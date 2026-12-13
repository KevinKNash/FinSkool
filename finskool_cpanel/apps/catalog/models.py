from decimal import Decimal
from urllib.parse import parse_qs, urlparse

from django.db import models
from django.utils.text import slugify


class Course(models.Model):
    """A trading topic grouping pre-recorded video lessons."""

    LEVEL_BEGINNER = 'Beginner'
    LEVEL_INTERMEDIATE = 'Intermediate'
    LEVEL_ADVANCED = 'Advanced'
    LEVEL_ALL = 'All levels'
    LEVEL_CHOICES = [
        (LEVEL_BEGINNER, 'Beginner'),
        (LEVEL_INTERMEDIATE, 'Intermediate'),
        (LEVEL_ADVANCED, 'Advanced'),
        (LEVEL_ALL, 'All levels'),
    ]

    slug = models.SlugField(unique=True, max_length=120)
    name = models.CharField(max_length=120)
    level = models.CharField(max_length=20, choices=LEVEL_CHOICES, default=LEVEL_ALL)
    description = models.TextField(blank=True)
    sort_order = models.PositiveIntegerField(default=0, db_index=True)
    is_published = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ['sort_order', 'id']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Lesson(models.Model):
    """A single 15-20 minute pre-recorded trading lecture video."""

    course = models.ForeignKey(Course, related_name='lessons', on_delete=models.CASCADE)
    slug = models.SlugField(unique=True, max_length=160)
    lesson_number = models.PositiveIntegerField()
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    duration_minutes = models.PositiveIntegerField(default=15)
    price_usd = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('1.00'))

    video_file = models.FileField(
        upload_to='lessons/videos/',
        blank=True,
        null=True,
        help_text='Upload an MP4/WebM video file (streamed securely to purchasers only).',
    )
    video_url = models.URLField(
        blank=True,
        help_text='Optional YouTube, Vimeo, or direct MP4/stream URL.',
    )
    thumbnail = models.ImageField(
        upload_to='lessons/thumbnails/',
        blank=True,
        null=True,
        help_text='Optional custom thumbnail image. Leave blank to use the generated chart SVG.',
    )

    chart_seed = models.PositiveIntegerField(default=1)
    chart_kind = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['course__sort_order', 'lesson_number', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['course', 'lesson_number'],
                name='unique_lesson_number_per_course',
            ),
        ]

    def __str__(self):
        return f'#{self.lesson_number} {self.title}'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = f'{self.course.slug}-{self.lesson_number}'
        super().save(*args, **kwargs)

    @property
    def display_price(self):
        """Format price cleanly ($1 for whole dollars, $1.50 otherwise)."""
        if self.price_usd == self.price_usd.to_integral_value():
            return f'${int(self.price_usd)}'
        return f'${self.price_usd:.2f}'

    @property
    def embed_url(self):
        """Return a safe iframe embed URL for YouTube/Vimeo links, or None."""
        if not self.video_url:
            return None
        parsed = urlparse(self.video_url.strip())
        host = parsed.netloc.lower().removeprefix('www.')
        path_parts = [p for p in parsed.path.split('/') if p]

        if host == 'youtu.be' and path_parts:
            return f'https://www.youtube.com/embed/{path_parts[0]}?rel=0'
        if host in ('youtube.com', 'm.youtube.com'):
            if parsed.path == '/watch':
                video_id = parse_qs(parsed.query).get('v', [None])[0]
                if video_id:
                    return f'https://www.youtube.com/embed/{video_id}?rel=0'
            if len(path_parts) >= 2 and path_parts[0] in ('embed', 'shorts'):
                return f'https://www.youtube.com/embed/{path_parts[1]}?rel=0'
        if host == 'vimeo.com' and path_parts and path_parts[0].isdigit():
            return f'https://player.vimeo.com/video/{path_parts[0]}'
        if host == 'player.vimeo.com' and len(path_parts) >= 2 and path_parts[0] == 'video':
            return f'https://player.vimeo.com/video/{path_parts[1]}'
        return None

    @property
    def video_source_type(self):
        """Classify attached video source: file, embed, direct_url, or placeholder."""
        if self.video_file:
            return 'file'
        if self.video_url:
            return 'embed' if self.embed_url else 'direct_url'
        return 'placeholder'
