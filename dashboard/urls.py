from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.index, name='index'),
    path('note/save/', views.save_note, name='save_note'),
    path('note/<int:pk>/delete/', views.delete_note, name='delete_note'),
    path('api/performance/', views.performance_api, name='performance_api'),
]
