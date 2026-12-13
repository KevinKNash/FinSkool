from django.urls import path

from . import views

app_name = 'library'

urlpatterns = [
    path('', views.my_library_view, name='my_library'),
    path('player/<int:lesson_id>/', views.player_payload_view, name='player_payload'),
    path('stream/<int:lesson_id>/', views.stream_lesson_video, name='stream_video'),
    path('progress/<int:lesson_id>/', views.update_progress_view, name='update_progress'),
]
