from dataclasses import dataclass
from decimal import Decimal
import uuid

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone

from apps.cart.models import Cart
from apps.library.models import UserLessonAccess

from .models import Order, OrderItem


class CheckoutError(Exception):
    """Raised when checkout cannot proceed (empty cart, invalid email, payment failure)."""


@dataclass
class PaymentResult:
    succeeded: bool
    provider_name: str
    reference: str
    error_message: str = ''


class PaymentProvider:
    """Interface for payment providers (DemoPaymentProvider now, Stripe/etc. later)."""

    name = 'base'

    def charge(self, order: Order) -> PaymentResult:
        raise NotImplementedError


class DemoPaymentProvider(PaymentProvider):
    """Simulated checkout provider that immediately marks demo orders as paid."""

    name = 'demo'

    def charge(self, order: Order) -> PaymentResult:
        return PaymentResult(
            succeeded=True,
            provider_name=self.name,
            reference=f'demo_{uuid.uuid4().hex[:12]}',
        )


def _generate_order_number():
    stamp = timezone.now().strftime('%Y%m%d')
    token = uuid.uuid4().hex[:6].upper()
    return f'TFS-{stamp}-{token}'


@transaction.atomic
def checkout_cart(user, receipt_email, provider: PaymentProvider = None) -> Order:
    """Convert the user's cart into a paid Order and unlock UserLessonAccess."""
    email = (receipt_email or '').strip()
    try:
        validate_email(email)
    except ValidationError as exc:
        raise CheckoutError('Enter a valid email address for your receipt.') from exc

    cart = Cart.objects.select_for_update().filter(user=user).first()
    if not cart:
        raise CheckoutError('Your cart is empty.')

    owned_ids = set(
        UserLessonAccess.objects.filter(user=user).values_list('lesson_id', flat=True)
    )
    items = list(
        cart.items.select_related('lesson', 'lesson__course').filter(
            lesson__is_published=True,
            lesson__course__is_published=True,
        )
    )
    purchasable = [item for item in items if item.lesson_id not in owned_ids]
    if not purchasable:
        cart.items.all().delete()
        raise CheckoutError('No new lessons to purchase in your cart.')

    total = sum((item.lesson.price_usd for item in purchasable), Decimal('0.00'))
    provider = provider or DemoPaymentProvider()

    order = Order.objects.create(
        order_number=_generate_order_number(),
        user=user,
        receipt_email=email,
        total_usd=total,
        status=Order.STATUS_PENDING,
        payment_provider=provider.name,
    )

    OrderItem.objects.bulk_create(
        [
            OrderItem(
                order=order,
                lesson=item.lesson,
                unit_price_usd=item.lesson.price_usd,
            )
            for item in purchasable
        ]
    )

    result = provider.charge(order)
    if not result.succeeded:
        raise CheckoutError(result.error_message or 'Payment could not be processed.')

    order.status = Order.STATUS_PAID
    order.provider_reference = result.reference
    order.save(update_fields=['status', 'provider_reference'])

    for item in purchasable:
        UserLessonAccess.objects.get_or_create(
            user=user,
            lesson=item.lesson,
            defaults={'order': order},
        )

    cart.items.all().delete()
    return order
