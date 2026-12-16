import json
from datetime import timedelta
import jdatetime
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_POST

from bookmarks.models import BookmarkedQuestion
from catalog.models import Subject
from exams.models import Exam, ExamQuestion
from .models import DailyNote

PERSIAN_MONTHS = [
    '', 'فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
    'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند'
]


def _build_jalali_calendar(user):
    today_g = timezone.localdate()
    today_j = jdatetime.date.fromgregorian(date=today_g)
    first_j = jdatetime.date(today_j.year, today_j.month, 1)
    # jdatetime weekday(): Sat=0, Sun=1, ..., Fri=6
    start_pad = first_j.weekday()
    if today_j.month < 12:
        next_month_first = jdatetime.date(today_j.year, today_j.month + 1, 1)
    else:
        next_month_first = jdatetime.date(today_j.year + 1, 1, 1)
    days_in_month = (next_month_first - first_j).days

    first_g = first_j.togregorian()
    last_g = (next_month_first - jdatetime.timedelta(days=1)).togregorian()
    notes_map = {}
    for n in DailyNote.objects.filter(user=user, date__range=(first_g, last_g)):
        iso = n.date.isoformat()
        notes_map.setdefault(iso, []).append({'id': n.id, 'text': n.text})

    cells = [None] * start_pad
    for day in range(1, days_in_month + 1):
        jd = jdatetime.date(today_j.year, today_j.month, day)
        gd = jd.togregorian()
        iso = gd.isoformat()
        day_notes = notes_map.get(iso, [])
        cells.append({
            'j_day': day,
            'iso': iso,
            'is_today': gd == today_g,
            'has_note': len(day_notes) > 0,
            'note_count': len(day_notes),
        })
    return {
        'month_name': PERSIAN_MONTHS[today_j.month],
        'year': today_j.year,
        'today_iso': today_g.isoformat(),
        'today_label': f'{today_j.day} {PERSIAN_MONTHS[today_j.month]}',
        'cells': cells,
        'notes_map': notes_map,
    }


def _compute_performance(user, period='weekly', subject_id='all'):
    now = timezone.now()
    if period == 'weekly':
        since = now - timedelta(days=7)
    elif period == 'monthly':
        since = now - timedelta(days=30)
    else:
        since = now - timedelta(days=365)

    qs = ExamQuestion.objects.filter(exam__owner=user, exam__created_at__gte=since)
    if subject_id and subject_id != 'all':
        qs = qs.filter(question__chapter__subject_id=subject_id)

    correct = qs.filter(selected_choice__is_correct=True).count()
    wrong = qs.filter(selected_choice__isnull=False, selected_choice__is_correct=False).count()
    unanswered = qs.filter(selected_choice__isnull=True).count()
    total = correct + wrong + unanswered
    return {
        'correct': correct,
        'wrong': wrong,
        'unanswered': unanswered,
        'total': total,
    }


@login_required
def index(request):
    user = request.user
    now = timezone.now()
    today_g = timezone.localdate()

    recent_exams = Exam.objects.filter(owner=user).order_by('-created_at')[:6]
    flagged_exams = Exam.objects.filter(owner=user, is_flagged=True).order_by('-created_at')[:6]

    period = request.GET.get('period', 'weekly')
    subject_id = request.GET.get('subject', 'all')
    perf = _compute_performance(user, period, subject_id)

    total_exams = Exam.objects.filter(owner=user).count()
    total_answered = ExamQuestion.objects.filter(exam__owner=user, selected_choice__isnull=False).count()
    total_bookmarked = BookmarkedQuestion.objects.filter(user=user).count()
    total_flagged = Exam.objects.filter(owner=user, is_flagged=True).count()

    today_tests = ExamQuestion.objects.filter(exam__owner=user, answered_at__date=today_g).count()
    week_tests = ExamQuestion.objects.filter(exam__owner=user, answered_at__gte=now - timedelta(days=7)).count()
    month_tests = ExamQuestion.objects.filter(exam__owner=user, answered_at__gte=now - timedelta(days=30)).count()

    upcoming_notes = DailyNote.objects.filter(user=user, date__gte=today_g).order_by('date')[:8]

    return render(request, 'dashboard/index.html', {
        'recent_exams': recent_exams,
        'flagged_exams': flagged_exams,
        'calendar': _build_jalali_calendar(user),
        'upcoming_notes': upcoming_notes,
        'subjects': Subject.objects.all(),
        'perf': perf,
        'period': period,
        'subject_id': str(subject_id),
        'stats': {
            'total_exams': total_exams,
            'total_answered': total_answered,
            'total_bookmarked': total_bookmarked,
            'total_flagged': total_flagged,
            'today_tests': today_tests,
            'week_tests': week_tests,
            'month_tests': month_tests,
        },
    })


@login_required
@require_POST
def save_note(request):
    try:
        data = json.loads(request.body)
        date_str = data.get('date')
        text = (data.get('text') or '').strip()
    except Exception:
        date_str = request.POST.get('date')
        text = (request.POST.get('text') or '').strip()

    if not date_str or not text:
        return JsonResponse({'ok': False, 'error': 'تاریخ و متن یادداشت الزامی است.'}, status=400)

    note = DailyNote.objects.create(
        user=request.user,
        date=date_str,
        text=text,
    )
    return JsonResponse({'ok': True, 'id': note.id, 'date': str(note.date), 'text': note.text})


@login_required
@require_POST
def delete_note(request, pk):
    DailyNote.objects.filter(pk=pk, user=request.user).delete()
    return JsonResponse({'ok': True})


@login_required
def performance_api(request):
    period = request.GET.get('period', 'weekly')
    subject_id = request.GET.get('subject', 'all')
    return JsonResponse(_compute_performance(request.user, period, subject_id))
