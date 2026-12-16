from django.urls import path
from . import views

app_name = 'exams'

urlpatterns = [
    path('', views.exam_list, name='list'),
    path('folder/create/', views.folder_create, name='folder_create'),
    path('folder/<int:pk>/rename/', views.folder_rename, name='folder_rename'),
    path('folder/<int:pk>/delete/', views.folder_delete, name='folder_delete'),
    path('<int:pk>/toggle-flag/', views.toggle_exam_flag, name='toggle_flag'),
    path('<int:pk>/toggle-folder/', views.toggle_exam_folder, name='toggle_folder'),
    path('api/filter-count/', views.filter_count_api, name='filter_count'),
    path('api/create/', views.exam_create_api, name='create_api'),
    path('<int:pk>/take/', views.exam_take, name='take'),
    path('<int:pk>/take-q/', views.exam_take_q, name='take_q'),
    path('<int:pk>/api/answer/', views.save_answer_api, name='save_answer'),
    path('<int:pk>/pause/', views.pause_exam, name='pause'),
    path('<int:pk>/finish/', views.finish_exam, name='finish'),
    path('<int:pk>/analysis/', views.exam_analysis, name='analysis'),
]
