from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
import json

from bookmarks.models import BookmarkedQuestion
from .models import Subject, Chapter, Question, Choice, QuestionReport


@login_required
def question_bank(request):
    qs = Question.objects.select_related('chapter__subject').prefetch_related('choices').order_by('-author_year', 'id')

    year = request.GET.get('year', '').strip()
    subject_id = request.GET.get('subject', '').strip()
    chapter_id = request.GET.get('chapter', '').strip()
    q_type = request.GET.get('question_type', '').strip()
    difficulty = request.GET.get('difficulty', '').strip()
    degree = request.GET.get('degree', '').strip()
    field = request.GET.get('field', '').strip()
    search = request.GET.get('q', '').strip()

    if year.isdigit():
        qs = qs.filter(author_year=int(year))
    if subject_id.isdigit():
        qs = qs.filter(chapter__subject_id=int(subject_id))
    if chapter_id.isdigit():
        qs = qs.filter(chapter_id=int(chapter_id))
    if q_type in ('konkuri', 'talifi'):
        qs = qs.filter(question_type=q_type)
    if difficulty in ('easy', 'medium', 'hard'):
        qs = qs.filter(difficulty=difficulty)
    if degree:
        qs = qs.filter(degree=degree)
    if field:
        qs = qs.filter(field=field)
    if search:
        qs = qs.filter(text__icontains=search) | qs.filter(explanation__icontains=search)

    filtered_ids = list(qs.values_list('id', flat=True))
    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get('page', 1))

    years_summary = list(
        Question.objects.values('author_year').annotate(cnt=Count('id')).order_by('-author_year')
    )
    bookmarked_ids = set(
        BookmarkedQuestion.objects.filter(user=request.user).values_list('question_id', flat=True)
    )

    return render(request, 'catalog/question_bank.html', {
        'page_obj': page_obj,
        'total_filtered': len(filtered_ids),
        'total_all': Question.objects.count(),
        'filtered_ids': filtered_ids,
        'years_summary': years_summary,
        'subjects': Subject.objects.prefetch_related('chapters').all(),
        'chapters': Chapter.objects.select_related('subject').all(),
        'degrees': list(Question.objects.order_by('degree').values_list('degree', flat=True).distinct()),
        'fields': list(Question.objects.order_by('field').values_list('field', flat=True).distinct()),
        'bookmarked_ids': bookmarked_ids,
        'filters': request.GET,
    })


def _is_admin(user):
    return user.is_superuser or (hasattr(user, 'profile') and user.profile.is_admin)


@login_required
def admin_panel(request):
    if not _is_admin(request.user):
        messages.error(request, 'دسترسی فقط برای مدیر سیستم مجاز است.')
        return redirect('dashboard:index')
    subjects = Subject.objects.prefetch_related('chapters').all()
    questions = Question.objects.select_related('chapter__subject').prefetch_related('choices').order_by('-id')
    reports = QuestionReport.objects.select_related('user', 'question').order_by('-created_at')[:20]
    return render(request, 'catalog/admin_panel.html', {
        'subjects': subjects,
        'questions': questions,
        'reports': reports,
    })


@login_required
@require_POST
def subject_create(request):
    if not _is_admin(request.user):
        return redirect('dashboard:index')
    name = request.POST.get('name', '').strip()
    description = request.POST.get('description', '').strip()
    if name:
        Subject.objects.create(name=name, description=description)
        messages.success(request, f'درس «{name}» اضافه شد.')
    return redirect('catalog:admin_panel')


@login_required
@require_POST
def chapter_create(request):
    if not _is_admin(request.user):
        return redirect('dashboard:index')
    subject = get_object_or_404(Subject, pk=request.POST.get('subject_id'))
    name = request.POST.get('name', '').strip()
    if name:
        Chapter.objects.create(subject=subject, name=name)
        messages.success(request, f'فصل «{name}» اضافه شد.')
    return redirect('catalog:admin_panel')


