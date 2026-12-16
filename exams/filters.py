import random
from django.db.models import Case, When, IntegerField
from catalog.models import Question
from exams.models import ExamQuestion


def filter_questions_for_user(user, params, base_qs=None):
    """Apply wizard/bookmark filters to Question queryset and return filtered queryset."""
    qs = base_qs if base_qs is not None else Question.objects.all()

    chapter_ids = params.get('chapter_ids') or []
    if chapter_ids:
        qs = qs.filter(chapter_id__in=chapter_ids)
    elif params.get('subject_id'):
        qs = qs.filter(chapter__subject_id=int(params['subject_id']))

    q_type = params.get('question_type')
    if q_type in ('konkuri', 'talifi'):
        qs = qs.filter(question_type=q_type)

    fields = params.get('fields') or []
    if fields:
        qs = qs.filter(field__in=fields)

    degrees = params.get('degrees') or []
    if degrees:
        qs = qs.filter(degree__in=degrees)

    difficulties = params.get('difficulties') or []
    if difficulties:
        qs = qs.filter(difficulty__in=difficulties)

    year_from = params.get('year_from')
    year_to = params.get('year_to')
    if year_from:
        qs = qs.filter(author_year__gte=int(year_from))
    if year_to:
        qs = qs.filter(author_year__lte=int(year_to))

    cond = params.get('conditional_exclude', 'none')
    if cond and cond != 'none':
        user_eqs = ExamQuestion.objects.filter(exam__owner=user)
        seen_ids = set(user_eqs.values_list('question_id', flat=True))
        correct_ids = set(
            user_eqs.filter(selected_choice__is_correct=True).values_list('question_id', flat=True)
        )
        wrong_ids = set(
            user_eqs.filter(selected_choice__isnull=False, selected_choice__is_correct=False)
            .values_list('question_id', flat=True)
        )
        if cond == 'seen':
            qs = qs.exclude(id__in=seen_ids)
        elif cond == 'correct':
            qs = qs.exclude(id__in=correct_ids)
        elif cond == 'seen_wrong':
            qs = qs.filter(id__in=wrong_ids)
        elif cond == 'wrong_or_unanswered':
            qs = qs.exclude(id__in=correct_ids)

    return qs.distinct()


def order_questions(questions_list, mode):
    diff_rank = {'easy': 1, 'medium': 2, 'hard': 3}
    if mode == 'random':
        random.shuffle(questions_list)
    elif mode == 'hard_to_easy':
        questions_list.sort(key=lambda q: diff_rank.get(q.difficulty, 2), reverse=True)
    elif mode == 'easy_to_hard':
        questions_list.sort(key=lambda q: diff_rank.get(q.difficulty, 2))
    elif mode == 'new_to_old':
        questions_list.sort(key=lambda q: (q.author_year, q.id), reverse=True)
    elif mode == 'old_to_new':
        questions_list.sort(key=lambda q: (q.author_year, q.id))
    return questions_list
