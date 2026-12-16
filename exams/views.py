import json
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Min, Max
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from bookmarks.models import BookmarkedQuestion
from catalog.models import Subject, Question, Choice
from .filters import filter_questions_for_user, order_questions
from .models import Exam, ExamFolder, ExamQuestion


@login_required
def exam_list(request):
    user = request.user
    folders = ExamFolder.objects.filter(owner=user)
    exams = Exam.objects.filter(owner=user).prefetch_related('folders', 'exam_questions__question__chapter__subject')

    folder_id = request.GET.get('folder', 'all')
    if folder_id != 'all' and folder_id.isdigit():
        exams = exams.filter(folders__id=int(folder_id))

    tab = request.GET.get('tab', 'recent')
    if tab == 'flagged':
        exams = exams.filter(is_flagged=True)
    elif tab in ('not_started', 'completed', 'half_finished'):
        exams = exams.filter(status=tab)

    search = request.GET.get('q', '').strip()
    if search:
        exams = exams.filter(title__icontains=search)

    subjects = Subject.objects.prefetch_related('chapters').all()
    fields = list(Question.objects.values_list('field', flat=True).distinct())
    degrees = list(Question.objects.values_list('degree', flat=True).distinct())
    year_bounds = Question.objects.aggregate(min_y=Min('author_year'), max_y=Max('author_year'))

    return render(request, 'exams/list.html', {
        'exams': exams,
        'folders': folders,
        'active_folder': folder_id,
        'active_tab': tab,
        'search_query': search,
        'subjects': subjects,
        'fields': fields,
        'degrees': degrees,
        'min_year': year_bounds['min_y'] or 1395,
        'max_year': year_bounds['max_y'] or 1404,
    })


@login_required
@require_POST
def folder_create(request):
    name = request.POST.get('name', '').strip()
    if name:
        ExamFolder.objects.get_or_create(owner=request.user, name=name)
    return redirect('exams:list')


@login_required
@require_POST
def folder_rename(request, pk):
    folder = get_object_or_404(ExamFolder, pk=pk, owner=request.user)
    name = request.POST.get('name', '').strip()
    if name:
        folder.name = name
        folder.save()
    return redirect('exams:list')


@login_required
@require_POST
def folder_delete(request, pk):
    folder = get_object_or_404(ExamFolder, pk=pk, owner=request.user)
    folder.delete()
    return redirect('exams:list')


@login_required
@require_POST
def toggle_exam_flag(request, pk):
    exam = get_object_or_404(Exam, pk=pk, owner=request.user)
    exam.is_flagged = not exam.is_flagged
    exam.save(update_fields=['is_flagged'])
    return JsonResponse({'ok': True, 'is_flagged': exam.is_flagged})


@login_required
@require_POST
def toggle_exam_folder(request, pk):
    exam = get_object_or_404(Exam, pk=pk, owner=request.user)
    data = json.loads(request.body)
    folder = get_object_or_404(ExamFolder, pk=data.get('folder_id'), owner=request.user)
    if exam.folders.filter(pk=folder.pk).exists():
        exam.folders.remove(folder)
        attached = False
    else:
        exam.folders.add(folder)
        attached = True
    return JsonResponse({'ok': True, 'attached': attached})


@login_required
@require_POST
def filter_count_api(request):
    data = json.loads(request.body or '{}')
    qs = filter_questions_for_user(request.user, data)
    total = qs.count()
    subj_rows = qs.values('chapter__subject_id', 'chapter__subject__name').annotate(cnt=Count('id'))
    per_subject = [
        {'id': r['chapter__subject_id'], 'name': r['chapter__subject__name'], 'count': r['cnt']}
        for r in subj_rows
    ]
    diff_rows = qs.values('difficulty').annotate(cnt=Count('id'))
    per_diff = {'easy': 0, 'medium': 0, 'hard': 0}
    for r in diff_rows:
        per_diff[r['difficulty']] = r['cnt']

    return JsonResponse({
        'total': total,
        'per_subject': per_subject,
        'per_difficulty': per_diff,
    })


