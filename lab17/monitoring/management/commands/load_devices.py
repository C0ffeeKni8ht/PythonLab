"""Завантажує три Device зі свого профілю (ЛР16). Паспорти й вимірювання — ЛР17."""
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from monitoring.models import Device


class Command(BaseCommand):
    help = "Створює Device з profile_variant21.json (лише варіант 21) для вказаного варіанта (ідемпотентно)."

    def add_arguments(self, parser):
        parser.add_argument("--variant", type=int, default=21)

    def handle(self, *args, **options):
        path = Path(settings.BASE_DIR) / "data" / "profile_variant21.json"
        profiles = json.loads(path.read_text(encoding="utf-8"))
        profile = next((p for p in profiles if p["variant"] == options["variant"]), None)
        if profile is None:
            raise CommandError(f"Варіант {options['variant']} не знайдено")
        devices = profile["devices"]
        if len(devices) != 3:
            raise CommandError("Очікується рівно три пристрої")
        for item in devices:
            _, created = Device.objects.get_or_create(
                serial=item["serial"], defaults={"name": item["name"]}
            )
            self.stdout.write(("створено " if created else "вже є ") + item["serial"])
