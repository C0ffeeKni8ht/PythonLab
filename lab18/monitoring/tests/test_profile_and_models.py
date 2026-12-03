from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Avg
from django.db.models.deletion import ProtectedError

from monitoring.models import Device, Measurement, Passport, Tag

from .base import PROFILE, ProfileTestCase


class ProfileDataTests(ProfileTestCase):
    def test_profile_counts_match_json(self):
        self.assertEqual(Device.objects.count(), 3)
        self.assertEqual(Passport.objects.count(), 2)
        self.assertEqual(Tag.objects.count(), 3)
        self.assertEqual(Measurement.objects.count(), 10)
        self.assertEqual(PROFILE["threshold"], "40")

    def test_ownerless_device_is_kept_with_null_owner(self):
        self.assertIsNone(self.dev_c.owner_id)
        self.assertEqual(self.dev_a.owner, self.user_a)
        self.assertEqual(self.dev_b.owner, self.user_b)

    def test_measurements_are_aware_decimal(self):
        m = Measurement.objects.filter(device=self.dev_a).first()
        self.assertIsNotNone(m.measured_at.tzinfo)
        self.assertIsInstance(m.temperature, Decimal)

    def test_aggregate_average_per_device(self):
        avg_a = Measurement.objects.filter(device=self.dev_a).aggregate(a=Avg("temperature"))["a"]
        avg_b = Measurement.objects.filter(device=self.dev_b).aggregate(a=Avg("temperature"))["a"]
        self.assertEqual(round(Decimal(avg_a), 2), Decimal("33.40"))
        self.assertEqual(round(Decimal(avg_b), 2), Decimal("37.60"))

    def test_duplicate_serial_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Device.objects.create(name="Дубль", serial="V21-A")
        self.assertEqual(Device.objects.count(), 3)

    def test_user_with_devices_cannot_be_deleted(self):
        with self.assertRaises(ProtectedError):
            self.user_a.delete()