@login_required
@require_POST
def exam_create_api(request):
    try:
        data = json.loads(request.body or '{}')
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'درخواست نامعتبر است.'}, status=400)

    title = (data.get('title') or '').strip() or 'آزمون جدید'
    exam_type = data.get('exam_type', 'exam')
    if exam_type not in ('exam', 'question_by_question'):
        exam_type = 'exam'
    order_mode = data.get('question_order_mode', 'random')
    time_minutes = data.get('time_minutes')

    qs = filter_questions_for_user(request.user, data)
    selected_questions = []

    def _safe_int(val, default=0):
        try:
            return max(0, int(val))
        except (TypeError, ValueError):
            return default

    if data.get('equal_per_subject') and data.get('per_subject_counts'):
        counts_map = data.get('per_subject_counts') or {}
        for sid, cnt in counts_map.items():
            c = _safe_int(cnt, 0)
            if c > 0:
                sub_qs = list(qs.filter(chapter__subject_id=_safe_int(sid)))
                order_questions(sub_qs, order_mode)
                selected_questions.extend(sub_qs[:c])
    elif data.get('by_difficulty') and data.get('difficulty_counts'):
        d_map = data.get('difficulty_counts') or {}
        for diff in ('easy', 'medium', 'hard'):
            c = _safe_int(d_map.get(diff), 0)
            if c > 0:
                d_qs = list(qs.filter(difficulty=diff))
                order_questions(d_qs, order_mode)
                selected_questions.extend(d_qs[:c])
    else:
        count = max(1, _safe_int(data.get('questions_count'), 10))
        all_qs = list(qs)
        order_questions(all_qs, order_mode)
        selected_questions = all_qs[:count]

    if not selected_questions:
        return JsonResponse({'ok': False, 'error': 'هیچ سوالی با فیلترهای انتخابی یافت نشد.'}, status=400)

    order_questions(selected_questions, order_mode)

    total_seconds = None
    if exam_type == 'exam':
        mins = max(1, _safe_int(time_minutes, max(5, len(selected_questions) * 2)))
        total_seconds = mins * 60

    exam = Exam.objects.create(
        owner=request.user,
        title=title,
        exam_type=exam_type,
        total_time_seconds=total_seconds,
        question_order_mode=order_mode,
        status='not_started',
    )
    for idx, q in enumerate(selected_questions, 1):
        ExamQuestion.objects.create(exam=exam, question=q, order=idx)

    take_url = reverse('exams:take_q' if exam_type == 'question_by_question' else 'exams:take', args=[exam.id])
    return JsonResponse({'ok': True, 'exam_id': exam.id, 'take_url': take_url})


def _ensure_exam_started(exam):
    if exam.status in ('not_started', 'half_finished'):
        if not exam.started_at:
            exam.started_at = timezone.now()
        exam.status = 'in_progress'
        exam.save(update_fields=['started_at', 'status'])


def _remaining_seconds(exam):
    if exam.total_time_seconds is None:
        return None
    if not exam.started_at:
        return exam.total_time_seconds
    elapsed = int((timezone.now() - exam.started_at).total_seconds())
    # If resumed from half_finished, use stored elapsed_seconds
    used = max(exam.elapsed_seconds, elapsed) if exam.status == 'half_finished' else exam.elapsed_seconds + elapsed
    # Simpler & consistent: track elapsed_seconds on pause, and on resume set started_at = now
    rem = exam.total_time_seconds - (exam.elapsed_seconds + elapsed)
    return max(0, rem)


@login_required
def exam_take(request, pk):
    exam = get_object_or_404(Exam, pk=pk, owner=request.user)
    if exam.status == 'completed':
        return redirect('exams:analysis', pk=exam.id)
    if exam.exam_type == 'question_by_question':
        return redirect('exams:take_q', pk=exam.id)

    if exam.status in ('not_started', 'half_finished'):
        exam.started_at = timezone.now()
        exam.status = 'in_progress'
        exam.save(update_fields=['started_at', 'status'])

    eqs = exam.exam_questions.select_related('question__chapter__subject', 'selected_choice').prefetch_related('question__choices')
    paginator = Paginator(eqs, 10)
    page_num = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_num)

    bookmarked_ids = set(
        BookmarkedQuestion.objects.filter(user=request.user).values_list('question_id', flat=True)
    )

    remaining = _remaining_seconds(exam)
    return render(request, 'exam_take/exam_mode.html', {
        'exam': exam,
        'all_eqs': eqs,
        'page_obj': page_obj,
        'bookmarked_ids': bookmarked_ids,
        'remaining_seconds': remaining,
    })


