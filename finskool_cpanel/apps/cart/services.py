import uuid
from decimal import Decimal

from django.db import transaction
from django.shortcuts import get_object_or_404

from apps.catalog.models import Course, Lesson

from .models import Cart, CartItem

CART_SESSION_KEY = 'cart_token'


def get_owned_lesson_ids(user):
    """Return IDs of lessons already owned by the user."""
    if not user or not user.is_authenticated or not hasattr(user, 'lesson_accesses'):
        return set()
    return set(user.lesson_accesses.values_list('lesson_id', flat=True))


def get_active_cart(request):
    """Return existing Cart for user or session token without creating DB rows."""
    if request.user.is_authenticated:
        return Cart.objects.filter(user=request.user).first()
    token = request.session.get(CART_SESSION_KEY)
    if not token:
        return None
    return Cart.objects.filter(session_key=token, user__isnull=True).first()


def get_or_create_cart(request):
    """Return or create a Cart for the current user or anonymous session."""
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart

    token = request.session.get(CART_SESSION_KEY)
    if not token:
        token = uuid.uuid4().hex
        request.session[CART_SESSION_KEY] = token
    cart, _ = Cart.objects.get_or_create(session_key=token, user__isnull=True)
    return cart


def get_cart_summary(request):
    """Return (cart, items_list, lesson_ids_set, count, total_usd)."""
    cart = get_active_cart(request)
    if not cart:
        return None, [], set(), 0, Decimal('0.00')

    owned_ids = get_owned_lesson_ids(request.user)
    items = list(
        cart.items.select_related('lesson', 'lesson__course').filter(
            lesson__is_published=True,
            lesson__course__is_published=True,
        )
    )
    if owned_ids:
        items = [item for item in items if item.lesson_id not in owned_ids]

    lesson_ids = {item.lesson_id for item in items}
    total = sum((item.lesson.price_usd for item in items), Decimal('0.00'))
    return cart, items, lesson_ids, len(items), total


def toggle_lesson_in_cart(request, lesson_id):
    """Toggle a lesson in the cart. Returns (in_cart, already_owned, cart)."""
    lesson = get_object_or_404(
        Lesson, pk=lesson_id, is_published=True, course__is_published=True
    )
    owned_ids = get_owned_lesson_ids(request.user)
    if lesson.id in owned_ids:
        return False, True, get_active_cart(request)

    cart = get_or_create_cart(request)
    existing = CartItem.objects.filter(cart=cart, lesson=lesson).first()
    if existing:
        existing.delete()
        return False, False, cart

    CartItem.objects.create(cart=cart, lesson=lesson)
    return True, False, cart


def add_course_remaining_to_cart(request, course_slug):
    """Add all published unowned lessons in a course to the cart. Returns added_count."""
    course = get_object_or_404(Course, slug=course_slug, is_published=True)
    cart = get_or_create_cart(request)
    owned_ids = get_owned_lesson_ids(request.user)
    existing_ids = set(cart.items.values_list('lesson_id', flat=True))

    to_add = [
        CartItem(cart=cart, lesson=lesson)
        for lesson in course.lessons.filter(is_published=True)
        if lesson.id not in owned_ids and lesson.id not in existing_ids
    ]
    if to_add:
        CartItem.objects.bulk_create(to_add, ignore_conflicts=True)
    return len(to_add), course


def remove_lesson_from_cart(request, lesson_id):
    """Remove a lesson from the active cart if present."""
    cart = get_active_cart(request)
    if not cart:
        return False
    deleted, _ = CartItem.objects.filter(cart=cart, lesson_id=lesson_id).delete()
    return deleted > 0


@transaction.atomic
def merge_session_cart_to_user(request, user):
    """Merge guest session cart items into the user's persistent cart on login."""
    token = request.session.pop(CART_SESSION_KEY, None)
    if not token:
        return 0

    guest_cart = Cart.objects.filter(session_key=token, user__isnull=True).first()
    if not guest_cart:
        return 0

    user_cart, _ = Cart.objects.get_or_create(user=user)
    owned_ids = get_owned_lesson_ids(user)
    existing_ids = set(user_cart.items.values_list('lesson_id', flat=True))

    merged = 0
    for item in guest_cart.items.select_related('lesson'):
        if item.lesson_id not in owned_ids and item.lesson_id not in existing_ids:
            CartItem.objects.create(cart=user_cart, lesson=item.lesson)
            existing_ids.add(item.lesson_id)
            merged += 1

    guest_cart.delete()
    return merged
