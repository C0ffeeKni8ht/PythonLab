from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

# Загальні фізичні межі навчальної моделі. Це НЕ поріг профілю (40 °C для варіанта 21).
TEMP_MIN = Decimal("-80")
TEMP_MAX = Decimal("150")


class Tag(models.Model):
    name = models.CharField(max_length=40, unique=True)

    def __str__(self):
        return self.name


class Device(models.Model):
    name = models.CharField(max_length=80)
    serial = models.CharField(max_length=40, unique=True)
    # M:N — мітка може належати багатьом пристроям і навпаки
    tags = models.ManyToManyField(Tag, related_name="devices", blank=True)

    def __str__(self):
        return f"{self.name} ({self.serial})"


class Passport(models.Model):
    # 1:1 — CASCADE: паспорт без пристрою не має сенсу, видаляється разом із ним
    device = models.OneToOneField(Device, on_delete=models.CASCADE, related_name="passport")
    location = models.CharField(max_length=120)

    def __str__(self):
        return f"Паспорт {self.device.serial}: {self.location}"


class Measurement(models.Model):
    # 1:N — PROTECT: історію вимірювань не можна втратити разом із пристроєм
    device = models.ForeignKey(Device, on_delete=models.PROTECT, related_name="measurements")
    temperature = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(TEMP_MIN), MaxValueValidator(TEMP_MAX)],
    )
    measured_at = models.DateTimeField(default=timezone.now)  # USE_TZ=True -> aware datetime

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(temperature__gte=TEMP_MIN) & Q(temperature__lte=TEMP_MAX),
                name="measurement_temperature_range",
            )
        ]

    def __str__(self):
        return f"{self.device.serial}: {self.temperature} °C @ {self.measured_at:%Y-%m-%d %H:%M}"
