"""Завантажує повний профіль варіанта (ЛР17): Device, Passport, Tag, зв'язки, Measurement.

Дані з data/profile_variant21.json; кожен запис проходить full_clean() (save() цього не робить).
Ідемпотентна: повторний запуск не створює дублів.
"""
import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from monitoring.models import Device, Measurement, Passport, Tag


class Command(BaseCommand):
    help = "Створює Device, Passport, Tag і Measurement з profile_variant21.json (лише варіант 21)."

    def add_arguments(self, parser):
        parser.add_argument("--variant", type=int, default=21)

    @transaction.atomic
    def handle(self, *args, **options):
        path = Path(settings.BASE_DIR) / "data" / "profile_variant21.json"
        profiles = json.loads(path.read_text(encoding="utf-8"))
        profile = next((p for p in profiles if p["variant"] == options["variant"]), None)
        if profile is None:
            raise CommandError(f"Варіант {options['variant']} не знайдено")

        counts = {"devices": 0, "passports": 0, "tags": 0, "measurements": 0}
        devices = {}
        for item in profile["devices"]:
            device, created = Device.objects.get_or_create(
                serial=item["serial"], defaults={"name": item["name"]}
            )
            devices[item["serial"]] = device
            counts["devices"] += created

        tags = {}
        for name in profile["tags"]:
            tag, created = Tag.objects.get_or_create(name=name)
            tags[name] = tag
            counts["tags"] += created

        for serial, tag_names in profile["device_tags"].items():
            devices[serial].tags.add(*[tags[n] for n in tag_names])

        for item in profile["passports"]:
            _, created = Passport.objects.get_or_create(
                device=devices[item["serial"]], defaults={"location": item["location"]}
            )
            counts["passports"] += created

        for item in profile["measurements"]:
            device = devices[item["serial"]]
            measured_at = datetime.fromisoformat(item["measured_at"])  # aware, +00:00
            if Measurement.objects.filter(device=device, measured_at=measured_at).exists():
                continue
            m = Measurement(
                device=device, temperature=Decimal(item["temperature"]), measured_at=measured_at
            )
            m.full_clean()  # валідатори моделі; save() їх сам не викликає
            m.save()
            counts["measurements"] += 1

        self.stdout.write(f"створено: {counts}")
