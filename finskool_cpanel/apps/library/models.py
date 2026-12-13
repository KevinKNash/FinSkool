from django.conf import settings
from django.db import models

from apps.catalog.models import Lesson


class UserLessonAccess(models.Model):
    """Grants a user permanent access to watch a purchased lesson."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='lesson_accesses',
        on_delete=models.CASCADE,
    )
    lesson = models.ForeignKey(
        Lesson,
        related_name='user_accesses',
        on_delete=models.CASCADE,
    )
    order = models.ForeignKey(
        'orders.Order',
        null=True,
        blank=True,
        related_name='granted_accesses',
        on_delete=models.SET_NULL,
    )
    granted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-granted_at', '-id']
        constraints = [
            models.UniqueConstraint(fields=['user', 'lesson'], name='unique_user_lesson_access'),
        ]

    def __str__(self):
        return f'{self.user.email} -> {self.lesson.title}'


class LessonProgress(models.Model):
    """Tracks how far a learner has watched a lesson and completion state."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='lesson_progress',
        on_delete=models.CASCADE,
    )
    lesson = models.ForeignKey(
        Lesson,
        related_name='progress_records',
        on_delete=models.CASCADE,
    )
    watched_seconds = models.PositiveIntegerField(default=0)
    completed = models.BooleanField(default=False)
    last_watched_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-last_watched_at']
        constraints = [
            models.UniqueConstraint(fields=['user', 'lesson'], name='unique_user_lesson_progress'),
        ]

    def __str__(self):
        status = 'Done' if self.completed else f'{self.watched_seconds}s'
        return f'{self.user.email} -> {self.lesson.title} ({status})'
