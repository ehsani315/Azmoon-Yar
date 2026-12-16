from django.db import models
from django.contrib.auth.models import User
from catalog.models import Question


class BookmarkedQuestion(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookmarked_questions')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='bookmarks')
    note = models.TextField(blank=True, verbose_name='یادداشت')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('user', 'question')
        verbose_name = 'سوال منتخب'
        verbose_name_plural = 'سوالات منتخب'

    def __str__(self):
        return f'{self.user.username} - سوال {self.question_id}'
