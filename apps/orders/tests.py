from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.cart.models import Cart
from apps.catalog.models import Lesson
from apps.library.models import UserLessonAccess
from apps.orders.models import Order

User = get_user_model()


class OrdersCheckoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_catalog', stdout=StringIO())

    def setUp(self):
        self.user = User.objects.create_user(
            email='buyer@example.com',
            password='StrongPassword123!',
            full_name='Buyer One',
        )
        self.other_user = User.objects.create_user(
            email='other@example.com',
            password='StrongPassword123!',
            full_name='Other User',
        )

    def test_unauthenticated_checkout_requires_auth(self):
        resp = self.client.post(
            reverse('orders:checkout'),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 401)
        self.assertTrue(resp.json()['auth_required'])

    def test_authenticated_checkout_fulfills_order_and_grants_access(self):
        l1, l2 = list(Lesson.objects.all()[:2])
        self.client.force_login(self.user)
        self.client.post(reverse('cart:toggle_lesson', args=[l1.id]))
        self.client.post(reverse('cart:toggle_lesson', args=[l2.id]))

        resp = self.client.post(
            reverse('orders:checkout'),
            data={'receipt_email': 'receipt@example.com'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertTrue(payload['ok'])
        self.assertEqual(payload['cart_count'], 0)

        order = Order.objects.get(order_number=payload['order_number'])
        self.assertEqual(order.status, Order.STATUS_PAID)
        self.assertEqual(order.total_usd, Decimal('2.00'))
        self.assertEqual(order.receipt_email, 'receipt@example.com')
        self.assertEqual(order.items.count(), 2)

        self.assertEqual(UserLessonAccess.objects.filter(user=self.user).count(), 2)
        self.assertEqual(Cart.objects.get(user=self.user).items.count(), 0)

        # Owner can view receipt; another user gets 404
        receipt_resp = self.client.get(payload['receipt_url'])
        self.assertEqual(receipt_resp.status_code, 200)
        self.assertContains(receipt_resp, order.order_number)

        self.client.force_login(self.other_user)
        forbidden_resp = self.client.get(payload['receipt_url'])
        self.assertEqual(forbidden_resp.status_code, 404)

    def test_invalid_email_rejected_and_cart_preserved(self):
        l1 = Lesson.objects.first()
        self.client.force_login(self.user)
        self.client.post(reverse('cart:toggle_lesson', args=[l1.id]))

        resp = self.client.post(
            reverse('orders:checkout'),
            data={'receipt_email': 'not-an-email'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(resp.json()['ok'])
        self.assertEqual(Cart.objects.get(user=self.user).items.count(), 1)
