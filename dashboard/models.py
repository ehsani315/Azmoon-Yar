from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class DailyNote(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='daily_notes')
    date = models.DateField(verbose_name='تاریخ')
    text = models.TextField(verbose_name='متن یادداشت')
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['date', '-created_at']
        verbose_name = 'یادداشت روزانه'
        verbose_name_plural = 'یادداشت‌های روزانه'

    def __str__(self):
        return f'{self.user.username} - {self.date}'
