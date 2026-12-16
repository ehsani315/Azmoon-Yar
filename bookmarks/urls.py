from django.urls import path
from . import views

app_name = 'bookmarks'

urlpatterns = [
    path('', views.bookmark_list, name='list'),
    path('toggle/', views.toggle_bookmark_api, name='toggle'),
    path('note/', views.update_bookmark_note_api, name='note'),
    path('create-exam/', views.create_exam_from_bookmarks, name='create_exam'),
]
