from io import StringIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Lesson
from apps.library.models import LessonProgress, UserLessonAccess

User = get_user_model()


class LibraryStreamingAndDashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_catalog', stdout=StringIO())

    def setUp(self):
        self.owner = User.objects.create_user(
            email='owner@example.com',
            password='StrongPassword123!',
            full_name='Owner Trader',
        )
        self.other = User.objects.create_user(
            email='stranger@example.com',
            password='StrongPassword123!',
            full_name='Stranger',
        )
        self.lesson = Lesson.objects.first()
        self.lesson.video_file = SimpleUploadedFile(
            'test_lecture.mp4',
            b'0123456789ABCDEFGHIJ',
            content_type='video/mp4',
        )
        self.lesson.save()
        UserLessonAccess.objects.create(user=self.owner, lesson=self.lesson)

    def tearDown(self):
        if self.lesson.video_file:
            self.lesson.video_file.delete(save=False)

    def test_player_and_stream_reject_unauthenticated_and_non_owners(self):
        anon_player = self.client.get(reverse('library:player_payload', args=[self.lesson.id]))
        self.assertEqual(anon_player.status_code, 401)

        self.client.force_login(self.other)
        forbidden_player = self.client.get(
            reverse('library:player_payload', args=[self.lesson.id])
        )
        self.assertEqual(forbidden_player.status_code, 403)

        forbidden_stream = self.client.get(reverse('library:stream_video', args=[self.lesson.id]))
        self.assertEqual(forbidden_stream.status_code, 403)

    def test_owner_can_stream_full_and_byte_range(self):
        self.client.force_login(self.owner)

        payload_resp = self.client.get(reverse('library:player_payload', args=[self.lesson.id]))
        self.assertEqual(payload_resp.status_code, 200)
        data = payload_resp.json()
        self.assertTrue(data['ok'])
        self.assertEqual(data['lesson']['source_type'], 'file')

        full_resp = self.client.get(reverse('library:stream_video', args=[self.lesson.id]))
        self.assertEqual(full_resp.status_code, 200)
        self.assertEqual(b''.join(full_resp.streaming_content), b'0123456789ABCDEFGHIJ')

        range_resp = self.client.get(
            reverse('library:stream_video', args=[self.lesson.id]),
            HTTP_RANGE='bytes=0-9',
        )
        self.assertEqual(range_resp.status_code, 206)
        self.assertEqual(range_resp['Content-Range'], 'bytes 0-9/20')
        self.assertEqual(b''.join(range_resp.streaming_content), b'0123456789')

    def test_progress_tracking_and_library_and_dashboard(self):
        self.client.force_login(self.owner)

        prog_resp = self.client.post(
            reverse('library:update_progress', args=[self.lesson.id]),
            data={'watched_seconds': '240', 'completed': 'true'},
        )
        self.assertEqual(prog_resp.status_code, 200)
        self.assertTrue(prog_resp.json()['completed'])

        prog = LessonProgress.objects.get(user=self.owner, lesson=self.lesson)
        self.assertEqual(prog.watched_seconds, 240)
        self.assertTrue(prog.completed)

        lib_resp = self.client.get(reverse('library:my_library'))
        self.assertEqual(lib_resp.status_code, 200)
        self.assertContains(lib_resp, self.lesson.title)
        self.assertContains(lib_resp, 'Completed')

        dash_resp = self.client.get(reverse('accounts:dashboard'))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, 'Owner Trader')
        self.assertContains(dash_resp, 'Owned Lessons')


class EndToEndStudentJourneyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_catalog', stdout=StringIO())

    def test_full_storefront_to_dashboard_journey_and_admin_pages(self):
        # 1. Guest visits storefront and filters/searches
        home_resp = self.client.get(reverse('catalog:home'))
        self.assertEqual(home_resp.status_code, 200)
        self.assertContains(home_resp, 'Every trading lesson costs')

        rsi_lesson = Lesson.objects.get(title='How to Use the RSI Indicator')

        # 2. Guest adds a lesson to cart
        cart_resp = self.client.post(reverse('cart:toggle_lesson', args=[rsi_lesson.id]))
        self.assertEqual(cart_resp.status_code, 200)
        self.assertEqual(cart_resp.json()['cart_count'], 1)

        # 3. Guest registers via modal endpoint; guest cart merges automatically
        reg_resp = self.client.post(
            reverse('accounts:register'),
            data={
                'full_name': 'E2E Student',
                'email': 'e2e@example.com',
                'password': 'StrongPassword123!',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(reg_resp.status_code, 200)
        self.assertEqual(self.client.get(reverse('cart:drawer')).json()['cart_count'], 1)

        # 4. Student completes demo checkout
        checkout_resp = self.client.post(
            reverse('orders:checkout'),
            data={'receipt_email': 'e2e@example.com'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(checkout_resp.status_code, 200)
        receipt_url = checkout_resp.json()['receipt_url']

        # 5. Student views receipt, library, player, marks complete, and checks dashboard
        self.assertEqual(self.client.get(receipt_url).status_code, 200)
        lib_resp = self.client.get(reverse('library:my_library'))
        self.assertContains(lib_resp, rsi_lesson.title)

        player_resp = self.client.get(reverse('library:player_payload', args=[rsi_lesson.id]))
        self.assertEqual(player_resp.status_code, 200)
        self.assertEqual(player_resp.json()['lesson']['source_type'], 'placeholder')

        self.client.post(
            reverse('library:update_progress', args=[rsi_lesson.id]),
            data={'toggle_complete': '1'},
        )
        dash_resp = self.client.get(reverse('accounts:dashboard'))
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, 'E2E Student')
        self.assertContains(dash_resp, checkout_resp.json()['order_number'])

        # 6. Staff admin pages load cleanly for all registered models
        staff = User.objects.create_superuser(
            email='admin@example.com',
            password='StrongPassword123!',
            full_name='Admin User',
        )
        self.client.force_login(staff)
        for admin_path in (
            '/admin/',
            '/admin/accounts/user/',
            '/admin/catalog/course/',
            '/admin/catalog/lesson/',
            '/admin/cart/cart/',
            '/admin/orders/order/',
            '/admin/library/userlessonaccess/',
            '/admin/library/lessonprogress/',
        ):
            admin_resp = self.client.get(admin_path)
            self.assertEqual(admin_resp.status_code, 200)
            self.assertContains(admin_resp, 'admin_theme.css')
            self.assertContains(admin_resp, 'finskool-admin-badge')
