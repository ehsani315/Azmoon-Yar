from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


class Subject(models.Model):
    name = models.CharField(max_length=150, verbose_name='نام درس')
    description = models.TextField(blank=True, verbose_name='توضیحات')
    order = models.PositiveIntegerField(default=0, verbose_name='ترتیب')

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'درس'
        verbose_name_plural = 'دروس'

    def __str__(self):
        return self.name


class Chapter(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='chapters', verbose_name='درس')
    name = models.CharField(max_length=200, verbose_name='نام فصل')
    order = models.PositiveIntegerField(default=0, verbose_name='ترتیب')

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'فصل'
        verbose_name_plural = 'فصل‌ها'

    def __str__(self):
        return f'{self.subject.name} - {self.name}'


class Question(models.Model):
    TYPE_CHOICES = [
        ('konkuri', 'کنکوری'),
        ('talifi', 'تالیفی'),
    ]
    DIFFICULTY_CHOICES = [
        ('easy', 'آسان'),
        ('medium', 'متوسط'),
        ('hard', 'سخت'),
    ]
    DEGREE_CHOICES = [
        ('کارشناسی', 'کارشناسی'),
        ('کارشناسی ارشد', 'کارشناسی ارشد'),
        ('دکتری', 'دکتری'),
    ]

    chapter = models.ForeignKey(Chapter, on_delete=models.CASCADE, related_name='questions', verbose_name='فصل')
    text = models.TextField(verbose_name='متن سوال')
    text_image = models.ImageField(upload_to='questions/', blank=True, null=True, verbose_name='تصویر سوال')
    question_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='konkuri', verbose_name='نوع سوال')
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='medium', verbose_name='سختی')
    degree = models.CharField(max_length=50, choices=DEGREE_CHOICES, default='کارشناسی ارشد', verbose_name='مقطع')
    field = models.CharField(max_length=100, default='مهندسی کامپیوتر', verbose_name='رشته')
    author_year = models.IntegerField(default=1402, verbose_name='بازه تالیف')
    explanation = models.TextField(blank=True, verbose_name='پاسخ تشریحی')
    explanation_image = models.ImageField(upload_to='explanations/', blank=True, null=True, verbose_name='تصویر پاسخ تشریحی')
    is_ltr = models.BooleanField(default=False, verbose_name='چپ‌به‌راست (انگلیسی)')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']
        verbose_name = 'سوال'
        verbose_name_plural = 'سوالات'

    def __str__(self):
        return f'سوال {self.id}: {self.text[:50]}'

    @property
    def correct_choice(self):
        return self.choices.filter(is_correct=True).first()


class Choice(models.Model):
    ORDER_CHOICES = [(1, 'گزینه ۱'), (2, 'گزینه ۲'), (3, 'گزینه ۳'), (4, 'گزینه ۴')]

    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='choices', verbose_name='سوال')
    text = models.TextField(verbose_name='متن گزینه')
    image = models.ImageField(upload_to='choices/', blank=True, null=True, verbose_name='تصویر گزینه')
    is_correct = models.BooleanField(default=False, verbose_name='گزینه صحیح')
    order = models.PositiveSmallIntegerField(
        default=1,
        choices=ORDER_CHOICES,
        validators=[MinValueValidator(1), MaxValueValidator(4)],
        verbose_name='شماره گزینه',
    )

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'گزینه'
        verbose_name_plural = 'گزینه‌ها'

    def __str__(self):
        return f'گزینه {self.order} ({self.question_id})'


class QuestionReport(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='question_reports')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='reports')
    reason = models.TextField(verbose_name='علت گزارش')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'گزارش خطا'
        verbose_name_plural = 'گزارش‌های خطا'

    def __str__(self):
        return f'گزارش {self.user.username} برای سوال {self.question_id}'
