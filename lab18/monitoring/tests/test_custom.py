"""Власні тести: межі −80/150, PUT, сортування aware datetime, критерій варіанта 21."""
from datetime import datetime, timedelta, timezone as dt_tz
from decimal import Decimal

from django.urls import reverse

from monitoring.models import Device, Measurement

from .base import ProfileTestCase


class BoundaryTests(ProfileTestCase):
    def post_temp(self, value):
        self.client.force_login(self.user_a)
        return self.client.post(self.url, self.payload(self.dev_a, temperature=value))

    def test_lower_bound_minus_80_accepted(self):
        before = self.total()
        self.assertEqual(self.post_temp("-80").status_code, 302)
        self.assertEqual(self.total(), before + 1)

    def test_upper_bound_150_accepted(self):
        before = self.total()
        self.assertEqual(self.post_temp("150").status_code, 302)
        self.assertEqual(self.total(), before + 1)

    def test_151_rejected(self):
        before = self.total()
        r = self.post_temp("151")
        self.assertEqual(r.status_code, 200)
        self.assertIn("temperature", r.context["form"].errors)
        self.assertEqual(self.total(), before)

    def test_just_outside_bounds_rejected(self):
        before = self.total()
        for value in ("-80.01", "150.01"):
            r = self.post_temp(value)
            self.assertEqual(r.status_code, 200)
            self.assertIn("temperature", r.context["form"].errors)
        self.assertEqual(self.total(), before)

    def test_non_numeric_rejected(self):
        before = self.total()
        r = self.post_temp("гарячо")
        self.assertIn("temperature", r.context["form"].errors)
        self.assertEqual(self.total(), before)


class MethodTests(ProfileTestCase):
    def test_put_not_allowed(self):
        self.client.force_login(self.user_a)
        before = self.total()
        r = self.client.put(self.url, "device=1", content_type="application/x-www-form-urlencoded")
        self.assertEqual(r.status_code, 405)
        self.assertEqual(self.total(), before)

    def test_delete_method_not_allowed_on_form(self):
        self.client.force_login(self.user_a)
        self.assertEqual(self.client.delete(self.url).status_code, 405)


class OrderingTests(ProfileTestCase):
    def test_sorted_by_aware_time_not_by_clock_text(self):
        d = Device.objects.create(name="Порядок", serial="V21-ORD", owner=self.user_a)
        # 10:00+02:00 = 08:00 UTC (раніше), 09:00+00:00 = 09:00 UTC (пізніше)
        later = Measurement.objects.create(
            device=d, temperature=Decimal("20"),
            measured_at=datetime(2026, 10, 21, 9, 0, tzinfo=dt_tz.utc))
        earlier = Measurement.objects.create(
            device=d, temperature=Decimal("21"),
            measured_at=datetime(2026, 10, 21, 10, 0, tzinfo=dt_tz(timedelta(hours=2))))
        r = self.client.get(reverse("monitoring:detail", args=[d.pk]))
        self.assertEqual(list(r.context["measurements"]), [earlier, later])

    def test_profile_device_measurements_ascending(self):
        r = self.client.get(reverse("monitoring:detail", args=[self.dev_a.pk]))
        times = [m.measured_at for m in r.context["measurements"]]
        self.assertEqual(times, sorted(times))
        self.assertTrue(all(t.tzinfo is not None for t in times))


class ThresholdCriterionTests(ProfileTestCase):
    """extra_criterion: позначати temperature > 40; рівність 40 — не перевищення."""

    MARK = "ПЕРЕВИЩЕННЯ"

    def make(self, serial, value):
        d = Device.objects.create(name=serial, serial=serial)
        Measurement.objects.create(
            device=d, temperature=Decimal(value),
            measured_at=datetime(2026, 10, 21, 12, 0, tzinfo=dt_tz.utc))
        return d

    def page(self, d):
        return self.client.get(reverse("monitoring:detail", args=[d.pk]))

    def test_positive_above_threshold_is_marked(self):
        r = self.page(self.make("V21-T1", "40.01"))
        self.assertContains(r, self.MARK, count=1)

    def test_negative_equal_to_threshold_not_marked(self):
        r = self.page(self.make("V21-T2", "40.00"))
        self.assertNotContains(r, self.MARK)

    def test_profile_data_has_exactly_one_exceedance_per_device(self):
        self.assertContains(self.page(self.dev_a), self.MARK, count=1)  # 41.00
        self.assertContains(self.page(self.dev_b), self.MARK, count=1)  # 42.00

    def test_model_property(self):
        self.assertTrue(Measurement(temperature=Decimal("40.01")).exceeds_threshold)
        self.assertFalse(Measurement(temperature=Decimal("40.00")).exceeds_threshold)
        self.assertFalse(Measurement(temperature=Decimal("39.99")).exceeds_threshold)
