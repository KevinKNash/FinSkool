from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Course, Lesson


class CatalogModelAndSeederTests(TestCase):
    def test_seed_catalog_creates_7_courses_and_84_lessons_idempotently(self):
        out = StringIO()
        call_command('seed_catalog', stdout=out)
        self.assertEqual(Course.objects.count(), 7)
        self.assertEqual(Lesson.objects.count(), 84)

        # Re-running without --reset is idempotent and preserves custom edits
        lesson = Lesson.objects.first()
        lesson.price_usd = Decimal('2.50')
        lesson.save()

        call_command('seed_catalog', stdout=out)
        self.assertEqual(Course.objects.count(), 7)
        self.assertEqual(Lesson.objects.count(), 84)
        lesson.refresh_from_db()
        self.assertEqual(lesson.price_usd, Decimal('2.50'))

    def test_video_source_type_and_embed_url(self):
        course = Course.objects.create(slug='test-course', name='Test Course')

        yt = Lesson.objects.create(
            course=course,
            slug='yt-1',
            lesson_number=1,
            title='YouTube Watch',
            video_url='https://www.youtube.com/watch?v=dQw4w9WgXcQ',
        )
        self.assertEqual(yt.video_source_type, 'embed')
        self.assertEqual(yt.embed_url, 'https://www.youtube.com/embed/dQw4w9WgXcQ?rel=0')

        vimeo = Lesson.objects.create(
            course=course,
            slug='vm-2',
            lesson_number=2,
            title='Vimeo Link',
            video_url='https://vimeo.com/123456789',
        )
        self.assertEqual(vimeo.video_source_type, 'embed')
        self.assertEqual(vimeo.embed_url, 'https://player.vimeo.com/video/123456789')

        mp4 = Lesson.objects.create(
            course=course,
            slug='mp4-3',
            lesson_number=3,
            title='Direct MP4',
            video_url='https://cdn.example.com/lesson3.mp4',
        )
        self.assertEqual(mp4.video_source_type, 'direct_url')
        self.assertIsNone(mp4.embed_url)

        placeholder = Lesson.objects.create(
            course=course,
            slug='ph-4',
            lesson_number=4,
            title='No Video Yet',
        )
        self.assertEqual(placeholder.video_source_type, 'placeholder')
        self.assertEqual(placeholder.display_price, '$1')


class StorefrontViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_catalog', stdout=StringIO())

    def test_home_renders_84_lessons_and_7_courses(self):
        resp = self.client.get(reverse('catalog:home'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Every trading lesson costs')
        self.assertContains(resp, '84 lessons')
        self.assertContains(resp, 'How to Start Trading in 2026')

    def test_filter_by_course_and_search_query(self):
        resp = self.client.get(reverse('catalog:home'), {'course': 'smc'})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Smart Money and Liquidity')
        self.assertContains(resp, '12 lessons')
        self.assertNotContains(resp, 'How to Start Trading in 2026')

        search_resp = self.client.get(
            reverse('catalog:home'),
            {'course': 'all', 'q': 'RSI Indicator', 'partial': '1'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(search_resp.status_code, 200)
        payload = search_resp.json()
        self.assertIn('How to Use the RSI Indicator', payload['grid_html'])
        self.assertIn('1 lesson', payload['grid_html'])
