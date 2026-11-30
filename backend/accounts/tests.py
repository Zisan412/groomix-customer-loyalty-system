from io import StringIO
from unittest.mock import patch

from django.contrib.auth.hashers import check_password
from django.core.management import call_command, CommandError
from rest_framework.test import APITestCase

from .models import User


class AccountApiTests(APITestCase):
    strong_password = "Z8!qL4@vN2#pR6$k"

    def create_wholesaler(self, email="partner@example.com", password=None):
        return User.objects.create_user(
            username=email,
            email=email,
            password=password or self.strong_password,
            business_name="Partner Shop",
        )

    def configure_security_question(self, user, answer="Blue Lake"):
        self.client.force_authenticate(user=user)
        response = self.client.put(
            "/api/auth/security-question/",
            {
                "question": User.SecurityQuestion.FIRST_SCHOOL,
                "answer": answer,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.client.force_authenticate(user=None)
        return response

    def start_password_reset(self, email):
        return self.client.post(
            "/api/auth/password-reset/question/",
            {"email": email},
            format="json",
        )

    def test_registration_creates_wholesaler_but_never_admin(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "email": "new@example.com",
                "password": self.strong_password,
                "first_name": "New",
                "business_name": "New Shop",
                "security_question": User.SecurityQuestion.FIRST_SCHOOL,
                "security_answer": "  GREEN valley ",
                "role": "ADMIN",
                "is_superuser": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email="new@example.com")
        self.assertEqual(user.role, User.Role.WHOLESALER)
        self.assertFalse(user.is_superuser)
        self.assertEqual(user.security_question, User.SecurityQuestion.FIRST_SCHOOL)
        self.assertTrue(check_password("green valley", user.security_answer_hash))
        self.assertNotIn("security_answer", response.data)

    def test_registration_requires_security_question_and_answer(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "email": "required@example.com",
                "password": self.strong_password,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("security_question", response.data)
        self.assertIn("security_answer", response.data)
        self.assertFalse(User.objects.filter(email="required@example.com").exists())

    def test_duplicate_registration_returns_validation_error(self):
        self.create_wholesaler()
        response = self.client.post(
            "/api/auth/register/",
            {
                "email": "PARTNER@example.com",
                "password": self.strong_password,
                "security_question": User.SecurityQuestion.FIRST_SCHOOL,
                "security_answer": "Green valley",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.data)

    def test_wholesaler_login_and_profile(self):
        user = self.create_wholesaler()
        response = self.client.post(
            "/api/auth/login/",
            {"email": user.email, "password": self.strong_password},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["user"]["role"], User.Role.WHOLESALER)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        profile = self.client.get("/api/auth/me/")
        self.assertEqual(profile.status_code, 200)
        self.assertEqual(profile.data["business_name"], "Partner Shop")

    def test_incorrect_login_credentials_are_rejected(self):
        user = self.create_wholesaler()
        response = self.client.post(
            "/api/auth/login/",
            {"email": user.email, "password": "wrong-password"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_admin_management_command_creates_login_capable_admin_without_printing_password(self):
        output = StringIO()
        with patch(
            "builtins.input",
            side_effect=["factory@example.com", "Rhea", "Kumar"],
        ), patch(
            "accounts.management.commands.create_factory_admin.getpass",
            side_effect=[self.strong_password, self.strong_password],
        ):
            call_command("create_factory_admin", stdout=output)

        admin = User.objects.get(email="factory@example.com")
        self.assertEqual(admin.role, User.Role.ADMIN)
        self.assertFalse(admin.is_superuser)
        self.assertTrue(check_password(self.strong_password, admin.password))
        self.assertNotIn(self.strong_password, output.getvalue())

        login = self.client.post(
            "/api/auth/login/",
            {"email": admin.email, "password": self.strong_password},
            format="json",
        )
        self.assertEqual(login.status_code, 200, login.data)
        self.assertEqual(login.data["user"]["role"], User.Role.ADMIN)

    def test_admin_management_command_refuses_to_create_a_second_admin(self):
        User.objects.create_user(
            username="existing-admin",
            email="existing-admin@example.com",
            password=self.strong_password,
            role=User.Role.ADMIN,
        )
        with self.assertRaises(CommandError):
            call_command("create_factory_admin", stdout=StringIO())
        self.assertEqual(User.objects.filter(role=User.Role.ADMIN).count(), 1)

    def test_admin_only_api_requires_admin_role(self):
        admin = User.objects.create_user(
            username="factory",
            email="factory@example.com",
            password=self.strong_password,
            role=User.Role.ADMIN,
        )
        self.client.force_authenticate(user=admin)
        admin_response = self.client.post("/api/loyalty/adjustments/", {}, format="json")
        self.assertEqual(admin_response.status_code, 400)

        wholesaler = self.create_wholesaler()
        self.client.force_authenticate(user=wholesaler)
        wholesaler_response = self.client.post("/api/loyalty/adjustments/", {}, format="json")
        self.assertEqual(wholesaler_response.status_code, 403)

    def test_wholesaler_dashboard_api_requires_wholesaler_role(self):
        wholesaler = self.create_wholesaler()
        self.client.force_authenticate(user=wholesaler)
        self.assertEqual(self.client.get("/api/loyalty/me/").status_code, 200)

        admin = User.objects.create_user(
            username="factory",
            email="factory@example.com",
            password=self.strong_password,
            role=User.Role.ADMIN,
        )
        self.client.force_authenticate(user=admin)
        self.assertEqual(self.client.get("/api/loyalty/me/").status_code, 403)

    def test_unauthenticated_user_cannot_access_current_user_api(self):
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, 401)

    def test_security_question_answer_is_hashed_and_never_returned(self):
        user = self.create_wholesaler()
        response = self.configure_security_question(user, answer="  BLUE lake ")
        self.assertNotIn("security_answer_hash", response.data)
        user.refresh_from_db()
        self.assertNotEqual(user.security_answer_hash, "  BLUE lake ")
        self.assertTrue(check_password("blue lake", user.security_answer_hash))

        self.client.force_authenticate(user=user)
        details = self.client.get("/api/auth/security-question/")
        self.assertEqual(details.data["question"], User.SecurityQuestion.FIRST_SCHOOL)
        self.assertNotIn("security_answer_hash", details.data)

    def test_password_reset_rejects_wrong_answer_then_resets_and_invalidates_refresh_token(self):
        registration = self.client.post(
            "/api/auth/register/",
            {
                "email": "reset@example.com",
                "password": self.strong_password,
                "first_name": "Reset",
                "business_name": "Reset Shop",
                "security_question": User.SecurityQuestion.CHILDHOOD_PLACE,
                "security_answer": "  Hidden Cove ",
            },
            format="json",
        )
        self.assertEqual(registration.status_code, 201, registration.data)
        user = User.objects.get(email="reset@example.com")

        login = self.client.post(
            "/api/auth/login/",
            {"email": user.email, "password": self.strong_password},
            format="json",
        )
        old_refresh = login.data["refresh"]
        question = self.start_password_reset(user.email)
        self.assertEqual(question.status_code, 200)
        self.assertEqual(question.data["question"], User.SecurityQuestion.CHILDHOOD_PLACE)
        self.assertNotIn("security_answer_hash", question.data)

        wrong = self.client.post(
            "/api/auth/password-reset/verify/",
            {"challenge_id": question.data["challenge_id"], "answer": "Wrong answer"},
            format="json",
        )
        self.assertEqual(wrong.status_code, 400)

        verified = self.client.post(
            "/api/auth/password-reset/verify/",
            {"challenge_id": question.data["challenge_id"], "answer": "  HIDDEN cove "},
            format="json",
        )
        self.assertEqual(verified.status_code, 200, verified.data)
        self.assertIn("reset_token", verified.data)

        new_password = "A-different-private-password-2026!"
        reset = self.client.post(
            "/api/auth/password-reset/confirm/",
            {"reset_token": verified.data["reset_token"], "new_password": new_password},
            format="json",
        )
        self.assertEqual(reset.status_code, 200, reset.data)

        old_refresh_response = self.client.post(
            "/api/auth/refresh/",
            {"refresh": old_refresh},
            format="json",
        )
        self.assertEqual(old_refresh_response.status_code, 401)
        new_login = self.client.post(
            "/api/auth/login/",
            {"email": user.email, "password": new_password},
            format="json",
        )
        self.assertEqual(new_login.status_code, 200, new_login.data)

    def test_password_reset_limits_incorrect_answers_across_attempts(self):
        user = self.create_wholesaler()
        self.configure_security_question(user)
        question = self.start_password_reset(user.email)

        for _ in range(5):
            response = self.client.post(
                "/api/auth/password-reset/verify/",
                {"challenge_id": question.data["challenge_id"], "answer": "wrong"},
                format="json",
            )
            self.assertEqual(response.status_code, 400)

        limited = self.client.post(
            "/api/auth/password-reset/verify/",
            {"challenge_id": question.data["challenge_id"], "answer": "wrong"},
            format="json",
        )
        self.assertEqual(limited.status_code, 429)

    def test_accounts_without_questions_remain_valid_and_reset_response_is_ambiguous(self):
        user = self.create_wholesaler()
        existing_account = self.start_password_reset(user.email)
        unknown_account = self.start_password_reset("not-found@example.com")
        self.assertEqual(existing_account.status_code, 200)
        self.assertEqual(existing_account.data, unknown_account.data)
        self.assertIsNone(existing_account.data["question"])

        login = self.client.post(
            "/api/auth/login/",
            {"email": user.email, "password": self.strong_password},
            format="json",
        )
        self.assertEqual(login.status_code, 200, login.data)

    def test_refresh_rotates_token_and_logout_blacklists_it(self):
        user = self.create_wholesaler()
        login = self.client.post(
            "/api/auth/login/",
            {"email": user.email, "password": self.strong_password},
            format="json",
        )
        refresh = self.client.post(
            "/api/auth/refresh/",
            {"refresh": login.data["refresh"]},
            format="json",
        )
        self.assertEqual(refresh.status_code, 200, refresh.data)
        rotated_refresh = refresh.data["refresh"]

        logout = self.client.post(
            "/api/auth/logout/",
            {"refresh": rotated_refresh},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {refresh.data['access']}",
        )
        self.assertEqual(logout.status_code, 205)

        after_logout = self.client.post(
            "/api/auth/refresh/",
            {"refresh": rotated_refresh},
            format="json",
        )
        self.assertEqual(after_logout.status_code, 401)

    def test_factory_admin_login_uses_superuser_account(self):
        admin = User.objects.create_superuser(
            username="factory",
            email="factory@example.com",
            password=self.strong_password,
        )
        response = self.client.post(
            "/api/auth/login/",
            {"email": admin.email, "password": self.strong_password},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["user"]["role"], User.Role.ADMIN)
