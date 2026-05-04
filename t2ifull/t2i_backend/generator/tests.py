from types import SimpleNamespace
from unittest.mock import patch

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import AdminAccount, AppUser, Favorite, Image, Notification, Prompt, Usage
from .openai_image_service import enhance_prompt, generate_image_with_openai


class GeneratorModelTests(TestCase):
    def setUp(self) -> None:
        self.user = AppUser.objects.create(
            username="testuser",
            email="test@example.com",
            password="temporary",
        )
        self.user.set_password("secret123")
        self.user.save()

        self.prompt = Prompt.objects.create(
            user=self.user,
            prompt_text="A cinematic city skyline at sunset",
            enhanced_prompt="A cinematic futuristic city skyline at sunset",
        )
        self.image = Image.objects.create(
            prompt=self.prompt,
            image_url="https://example.com/image.png",
        )

    def test_user_password_is_hashed(self) -> None:
        self.assertNotEqual(self.user.password, "secret123")
        self.assertTrue(self.user.check_password("secret123"))

    def test_favorite_is_unique_per_user_and_image(self) -> None:
        Favorite.objects.create(user=self.user, image=self.image)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Favorite.objects.create(user=self.user, image=self.image)

    def test_admin_password_is_hashed(self) -> None:
        admin_account = AdminAccount.objects.create(
            name="Support Admin",
            username="support_admin",
            email="support-admin@example.com",
            password="temporary",
        )
        admin_account.set_password("supersecret")
        admin_account.save()

        self.assertTrue(admin_account.check_password("supersecret"))

    def test_notification_and_usage_can_be_created(self) -> None:
        notification = Notification.objects.create(
            user=self.user,
            message="Your image is ready.",
        )
        usage = Usage.objects.create(user=self.user, generate_count=3)

        self.assertEqual(notification.user, self.user)
        self.assertEqual(usage.generate_count, 3)


