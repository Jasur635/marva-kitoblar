from django.test import TestCase
from django.urls import reverse

from .models import User


class RegistrationTests(TestCase):
    def test_register_creates_user_and_logs_in(self):
        response = self.client.post(reverse("accounts:register"), {
            "username": "ali_99", "password1": "kitob2026", "password2": "kitob2026",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username="ali_99").exists())
        self.assertIn("_auth_user_id", self.client.session)

    def test_username_is_case_insensitive_unique(self):
        User.objects.create_user("Ali", password="kitob2026")
        response = self.client.post(reverse("accounts:register"), {
            "username": "ali", "password1": "kitob2026", "password2": "kitob2026",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(username__iexact="ali").count(), 1)

    def test_invalid_username_rejected(self):
        response = self.client.post(reverse("accounts:register"), {
            "username": "a b!", "password1": "kitob2026", "password2": "kitob2026",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.exists())

    def test_login_ignores_case(self):
        User.objects.create_user("Aziza", password="kitob2026")
        response = self.client.post(reverse("accounts:login"), {"username": "aziza", "password": "kitob2026"})
        self.assertEqual(response.status_code, 302)

    def test_blocked_user_cannot_login(self):
        User.objects.create_user("bloklangan", password="kitob2026", is_active=False)
        response = self.client.post(reverse("accounts:login"), {"username": "bloklangan", "password": "kitob2026"})
        self.assertEqual(response.status_code, 200)
