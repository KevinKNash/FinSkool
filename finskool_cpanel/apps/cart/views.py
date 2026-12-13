from django.http import JsonResponse
from django.template.loader import render_to_string
from django.views.decorators.http import require_GET, require_POST

from .services import (
    add_course_remaining_to_cart,
    get_cart_summary,
    remove_lesson_from_cart,
    toggle_lesson_in_cart,
)


def _drawer_payload(request, **extra):
    _, items, lesson_ids, count, total = get_cart_summary(request)
    drawer_html = render_to_string(
        'partials/_cart_drawer_inner.html',
        {
            'cart_items': items,
            'cart_count': count,
            'cart_total': total,
        },
        request=request,
    )
    payload = {
        'ok': True,
        'cart_count': count,
        'cart_total': f'{total:.2f}',
        'cart_lesson_ids': sorted(lesson_ids),
        'drawer_html': drawer_html,
    }
    payload.update(extra)
    return JsonResponse(payload)


@require_POST
def toggle_lesson_view(request, lesson_id):
    in_cart, already_owned, _ = toggle_lesson_in_cart(request, lesson_id)
    if already_owned:
        return _drawer_payload(
            request,
            in_cart=False,
            already_owned=True,
            message='You already own this lesson.',
        )
    msg = 'Added to cart' if in_cart else 'Removed from cart'
    return _drawer_payload(
        request,
        in_cart=in_cart,
        already_owned=False,
        message=msg,
    )


@require_POST
def add_course_view(request, course_slug):
    added_count, course = add_course_remaining_to_cart(request, course_slug)
    msg = (
        f'Added {added_count} lesson{"s" if added_count != 1 else ""} from {course.name}'
        if added_count
        else f'All lessons in {course.name} are already in your cart or library.'
    )
    return _drawer_payload(request, added_count=added_count, message=msg)


@require_POST
def remove_lesson_view(request, lesson_id):
    remove_lesson_from_cart(request, lesson_id)
    return _drawer_payload(request, message='Removed from cart')


@require_GET
def drawer_view(request):
    return _drawer_payload(request)