class AuthApiTests(TestCase):
    def setUp(self) -> None:
        self.user = AppUser(username="bat", email="bat@example.com")
        self.user.set_password("password123")
        self.user.save()

        self.admin_account, _ = AdminAccount.objects.get_or_create(
            username="admin",
            defaults={
                "name": "Main Admin",
                "email": "admin@gmail.com",
                "password": "temporary",
            },
        )
        self.admin_account.name = "Main Admin"
        self.admin_account.email = "admin@gmail.com"
        self.admin_account.set_password("123456")
        self.admin_account.save()

    def test_register_creates_user(self) -> None:
        response = self.client.post(
            reverse("register"),
            data={
                "username": "saraa",
                "email": "saraa@example.com",
                "password": "secret123",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        payload = response.json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["user"]["role"], "user")
        self.assertTrue(AppUser.objects.filter(email="saraa@example.com").exists())

    def test_register_rejects_existing_admin_email(self) -> None:
        response = self.client.post(
            reverse("register"),
            data={
                "username": "newadmin",
                "email": "admin@gmail.com",
                "password": "secret123",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], "Email already exists")

    def test_login_allows_user_email(self) -> None:
        response = self.client.post(
            reverse("login"),
            data={
                "email": "bat@example.com",
                "password": "password123",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["user"]["role"], "user")
        self.assertEqual(payload["user"]["email"], "bat@example.com")

    def test_login_allows_admin_email(self) -> None:
        response = self.client.post(
            reverse("login"),
            data={
                "email": "admin@gmail.com",
                "password": "123456",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["user"]["role"], "admin")
        self.assertEqual(payload["user"]["email"], "admin@gmail.com")


class GenerationHistoryApiTests(TestCase):
    def setUp(self) -> None:
        self.user_one = AppUser(username="user1", email="user1@example.com")
        self.user_one.set_password("password123")
        self.user_one.save()

        self.user_two = AppUser(username="user2", email="user2@example.com")
        self.user_two.set_password("password123")
        self.user_two.save()

        self.admin_account, _ = AdminAccount.objects.get_or_create(
            username="admin",
            defaults={
                "name": "Main Admin",
                "email": "admin@gmail.com",
                "password": "temporary",
            },
        )
        self.admin_account.name = "Main Admin"
        self.admin_account.email = "admin@gmail.com"
        self.admin_account.set_password("123456")
        self.admin_account.save()

        prompt_one = Prompt.objects.create(
            user=self.user_one,
            prompt_text="User one prompt",
            enhanced_prompt="User one enhanced prompt",
        )
        prompt_two = Prompt.objects.create(
            user=self.user_two,
            prompt_text="User two prompt",
            enhanced_prompt="User two enhanced prompt",
        )
        self.user_one_image = Image.objects.create(
            prompt=prompt_one,
            image_url="data:image/png;base64,userone",
        )
        self.user_two_image = Image.objects.create(
            prompt=prompt_two,
            image_url="data:image/png;base64,usertwo",
        )

    @patch("generator.views.generate_image_with_openai")
    def test_generate_saves_history_only_for_request_user(self, mock_generate) -> None:
        mock_generate.return_value = {
            "final_prompt": "better prompt",
            "images": ["img1base64", "img2base64"],
        }

        response = self.client.post(
            reverse("generate_image"),
            data={
                "prompt": "draw a dragon",
                "user_id": self.user_one.id,
                "count": 2,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["history_saved"])
        self.assertEqual(len(payload["history"]), 2)
        self.assertNotIn("image_url", payload["history"][0])
        self.assertEqual(
            Image.objects.filter(prompt__user=self.user_one, prompt__prompt_text="draw a dragon").count(),
            2,
        )
        self.assertTrue(Usage.objects.filter(user=self.user_one, generate_count=2).exists())

    def test_history_returns_only_current_user_items(self) -> None:
        response = self.client.get(
            reverse("generation_history"),
            {"user_id": self.user_one.id},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["role"], "user")
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["history"][0]["image_id"], self.user_one_image.image_id)
        self.assertEqual(payload["history"][0]["user"]["id"], self.user_one.id)

    def test_admin_history_returns_all_items_with_user_info(self) -> None:
        response = self.client.get(
            reverse("generation_history"),
            {"role": "admin", "admin_id": self.admin_account.admin_id},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["role"], "admin")
        self.assertEqual(payload["total"], 2)
        returned_user_ids = sorted(item["user"]["id"] for item in payload["history"])
        self.assertEqual(returned_user_ids, sorted([self.user_one.id, self.user_two.id]))

    def test_history_can_skip_large_image_payloads(self) -> None:
        response = self.client.get(
            reverse("generation_history"),
            {"user_id": self.user_one.id, "include_images": "false"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertNotIn("image_url", payload["history"][0])


class UserProfileApiTests(TestCase):
    def setUp(self) -> None:
        self.user = AppUser(username="profile_user", email="profile@example.com")
        self.user.set_password("password123")
        self.user.save()

        other_user = AppUser(username="other_user", email="other@example.com")
        other_user.set_password("password123")
        other_user.save()

        self.prompt = Prompt.objects.create(
            user=self.user,
            prompt_text="Profile prompt",
            enhanced_prompt="Profile enhanced prompt",
        )
        self.image = Image.objects.create(
            prompt=self.prompt,
            image_url="data:image/png;base64,profile-image",
        )
        other_prompt = Prompt.objects.create(
            user=other_user,
            prompt_text="Other prompt",
            enhanced_prompt="Other enhanced prompt",
        )
        Image.objects.create(
            prompt=other_prompt,
            image_url="data:image/png;base64,other-image",
        )

        Favorite.objects.create(user=self.user, image=self.image)
        Notification.objects.create(user=self.user, message="Profile notification")
        Usage.objects.create(user=self.user, generate_count=4)

    def test_user_profile_returns_own_profile_data(self) -> None:
        response = self.client.get(
            reverse("user_profile"),
            {"user_id": self.user.id},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["profile"]["id"], self.user.id)
        self.assertEqual(payload["stats"]["prompt_count"], 1)
        self.assertEqual(payload["stats"]["generated_images_count"], 1)
        self.assertEqual(payload["stats"]["favorites_count"], 1)
        self.assertEqual(payload["stats"]["notifications_count"], 1)
        self.assertEqual(payload["stats"]["total_generated_count"], 4)
        self.assertEqual(len(payload["recent_history"]), 1)
        self.assertNotIn("image_url", payload["recent_history"][0])

    def test_user_profile_can_include_images(self) -> None:
        response = self.client.get(
            reverse("user_profile"),
            {"user_id": self.user.id, "include_images": "true"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(
            payload["recent_history"][0]["image_url"],
            "data:image/png;base64,profile-image",
        )


class AdminUserManagementApiTests(TestCase):
    def setUp(self) -> None:
        self.admin_account, _ = AdminAccount.objects.get_or_create(
            username="admin",
            defaults={
                "name": "Main Admin",
                "email": "admin@gmail.com",
                "password": "temporary",
            },
        )
        self.admin_account.name = "Main Admin"
        self.admin_account.email = "admin@gmail.com"
        self.admin_account.set_password("123456")
        self.admin_account.save()
        self.second_admin = AdminAccount.objects.create(
            name="Support Admin",
            username="support_admin_manager",
            email="support-manager@example.com",
            password="temporary",
        )
        self.second_admin.set_password("123456")
        self.second_admin.save()

        self.user_one = AppUser(username="manage_user", email="manage@example.com")
        self.user_one.set_password("password123")
        self.user_one.save()

        self.user_two = AppUser(username="second_user", email="second@example.com")
        self.user_two.set_password("password123")
        self.user_two.save()

        prompt = Prompt.objects.create(
            user=self.user_one,
            prompt_text="Admin managed prompt",
            enhanced_prompt="Admin managed enhanced prompt",
        )
        image = Image.objects.create(
            prompt=prompt,
            image_url="data:image/png;base64,managed-image",
        )
        Favorite.objects.create(user=self.user_one, image=image)
        Notification.objects.create(user=self.user_one, message="Managed notification")
        Usage.objects.create(user=self.user_one, generate_count=5)

    def test_admin_can_list_users(self) -> None:
        response = self.client.get(
            reverse("admin_users"),
            {"admin_id": self.admin_account.admin_id},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["admin"]["id"], self.admin_account.admin_id)
        self.assertEqual(payload["total"], 4)
        self.assertEqual(payload["app_user_total"], 2)
        self.assertEqual(payload["admin_account_total"], 2)
        first_user = payload["users"][0]
        self.assertIn("user", first_user)
        self.assertIn("stats", first_user)

    def test_admin_can_filter_users_by_active_status(self) -> None:
        self.user_two.is_active = False
        self.user_two.save()

        response = self.client.get(
            reverse("admin_users"),
            {"admin_id": self.admin_account.admin_id, "is_active": "false"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["users"][0]["user"]["id"], self.user_two.id)
        self.assertEqual(payload["users"][0]["account_type"], "user")

    def test_admin_can_exclude_admin_accounts_from_list(self) -> None:
        response = self.client.get(
            reverse("admin_users"),
            {
                "admin_id": self.admin_account.admin_id,
                "include_admins": "false",
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 2)
        self.assertEqual(payload["admin_account_total"], 0)
        self.assertTrue(all(item["account_type"] == "user" for item in payload["users"]))

    def test_admin_can_create_user(self) -> None:
        response = self.client.post(
            reverse("admin_users"),
            data={
                "admin_id": self.admin_account.admin_id,
                "username": "created_user",
                "email": "created@example.com",
                "password": "created123",
                "is_active": True,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        payload = response.json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["profile"]["username"], "created_user")
        self.assertTrue(AppUser.objects.filter(email="created@example.com").exists())

    def test_admin_can_view_user_detail(self) -> None:
        response = self.client.get(
            reverse("admin_user_detail", args=[self.user_one.id]),
            {"admin_id": self.admin_account.admin_id, "include_images": "true"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["profile"]["id"], self.user_one.id)
        self.assertEqual(payload["stats"]["generated_images_count"], 1)
        self.assertEqual(payload["stats"]["favorites_count"], 1)
        self.assertEqual(payload["recent_history"][0]["image_url"], "data:image/png;base64,managed-image")

    def test_admin_can_update_user(self) -> None:
        response = self.client.patch(
            reverse("admin_user_detail", args=[self.user_one.id]),
            data={
                "admin_id": self.admin_account.admin_id,
                "username": "updated_user",
                "email": "updated@example.com",
                "is_active": False,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["profile"]["username"], "updated_user")
        self.assertFalse(payload["profile"]["is_active"])

        self.user_one.refresh_from_db()
        self.assertEqual(self.user_one.username, "updated_user")
        self.assertEqual(self.user_one.email, "updated@example.com")
        self.assertFalse(self.user_one.is_active)

    def test_admin_can_delete_user(self) -> None:
        response = self.client.delete(
            reverse("admin_user_detail", args=[self.user_two.id]),
            data={
                "admin_id": self.admin_account.admin_id,
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["success"])
        self.assertFalse(AppUser.objects.filter(id=self.user_two.id).exists())


class PromptEnhancementTests(TestCase):
    @patch("generator.openai_image_service.client.responses.create")
    def test_enhance_prompt_prefers_ai_rewrite(self, mock_create) -> None:
        mock_create.return_value = SimpleNamespace(
            output_text=" cinematic portrait of a woman in a forest, warm sunrise light "
        )

        result = enhance_prompt("portrait of a woman in a forest at sunrise")

        self.assertEqual(
            result,
            "cinematic portrait of a woman in a forest, warm sunrise light",
        )

    @patch("generator.openai_image_service.client.responses.create")
    def test_enhance_prompt_preserves_named_public_figures(self, mock_create) -> None:
        mock_create.return_value = SimpleNamespace(
            output_text="Taylor Swift performing on stage, dramatic concert lighting",
        )

        result = enhance_prompt("Create a concert poster of Taylor Swift on stage")
        rewrite_input = mock_create.call_args.kwargs["input"]

        self.assertIn("Taylor Swift", rewrite_input)
        self.assertIn("Likely named public figures or celebrities", rewrite_input)
        self.assertIn("Taylor Swift", result)

    @patch(
        "generator.openai_image_service.client.responses.create",
        side_effect=RuntimeError("temporary failure"),
    )
    def test_enhance_prompt_has_strong_local_fallback(self, _mock_create) -> None:
        result = enhance_prompt("concert poster for a live band on stage")

        self.assertIn("concert poster", result.lower())
        self.assertIn("clear visual hierarchy", result.lower())
        self.assertIn("live performance energy", result.lower())

    @patch(
        "generator.openai_image_service.client.responses.create",
        side_effect=RuntimeError("temporary failure"),
    )
    def test_enhance_prompt_keeps_public_figure_name_in_local_fallback(self, _mock_create) -> None:
        result = enhance_prompt("Poster of Lionel Messi scoring a goal in a stadium")

        self.assertIn("Lionel Messi", result)
        self.assertIn("strong subject presence", result)

    @patch(
        "generator.openai_image_service.client.responses.create",
        side_effect=RuntimeError("temporary failure"),
    )
    def test_enhance_prompt_detects_lowercase_public_figure_name(self, _mock_create) -> None:
        result = enhance_prompt("portrait of lionel messi in stadium lights")

        self.assertIn("Lionel Messi", result)
        self.assertIn("strong subject presence", result)

    @patch("generator.openai_image_service.client.images.generate")
    @patch("generator.openai_image_service._prepare_prompt")
    def test_generate_image_uses_enhanced_prompt(
        self,
        mock_prepare_prompt,
        mock_generate,
    ) -> None:
        mock_prepare_prompt.return_value = (
            "refined prompt",
            {
                "named_entities": [],
                "has_public_figure_signal": False,
                "safe_public_figure_prompt": "refined prompt",
            },
        )
        mock_generate.return_value = SimpleNamespace(
            data=[SimpleNamespace(b64_json="abc123")]
        )

        result = generate_image_with_openai(
            prompt="simple prompt",
            size="1024x1024",
            count=1,
        )

        self.assertEqual(mock_generate.call_count, 1)
        self.assertEqual(mock_generate.call_args.kwargs["prompt"], "refined prompt")
        self.assertEqual(mock_generate.call_args.kwargs["size"], "1024x1024")
        self.assertEqual(mock_generate.call_args.kwargs["quality"], "low")
        self.assertEqual(mock_generate.call_args.kwargs["n"], 1)
        self.assertEqual(result["final_prompt"], "refined prompt")
        self.assertEqual(result["images"], ["abc123"])
        self.assertEqual(result["image_quality"], "low")

    @patch("generator.openai_image_service.client.images.generate")
    @patch("generator.openai_image_service._prepare_prompt")
    def test_generate_image_can_fallback_from_named_public_figure(
        self,
        mock_prepare_prompt,
        mock_generate,
    ) -> None:
        mock_prepare_prompt.return_value = (
            "Taylor Swift performing on stage, dramatic concert lighting",
            {
                "named_entities": ["Taylor Swift"],
                "has_public_figure_signal": True,
                "safe_public_figure_prompt": "charismatic singer on stage, original character design",
            },
        )
        mock_generate.side_effect = [
            RuntimeError("content policy violation"),
            SimpleNamespace(data=[SimpleNamespace(b64_json="xyz789")]),
        ]

        result = generate_image_with_openai(
            prompt="Taylor Swift performing on stage",
            size="1024x1024",
            count=1,
        )

        self.assertEqual(mock_generate.call_count, 2)
        self.assertEqual(mock_generate.call_args_list[1].kwargs["prompt"], "charismatic singer on stage, original character design")
        self.assertEqual(mock_generate.call_args_list[0].kwargs["quality"], "high")
        self.assertTrue(result["used_public_figure_fallback"])
        self.assertEqual(result["final_prompt"], "charismatic singer on stage, original character design")
        self.assertEqual(result["named_public_figures"], ["Taylor Swift"])
        self.assertEqual(result["image_quality"], "high")
