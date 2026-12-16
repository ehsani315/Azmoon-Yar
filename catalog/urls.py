from django.urls import path
from . import views

app_name = 'catalog'

urlpatterns = [
    path('bank/', views.question_bank, name='question_bank'),
    path('manage/', views.admin_panel, name='admin_panel'),
    path('manage/subject/add/', views.subject_create, name='subject_create'),
    path('manage/chapter/add/', views.chapter_create, name='chapter_create'),
    path('manage/question/add/', views.question_create, name='question_create'),
    path('manage/question/<int:pk>/edit/', views.question_edit, name='question_edit'),
    path('manage/question/<int:pk>/delete/', views.question_delete, name='question_delete'),
    path('report/', views.report_question, name='report_question'),
]
