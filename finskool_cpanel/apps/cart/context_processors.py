from .services import get_cart_summary


def cart_context(request):
    """Inject cart items, IDs, count, and total into all template contexts."""
    cart, items, lesson_ids, count, total = get_cart_summary(request)
    request._cached_cart_lesson_ids = lesson_ids
    return {
        'active_cart': cart,
        'cart_items': items,
        'cart_lesson_ids': lesson_ids,
        'cart_count': count,
        'cart_total': total,
    }
