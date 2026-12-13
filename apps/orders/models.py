from django.conf import settings
from django.db import models

from apps.catalog.models import Lesson


class Order(models.Model):
    """Completed or pending purchase order for one or more lessons."""

    STATUS_PENDING = 'pending'
    STATUS_PAID = 'paid'
    STATUS_FAILED = 'failed'
    STATUS_REFUNDED = 'refunded'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_PAID, 'Paid'),
        (STATUS_FAILED, 'Failed'),
        (STATUS_REFUNDED, 'Refunded'),
    ]

    order_number = models.CharField(max_length=32, unique=True, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='orders',
        on_delete=models.PROTECT,
    )
    receipt_email = models.EmailField(max_length=254)
    total_usd = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)
    payment_provider = models.CharField(max_length=32, default='demo')
    provider_reference = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'{self.order_number} ({self.user.email})'


class OrderItem(models.Model):
    """Snapshot of a single lesson purchased inside an Order."""

    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    lesson = models.ForeignKey(Lesson, related_name='order_items', on_delete=models.PROTECT)
    unit_price_usd = models.DecimalField(max_digits=6, decimal_places=2)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.order.order_number} - {self.lesson.title}'
