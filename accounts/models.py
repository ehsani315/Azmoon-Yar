from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    is_admin = models.BooleanField(default=False, verbose_name='مدیر سیستم')
    full_name = models.CharField(max_length=150, blank=True, verbose_name='نام و نام خانوادگی')

    def __str__(self):
        return self.full_name or self.user.username


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(user=instance, defaults={'is_admin': instance.is_superuser})
    else:
        if hasattr(instance, 'profile'):
            instance.profile.save()
