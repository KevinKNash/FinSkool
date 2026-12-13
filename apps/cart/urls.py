from django.urls import path

from . import views

app_name = 'cart'

urlpatterns = [
    path('drawer/', views.drawer_view, name='drawer'),
    path('toggle/<int:lesson_id>/', views.toggle_lesson_view, name='toggle_lesson'),
    path('add-course/<slug:course_slug>/', views.add_course_view, name='add_course'),
    path('remove/<int:lesson_id>/', views.remove_lesson_view, name='remove_lesson'),
]
