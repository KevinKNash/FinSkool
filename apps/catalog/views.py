from decimal import Decimal

from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import render
from django.template.loader import render_to_string

from .models import Course, Lesson
from apps.cart.services import get_cart_summary


def _get_owned_lesson_ids(user):
    """Return purchased lesson IDs once the library app provides UserLessonAccess."""
    if not user or not user.is_authenticated or not hasattr(user, 'lesson_accesses'):
        return set()
    return set(user.lesson_accesses.values_list('lesson_id', flat=True))


def _get_cart_lesson_ids(request):
    """Return cart lesson IDs from cached context or cart service."""
    cart_ids = getattr(request, '_cached_cart_lesson_ids', None)
    if cart_ids is not None:
        return cart_ids
    _, _, lesson_ids, _, _ = get_cart_summary(request)
    request._cached_cart_lesson_ids = lesson_ids
    return lesson_ids


def _build_storefront_context(request):
    course_slug = (request.GET.get('course') or 'all').strip()
    search_query = (request.GET.get('q') or '').strip()

    courses = list(
        Course.objects.filter(is_published=True)
        .annotate(
            published_lesson_count=Count(
                'lessons', filter=Q(lessons__is_published=True)
            )
        )
        .order_by('sort_order', 'id')
    )
    total_lessons = sum(c.published_lesson_count for c in courses)
    total_courses = len(courses)

    active_course = None
    if course_slug and course_slug != 'all':
        active_course = next((c for c in courses if c.slug == course_slug), None)
        if active_course is None:
            course_slug = 'all'

    lessons_qs = Lesson.objects.select_related('course').filter(
        is_published=True, course__is_published=True
    )
    if active_course is not None:
        lessons_qs = lessons_qs.filter(course=active_course)
    if search_query:
        lessons_qs = lessons_qs.filter(
            Q(title__icontains=search_query) | Q(course__name__icontains=search_query)
        )

    lessons = list(lessons_qs)
    owned_ids = _get_owned_lesson_ids(request.user)
    cart_ids = _get_cart_lesson_ids(request)

    remaining_course_count = 0
    remaining_course_total = Decimal('0.00')
    if active_course is not None:
        course_lessons = Lesson.objects.filter(course=active_course, is_published=True)
        unowned = [l for l in course_lessons if l.id not in owned_ids]
        remaining_course_count = len(unowned)
        remaining_course_total = sum((l.price_usd for l in unowned), Decimal('0.00'))

    owned_lessons = []
    if owned_ids:
        owned_lessons = list(
            Lesson.objects.select_related('course')
            .filter(id__in=owned_ids, is_published=True)
            .order_by('course__sort_order', 'lesson_number')
        )

    return {
        'courses': courses,
        'active_course': active_course,
        'course_slug': course_slug,
        'search_query': search_query,
        'lessons': lessons,
        'total_lessons': total_lessons,
        'total_courses': total_courses,
        'owned_ids': owned_ids,
        'cart_ids': cart_ids,
        'owned_lessons': owned_lessons,
        'remaining_course_count': remaining_course_count,
        'remaining_course_total': remaining_course_total,
    }


def home_view(request):
    """Render the main FinSkool marketplace storefront or AJAX partial updates."""
    ctx = _build_storefront_context(request)

    if (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        and request.GET.get('partial') == '1'
    ):
        rail_html = render_to_string(
            'catalog/partials/_course_rail.html', ctx, request=request
        )
        grid_html = render_to_string(
            'catalog/partials/_lesson_grid.html', ctx, request=request
        )
        return JsonResponse({'rail_html': rail_html, 'grid_html': grid_html})

    return render(request, 'catalog/home.html', ctx)
