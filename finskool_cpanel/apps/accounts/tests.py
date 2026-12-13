from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class AccountsTests(TestCase):
    def test_create_user_normalizes_email(self):
        user = User.objects.create_user(
            email='Trader@Example.COM',
            password='StrongPassword123!',
            full_name='Jane Trader',
        )
        self.assertEqual(user.email, 'trader@example.com')
        self.assertEqual(user.display_name, 'Jane Trader')
        self.assertTrue(user.check_password('StrongPassword123!'))
        self.assertFalse(user.is_staff)

    def test_register_and_login_json_flow(self):
        reg_resp = self.client.post(
            reverse('accounts:register'),
            data={
                'full_name': 'Alex Markets',
                'email': 'alex@example.com',
                'password': 'StrongPassword123!',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(reg_resp.status_code, 200)
        self.assertTrue(reg_resp.json()['ok'])
        self.assertEqual(reg_resp.json()['user']['display_name'], 'Alex Markets')

        self.client.post(reverse('accounts:logout'), HTTP_X_REQUESTED_WITH='XMLHttpRequest')

        login_resp = self.client.post(
            reverse('accounts:login'),
            data={'email': 'alex@example.com', 'password': 'StrongPassword123!'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(login_resp.status_code, 200)
        self.assertTrue(login_resp.json()['ok'])

    def test_login_invalid_credentials_returns_400_json(self):
        User.objects.create_user(email='user@example.com', password='StrongPassword123!')
        resp = self.client.post(
            reverse('accounts:login'),
            data={'email': 'user@example.com', 'password': 'WrongPassword99!'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(resp.json()['ok'])
        self.assertIn('error', resp.json())

    def test_register_duplicate_email_rejected(self):
        User.objects.create_user(email='dup@example.com', password='StrongPassword123!')
        resp = self.client.post(
            reverse('accounts:register'),
            data={
                'full_name': 'Dup User',
                'email': 'dup@example.com',
                'password': 'StrongPassword123!',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(resp.json()['ok'])
