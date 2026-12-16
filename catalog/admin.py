from django.contrib import admin
from .models import Subject, Chapter, Question, Choice, QuestionReport


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 0
    min_num = 4
    max_num = 4
    can_delete = False


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'order')


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    list_display = ('name', 'subject', 'order')
    list_filter = ('subject',)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('id', 'chapter', 'question_type', 'difficulty', 'degree', 'author_year')
    list_filter = ('chapter__subject', 'question_type', 'difficulty', 'degree')
    inlines = [ChoiceInline]


admin.site.register(QuestionReport)
