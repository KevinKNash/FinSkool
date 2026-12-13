from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.cart.models import Cart, CartItem
from apps.catalog.models import Course, Lesson

User = get_user_model()


class CartTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_catalog', stdout=StringIO())

    def test_guest_toggle_and_remove_lesson(self):
        lesson = Lesson.objects.first()

        add_resp = self.client.post(reverse('cart:toggle_lesson', args=[lesson.id]))
        self.assertEqual(add_resp.status_code, 200)
        data = add_resp.json()
        self.assertTrue(data['in_cart'])
        self.assertEqual(data['cart_count'], 1)
        self.assertEqual(data['cart_total'], '1.00')

        # Toggling again removes it
        rem_resp = self.client.post(reverse('cart:toggle_lesson', args=[lesson.id]))
        self.assertEqual(rem_resp.status_code, 200)
        self.assertFalse(rem_resp.json()['in_cart'])
        self.assertEqual(rem_resp.json()['cart_count'], 0)

    def test_add_course_adds_all_remaining_without_duplicates(self):
        course = Course.objects.get(slug='start')
        first_lesson = course.lessons.first()
        self.client.post(reverse('cart:toggle_lesson', args=[first_lesson.id]))

        resp = self.client.post(reverse('cart:add_course', args=[course.slug]))
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertEqual(payload['added_count'], 9)
        self.assertEqual(payload['cart_count'], 10)
        self.assertEqual(payload['cart_total'], '10.00')

    def test_guest_cart_merges_into_user_cart_on_login(self):
        user = User.objects.create_user(email='merge@example.com', password='StrongPassword123!')
        l1, l2, l3 = list(Lesson.objects.all()[:3])

        # Existing user cart has l1
        user_cart = Cart.objects.create(user=user)
        CartItem.objects.create(cart=user_cart, lesson=l1)

        # Guest adds l1 (duplicate) and l2, l3
        self.client.post(reverse('cart:toggle_lesson', args=[l1.id]))
        self.client.post(reverse('cart:toggle_lesson', args=[l2.id]))
        self.client.post(reverse('cart:toggle_lesson', args=[l3.id]))

        # Guest logs in
        login_resp = self.client.post(
            reverse('accounts:login'),
            data={'email': 'merge@example.com', 'password': 'StrongPassword123!'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(login_resp.status_code, 200)

        drawer_resp = self.client.get(reverse('cart:drawer'))
        self.assertEqual(drawer_resp.json()['cart_count'], 3)
        self.assertEqual(drawer_resp.json()['cart_total'], '3.00')
        # Guest cart row should have been cleaned up
        self.assertEqual(Cart.objects.filter(user__isnull=True).count(), 0)
