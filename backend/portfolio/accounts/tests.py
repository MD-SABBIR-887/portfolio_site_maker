from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

User = get_user_model()

REGISTER = '/api/auth/register/'
LOGIN = '/api/auth/login/'
REFRESH = '/api/auth/token/refresh/'
ME = '/api/auth/me/'

VALID = {
    'username': 'jane',
    'email': 'Jane@Example.com',
    'gender': 'female',
    'password': 'sunflower-river-42',
    'password_confirm': 'sunflower-river-42',
}


class AuthTestCase(TestCase):
    def setUp(self):
        cache.clear()  # reset rate-limit counters between tests
        self.client = APIClient()


class RegisterTests(AuthTestCase):
    def test_register_creates_user(self):
        res = self.client.post(REGISTER, VALID, format='json')

        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data['email'], 'jane@example.com')
        self.assertEqual(res.data['gender'], 'female')
        self.assertNotIn('password', res.data)
        user = User.objects.get(username='jane')
        self.assertTrue(user.check_password(VALID['password']))

    def test_register_then_obtain_tokens(self):
        self.client.post(REGISTER, VALID, format='json')
        res = self.client.post(
            LOGIN, {'email': VALID['email'], 'password': VALID['password']}, format='json'
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn('access', res.data)
        self.assertIn('refresh', res.data)

    def test_register_rejects_duplicate_email_case_insensitively(self):
        self.client.post(REGISTER, VALID, format='json')
        res = self.client.post(
            REGISTER, {**VALID, 'username': 'jane2', 'email': 'JANE@example.COM'}, format='json'
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.data['email'], ['An account with this email already exists.'])

    def test_register_rejects_duplicate_username(self):
        self.client.post(REGISTER, VALID, format='json')
        res = self.client.post(REGISTER, {**VALID, 'email': 'other@example.com'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('username', res.data)

    def test_register_requires_valid_gender(self):
        res = self.client.post(REGISTER, {**VALID, 'gender': 'robot'}, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('gender', res.data)

        data = {k: v for k, v in VALID.items() if k != 'gender'}
        res = self.client.post(REGISTER, data, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('gender', res.data)

    def test_register_rejects_weak_password(self):
        res = self.client.post(
            REGISTER, {**VALID, 'password': '12345678', 'password_confirm': '12345678'}, format='json'
        )
        self.assertEqual(res.status_code, 400)
        self.assertIn('password', res.data)

    def test_register_rejects_mismatched_password_confirm(self):
        res = self.client.post(
            REGISTER, {**VALID, 'password_confirm': 'sunflower-river-43'}, format='json'
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.data['password_confirm'], ['Passwords do not match.'])
        self.assertFalse(User.objects.filter(username='jane').exists())

    def test_register_requires_password_confirm(self):
        data = {k: v for k, v in VALID.items() if k != 'password_confirm'}
        res = self.client.post(REGISTER, data, format='json')
        self.assertEqual(res.status_code, 400)
        self.assertIn('password_confirm', res.data)


class LoginTests(AuthTestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user(
            username='jane', email='jane@example.com', password='sunflower-river-42', gender='female'
        )

    def test_login_with_email_and_password_returns_tokens(self):
        res = self.client.post(
            LOGIN, {'email': 'JANE@example.com', 'password': 'sunflower-river-42'}, format='json'
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn('access', res.data)
        self.assertIn('refresh', res.data)

    def test_login_with_wrong_password_fails(self):
        res = self.client.post(
            LOGIN, {'email': 'jane@example.com', 'password': 'wrong'}, format='json'
        )
        self.assertEqual(res.status_code, 401)

    def test_me_requires_token_and_refresh_works(self):
        self.assertEqual(self.client.get(ME).status_code, 401)

        tokens = self.client.post(
            LOGIN, {'email': 'jane@example.com', 'password': 'sunflower-river-42'}, format='json'
        ).data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        res = self.client.get(ME)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['id'], self.user.id)
        self.assertEqual(res.data['gender'], 'female')

        self.client.credentials()
        res = self.client.post(REFRESH, {'refresh': tokens['refresh']}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertIn('access', res.data)