@login_required
def exam_take_q(request, pk):
    exam = get_object_or_404(Exam, pk=pk, owner=request.user)
    if exam.status == 'completed':
        return redirect('exams:analysis', pk=exam.id)

    if exam.status in ('not_started', 'half_finished'):
        exam.started_at = timezone.now()
        exam.status = 'in_progress'
        exam.save(update_fields=['started_at', 'status'])

    all_eqs = list(
        exam.exam_questions.select_related('question__chapter__subject', 'selected_choice')
        .prefetch_related('question__choices')
    )
    total_q = len(all_eqs)
    idx = int(request.GET.get('q', 1))
    if idx < 1:
        idx = 1
    if idx > total_q:
        idx = total_q

    current_eq = all_eqs[idx - 1] if total_q > 0 else None
    is_bookmarked = False
    if current_eq:
        is_bookmarked = BookmarkedQuestion.objects.filter(user=request.user, question=current_eq.question).exists()

    return render(request, 'exam_take/q_by_q_mode.html', {
        'exam': exam,
        'all_eqs': all_eqs,
        'current_eq': current_eq,
        'q_index': idx,
        'total_q': total_q,
        'is_bookmarked': is_bookmarked,
        'remaining_seconds': _remaining_seconds(exam),
    })


@login_required
@require_POST
def save_answer_api(request, pk):
    exam = get_object_or_404(Exam, pk=pk, owner=request.user)
    data = json.loads(request.body or '{}')
    eq = get_object_or_404(ExamQuestion, pk=data.get('eq_id'), exam=exam)

    if 'choice_id' in data:
        cid = data.get('choice_id')
        if cid is None:
            eq.selected_choice = None
            eq.answered_at = None
        else:
            choice = get_object_or_404(Choice, pk=cid, question=eq.question)
            eq.selected_choice = choice
            eq.answered_at = timezone.now()
            eq.is_skipped = False

    if 'is_skipped' in data:
        eq.is_skipped = bool(data['is_skipped'])
        if eq.is_skipped:
            eq.selected_choice = None

    if 'toggle_mark_choice_id' in data:
        cid = int(data['toggle_mark_choice_id'])
        marked = list(eq.marked_choice_ids or [])
        if cid in marked:
            marked.remove(cid)
        else:
            marked.append(cid)
        eq.marked_choice_ids = marked
        eq.is_marked = len(marked) > 0

    if 'note' in data:
        eq.note = data['note']

    eq.save()

    correct_choice = eq.question.correct_choice
    is_correct = bool(eq.selected_choice and eq.selected_choice.is_correct)
    return JsonResponse({
        'ok': True,
        'is_correct': is_correct,
        'is_answered': eq.selected_choice_id is not None,
        'correct_choice_id': correct_choice.id if correct_choice else None,
        'correct_choice_order': correct_choice.order if correct_choice else None,
        'explanation': eq.question.explanation,
        'marked_choice_ids': eq.marked_choice_ids,
        'answered_count': exam.exam_questions.filter(selected_choice__isnull=False).count(),
        'correct_count': exam.correct_count,
        'unanswered_count': exam.unanswered_count,
    })


@login_required
@require_POST
def pause_exam(request, pk):
    exam = get_object_or_404(Exam, pk=pk, owner=request.user)
    if exam.started_at and exam.status == 'in_progress':
        delta = int((timezone.now() - exam.started_at).total_seconds())
        exam.elapsed_seconds += max(0, delta)
    exam.status = 'half_finished'
    exam.save(update_fields=['elapsed_seconds', 'status'])
    if request.headers.get('Accept') == 'application/json':
        return JsonResponse({'ok': True, 'redirect_url': reverse('exams:list')})
    return redirect('exams:list')


@login_required
@require_POST
def finish_exam(request, pk):
    exam = get_object_or_404(Exam, pk=pk, owner=request.user)
    if exam.started_at and exam.status == 'in_progress':
        delta = int((timezone.now() - exam.started_at).total_seconds())
        exam.elapsed_seconds += max(0, delta)
    exam.status = 'completed'
    exam.finished_at = timezone.now()
    exam.save(update_fields=['elapsed_seconds', 'status', 'finished_at'])
    if request.headers.get('Accept') == 'application/json':
        return JsonResponse({'ok': True, 'redirect_url': reverse('exams:analysis', args=[exam.id])})
    return redirect('exams:analysis', pk=exam.id)


