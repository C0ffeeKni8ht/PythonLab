import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import Permission, User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Device

PROFILE = next(
    p
    for p in json.loads(
        (Path(settings.BASE_DIR) / "data" / "profiles_15_18.json").read_text(encoding="utf-8")
    )
    if p["variant"] == 21
)


def load_profile_devices():
    for item in PROFILE["devices"]:
        Device.objects.create(name=item["name"], serial=item["serial"])


class PagesTests(TestCase):
    def test_empty_index(self):
        r = self.client.get(reverse("monitoring:index"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Пристроїв немає")

    def test_index_lists_three_devices(self):
        load_profile_devices()
        r = self.client.get(reverse("monitoring:index"))
        self.assertEqual(r.status_code, 200)
        for item in PROFILE["devices"]:
            self.assertContains(r, item["name"])
        self.assertNotContains(r, "Пристроїв немає")

    def test_detail_ok(self):
        load_profile_devices()
        d = Device.objects.get(serial="V21-A")
        r = self.client.get(reverse("monitoring:detail", kwargs={"pk": d.pk}))
        self.assertContains(r, "Робот стенд")
        self.assertContains(r, "V21-A")

    def test_detail_unknown_is_404(self):
        self.assertEqual(self.client.get("/devices/999/").status_code, 404)

    def test_non_int_pk_is_404(self):
        self.assertEqual(self.client.get("/devices/wrong/").status_code, 404)

    def test_post_is_405(self):
        load_profile_devices()
        d = Device.objects.first()
        self.assertEqual(self.client.post("/").status_code, 405)
        self.assertEqual(self.client.post(f"/devices/{d.pk}/").status_code, 405)

    def test_autoescape(self):
        d = Device.objects.create(name="<script>alert(1)</script>", serial="X-1")
        r = self.client.get(reverse("monitoring:detail", kwargs={"pk": d.pk}))
        self.assertNotContains(r, "<script>alert(1)</script>")
        self.assertContains(r, "&lt;script&gt;")


class SearchTests(TestCase):
    def setUp(self):
        load_profile_devices()

    def serials(self, q):
        r = self.client.get(reverse("monitoring:index"), {"q": q})
        self.assertEqual(r.status_code, 200)
        return sorted(d.serial for d in r.context["devices"])

    def test_search_expected(self):
        self.assertEqual(self.serials(PROFILE["search"]["q"]), PROFILE["search"]["expected_serials"])

    def test_empty_q_full_list(self):
        self.assertEqual(self.serials(""), ["V21-A", "V21-B", "V21-C"])
        self.assertEqual(self.serials("   "), ["V21-A", "V21-B", "V21-C"])

    def test_no_match(self):
        self.assertEqual(self.serials(PROFILE["search"]["no_match"]), [])
        r = self.client.get("/", {"q": PROFILE["search"]["no_match"]})
        self.assertContains(r, "Пристроїв немає")

    def test_ukrainian_substring(self):
        self.assertEqual(self.serials("батарея"), ["V21-B"])

    def test_search_does_not_modify(self):
        before = list(Device.objects.values_list("pk", "name", "serial"))
        self.client.get("/", {"q": "Робот"})
        self.assertEqual(before, list(Device.objects.values_list("pk", "name", "serial")))


class IntegrityTests(TestCase):
    def test_duplicate_serial(self):
        Device.objects.create(name="A", serial="S-1")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Device.objects.create(name="B", serial="S-1")
        self.assertEqual(Device.objects.count(), 1)


class AccessTests(TestCase):
    """Паролі існують лише в тестовій БД і не є реальними."""

    def setUp(self):
        self.pw = "test-only-pass-123"
        self.regular = User.objects.create_user("learner_regular", password=self.pw)
        self.staff = User.objects.create_user("learner_staff", password=self.pw, is_staff=True)

    def test_anonymous_redirected_to_login(self):
        r = self.client.get("/admin/monitoring/device/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/admin/login/", r["Location"])

    def test_regular_user_has_no_admin(self):
        self.client.force_login(self.regular)
        r = self.client.get("/admin/monitoring/device/")
        self.assertEqual(r.status_code, 302)  # не is_staff -> перенаправлення на вхід
        self.assertIn("/admin/login/", r["Location"])

    def test_staff_without_model_permissions_forbidden(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get("/admin/").status_code, 200)  # увійти може
        self.assertEqual(self.client.get("/admin/monitoring/device/").status_code, 403)

    def test_staff_with_view_permission(self):
        self.staff.user_permissions.add(Permission.objects.get(codename="view_device"))
        self.client.force_login(User.objects.get(pk=self.staff.pk))
        self.assertEqual(self.client.get("/admin/monitoring/device/").status_code, 200)
        self.assertEqual(self.client.get("/admin/monitoring/device/add/").status_code, 403)

    def test_inactive_user_cannot_login(self):
        self.staff.is_active = False
        self.staff.save()
        self.assertFalse(self.client.login(username="learner_staff", password=self.pw))


class CsrfAndAdminTests(TestCase):
    def test_post_without_csrf_token_is_403_before_view(self):
        from django.test import Client

        strict = Client(enforce_csrf_checks=True)
        self.assertEqual(strict.post("/").status_code, 403)

    def test_post_with_csrf_token_is_405(self):
        from django.test import Client

        strict = Client(enforce_csrf_checks=True)
        strict.get("/")  # отримати cookie csrftoken не потрібно: беремо токен з cookie після get_token
        from django.middleware.csrf import _get_new_csrf_string

        token = _get_new_csrf_string()
        strict.cookies["csrftoken"] = token
        r = strict.post("/", {"csrfmiddlewaretoken": token})
        self.assertEqual(r.status_code, 405)

    def test_admin_duplicate_serial_rejected(self):
        admin_user = User.objects.create_superuser("learner_admin", password="test-only-pass-123")
        self.client.force_login(admin_user)
        Device.objects.create(name="A", serial="S-1")
        r = self.client.post("/admin/monitoring/device/add/", {"name": "B", "serial": "S-1"})
        self.assertEqual(r.status_code, 200)  # форма повернулась з помилкою
        self.assertTrue(r.context["adminform"].form.errors.get("serial"))
        self.assertEqual(Device.objects.filter(serial="S-1").count(), 1)
