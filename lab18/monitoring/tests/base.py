"""Спільна основа тестів: незалежні дані профілю 21 і двох синтетичних користувачів.

Дані беруться з data/profile_21.json (вхідна умова), а НЕ з db.sqlite3.
Власників задано тут, у тестових даних; JSON не містить owner.
"""
import json
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from monitoring.management.commands.load_profile import load_profile
from monitoring.models import Device, Measurement

PROFILE_PATH = settings.BASE_DIR / "data" / "profile_21.json"
PROFILE = next(
    p for p in json.loads(PROFILE_PATH.read_text(encoding="utf-8")) if p["variant"] == 21
)


class ProfileTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        load_profile(PROFILE)
        User = get_user_model()
        cls.user_a = User.objects.create_user("student_a")
        cls.user_b = User.objects.create_user("student_b")
        # Явна відповідність користувач -> serial; V21-C навмисно без власника.
        Device.objects.filter(serial="V21-A").update(owner=cls.user_a)
        Device.objects.filter(serial="V21-B").update(owner=cls.user_b)
        cls.dev_a = Device.objects.get(serial="V21-A")
        cls.dev_b = Device.objects.get(serial="V21-B")
        cls.dev_c = Device.objects.get(serial="V21-C")

    url = reverse("monitoring:measurement_new")

    @staticmethod
    def payload(device, temperature="36.60", measured_at="2026-10-21 11:00:00"):
        return {
            "device": device.pk,
            "temperature": temperature,
            "measured_at": measured_at,
        }

    def total(self):
        return Measurement.objects.count()
