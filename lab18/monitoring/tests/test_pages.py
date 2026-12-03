from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from monitoring.models import Device, Measurement

from .base import PROFILE, ProfileTestCase


class ListAndSearchTests(ProfileTestCase):
    def test_list_shows_all_devices_publicly(self):
        r = self.client.get(reverse("monitoring:list"))
        self.assertEqual(r.status_code, 200)
        for name in ("Робот стенд", "Робот батарея", "Офіс"):
            self.assertContains(r, name)

    def test_search_returns_expected_serials(self):
        q = PROFILE["search"]["q"]
        r = self.client.get(reverse("monitoring:list"), {"q": q})
        found = {d.serial for d in r.context["devices"]}
        self.assertEqual(found, set(PROFILE["search"]["expected_serials"]))
        self.assertNotContains(r, "Офіс")

    def test_search_without_match(self):
        r = self.client.get(reverse("monitoring:list"), {"q": PROFILE["search"]["no_match"]})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Пристроїв не знайдено.")

    def test_empty_device_list(self):
        Measurement.objects.all().delete()
        Device.objects.all().delete()
        r = self.client.get(reverse("monitoring:list"))
        self.assertContains(r, "Пристроїв не знайдено.")


class DetailTests(ProfileTestCase):
    def test_unknown_device_returns_404(self):
        r = self.client.get(reverse("monitoring:detail", args=[999999]))
        self.assertEqual(r.status_code, 404)

    def test_device_without_measurements(self):
        r = self.client.get(reverse("monitoring:detail", args=[self.dev_c.pk]))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Вимірювань немає.")
        self.assertIsNone(r.context["device"].avg_temperature)

    def test_detail_average_is_decimal(self):
        r = self.client.get(reverse("monitoring:detail", args=[self.dev_a.pk]))
        avg = r.context["device"].avg_temperature
        self.assertEqual(round(Decimal(avg), 2), Decimal("33.40"))

    def test_detail_is_public_for_foreign_and_ownerless(self):
        for d in (self.dev_a, self.dev_b, self.dev_c):
            r = self.client.get(reverse("monitoring:detail", args=[d.pk]))
            self.assertEqual(r.status_code, 200)


class DeleteTests(ProfileTestCase):
    def url_of(self, d):
        return reverse("monitoring:delete", args=[d.pk])

    def test_get_is_not_allowed(self):
        self.client.force_login(self.user_a)
        self.assertEqual(self.client.get(self.url_of(self.dev_a)).status_code, 405)
        self.assertTrue(Device.objects.filter(pk=self.dev_a.pk).exists())

    def test_anonymous_redirected_and_nothing_deleted(self):
        r = self.client.post(self.url_of(self.dev_a))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/admin/login/", r["Location"])
        self.assertTrue(Device.objects.filter(pk=self.dev_a.pk).exists())

    def test_device_with_measurements_is_protected(self):
        self.client.force_login(self.user_a)
        r = self.client.post(self.url_of(self.dev_a))
        self.assertEqual(r.status_code, 409)
        self.assertEqual(Measurement.objects.filter(device=self.dev_a).count(), 5)

    def test_foreign_and_ownerless_device_not_deletable(self):
        self.client.force_login(self.user_a)
        for d in (self.dev_b, self.dev_c):
            self.assertEqual(self.client.post(self.url_of(d)).status_code, 404)
            self.assertTrue(Device.objects.filter(pk=d.pk).exists())

    def test_own_device_without_measurements_is_deleted(self):
        Device.objects.filter(pk=self.dev_c.pk).update(owner=self.user_a)
        self.client.force_login(self.user_a)
        r = self.client.post(self.url_of(self.dev_c))
        self.assertEqual(r.status_code, 302)
        self.assertFalse(Device.objects.filter(pk=self.dev_c.pk).exists())
