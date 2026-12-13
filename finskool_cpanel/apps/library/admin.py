from django.contrib import admin

from .models import LessonProgress, UserLessonAccess


@admin.register(UserLessonAccess)
class UserLessonAccessAdmin(admin.ModelAdmin):
    list_display = ('user', 'lesson', 'order', 'granted_at')
    list_filter = ('granted_at', 'lesson__course')
    search_fields = ('user__email', 'lesson__title', 'order__order_number')
    raw_id_fields = ('user', 'lesson', 'order')


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = ('user', 'lesson', 'watched_seconds', 'completed', 'last_watched_at')
    list_filter = ('completed', 'lesson__course')
    search_fields = ('user__email', 'lesson__title')
    raw_id_fields = ('user', 'lesson')
