from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.library.models import LessonProgress, UserLessonAccess
from apps.orders.models import Order

from .forms import EmailLoginForm, RegistrationForm


def _wants_json(request):
    accept = request.headers.get('Accept', '')
    return (
        request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        or 'application/json' in accept
    )


def _safe_next_url(request, default='/'):
    candidate = request.POST.get('next') or request.GET.get('next') or ''
    if candidate and url_has_allowed_host_and_scheme(
        url=candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return default


def _first_form_error(form):
    for field_errors in form.errors.values():
        if field_errors:
            return str(field_errors[0])
    return 'Please check your input and try again.'


def _user_payload(user):
    return {
        'id': user.pk,
        'email': user.email,
        'full_name': user.full_name,
        'display_name': user.display_name,
    }


@require_http_methods(['GET', 'POST'])
def login_view(request):
    """Log in an existing user via email & password (supports JSON modal or page)."""
    next_url = _safe_next_url(request)
    if request.method == 'GET':
        if request.user.is_authenticated:
            return redirect(next_url)
        return render(
            request,
            'accounts/login.html',
            {'form': EmailLoginForm(request=request), 'next': next_url},
        )

    form = EmailLoginForm(request=request, data=request.POST)
    if form.is_valid():
        user = form.get_user()
        login(request, user)
        if _wants_json(request):
            return JsonResponse({'ok': True, 'user': _user_payload(user), 'next': next_url})
        messages.success(request, f'Welcome back, {user.display_name}!')
        return redirect(next_url)

    if _wants_json(request):
        return JsonResponse({'ok': False, 'error': _first_form_error(form)}, status=400)
    return render(request, 'accounts/login.html', {'form': form, 'next': next_url}, status=400)


@require_http_methods(['GET', 'POST'])
def register_view(request):
    """Register a new user account and sign them in immediately."""
    next_url = _safe_next_url(request)
    if request.method == 'GET':
        if request.user.is_authenticated:
            return redirect(next_url)
        return render(
            request,
            'accounts/register.html',
            {'form': RegistrationForm(), 'next': next_url},
        )

    form = RegistrationForm(data=request.POST)
    if form.is_valid():
        user = form.save()
        login(request, user)
        if _wants_json(request):
            return JsonResponse({'ok': True, 'user': _user_payload(user), 'next': next_url})
        messages.success(request, f'Welcome to TheFinSkool, {user.display_name}!')
        return redirect(next_url)

    if _wants_json(request):
        return JsonResponse({'ok': False, 'error': _first_form_error(form)}, status=400)
    return render(request, 'accounts/register.html', {'form': form, 'next': next_url}, status=400)


@require_POST
def logout_view(request):
    """Sign out the current user."""
    logout(request)
    if _wants_json(request):
        return JsonResponse({'ok': True})
    messages.info(request, 'You have been logged out.')
    return redirect('/')


@login_required
@require_GET
def dashboard_view(request):
    """Student dashboard summarizing owned lessons, progress, and recent orders."""
    accesses = list(
        UserLessonAccess.objects.select_related('lesson', 'lesson__course')
        .filter(user=request.user, lesson__is_published=True)
        .order_by('-granted_at')
    )
    progress_records = list(
        LessonProgress.objects.select_related('lesson', 'lesson__course')
        .filter(user=request.user, lesson__is_published=True)
        .order_by('-last_watched_at')
    )
    progress_by_lesson = {p.lesson_id: p for p in progress_records}

    completed_count = sum(1 for p in progress_records if p.completed)
    total_minutes_owned = sum(a.lesson.duration_minutes for a in accesses)
    total_watched_minutes = sum(p.watched_seconds for p in progress_records) // 60

    continue_items = []
    seen_ids = set()
    for p in progress_records:
        if not p.completed and p.lesson_id not in seen_ids:
            continue_items.append({'lesson': p.lesson, 'watched_seconds': p.watched_seconds})
            seen_ids.add(p.lesson_id)
    for a in accesses:
        if a.lesson_id not in seen_ids and not (
            progress_by_lesson.get(a.lesson_id) and progress_by_lesson[a.lesson_id].completed
        ):
            continue_items.append({'lesson': a.lesson, 'watched_seconds': 0})
            seen_ids.add(a.lesson_id)

    recent_orders = list(
        Order.objects.filter(user=request.user)
        .prefetch_related('items__lesson')
        .order_by('-created_at')[:10]
    )

    return render(
        request,
        'accounts/dashboard.html',
        {
            'owned_count': len(accesses),
            'completed_count': completed_count,
            'total_minutes_owned': total_minutes_owned,
            'total_watched_minutes': total_watched_minutes,
            'continue_items': continue_items[:6],
            'recent_orders': recent_orders,
        },
    )
