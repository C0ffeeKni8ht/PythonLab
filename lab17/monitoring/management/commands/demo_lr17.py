"""Демонстрація CRUD, запитів і цілісності ЛР17. Усе виконується в транзакції з ВІДКОТОМ:
демо-записи (серійні DEMO-*) не лишаються в БД і не змінюють підсумки профілю."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, ProtectedError
from django.utils import timezone

from monitoring.models import Device, Measurement, Passport, Tag


class Command(BaseCommand):
    help = "Показує результати запитів ЛР17 для профілю та демо-записів (з відкотом)."

    def handle(self, *args, **options):
        out = self.stdout.write
        out("=== Запити за даними профілю ===")
        out(f"пристроїв={Device.objects.count()} паспортів={Passport.objects.count()} "
            f"міток={Tag.objects.count()} вимірювань={Measurement.objects.count()}")
        for row in Device.objects.annotate(n=Count("measurements"), mean=Avg("measurements__temperature")).order_by("serial"):
            out(f"  {row.serial}: n={row.n} середнє={row.mean}")
        out(f"aggregate (усі): {Measurement.objects.aggregate(mean=Avg('temperature'), n=Count('id'))}")
        out(f"перевищення > 40: {sorted(Measurement.objects.filter(temperature__gt=Decimal('40')).values_list('device__serial', 'temperature'))}")
        out(f"пристрої з міткою Роботика: {list(Device.objects.filter(tags__name='Роботика').order_by('serial').values_list('serial', flat=True))}")
        out(f"пристрої з Роботика або Живлення БЕЗ distinct: {Device.objects.filter(tags__name__in=['Роботика','Живлення']).count()}, з distinct: {Device.objects.filter(tags__name__in=['Роботика','Живлення']).distinct().count()}")
        out(f"діапазон 33..37 (A): {Measurement.objects.filter(device__serial='V21-A', temperature__range=(33, 37)).count()}")
        out(f"за датою 2026-10-21: {Measurement.objects.filter(measured_at__date='2026-10-21').count()}")

        out("\n=== Лінощі QuerySet ===")
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as ctx:
            qs = Measurement.objects.filter(device__serial="V21-A")
            out(f"після створення QuerySet запитів: {len(ctx)}")
            list(qs)
            out(f"після list(qs) запитів: {len(ctx)}")

        out("\n=== Демо в транзакції з відкотом ===")
        with transaction.atomic():
            d = Device.objects.create(name="Демо датчик", serial="DEMO-1")
            Passport.objects.create(device=d, location="Демо")
            t, _ = Tag.objects.get_or_create(name="ДемоМітка")
            d.tags.add(t)
            for v in ("20.00", "30.00"):
                Measurement.objects.create(device=d, temperature=Decimal(v), measured_at=timezone.now())
            out(f"≥25: {Measurement.objects.filter(device=d, temperature__gte=25).count()}  "
                f"середнє: {Measurement.objects.filter(device=d).aggregate(mean=Avg('temperature'))}  "
                f"кількість: {d.measurements.count()}")
            m = d.measurements.order_by('pk').first()
            m.temperature = Decimal("22.00")
            m.save()
            m.temperature = Decimal("99.00")  # зміна лише в об'єкті Python, без save()
            m.refresh_from_db()
            out(f"update 20->22 збережено; після зміни в пам'яті на 99 і refresh_from_db: {m.temperature}")
            before = Measurement.objects.count()
            m.delete()
            out(f"видалення одного вимірювання: {before} -> {Measurement.objects.count()}")
            try:
                with transaction.atomic():
                    d.delete()
            except ProtectedError as e:
                out(f"ProtectedError: пристрій не видалено; вимірювань лишилось {d.measurements.count()}")
            try:
                Measurement(device=d, temperature=Decimal("151.00")).full_clean()
            except ValidationError as e:
                out(f"full_clean(151.00) -> ValidationError (рівень моделі): {e.message_dict}")
            try:
                with transaction.atomic():
                    Measurement.objects.create(device=d, temperature=Decimal("151.00"))
            except IntegrityError as e:
                out(f"create(151.00) без full_clean -> IntegrityError (рівень БД): {e}")
            for edge in ("-80", "150"):
                Measurement(device=d, temperature=Decimal(edge)).full_clean()
            out("межі -80 і 150 допустимі")
            d.measurements.all().delete()
            pid = d.passport.pk
            d.delete()
            out(f"CASCADE: паспорт існує після видалення пристрою? {Passport.objects.filter(pk=pid).exists()}")
            transaction.set_rollback(True)
        out(f"\nпісля відкоту: DEMO-пристроїв={Device.objects.filter(serial__startswith='DEMO-').count()}, "
            f"вимірювань={Measurement.objects.count()}")
