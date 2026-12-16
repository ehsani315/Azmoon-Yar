import json
import zipfile
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.models import Chapter, Choice, Question, Subject


QUESTION_TYPES = {'konkuri', 'talifi'}
DIFFICULTIES = {'easy', 'medium', 'hard'}


class Command(BaseCommand):
    help = 'Import subjects, chapters, questions and images from a zip file made by export_data.'

    def add_arguments(self, parser):
        parser.add_argument(
            'zip_file',
            help='Path to the zip file made by export_data.',
        )
        parser.add_argument(
            '--subject',
            action='append',
            default=[],
            dest='subjects',
            help='Import only this subject (name, case-insensitive). Repeat for more subjects. Default: all subjects in the zip.',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Validate the zip and report counts without writing anything.',
        )

    def handle(self, *args, **options):
        zip_path = Path(options['zip_file']).expanduser()
        if not zip_path.is_file():
            raise CommandError(f'Zip file not found: {zip_path}')

        dry_run = options['dry_run']
        try:
            zf = zipfile.ZipFile(zip_path, 'r')
        except zipfile.BadZipFile as exc:
            raise CommandError(f'Not a valid zip file: {exc}')

        with zf:
            names = zf.namelist()
            if 'data.json' not in names:
                raise CommandError('data.json is missing from the zip file.')

            try:
                data = json.loads(zf.read('data.json').decode('utf-8'))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise CommandError(f'Invalid data.json: {exc}')

            if data.get('format') != 'azmoonyar-data':
                raise CommandError('Unsupported data format in data.json.')
            if not isinstance(data.get('subjects'), list):
                raise CommandError('data.json has no subjects list.')

            subjects_data = self._filter_subjects(data['subjects'], options['subjects'])
            media_entries = self._media_entries(names)

            stats = {
                'subjects_created': 0,
                'subjects_existing': 0,
                'chapters_created': 0,
                'chapters_existing': 0,
                'questions_created': 0,
                'questions_skipped': 0,
                'images_extracted': 0,
                'images_existing': 0,
            }

            if dry_run:
                self._import_subjects(subjects_data, stats, simulate=True)
                for rel_path in media_entries:
                    if (Path(settings.MEDIA_ROOT) / rel_path).is_file():
                        stats['images_existing'] += 1
                    else:
                        stats['images_extracted'] += 1
                prefix = 'Dry run: would import'
            else:
                with transaction.atomic():
                    self._import_subjects(subjects_data, stats, simulate=False)
                for rel_path in media_entries:
                    dest = Path(settings.MEDIA_ROOT) / rel_path
                    if dest.is_file():
                        stats['images_existing'] += 1
                        continue
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(f'media/{rel_path}') as src, open(dest, 'wb') as out:
                        out.write(src.read())
                    stats['images_extracted'] += 1
                prefix = 'Imported'

        self.stdout.write(self.style.SUCCESS(
            f'{prefix} {stats["subjects_created"]} new subject(s) '
            f'({stats["subjects_existing"]} already existed), '
            f'{stats["chapters_created"]} new chapter(s) '
            f'({stats["chapters_existing"]} already existed), '
            f'{stats["questions_created"]} new question(s) '
            f'({stats["questions_skipped"]} duplicate(s) skipped), '
            f'{stats["images_extracted"]} new image(s) '
            f'({stats["images_existing"]} already existed).'
        ))

    def _filter_subjects(self, subjects_data, wanted):
        if not wanted:
            return subjects_data

        wanted_lower = {w.strip().lower() for w in wanted if w.strip()}
        selected = [s for s in subjects_data if str(s.get('name', '')).lower() in wanted_lower]
        found_lower = {str(s.get('name', '')).lower() for s in selected}
        unknown = [w for w in wanted if w.strip().lower() not in found_lower]
        if unknown:
            raise CommandError('Subject(s) not found in the zip: ' + ', '.join(unknown))
        if not selected:
            raise CommandError('No subjects selected for import.')
        return selected

    def _media_entries(self, names):
        entries = []
        for name in names:
            if not name.startswith('media/') or name.endswith('/'):
                continue
            rel_path = name[len('media/'):]
            if not rel_path or rel_path.startswith('/') or '\\' in rel_path:
                raise CommandError(f'Unsafe media path in zip: {name}')
            if '..' in Path(rel_path).parts:
                raise CommandError(f'Unsafe media path in zip: {name}')
            entries.append(rel_path)
        return sorted(set(entries))

    def _import_subjects(self, subjects_data, stats, simulate):
        for subject_data in subjects_data:
            name = str(subject_data.get('name', '')).strip()
            if not name:
                raise CommandError('A subject in data.json has no name.')

            subject = Subject.objects.filter(name__iexact=name).order_by('id').first()
            if subject is None:
                stats['subjects_created'] += 1
                if not simulate:
                    subject = Subject.objects.create(
                        name=name,
                        description=str(subject_data.get('description') or ''),
                        order=int(subject_data.get('order') or 0),
                    )
            else:
                stats['subjects_existing'] += 1

            for chapter_data in subject_data.get('chapters') or []:
                chapter_name = str(chapter_data.get('name', '')).strip()
                if not chapter_name:
                    raise CommandError(f'Subject "{name}" has a chapter with no name.')

                chapter = None
                if subject is not None:
                    chapter = Chapter.objects.filter(subject=subject, name__iexact=chapter_name).order_by('id').first()

                if chapter is None:
                    stats['chapters_created'] += 1
                    if not simulate:
                        chapter = Chapter.objects.create(
                            subject=subject,
                            name=chapter_name,
                            order=int(chapter_data.get('order') or 0),
                        )
                else:
                    stats['chapters_existing'] += 1

                for q_data in chapter_data.get('questions') or []:
                    text = str(q_data.get('text') or '')
                    exists = False
                    if chapter is not None:
                        exists = Question.objects.filter(chapter=chapter, text=text).exists()
                    if exists:
                        stats['questions_skipped'] += 1
                        continue

                    choices_data = q_data.get('choices') or []
                    if not choices_data:
                        raise CommandError(
                            f'Question in "{name}" / "{chapter_name}" has no choices: {text[:60]}'
                        )

                    stats['questions_created'] += 1
                    if simulate:
                        continue

                    question = Question.objects.create(
                        chapter=chapter,
                        text=text,
                        text_image=q_data.get('text_image') or None,
                        question_type=self._choice_or(q_data.get('question_type'), QUESTION_TYPES, 'konkuri'),
                        difficulty=self._choice_or(q_data.get('difficulty'), DIFFICULTIES, 'medium'),
                        degree=str(q_data.get('degree') or 'کارشناسی ارشد'),
                        field=str(q_data.get('field') or 'مهندسی کامپیوتر'),
                        author_year=int(q_data.get('author_year') or 1402),
                        explanation=str(q_data.get('explanation') or ''),
                        explanation_image=q_data.get('explanation_image') or None,
                        is_ltr=bool(q_data.get('is_ltr', False)),
                    )
                    for idx, c_data in enumerate(choices_data, start=1):
                        Choice.objects.create(
                            question=question,
                            text=str(c_data.get('text') or ''),
                            image=c_data.get('image') or None,
                            is_correct=bool(c_data.get('is_correct', False)),
                            order=int(c_data.get('order') or idx),
                        )

    @staticmethod
    def _choice_or(value, allowed, default):
        return value if value in allowed else default
