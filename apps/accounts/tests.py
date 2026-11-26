from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class UserModelTests(TestCase):
    def test_create_user(self):
        user = get_user_model().objects.create_user(
            username="vinylfan",
            email="vinylfan@example.com",
            password="test-password",
        )

        self.assertEqual(user.username, "vinylfan")
        self.assertTrue(user.check_password("test-password"))
        self.assertFalse(user.is_staff)


class AuthenticationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="testlistener",
            email="listener@example.com",
            password="StrongPass123!",
        )

    def test_registration_creates_user(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "newlistener",
                "email": "newlistener@example.com",
                "password1": "StrongPass456!",
                "password2": "StrongPass456!",
            },
        )

        self.assertRedirects(response, reverse("accounts:login"))
        self.assertTrue(
            get_user_model().objects.filter(username="newlistener").exists()
        )

    def test_registration_rejects_duplicate_email(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "anotherlistener",
                "email": "listener@example.com",
                "password1": "StrongPass456!",
                "password2": "StrongPass456!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "An account with this email already exists.",
        )

    def test_login_redirects_to_profile(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": "testlistener",
                "password": "StrongPass123!",
            },
        )

        self.assertRedirects(response, reverse("accounts:profile"))

    def test_profile_requires_login(self):
        response = self.client.get(reverse("accounts:profile"))

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('accounts:profile')}",
        )

    def test_logout_logs_user_out(self):
        self.client.login(username="testlistener", password="StrongPass123!")

        response = self.client.post(reverse("accounts:logout"))

        self.assertRedirects(response, reverse("accounts:login"))
        self.assertNotIn("_auth_user_id", self.client.session)
