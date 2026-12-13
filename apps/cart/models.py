from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.catalog.models import Lesson


class Cart(models.Model):
    """Shopping cart linked to an authenticated user or an anonymous session token."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        related_name='cart',
        on_delete=models.CASCADE,
    )
    session_key = models.CharField(max_length=64, null=True, blank=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        if self.user:
            return f'Cart({self.user.email})'
        return f'Cart(guest:{self.session_key})'

    @property
    def total_usd(self):
        return sum((item.lesson.price_usd for item in self.items.select_related('lesson')), Decimal('0.00'))


class CartItem(models.Model):
    """Individual lesson inside a Cart."""

    cart = models.ForeignKey(Cart, related_name='items', on_delete=models.CASCADE)
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['added_at', 'id']
        constraints = [
            models.UniqueConstraint(fields=['cart', 'lesson'], name='unique_lesson_per_cart'),
        ]

    def __str__(self):
        return f'{self.cart} -> {self.lesson.title}'
