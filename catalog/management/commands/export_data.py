import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from catalog.models import Subject


IMG_MARKER_RE = re.compile(r'\[\[img:([^\]]+)\]\]')


class Command(BaseCommand):
    help = 'Export subjects, chapters, questions and referenced images to a zip file.'

    def add_arguments(self, parser):
        parser.add_argument(
            'subjects',
            nargs='*',
            help='Subject names or IDs to export. Omit to export all subjects.',
        )
        parser.add_argument(
            '-o', '--output',
            default='azmoonyar-backup.zip',
            help='Path of the zip file to create (default: azmoonyar-backup.zip).',
        )

    def handle(self, *args, **options):
        subjects = self._select_subjects(options['subjects'])
        if not subjects:
            raise CommandError('No subjects found to export.')

        media_files = {}
        missing_media = set()

        def add_media(rel_path):
            rel_path = (rel_path or '').strip().lstrip('/')
            if rel_path.startswith('media/'):
                rel_path = rel_path[len('media/'):]
            if not rel_path or '..' in Path(rel_path).parts:
                return
            file_path = Path(settings.MEDIA_ROOT) / rel_path
            if file_path.is_file():
                media_files.setdefault(rel_path, file_path)
            else:
                missing_media.add(rel_path)

        def add_text_media(text):
            for raw in IMG_MARKER_RE.findall(text or ''):
                marker = raw.strip()
                if marker.startswith('/media/'):
                    add_media(marker[len('/media/'):])
                elif marker.startswith('media/'):
                    add_media(marker[len('media/'):])
                else:
                    add_media(marker)

        data = {
            'format': 'azmoonyar-data',
            'version': 1,
            'exported_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
            'subjects': [],
        }

        chapter_count = 0
        question_count = 0
        choice_count = 0

        for subject in subjects:
            subject_data = {
                'name': subject.name,
                'description': subject.description,
                'order': subject.order,
                'chapters': [],
            }
            chapters = subject.chapters.prefetch_related('questions__choices').order_by('order', 'id')
            for chapter in chapters:
                chapter_data = {
                    'name': chapter.name,
                    'order': chapter.order,
                    'questions': [],
                }
                questions = chapter.questions.prefetch_related('choices').order_by('id')
                for q in questions:
                    add_text_media(q.text)
                    add_text_media(q.explanation)
                    if q.text_image:
                        add_media(q.text_image.name)
                    if q.explanation_image:
                        add_media(q.explanation_image.name)

                    choices_data = []
                    for choice in q.choices.all():
                        add_text_media(choice.text)
                        if choice.image:
                            add_media(choice.image.name)
                        choices_data.append({
                            'text': choice.text,
                            'image': choice.image.name or None,
                            'is_correct': choice.is_correct,
                            'order': choice.order,
                        })

                    chapter_data['questions'].append({
                        'text': q.text,
                        'text_image': q.text_image.name or None,
                        'question_type': q.question_type,
                        'difficulty': q.difficulty,
                        'degree': q.degree,
                        'field': q.field,
                        'author_year': q.author_year,
                        'explanation': q.explanation,
                        'explanation_image': q.explanation_image.name or None,
                        'is_ltr': q.is_ltr,
                        'choices': choices_data,
                    })
                    question_count += 1
                    choice_count += len(choices_data)

                if chapter_data['questions']:
                    subject_data['chapters'].append(chapter_data)
                    chapter_count += 1

            data['subjects'].append(subject_data)

        output_path = Path(options['output']).expanduser()
        if output_path.parent and not output_path.parent.exists():
            output_path.parent.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(output_path, 'w', allowZip64=True) as zf:
            zf.writestr(
                'data.json',
                json.dumps(data, ensure_ascii=False, indent=1),
                compress_type=zipfile.ZIP_DEFLATED,
            )
            for rel_path, file_path in sorted(media_files.items()):
                zf.write(file_path, f'media/{rel_path}', compress_type=zipfile.ZIP_STORED)

        self.stdout.write(self.style.SUCCESS(
            f'Exported {len(subjects)} subject(s), {chapter_count} chapter(s), '
            f'{question_count} question(s), {choice_count} choice(s), '
            f'{len(media_files)} image(s) to {output_path.resolve()}'
        ))
        if missing_media:
            self.stdout.write(self.style.WARNING(
                f'Warning: {len(missing_media)} referenced image file(s) were missing and skipped: '
                + ', '.join(sorted(missing_media)[:5])
            ))

    def _select_subjects(self, keys):
        all_subjects = list(Subject.objects.order_by('order', 'id'))
        if not keys:
            return all_subjects

        selected = []
        unknown = []
        for key in keys:
            key = key.strip()
            match = None
            if key.isdigit():
                match = next((s for s in all_subjects if s.pk == int(key)), None)
            if match is None:
                matches = [s for s in all_subjects if s.name.lower() == key.lower()]
                if len(matches) > 1:
                    raise CommandError(f'Subject name is ambiguous: {key}')
                match = matches[0] if matches else None
            if match is None:
                unknown.append(key)
            elif match not in selected:
                selected.append(match)

        if unknown:
            raise CommandError('Unknown subject(s): ' + ', '.join(unknown))
        return selected
