from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect
from catalog import api_views as superuser_api

urlpatterns = [
    path('', lambda request: redirect('dashboard:index'), name='home'),
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('catalog/', include('catalog.urls')),
    path('dashboard/', include('dashboard.urls')),
    path('exams/', include('exams.urls')),
    path('bookmarks/', include('bookmarks.urls')),
    path('api/superuser/stats/', superuser_api.superuser_stats, name='api_superuser_stats'),
    path('api/superuser/questions/', superuser_api.superuser_questions, name='api_superuser_questions'),
    path('api/superuser/questions/create/', superuser_api.superuser_question_create, name='api_superuser_question_create'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
