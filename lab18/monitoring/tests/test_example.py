from decimal import Decimal

from django.test import SimpleTestCase


class MeanExample(SimpleTestCase):
    """Навчальний приклад з методички (для досліду 25 -> 26 у кроці 7)."""

    def test_expected_mean(self):
        values = [Decimal("20.00"), Decimal("30.00")]
        self.assertEqual(sum(values) / len(values), Decimal("25.00"))
