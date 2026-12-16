from django.db import models
from django.contrib.auth.models import User
from catalog.models import Question, Choice


class ExamFolder(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exam_folders')
    name = models.CharField(max_length=100, verbose_name='نام فولدر')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        unique_together = ('owner', 'name')
        verbose_name = 'فولدر آزمون'
        verbose_name_plural = 'فولدرهای آزمون'

    def __str__(self):
        return self.name


class Exam(models.Model):
    TYPE_CHOICES = [
        ('exam', 'آزمونی'),
        ('question_by_question', 'سوال به سوال'),
    ]
    STATUS_CHOICES = [
        ('not_started', 'شروع نشده'),
        ('in_progress', 'در حال برگزاری'),
        ('completed', 'تکمیل شده'),
        ('half_finished', 'نیمه تمام'),
    ]
    ORDER_CHOICES = [
        ('random', 'رندوم'),
        ('hard_to_easy', 'سخت به آسون'),
        ('easy_to_hard', 'آسون به سخت'),
        ('new_to_old', 'جدید به قدیم'),
        ('old_to_new', 'قدیم به جدید'),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exams')
    title = models.CharField(max_length=200, verbose_name='عنوان آزمون')
    exam_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='exam', verbose_name='نوع آزمون')
    total_time_seconds = models.IntegerField(null=True, blank=True, verbose_name='زمان کل (ثانیه)')
    elapsed_seconds = models.IntegerField(default=0, verbose_name='زمان سپری شده (ثانیه)')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='not_started', verbose_name='وضعیت')
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    is_flagged = models.BooleanField(default=False, verbose_name='علامت‌گذاری شده')
    question_order_mode = models.CharField(max_length=20, choices=ORDER_CHOICES, default='random')
    folders = models.ManyToManyField(ExamFolder, blank=True, related_name='exams')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'آزمون'
        verbose_name_plural = 'آزمون‌ها'

    def __str__(self):
        return self.title

    @property
    def question_count(self):
        return self.exam_questions.count()

    @property
    def subjects_display(self):
        names = list(
            self.exam_questions.values_list('question__chapter__subject__name', flat=True).distinct()
        )
        return '، '.join(names) if names else 'عمومی'

    @property
    def progress_percent(self):
        total = self.exam_questions.count()
        if total == 0:
            return 0
        answered = self.exam_questions.filter(selected_choice__isnull=False).count()
        return int(round((answered / total) * 100))

    @property
    def correct_count(self):
        return self.exam_questions.filter(selected_choice__is_correct=True).count()

    @property
    def wrong_count(self):
        return self.exam_questions.filter(selected_choice__isnull=False, selected_choice__is_correct=False).count()

    @property
    def unanswered_count(self):
        return self.exam_questions.filter(selected_choice__isnull=True).count()


class ExamQuestion(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='exam_questions')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='exam_questions')
    order = models.PositiveIntegerField(default=1)
    selected_choice = models.ForeignKey(Choice, null=True, blank=True, on_delete=models.SET_NULL)
    marked_choice_ids = models.JSONField(default=list, blank=True)
    is_marked = models.BooleanField(default=False)
    is_flagged = models.BooleanField(default=False)
    is_skipped = models.BooleanField(default=False)
    answered_at = models.DateTimeField(null=True, blank=True)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ['order', 'id']
        unique_together = ('exam', 'question')

    def __str__(self):
        return f'{self.exam_id} - Q{self.order}'
