"""Форма, автентифікація, власник і CSRF для measurements/new/."""
from decimal import Decimal

from django.test import Client
from django.urls import reverse

from monitoring.models import Measurement

from .base import ProfileTestCase


class AnonymousTests(ProfileTestCase):
    def test_anonymous_get_redirects_to_login(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith("/admin/login/?next="))

    def test_anonymous_post_redirects_and_does_not_save(self):
        before = self.total()
        r = self.client.post(self.url, self.payload(self.dev_a))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/admin/login/", r["Location"])
        self.assertEqual(self.total(), before)


class OwnerPostTests(ProfileTestCase):
    def test_get_shows_only_own_devices_and_changes_nothing(self):
        self.client.force_login(self.user_a)
        before = self.total()
        r = self.client.get(self.url, {"device": self.dev_a.pk, "temperature": "20"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(list(r.context["form"].fields["device"].queryset), [self.dev_a])
        self.assertContains(r, "csrfmiddlewaretoken")
        self.assertEqual(self.total(), before)

    def test_own_post_creates_one_record_and_redirects(self):
        self.client.force_login(self.user_a)
        before, before_dev = self.total(), self.dev_a.measurements.count()
        r = self.client.post(self.url, self.payload(self.dev_a))
        self.assertRedirects(r, reverse("monitoring:detail", args=[self.dev_a.pk]))
        self.assertEqual(self.total(), before + 1)
        self.assertEqual(self.dev_a.measurements.count(), before_dev + 1)
        self.assertEqual(self.dev_a.measurements.latest("measured_at").temperature, Decimal("36.60"))

    def test_foreign_authorized_user_rejected_without_insert(self):
        self.client.force_login(self.user_b)
        before, before_dev = self.total(), self.dev_a.measurements.count()
        r = self.client.post(self.url, self.payload(self.dev_a))
        self.assertEqual(r.status_code, 200)
        self.assertIn("device", r.context["form"].errors)
        self.assertEqual(self.total(), before)
        self.assertEqual(self.dev_a.measurements.count(), before_dev)

    def test_ownerless_device_rejected_without_insert(self):
        self.client.force_login(self.user_a)
        before = self.total()
        r = self.client.post(self.url, self.payload(self.dev_c))
        self.assertEqual(r.status_code, 200)
        self.assertIn("device", r.context["form"].errors)
        self.assertEqual(self.total(), before)
        self.assertEqual(self.dev_c.measurements.count(), 0)

    def test_unknown_device_rejected_without_insert(self):
        self.client.force_login(self.user_a)
        before = self.total()
        data = self.payload(self.dev_a)
        data["device"] = 999999
        r = self.client.post(self.url, data)
        self.assertEqual(r.status_code, 200)
        self.assertIn("device", r.context["form"].errors)
        self.assertEqual(self.total(), before)

    def test_hidden_owner_and_user_id_fields_are_ignored(self):
        self.client.force_login(self.user_b)
        before = self.total()
        data = self.payload(self.dev_a)
        data.update({"owner": self.user_a.pk, "user_id": self.user_a.pk, "user": self.user_a.pk})
        r = self.client.post(self.url, data)
        self.assertEqual(r.status_code, 200)
        self.assertIn("device", r.context["form"].errors)
        self.assertEqual(self.total(), before)

    def test_empty_bound_post(self):
        self.client.force_login(self.user_a)
        before = self.total()
        r = self.client.post(self.url, {})
        self.assertEqual(r.status_code, 200)
        form = r.context["form"]
        self.assertTrue(form.is_bound)
        for field in ("device", "temperature", "measured_at"):
            self.assertIn(field, form.errors)
        self.assertEqual(self.total(), before)

    def test_isolation_of_two_users_both_succeed_on_own_devices(self):
        self.client.force_login(self.user_a)
        self.assertEqual(self.client.post(self.url, self.payload(self.dev_a)).status_code, 302)
        self.client.force_login(self.user_b)
        self.assertEqual(self.client.post(self.url, self.payload(self.dev_b)).status_code, 302)
        self.assertEqual(self.total(), 12)


class CsrfTests(ProfileTestCase):
    def setUp(self):
        self.csrf_client = Client(enforce_csrf_checks=True)
        self.csrf_client.force_login(self.user_a)

    def test_post_without_token_is_forbidden(self):
        before = self.total()
        r = self.csrf_client.post(self.url, self.payload(self.dev_a))
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.total(), before)

    def test_own_post_with_token_succeeds(self):
        token = str(self.csrf_client.get(self.url).context["csrf_token"])
        before = self.total()
        data = self.payload(self.dev_a)
        data["csrfmiddlewaretoken"] = token
        r = self.csrf_client.post(self.url, data)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.total(), before + 1)

    def test_valid_token_does_not_allow_foreign_device(self):
        token = str(self.csrf_client.get(self.url).context["csrf_token"])
        before = self.total()
        data = self.payload(self.dev_b)
        data["csrfmiddlewaretoken"] = token
        r = self.csrf_client.post(self.url, data)
        self.assertEqual(r.status_code, 200)
        self.assertIn("device", r.context["form"].errors)
        self.assertEqual(self.total(), before)
