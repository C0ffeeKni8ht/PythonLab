"""Завантажує умови профілю з JSON у навчальну базу БЕЗ власників (owner=NULL).

Власників призначайте окремо й свідомо (див. README, розділ «Власники»).
"""
import json
from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.dateparse import parse_datetime

from monitoring.models import Device, Measurement, Passport, Tag


def load_profile(profile):
    """Створює дані профілю. Використовується командою та тестами."""
    devices = {}
    for item in profile["devices"]:
        devices[item["serial"]], _ = Device.objects.get_or_create(
            serial=item["serial"], defaults={"name": item["name"]}
        )
    for item in profile["passports"]:
        Passport.objects.get_or_create(
            device=devices[item["serial"]], defaults={"location": item["location"]}
        )
    tags = {name: Tag.objects.get_or_create(name=name)[0] for name in profile["tags"]}
    for serial, names in profile["device_tags"].items():
        devices[serial].tags.add(*[tags[n] for n in names])
    for item in profile["measurements"]:
        Measurement.objects.get_or_create(
            device=devices[item["serial"]],
            measured_at=parse_datetime(item["measured_at"]),
            defaults={"temperature": Decimal(item["temperature"])},
        )
    return devices


class Command(BaseCommand):
    help = "Завантажити профіль з profiles JSON (без власників)."

    def add_arguments(self, parser):
        parser.add_argument("--file", default="data/profile_21.json")
        parser.add_argument("--variant", type=int, default=21)

    @transaction.atomic
    def handle(self, *args, **opts):
        profiles = json.loads(Path(opts["file"]).read_text(encoding="utf-8"))
        profile = next((p for p in profiles if p["variant"] == opts["variant"]), None)
        if profile is None:
            raise CommandError("Профіль не знайдено")
        load_profile(profile)
        self.stdout.write(self.style.SUCCESS(f"Профіль {opts['variant']} завантажено"))
