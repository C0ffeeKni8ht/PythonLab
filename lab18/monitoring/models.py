from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Device(models.Model):
    name = models.CharField(max_length=100)
    serial = models.CharField(max_length=50, unique=True)
    tags = models.ManyToManyField(Tag, related_name="devices", blank=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="devices",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["serial"]

    def __str__(self):
        return f"{self.name} ({self.serial})"


class Passport(models.Model):
    device = models.OneToOneField(
        Device, on_delete=models.CASCADE, related_name="passport"
    )
    location = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.device.serial}: {self.location}"


class Measurement(models.Model):
    device = models.ForeignKey(
        Device, on_delete=models.PROTECT, related_name="measurements"
    )
    temperature = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("-80")), MaxValueValidator(Decimal("150"))],
    )
    measured_at = models.DateTimeField()

    class Meta:
        ordering = ["measured_at"]

    def __str__(self):
        return f"{self.device.serial} {self.temperature} @ {self.measured_at:%Y-%m-%d %H:%M}"

    @property
    def exceeds_threshold(self):
        """Індивідуальний критерій варіанта 21: temperature > 40 (рівність — не перевищення)."""
        return self.temperature > settings.TEMPERATURE_THRESHOLD
