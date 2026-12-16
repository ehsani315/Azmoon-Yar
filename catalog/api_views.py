import json
from functools import wraps
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from catalog.models import Subject, Chapter, Question, Choice
from exams.models import Exam


def superuser_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({'ok': False, 'error': 'Authentication required'}, status=401)
        if not request.user.is_superuser:
            return JsonResponse({'ok': False, 'error': 'Superuser access required'}, status=403)
        return view_func(request, *args, **kwargs)
    return _wrapped


@superuser_required
@require_GET
def superuser_stats(request):
    return JsonResponse({
        'ok': True,
        'users_count': User.objects.count(),
        'subjects_count': Subject.objects.count(),
        'chapters_count': Chapter.objects.count(),
        'questions_count': Question.objects.count(),
        'exams_count': Exam.objects.count(),
    })


@superuser_required
@require_GET
def superuser_questions(request):
    qs = Question.objects.select_related('chapter__subject').prefetch_related('choices').order_by('-id')[:100]
    data = []
    for q in qs:
        data.append({
            'id': q.id,
            'subject': q.chapter.subject.name,
            'chapter': q.chapter.name,
            'text': q.text,
            'question_type': q.question_type,
            'difficulty': q.difficulty,
            'degree': q.degree,
            'field': q.field,
            'author_year': q.author_year,
            'choices': [
                {'id': c.id, 'order': c.order, 'text': c.text, 'is_correct': c.is_correct}
                for c in q.choices.all()
            ],
        })
    return JsonResponse({'ok': True, 'count': len(data), 'questions': data})


@csrf_exempt
@superuser_required
@require_POST
def superuser_question_create(request):
    try:
        payload = json.loads(request.body or '{}')
    except json.JSONDecodeError:
        return JsonResponse({'ok': False, 'error': 'Invalid JSON'}, status=400)

    subj_name = (payload.get('subject') or '').strip()
    chap_name = (payload.get('chapter') or '').strip()
    text = (payload.get('text') or '').strip()
    choices = payload.get('choices') or []
    if not subj_name or not chap_name or not text or len(choices) < 2 or len(choices) > 4:
        return JsonResponse({'ok': False, 'error': 'subject, chapter, text, and 2 to 4 choices are required'}, status=400)

    subj, _ = Subject.objects.get_or_create(name=subj_name)
    chap, _ = Chapter.objects.get_or_create(subject=subj, name=chap_name)
    q = Question.objects.create(
        chapter=chap,
        text=text,
        question_type=payload.get('question_type', 'konkuri'),
        difficulty=payload.get('difficulty', 'medium'),
        degree=payload.get('degree', 'کارشناسی ارشد'),
        field=payload.get('field', 'مهندسی کامپیوتر'),
        author_year=int(payload.get('author_year') or 1403),
        explanation=payload.get('explanation', ''),
        is_ltr=bool(payload.get('is_ltr', False)),
    )
    for idx, ch in enumerate(choices[:4], 1):
        Choice.objects.create(
            question=q,
            text=ch.get('text', ''),
            is_correct=bool(ch.get('is_correct', False)),
            order=idx,
        )
    return JsonResponse({'ok': True, 'question_id': q.id}, status=201)