def _konkur_metrics(correct, wrong, total):
    if total <= 0:
        return {
            'percent': 0.0,
            'raw_percent': 0.0,
            'taraz': 0,
            'rating_label': 'بدون داده',
            'rating_stars': 0,
            'rating_color': 'gray',
            'rank_est': '-',
        }
    percent = round(((3 * correct - wrong) / (3 * total)) * 100, 1)
    raw_percent = round((correct / total) * 100, 1)
    taraz = max(0, min(10000, int(round(5000 + percent * 50))))
    if percent >= 75:
        rating_label, rating_stars, rating_color, rank_est = 'فوق‌العاده (رتبه برتر)', 5, 'success', 'تراز طلایی کنکور'
    elif percent >= 55:
        rating_label, rating_stars, rating_color, rank_est = 'خیلی خوب (قبولی رقابتی)', 4, 'success', 'شانس بالای قبولی'
    elif percent >= 35:
        rating_label, rating_stars, rating_color, rank_est = 'متوسط (در مسیر پیشرفت)', 3, 'primary', 'نیاز به تثبیت مباحث'
    elif percent >= 15:
        rating_label, rating_stars, rating_color, rank_est = 'ضعیف (نیازمند تمرین)', 2, 'warning', 'نیاز به مرور و تست بیشتر'
    else:
        rating_label, rating_stars, rating_color, rank_est = 'نمره منفی / بازبینی جدی', 1, 'error', 'کاهش خطا و تست زنی هدفمند'
    return {
        'percent': percent,
        'raw_percent': raw_percent,
        'taraz': taraz,
        'rating_label': rating_label,
        'rating_stars': rating_stars,
        'rating_color': rating_color,
        'rank_est': rank_est,
    }


@login_required
def exam_analysis(request, pk):
    exam = get_object_or_404(Exam, pk=pk, owner=request.user)
    filter_mode = request.GET.get('filter', 'all')
    all_eqs = list(
        exam.exam_questions.select_related('question__chapter__subject', 'selected_choice')
        .prefetch_related('question__choices')
    )
    if filter_mode == 'correct':
        eqs = [e for e in all_eqs if e.selected_choice and e.selected_choice.is_correct]
    elif filter_mode == 'wrong':
        eqs = [e for e in all_eqs if e.selected_choice and not e.selected_choice.is_correct]
    elif filter_mode == 'unanswered':
        eqs = [e for e in all_eqs if not e.selected_choice]
    else:
        eqs = all_eqs

    total = len(all_eqs)
    correct = sum(1 for e in all_eqs if e.selected_choice and e.selected_choice.is_correct)
    wrong = sum(1 for e in all_eqs if e.selected_choice and not e.selected_choice.is_correct)
    unanswered = total - correct - wrong
    metrics = _konkur_metrics(correct, wrong, total)

    # Per-subject breakdown
    subj_stats = {}
    for e in all_eqs:
        s_name = e.question.chapter.subject.name
        st = subj_stats.setdefault(s_name, {'name': s_name, 'total': 0, 'correct': 0, 'wrong': 0, 'unanswered': 0})
        st['total'] += 1
        if e.selected_choice:
            if e.selected_choice.is_correct:
                st['correct'] += 1
            else:
                st['wrong'] += 1
        else:
            st['unanswered'] += 1
    subject_breakdown = []
    for st in subj_stats.values():
        st.update(_konkur_metrics(st['correct'], st['wrong'], st['total']))
        subject_breakdown.append(st)

    bookmarked_ids = set(
        BookmarkedQuestion.objects.filter(user=request.user).values_list('question_id', flat=True)
    )

    return render(request, 'analysis/detail.html', {
        'exam': exam,
        'exam_questions': eqs,
        'filter_mode': filter_mode,
        'total': total,
        'correct': correct,
        'wrong': wrong,
        'unanswered': unanswered,
        'percent': metrics['percent'],
        'raw_percent': metrics['raw_percent'],
        'taraz': metrics['taraz'],
        'metrics': metrics,
        'subject_breakdown': subject_breakdown,
        'bookmarked_ids': bookmarked_ids,
    })
