from django.test import TestCase
from django.urls import reverse

from .models import User


class UserManagerTests(TestCase):
    def test_create_user_generates_avatar(self):
        user = User.objects.create_user(
            email="test@example.com",
            password="strongpass123",
            name="Тест",
            surname="Тестов",
            phone="+70000000000",
        )
        self.assertTrue(user.avatar.name)
        self.assertTrue(user.check_password("strongpass123"))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_create_superuser(self):
        admin = User.objects.create_superuser(
            email="admin@example.com", password="strongpass123"
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)

    def test_email_is_required(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password="x", name="A", surname="B")


class RegistrationLoginTests(TestCase):
    def test_register_creates_user_and_logs_in(self):
        response = self.client.post(
            reverse("users:register"),
            {
                "name": "Анна",
                "surname": "Иванова",
                "email": "anna@example.com",
                "password": "strongpass123",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email="anna@example.com").exists())
        # Registering also logs the user in straight away.
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        self.assertEqual(response.wsgi_request.user.email, "anna@example.com")

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user(
            email="dup@example.com", password="x12345678", name="A", surname="B"
        )
        response = self.client.post(
            reverse("users:register"),
            {
                "name": "C",
                "surname": "D",
                "email": "dup@example.com",
                "password": "strongpass123",
            },
        )
        self.assertEqual(response.status_code, 200)  # re-renders form with errors
        self.assertEqual(User.objects.filter(email="dup@example.com").count(), 1)

    def test_login_with_correct_credentials(self):
        User.objects.create_user(
            email="login@example.com",
            password="strongpass123",
            name="A",
            surname="B",
        )
        response = self.client.post(
            reverse("users:login"),
            {"email": "login@example.com", "password": "strongpass123"},
        )
        self.assertEqual(response.status_code, 302)

    def test_login_with_wrong_password_fails(self):
        User.objects.create_user(
            email="login2@example.com",
            password="strongpass123",
            name="A",
            surname="B",
        )
        response = self.client.post(
            reverse("users:login"),
            {"email": "login2@example.com", "password": "wrong"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)


class UserViewsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="owner@example.com",
            password="strongpass123",
            name="Олег",
            surname="Орлов",
            phone="+70000000001",
        )

    def test_user_list_view(self):
        response = self.client.get(reverse("users:list"))
        self.assertEqual(response.status_code, 200)
        self.assertIn(self.user, response.context["participants"])

    def test_user_detail_view(self):
        response = self.client.get(reverse("users:detail", args=[self.user.id]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["user"], self.user)

    def test_edit_profile_requires_login(self):
        response = self.client.get(reverse("users:edit-profile"))
        self.assertEqual(response.status_code, 302)

    def test_edit_profile_updates_data(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("users:edit-profile"),
            {
                "name": "Олег",
                "surname": "Орлов-Новый",
                "about": "Обновлённое описание",
                "phone": "+70000000002",
                "github_url": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.surname, "Орлов-Новый")
