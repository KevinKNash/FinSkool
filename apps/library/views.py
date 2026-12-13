import mimetypes
import os

from django.contrib.auth.decorators import login_required
from django.http import (
    Http404,
    HttpResponse,
    HttpResponseForbidden,
    JsonResponse,
    StreamingHttpResponse,
)
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from apps.catalog.models import Lesson

from .models import LessonProgress, UserLessonAccess
from .services import file_range_iterator, get_file_size, parse_byte_range, user_owns_lesson


@login_required
@require_GET
def my_library_view(request):
    """List all lessons owned by the user with watch progress and filtering."""
    status_filter = request.GET.get('status', 'all')
    course_filter = request.GET.get('course', 'all')

    accesses = list(
        UserLessonAccess.objects.select_related('lesson', 'lesson__course')
        .filter(user=request.user, lesson__is_published=True)
        .order_by('lesson__course__sort_order', 'lesson__lesson_number')
    )
    progress_map = {
        p.lesson_id: p
        for p in LessonProgress.objects.filter(
            user=request.user, lesson_id__in=[a.lesson_id for a in accesses]
        )
    }

    courses_seen = {}
    items = []
    completed_total = 0
    for access in accesses:
        lesson = access.lesson
        courses_seen[lesson.course.slug] = lesson.course
        progress = progress_map.get(lesson.id)
        is_completed = bool(progress and progress.completed)
        watched_sec = progress.watched_seconds if progress else 0
        if is_completed:
            completed_total += 1

        if course_filter != 'all' and lesson.course.slug != course_filter:
            continue
        if status_filter == 'completed' and not is_completed:
            continue
        if status_filter == 'in_progress' and is_completed:
            continue

        items.append(
            {
                'lesson': lesson,
                'access': access,
                'watched_seconds': watched_sec,
                'completed': is_completed,
            }
        )

    return render(
        request,
        'library/my_library.html',
        {
            'library_items': items,
            'owned_courses': sorted(courses_seen.values(), key=lambda c: c.sort_order),
            'total_owned': len(accesses),
            'completed_total': completed_total,
            'status_filter': status_filter,
            'course_filter': course_filter,
        },
    )


@require_GET
def player_payload_view(request, lesson_id):
    """Return authorized playback metadata and URL for the video player modal."""
    if not request.user.is_authenticated:
        return JsonResponse(
            {'ok': False, 'error': 'Please log in to watch this lesson.'},
            status=401,
        )

    lesson = get_object_or_404(
        Lesson.objects.select_related('course'),
        pk=lesson_id,
        is_published=True,
    )
    if not user_owns_lesson(request.user, lesson.id):
        return JsonResponse(
            {'ok': False, 'error': 'Purchase this lesson for $1 to unlock playback.'},
            status=403,
        )

    progress, _ = LessonProgress.objects.get_or_create(user=request.user, lesson=lesson)
    # Touch last_watched_at when opening player
    progress.save(update_fields=['last_watched_at'])

    source_type = lesson.video_source_type
    stream_url = None
    embed_url = None
    if source_type == 'file':
        stream_url = reverse('library:stream_video', args=[lesson.id])
    elif source_type == 'embed':
        embed_url = lesson.embed_url
    elif source_type == 'direct_url':
        stream_url = lesson.video_url

    return JsonResponse(
        {
            'ok': True,
            'lesson': {
                'id': lesson.id,
                'title': lesson.title,
                'course_name': lesson.course.name,
                'duration_minutes': lesson.duration_minutes,
                'chart_seed': lesson.chart_seed,
                'chart_kind': lesson.chart_kind,
                'source_type': source_type,
                'stream_url': stream_url,
                'embed_url': embed_url,
            },
            'progress': {
                'watched_seconds': progress.watched_seconds,
                'completed': progress.completed,
            },
            'progress_url': reverse('library:update_progress', args=[lesson.id]),
        }
    )


@login_required
@require_GET
def stream_lesson_video(request, lesson_id):
    """Stream an uploaded video file with HTTP Range support for authorized users."""
    lesson = get_object_or_404(Lesson, pk=lesson_id, is_published=True)
    if not user_owns_lesson(request.user, lesson.id):
        return HttpResponseForbidden('You do not own this lesson.')

    if not lesson.video_file:
        raise Http404('No video file attached to this lesson.')

    file_path = lesson.video_file.path
    if not os.path.exists(file_path):
        raise Http404('Video file is missing from storage.')

    file_size = get_file_size(file_path)
    content_type, _ = mimetypes.guess_type(file_path)
    content_type = content_type or 'video/mp4'

    byte_range = parse_byte_range(request.META.get('HTTP_RANGE'), file_size)
    if byte_range == 'invalid':
        resp = HttpResponse(status=416)
        resp['Content-Range'] = f'bytes */{file_size}'
        return resp

    if byte_range is not None:
        start, end = byte_range
        length = end - start + 1
        resp = StreamingHttpResponse(
            file_range_iterator(file_path, offset=start, length=length),
            status=206,
            content_type=content_type,
        )
        resp['Content-Range'] = f'bytes {start}-{end}/{file_size}'
        resp['Content-Length'] = str(length)
    else:
        resp = StreamingHttpResponse(
            file_range_iterator(file_path, offset=0, length=file_size),
            status=200,
            content_type=content_type,
        )
        resp['Content-Length'] = str(file_size)

    resp['Accept-Ranges'] = 'bytes'
    return resp


@require_POST
def update_progress_view(request, lesson_id):
    """Persist watched seconds and/or completion status for an owned lesson."""
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'error': 'Authentication required.'}, status=401)

    lesson = get_object_or_404(Lesson, pk=lesson_id, is_published=True)
    if not user_owns_lesson(request.user, lesson.id):
        return JsonResponse({'ok': False, 'error': 'Access denied.'}, status=403)

    progress, _ = LessonProgress.objects.get_or_create(user=request.user, lesson=lesson)

    if 'watched_seconds' in request.POST:
        try:
            seconds = max(0, int(float(request.POST['watched_seconds'])))
            progress.watched_seconds = seconds
        except (TypeError, ValueError):
            pass

    if 'completed' in request.POST:
        val = str(request.POST['completed']).strip().lower()
        if val in ('1', 'true', 'yes', 'on'):
            progress.completed = True
        elif val in ('0', 'false', 'no', 'off'):
            progress.completed = False
    elif request.POST.get('toggle_complete') == '1':
        progress.completed = not progress.completed

    progress.save()
    return JsonResponse(
        {
            'ok': True,
            'watched_seconds': progress.watched_seconds,
            'completed': progress.completed,
        }
    )
