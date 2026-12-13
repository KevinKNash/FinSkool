import os
import re

from .models import UserLessonAccess

RANGE_RE = re.compile(r'bytes=(\d*)-(\d*)')


def user_owns_lesson(user, lesson_id):
    """Return True if the user purchased the lesson or is staff."""
    if not user or not user.is_authenticated:
        return False
    if user.is_staff:
        return True
    return UserLessonAccess.objects.filter(user=user, lesson_id=lesson_id).exists()


def parse_byte_range(range_header, file_size):
    """Parse an HTTP Range header and return (start, end) inclusive, or None."""
    if not range_header:
        return None
    match = RANGE_RE.match(range_header.strip())
    if not match:
        return None
    start_str, end_str = match.groups()
    if not start_str and not end_str:
        return None

    if start_str:
        start = int(start_str)
        end = int(end_str) if end_str else file_size - 1
    else:
        suffix_len = int(end_str)
        start = max(0, file_size - suffix_len)
        end = file_size - 1

    if start >= file_size or start < 0 or end < start:
        return 'invalid'
    end = min(end, file_size - 1)
    return start, end


def file_range_iterator(file_path, offset=0, length=None, chunk_size=65536):
    """Yield file chunks starting at offset up to length bytes."""
    remaining = length
    with open(file_path, 'rb') as f:
        f.seek(offset)
        while True:
            to_read = chunk_size if remaining is None else min(chunk_size, remaining)
            if to_read <= 0:
                break
            data = f.read(to_read)
            if not data:
                break
            if remaining is not None:
                remaining -= len(data)
            yield data


def get_file_size(file_path):
    return os.path.getsize(file_path)