@login_required
def question_create(request):
    if not _is_admin(request.user):
        return redirect('dashboard:index')
    chapters = Chapter.objects.select_related('subject').all()
    if request.method == 'POST':
        chapter = get_object_or_404(Chapter, pk=request.POST.get('chapter_id'))
        q = Question.objects.create(
            chapter=chapter,
            text=request.POST.get('text', '').strip(),
            text_image=request.FILES.get('text_image'),
            question_type=request.POST.get('question_type', 'konkuri'),
            difficulty=request.POST.get('difficulty', 'medium'),
            degree=request.POST.get('degree', 'کارشناسی ارشد'),
            field=request.POST.get('field', 'مهندسی کامپیوتر').strip(),
            author_year=int(request.POST.get('author_year') or 1402),
            explanation=request.POST.get('explanation', '').strip(),
            explanation_image=request.FILES.get('explanation_image'),
            is_ltr=bool(request.POST.get('is_ltr')),
        )
        try:
            correct_idx = int(request.POST.get('correct_choice') or 1)
        except ValueError:
            correct_idx = 1
        if correct_idx not in (1, 2, 3, 4):
            correct_idx = 1
        for i in range(1, 5):
            c_text = request.POST.get(f'choice_{i}', '').strip()
            Choice.objects.create(
                question=q,
                text=c_text or f'گزینه {i}',
                image=request.FILES.get(f'choice_image_{i}'),
                is_correct=(i == correct_idx),
                order=i,
            )
        messages.success(request, 'سوال جدید با موفقیت ثبت شد.')
        return redirect('catalog:admin_panel')
    return render(request, 'catalog/question_form.html', {
        'chapters': chapters,
        'question': None,
    })


@login_required
def question_edit(request, pk):
    if not _is_admin(request.user):
        return redirect('dashboard:index')
    q = get_object_or_404(Question, pk=pk)
    chapters = Chapter.objects.select_related('subject').all()
    if request.method == 'POST':
        q.chapter = get_object_or_404(Chapter, pk=request.POST.get('chapter_id'))
        q.text = request.POST.get('text', '').strip()
        if request.FILES.get('text_image'):
            q.text_image = request.FILES['text_image']
        q.question_type = request.POST.get('question_type', 'konkuri')
        q.difficulty = request.POST.get('difficulty', 'medium')
        q.degree = request.POST.get('degree', 'کارشناسی ارشد')
        q.field = request.POST.get('field', 'مهندسی کامپیوتر').strip()
        q.author_year = int(request.POST.get('author_year') or 1402)
        q.explanation = request.POST.get('explanation', '').strip()
        if request.FILES.get('explanation_image'):
            q.explanation_image = request.FILES['explanation_image']
        q.is_ltr = bool(request.POST.get('is_ltr'))
        q.save()
        try:
            correct_idx = int(request.POST.get('correct_choice') or 1)
        except ValueError:
            correct_idx = 1
        if correct_idx not in (1, 2, 3, 4):
            correct_idx = 1
        choices = list(q.choices.order_by('order'))
        for i in range(1, 5):
            c_text = request.POST.get(f'choice_{i}', '').strip()
            if i - 1 < len(choices):
                ch = choices[i - 1]
                ch.text = c_text
                ch.is_correct = (i == correct_idx)
                if request.FILES.get(f'choice_image_{i}'):
                    ch.image = request.FILES[f'choice_image_{i}']
                ch.save()
            else:
                Choice.objects.create(question=q, text=c_text, is_correct=(i == correct_idx), order=i)
        messages.success(request, 'سوال ویرایش شد.')
        return redirect('catalog:admin_panel')
    return render(request, 'catalog/question_form.html', {
        'chapters': chapters,
        'question': q,
    })


@login_required
@require_POST
def question_delete(request, pk):
    if not _is_admin(request.user):
        return redirect('dashboard:index')
    q = get_object_or_404(Question, pk=pk)
    q.delete()
    messages.success(request, 'سوال حذف شد.')
    return redirect('catalog:admin_panel')


@login_required
@require_POST
def report_question(request):
    try:
        data = json.loads(request.body)
        q_id = data.get('question_id')
        reason = (data.get('reason') or '').strip()
    except Exception:
        q_id = request.POST.get('question_id')
        reason = (request.POST.get('reason') or '').strip()
    if not q_id or not reason:
        return JsonResponse({'ok': False, 'error': 'علت گزارش را وارد کنید.'}, status=400)
    q = get_object_or_404(Question, pk=q_id)
    QuestionReport.objects.create(user=request.user, question=q, reason=reason)
    return JsonResponse({'ok': True, 'message': 'گزارش شما با موفقیت ثبت شد.'})
