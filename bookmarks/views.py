import json
from django.contrib.auth.decorators import login_required
from django.db.models import Min, Max
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from catalog.models import Subject, Chapter, Question
from exams.filters import order_questions
from exams.models import Exam, ExamQuestion
from .models import BookmarkedQuestion


def _filtered_bookmarks(user, params):
    qs = BookmarkedQuestion.objects.filter(user=user).select_related(
        'question__chapter__subject'
    ).prefetch_related('question__choices')

    subj_id = params.get('subject')
    if subj_id and subj_id.isdigit():
        qs = qs.filter(question__chapter__subject_id=int(subj_id))

    chap_id = params.get('chapter')
    if chap_id and chap_id.isdigit():
        qs = qs.filter(question__chapter_id=int(chap_id))

    q_type = params.get('question_type')
    if q_type in ('konkuri', 'talifi'):
        qs = qs.filter(question__question_type=q_type)

    diff = params.get('difficulty')
    if diff in ('easy', 'medium', 'hard'):
        qs = qs.filter(question__difficulty=diff)

    degree = params.get('degree')
    if degree:
        qs = qs.filter(question__degree=degree)

    field = params.get('field')
    if field:
        qs = qs.filter(question__field=field)

    year_from = params.get('year_from')
    if year_from and year_from.isdigit():
        qs = qs.filter(question__author_year__gte=int(year_from))

    year_to = params.get('year_to')
    if year_to and year_to.isdigit():
        qs = qs.filter(question__author_year__lte=int(year_to))

    search = (params.get('q') or '').strip()
    if search:
        qs = qs.filter(question__text__icontains=search)

    return qs


@login_required
def bookmark_list(request):
    bookmarks = _filtered_bookmarks(request.user, request.GET)
    subjects = Subject.objects.all()
    chapters = Chapter.objects.select_related('subject').all()
    fields = list(Question.objects.values_list('field', flat=True).distinct())
    degrees = list(Question.objects.values_list('degree', flat=True).distinct())
    year_bounds = Question.objects.aggregate(min_y=Min('author_year'), max_y=Max('author_year'))

    return render(request, 'bookmarks/list.html', {
        'bookmarks': bookmarks,
        'subjects': subjects,
        'chapters': chapters,
        'fields': fields,
        'degrees': degrees,
        'min_year': year_bounds['min_y'] or 1395,
        'max_year': year_bounds['max_y'] or 1404,
        'filtered_ids': [b.question_id for b in bookmarks],
        'filters': request.GET,
    })


@login_required
@require_POST
def toggle_bookmark_api(request):
    data = json.loads(request.body or '{}')
    q_id = data.get('question_id')
    q = get_object_or_404(Question, pk=q_id)
    obj = BookmarkedQuestion.objects.filter(user=request.user, question=q).first()
    if obj:
        obj.delete()
        bookmarked = False
    else:
        BookmarkedQuestion.objects.create(user=request.user, question=q)
        bookmarked = True

    eq_id = data.get('eq_id')
    if eq_id:
        ExamQuestion.objects.filter(pk=eq_id, exam__owner=request.user).update(is_flagged=bookmarked)

    return JsonResponse({'ok': True, 'bookmarked': bookmarked})


@login_required
@require_POST
def update_bookmark_note_api(request):
    data = json.loads(request.body or '{}')
    q_id = data.get('question_id')
    note = data.get('note', '')
    bm = get_object_or_404(BookmarkedQuestion, user=request.user, question_id=q_id)
    bm.note = note
    bm.save(update_fields=['note'])
    return JsonResponse({'ok': True})


@login_required
@require_POST
def create_exam_from_bookmarks(request):
    data = json.loads(request.body or '{}')
    q_ids = data.get('question_ids') or []
    questions = list(Question.objects.filter(
        id__in=q_ids,
        bookmarks__user=request.user,
    ).distinct())

    if not questions:
        return JsonResponse({'ok': False, 'error': 'هیچ سوال منتخبی برای ساخت آزمون وجود ندارد.'}, status=400)

    title = (data.get('title') or '').strip() or 'آزمون سوالات منتخب'
    exam_type = data.get('exam_type', 'exam')
    order_mode = data.get('question_order_mode', 'random')
    count = int(data.get('questions_count') or len(questions))

    order_questions(questions, order_mode)
    selected = questions[:count]

    total_seconds = None
    if exam_type == 'exam':
        mins = int(data.get('time_minutes') or max(5, len(selected) * 2))
        total_seconds = mins * 60

    exam = Exam.objects.create(
        owner=request.user,
        title=title,
        exam_type=exam_type,
        total_time_seconds=total_seconds,
        question_order_mode=order_mode,
        status='not_started',
    )
    for idx, q in enumerate(selected, 1):
        ExamQuestion.objects.create(exam=exam, question=q, order=idx)

    take_url = reverse('exams:take_q' if exam_type == 'question_by_question' else 'exams:take', args=[exam.id])
    return JsonResponse({'ok': True, 'exam_id': exam.id, 'take_url': take_url})
