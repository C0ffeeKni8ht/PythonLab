from io import StringIO
import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import Permission, User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Device

PROFILE = next(
    p
    for p in json.loads(
        (Path(settings.BASE_DIR) / "data" / "profile_variant21.json").read_text(encoding="utf-8")
    )
    if p["variant"] == 21
)


def load_profile_devices():
    for item in PROFILE["devices"]:
        Device.objects.create(name=item["name"], serial=item["serial"])


class PagesTests(TestCase):
    def test_empty_index(self):
        r = self.client.get(reverse("monitoring:index"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Пристроїв немає")

    def test_index_lists_three_devices(self):
        load_profile_devices()
        r = self.client.get(reverse("monitoring:index"))
        self.assertEqual(r.status_code, 200)
        for item in PROFILE["devices"]:
            self.assertContains(r, item["name"])
        self.assertNotContains(r, "Пристроїв немає")

    def test_detail_ok(self):
        load_profile_devices()
        d = Device.objects.get(serial="V21-A")
        r = self.client.get(reverse("monitoring:detail", kwargs={"pk": d.pk}))
        self.assertContains(r, "Робот стенд")
        self.assertContains(r, "V21-A")

    def test_detail_unknown_is_404(self):
        self.assertEqual(self.client.get("/devices/999/").status_code, 404)

    def test_non_int_pk_is_404(self):
        self.assertEqual(self.client.get("/devices/wrong/").status_code, 404)

    def test_post_is_405(self):
        load_profile_devices()
        d = Device.objects.first()
        self.assertEqual(self.client.post("/").status_code, 405)
        self.assertEqual(self.client.post(f"/devices/{d.pk}/").status_code, 405)

    def test_autoescape(self):
        d = Device.objects.create(name="<script>alert(1)</script>", serial="X-1")
        r = self.client.get(reverse("monitoring:detail", kwargs={"pk": d.pk}))
        self.assertNotContains(r, "<script>alert(1)</script>")
        self.assertContains(r, "&lt;script&gt;")


class SearchTests(TestCase):
    def setUp(self):
        load_profile_devices()

    def serials(self, q):
        r = self.client.get(reverse("monitoring:index"), {"q": q})
        self.assertEqual(r.status_code, 200)
        return sorted(d.serial for d in r.context["devices"])

    def test_search_expected(self):
        self.assertEqual(self.serials(PROFILE["search"]["q"]), PROFILE["search"]["expected_serials"])

    def test_empty_q_full_list(self):
        self.assertEqual(self.serials(""), ["V21-A", "V21-B", "V21-C"])
        self.assertEqual(self.serials("   "), ["V21-A", "V21-B", "V21-C"])

    def test_no_match(self):
        self.assertEqual(self.serials(PROFILE["search"]["no_match"]), [])
        r = self.client.get("/", {"q": PROFILE["search"]["no_match"]})
        self.assertContains(r, "Пристроїв немає")

    def test_ukrainian_substring(self):
        self.assertEqual(self.serials("батарея"), ["V21-B"])

    def test_search_does_not_modify(self):
        before = list(Device.objects.values_list("pk", "name", "serial"))
        self.client.get("/", {"q": "Робот"})
        self.assertEqual(before, list(Device.objects.values_list("pk", "name", "serial")))


class IntegrityTests(TestCase):
    def test_duplicate_serial(self):
        Device.objects.create(name="A", serial="S-1")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Device.objects.create(name="B", serial="S-1")
        self.assertEqual(Device.objects.count(), 1)


class AccessTests(TestCase):
    """Паролі існують лише в тестовій БД і не є реальними."""

    def setUp(self):
        self.pw = "test-only-pass-123"
        self.regular = User.objects.create_user("learner_regular", password=self.pw)
        self.staff = User.objects.create_user("learner_staff", password=self.pw, is_staff=True)

    def test_anonymous_redirected_to_login(self):
        r = self.client.get("/admin/monitoring/device/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/admin/login/", r["Location"])

    def test_regular_user_has_no_admin(self):
        self.client.force_login(self.regular)
        r = self.client.get("/admin/monitoring/device/")
        self.assertEqual(r.status_code, 302)  # не is_staff -> перенаправлення на вхід
        self.assertIn("/admin/login/", r["Location"])

    def test_staff_without_model_permissions_forbidden(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get("/admin/").status_code, 200)  # увійти може
        self.assertEqual(self.client.get("/admin/monitoring/device/").status_code, 403)

    def test_staff_with_view_permission(self):
        self.staff.user_permissions.add(Permission.objects.get(codename="view_device"))
        self.client.force_login(User.objects.get(pk=self.staff.pk))
        self.assertEqual(self.client.get("/admin/monitoring/device/").status_code, 200)
        self.assertEqual(self.client.get("/admin/monitoring/device/add/").status_code, 403)

    def test_inactive_user_cannot_login(self):
        self.staff.is_active = False
        self.staff.save()
        self.assertFalse(self.client.login(username="learner_staff", password=self.pw))


class CsrfAndAdminTests(TestCase):
    def test_post_without_csrf_token_is_403_before_view(self):
        from django.test import Client

        strict = Client(enforce_csrf_checks=True)
        self.assertEqual(strict.post("/").status_code, 403)

    def test_post_with_csrf_token_is_405(self):
        from django.test import Client

        strict = Client(enforce_csrf_checks=True)
        strict.get("/")  # отримати cookie csrftoken не потрібно: беремо токен з cookie після get_token
        from django.middleware.csrf import _get_new_csrf_string

        token = _get_new_csrf_string()
        strict.cookies["csrftoken"] = token
        r = strict.post("/", {"csrfmiddlewaretoken": token})
        self.assertEqual(r.status_code, 405)

    def test_admin_duplicate_serial_rejected(self):
        admin_user = User.objects.create_superuser("learner_admin", password="test-only-pass-123")
        self.client.force_login(admin_user)
        Device.objects.create(name="A", serial="S-1")
        r = self.client.post("/admin/monitoring/device/add/", {"name": "B", "serial": "S-1"})
        self.assertEqual(r.status_code, 200)  # форма повернулась з помилкою
        self.assertTrue(r.context["adminform"].form.errors.get("serial"))
        self.assertEqual(Device.objects.filter(serial="S-1").count(), 1)


# ---------------------------- ЛР17 ----------------------------
from decimal import Decimal  # noqa: E402

from django.core.exceptions import ValidationError  # noqa: E402
from django.core.management import call_command  # noqa: E402
from django.db.models import Avg, Count, ProtectedError  # noqa: E402
from django.utils import timezone  # noqa: E402

from .models import Measurement, Passport, Tag  # noqa: E402

# Незалежні очікування, пораховані з JSON без ORM (Decimal, не float)
_by = {}
for _m in PROFILE["measurements"]:
    _by.setdefault(_m["serial"], []).append(Decimal(_m["temperature"]))
THRESHOLD = Decimal(PROFILE["threshold"])
EXPECTED_COUNT = {s: len(v) for s, v in _by.items()}
EXPECTED_MEAN = {s: sum(v) / len(v) for s, v in _by.items()}
EXPECTED_OVER = {s: sum(x > THRESHOLD for x in v) for s, v in _by.items()}


class ProfileDataTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_profile", stdout=StringIO())

    def test_minimum_counts(self):
        self.assertEqual(Device.objects.count(), 3)
        self.assertEqual(Passport.objects.count(), 2)
        self.assertEqual(Tag.objects.count(), 3)
        self.assertEqual(Measurement.objects.count(), 10)

    def test_third_device_without_measurements_and_passport(self):
        c = Device.objects.get(serial="V21-C")
        self.assertEqual(c.measurements.count(), 0)
        self.assertFalse(Passport.objects.filter(device=c).exists())

    def test_load_profile_idempotent(self):
        call_command("load_profile", stdout=StringIO())
        self.assertEqual(Measurement.objects.count(), 10)
        self.assertEqual(Passport.objects.count(), 2)

    def test_literal_expectations(self):
        # ручні значення, незалежні від коду: (30+32+31+41+33)/5 і (36+35+38+42+37)/5
        self.assertEqual(EXPECTED_MEAN["V21-A"], Decimal("33.4"))
        self.assertEqual(EXPECTED_MEAN["V21-B"], Decimal("37.6"))

    def test_annotate_count_and_mean(self):
        rows = {
            d.serial: d
            for d in Device.objects.annotate(
                n=Count("measurements"), mean=Avg("measurements__temperature")
            )
        }
        for serial in ("V21-A", "V21-B"):
            self.assertEqual(rows[serial].n, EXPECTED_COUNT[serial])
            self.assertEqual(Decimal(rows[serial].mean).quantize(Decimal("0.01")),
                             EXPECTED_MEAN[serial].quantize(Decimal("0.01")))
        self.assertEqual(rows["V21-C"].n, 0)
        self.assertIsNone(rows["V21-C"].mean)  # None, не 0

    def test_aggregate_overall(self):
        agg = Measurement.objects.aggregate(mean=Avg("temperature"), n=Count("id"))
        self.assertEqual(agg["n"], 10)
        self.assertEqual(Decimal(agg["mean"]).quantize(Decimal("0.01")), Decimal("35.50"))

    def test_threshold_exceedances_strictly_greater(self):
        qs = Measurement.objects.filter(temperature__gt=THRESHOLD)
        self.assertEqual(qs.count(), sum(EXPECTED_OVER.values()))
        self.assertEqual(
            sorted(qs.values_list("device__serial", "temperature")),
            [("V21-A", Decimal("41.00")), ("V21-B", Decimal("42.00"))],
        )

    def test_filters_device_range_date_tag(self):
        self.assertEqual(Measurement.objects.filter(device__serial="V21-A").count(), 5)
        self.assertEqual(
            Measurement.objects.filter(device__serial="V21-A", temperature__range=(33, 37)).count(), 1
        )
        self.assertEqual(Measurement.objects.filter(measured_at__date="2026-10-21").count(), 10)
        self.assertEqual(Measurement.objects.filter(measured_at__date="2026-10-22").count(), 0)
        self.assertEqual(
            list(Device.objects.filter(tags__name="Роботика").order_by("serial").values_list("serial", flat=True)),
            ["V21-A", "V21-B"],
        )
        self.assertEqual(
            list(Device.objects.filter(tags__name="Резерв").values_list("serial", flat=True)), ["V21-C"]
        )

    def test_distinct_needed_for_multivalued(self):
        qs = Device.objects.filter(tags__name__in=["Роботика", "Живлення"])
        self.assertEqual(qs.count(), 3)  # V21-A двічі
        self.assertEqual(qs.distinct().count(), 2)

    def test_get_vs_filter(self):
        self.assertEqual(Device.objects.get(serial="V21-A").name, "Робот стенд")
        with self.assertRaises(Device.DoesNotExist):
            Device.objects.get(serial="NOPE")
        with self.assertRaises(Device.MultipleObjectsReturned):
            Device.objects.get(name__icontains="Робот")
        self.assertEqual(Device.objects.filter(serial="NOPE").count(), 0)  # QuerySet, без винятку

    def test_queryset_lazy(self):
        with self.assertNumQueries(0):
            qs = Measurement.objects.filter(device__serial="V21-A")
        with self.assertNumQueries(1):
            list(qs)

    def test_related_names(self):
        a = Device.objects.get(serial="V21-A")
        self.assertEqual(a.passport.location, "Стенд руху")
        self.assertEqual(a.measurements.count(), 5)
        self.assertEqual(set(a.tags.values_list("name", flat=True)), {"Роботика", "Живлення"})
        self.assertEqual(Tag.objects.get(name="Роботика").devices.count(), 2)

    def test_update_and_refresh_from_db(self):
        m = Measurement.objects.filter(device__serial="V21-A").order_by("pk").first()
        pk = m.pk
        m.temperature = Decimal("22.00")
        m.save()
        stale = Measurement.objects.get(pk=pk)
        m.temperature = Decimal("99.00")  # лише в пам'яті
        m.refresh_from_db()
        self.assertEqual(m.temperature, Decimal("22.00"))
        self.assertEqual(stale.temperature, Decimal("22.00"))

    def test_delete_one_changes_count(self):
        before = Measurement.objects.count()
        Measurement.objects.filter(device__serial="V21-A").order_by("pk").first().delete()
        self.assertEqual(Measurement.objects.count(), before - 1)

    def test_protect_keeps_history(self):
        a = Device.objects.get(serial="V21-A")
        with self.assertRaises(ProtectedError):
            a.delete()
        self.assertTrue(Device.objects.filter(serial="V21-A").exists())
        self.assertEqual(Measurement.objects.filter(device__serial="V21-A").count(), 5)

    def test_cascade_passport_with_device_without_measurements(self):
        d = Device.objects.create(name="Тимчасовий", serial="DEMO-9")
        Passport.objects.create(device=d, location="Демо")
        pid = d.passport.pk
        d.delete()
        self.assertFalse(Passport.objects.filter(pk=pid).exists())

    def test_deleting_passport_keeps_device(self):
        Passport.objects.get(device__serial="V21-A").delete()
        self.assertTrue(Device.objects.filter(serial="V21-A").exists())

    def test_passport_one_to_one(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Passport.objects.create(device=Device.objects.get(serial="V21-A"), location="Другий")

    def test_tag_name_unique(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Tag.objects.create(name="Роботика")

    def test_measured_at_is_aware(self):
        for m in Measurement.objects.all():
            self.assertIsNotNone(m.measured_at.utcoffset())
        self.assertIsNotNone(Measurement.objects.create(
            device=Device.objects.get(serial="V21-C"), temperature=Decimal("1.00")).measured_at.tzinfo)


class ValidationLevelTests(TestCase):
    def setUp(self):
        self.d = Device.objects.create(name="Т", serial="T-1")

    def test_bounds_accepted_by_validator_and_db(self):
        for v in ("-80", "150", "-80.00", "150.00"):
            m = Measurement(device=self.d, temperature=Decimal(v))
            m.full_clean()
            m.save()
        self.assertEqual(Measurement.objects.count(), 4)

    def test_out_of_range_rejected_by_validator(self):
        for v in ("-80.01", "150.01", "151"):
            with self.assertRaises(ValidationError):
                Measurement(device=self.d, temperature=Decimal(v)).full_clean()

    def test_save_does_not_call_full_clean_but_db_constraint_catches(self):
        for v in ("-80.01", "150.01", "151"):
            with self.assertRaises(IntegrityError), transaction.atomic():
                Measurement.objects.create(device=self.d, temperature=Decimal(v))
        self.assertEqual(Measurement.objects.count(), 0)

    def test_profile_threshold_is_not_the_bound(self):
        # 41 > поріг 40, але в межах -80..150 -> зберігається
        m = Measurement(device=self.d, temperature=Decimal("41.00"))
        m.full_clean()
        m.save()
        self.assertEqual(Measurement.objects.count(), 1)


class PagesLR17Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("load_profile", stdout=StringIO())

    def test_index_one_query_and_values(self):
        with self.assertNumQueries(1):
            r = self.client.get("/")
        self.assertContains(r, "вимірювань: 5")
        self.assertContains(r, "33,40 °C")
        self.assertContains(r, "37,60 °C")
        self.assertContains(r, "вимірювань: 0")
        self.assertContains(r, "немає даних")
        self.assertNotContains(r, "0,00 °C")

    def test_index_no_data_not_zero(self):
        r = self.client.get("/", {"q": "Офіс"})
        body = r.content.decode()
        self.assertIn("немає даних", body)
        self.assertNotIn("0,00", body)

    def test_search_still_works_with_annotations(self):
        r = self.client.get("/", {"q": "Робот"})
        self.assertEqual(sorted(d.serial for d in r.context["devices"]), ["V21-A", "V21-B"])
        self.assertEqual(len(r.context["devices"]), 2)  # без дублів від JOIN

    def test_detail_newest_first(self):
        d = Device.objects.get(serial="V21-A")
        r = self.client.get(reverse("monitoring:detail", kwargs={"pk": d.pk}))
        times = [m.measured_at for m in r.context["measurements"]]
        self.assertEqual(times, sorted(times, reverse=True))
        body = r.content.decode()
        self.assertLess(body.index("12:00"), body.index("11:00"))  # Europe/Kyiv = UTC+3
        self.assertContains(r, "Стенд руху")
        self.assertContains(r, "Роботика")

    def test_detail_without_data(self):
        d = Device.objects.get(serial="V21-C")
        r = self.client.get(reverse("monitoring:detail", kwargs={"pk": d.pk}))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "немає даних")
        self.assertContains(r, "Паспорт:")
        self.assertContains(r, "Резерв")


class AdminLR17Tests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("learner_admin", password="test-only-pass-123")
        self.client.force_login(self.admin)
        self.d = Device.objects.create(name="Т", serial="T-1")

    def test_models_registered(self):
        for name in ("device", "tag", "passport", "measurement"):
            self.assertEqual(self.client.get(f"/admin/monitoring/{name}/").status_code, 200)

    def test_admin_rejects_out_of_range(self):
        r = self.client.post(
            "/admin/monitoring/measurement/add/",
            {"device": self.d.pk, "temperature": "151.00",
             "measured_at_0": "2026-10-21", "measured_at_1": "12:00:00"},
        )
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.context["adminform"].form.errors.get("temperature"))
        self.assertEqual(Measurement.objects.count(), 0)

    def test_admin_accepts_valid(self):
        r = self.client.post(
            "/admin/monitoring/measurement/add/",
            {"device": self.d.pk, "temperature": "25.50",
             "measured_at_0": "2026-10-21", "measured_at_1": "12:00:00"},
        )
        self.assertEqual(r.status_code, 302)
        m = Measurement.objects.get()
        self.assertEqual(m.temperature, Decimal("25.50"))
        self.assertIsNotNone(m.measured_at.utcoffset())

    def test_admin_delete_device_with_measurements_is_protected(self):
        Measurement.objects.create(device=self.d, temperature=Decimal("1.00"))
        r = self.client.post(f"/admin/monitoring/device/{self.d.pk}/delete/", {"post": "yes"})
        self.assertTrue(Device.objects.filter(pk=self.d.pk).exists())
        self.assertIn(r.status_code, (200, 302))
