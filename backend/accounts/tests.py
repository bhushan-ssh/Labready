from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase

from .models import User

VALID = {
    "username": "new_student",
    "email": "new@college.example",
    "password": "only-for-automated-tests",
}


@override_settings(SIGNUP_EMAIL_DOMAINS=["college.example"])
class SignupTests(APITestCase):
    def setUp(self):
        cache.clear()

    def signup(self, **changes):
        return self.client.post("/api/auth/signup/", {**VALID, **changes}, format="json")

    def test_signup_creates_a_student_and_logs_in(self):
        response = self.signup()
        self.assertEqual(response.status_code, 201, response.data)
        self.assertNotIn("password", response.data)
        self.assertEqual(self.client.get("/api/auth/me/").data["role"], "student")
        self.assertTrue(User.objects.get().check_password(VALID["password"]))

    def test_nobody_can_sign_up_as_staff(self):
        self.signup(role="admin", is_staff=True, is_superuser=True)
        user = User.objects.get()
        self.assertEqual((user.role, user.is_staff, user.is_superuser), ("student", False, False))

    def test_bad_details_are_rejected(self):
        for changes in [
            {"email": "new@elsewhere.example"},
            {"email": "new@college.example.evil.test"},
            {"email": ""},
            {"password": "12345678"},
            {"username": ""},
        ]:
            with self.subTest(changes=changes):
                self.assertEqual(self.signup(**changes).status_code, 400)
        self.assertEqual(User.objects.count(), 0)

    def test_username_and_email_must_be_unused(self):
        self.signup()
        self.client.logout()
        self.assertEqual(self.signup(email="two@college.example").status_code, 400)
        self.assertEqual(
            self.signup(username="second", email="NEW@college.example").status_code, 400
        )

    def test_signup_requires_csrf_token(self):
        client = APIClient(enforce_csrf_checks=True)
        response = client.post("/api/auth/signup/", VALID, format="json")
        self.assertEqual(response.status_code, 403)

    @override_settings(SIGNUP_EMAIL_DOMAINS=[])
    def test_signup_is_closed_until_domains_are_set(self):
        self.assertEqual(self.signup().status_code, 403)
        self.assertEqual(
            self.client.get("/api/auth/signup/").data, {"open": False, "email_domains": []}
        )
