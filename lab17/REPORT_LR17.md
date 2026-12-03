# Лабораторна робота 17 — Пов'язані моделі та запити Django ORM

## Номер варіанта
21 — «Кімната робототехніки» (як у ЛР15, 16, 18). Поріг профілю: 40 °C.

## Мета власними словами
Розширити застосунок `monitoring` трьома типами зв'язків (M:N, 1:1, 1:N), додати вимірювання з `DecimalField` і часом із поясом, застосувати нову міграцію без редагування старої, виконати CRUD, фільтри та агрегування, показати агрегати на сторінках і довести цілісність негативними перевірками (валідатор, `CheckConstraint`, `PROTECT`, `CASCADE`, унікальність).

## Фактичні версії та команди
Python 3.12.3 (`.venv`), Django 6.1.2, SQLite 3.45.1 (ЗАМІНІТЬ на свої фактичні версії, якщо відрізняються).
```
.venv/bin/python manage.py makemigrations monitoring -n related_models
.venv/bin/python manage.py sqlmigrate monitoring 0002
.venv/bin/python manage.py showmigrations monitoring
.venv/bin/python manage.py migrate
.venv/bin/python manage.py makemigrations --check --dry-run   # No changes detected, код виходу 0
.venv/bin/python manage.py check                              # no issues
.venv/bin/python manage.py load_profile                        # дані профілю 21
.venv/bin/python manage.py demo_lr17                           # запити й демо (з відкотом)
.venv/bin/python manage.py test monitoring -v 2                # 54 тести, OK
```
Windows: `.venv\Scripts\python.exe` замість `.venv/bin/python`.

`showmigrations monitoring`: `[X] 0001_initial`, `[X] 0002_related_models`. Міграцію ЛР16 (`0001_initial`) не змінювано й не видалено.

## Початкові дані й обмеження
Профіль 21 із `data/profile_variant21.json`: 3 пристрої (Робот стенд V21-A, Робот батарея V21-B, Офіс V21-C), 2 паспорти (V21-A «Стенд руху», V21-B «Стіл батарей»), 3 мітки (Роботика, Живлення, Резерв), зв'язки A: Роботика+Живлення, B: Роботика, C: Резерв, 10 вимірювань 2026-10-21 08:00–10:00 UTC (по 5 для A і B). Третій пристрій навмисно без вимірювань і без паспорта. Усі дані вигадані. Температура — `Decimal`, не `float`. Загальні межі −80…150 °C **не** підмінені порогом 40 °C.

Відомі обмеження: (1) `Avg` на SQLite повертає значення через число з рухомою комою, тому в консолі `33.4000000000000`; у тестах порівнюється після `quantize(0.01)`. (2) Час зберігається в UTC, на сторінках показується в `Europe/Kyiv` (UTC+3): 08:00 UTC = 11:00 на сторінці. (3) Фільтр `measured_at__date` працює за локальною датою (Kyiv).

## Власні файли та пояснення
- `monitoring/models.py` — моделі й зв'язки (схема нижче).
- `monitoring/migrations/0002_related_models.py` — нова міграція: `CreateModel Tag, Passport, Measurement`, `AddField Device.tags`.
- `monitoring/views.py` — `index` з `annotate(Count, Avg)`; `detail` із `select_related("passport")`, `prefetch_related("tags")`, вимірювання `order_by("-measured_at")`.
- `monitoring/templates/monitoring/{index,detail}.html` — кількість і середня («немає даних» якщо `None`), паспорт, мітки, вимірювання від найновішого.
- `monitoring/admin.py` — Device (з `filter_horizontal`), Tag, Passport, Measurement.
- `monitoring/management/commands/load_profile.py` — завантаження профілю (ідемпотентне, `full_clean()` перед `save()`); `demo_lr17.py` — демонстрація в транзакції з відкотом (демо-записи `DEMO-*` не лишаються й не змінюють підсумки профілю).
- `monitoring/tests.py` — 54 автотести (з них 21 з ЛР16).

### Схема зв'язків
```mermaid
erDiagram
    Tag }o--o{ Device : "M:N tags / devices"
    Device ||--o| Passport : "1:1 passport (CASCADE)"
    Device ||--o{ Measurement : "1:N measurements (PROTECT)"
    Tag { string name UK }
    Device { string name  string serial UK }
    Passport { string location }
    Measurement { decimal temperature  datetime measured_at }
```
- **M:N** Device ↔ Tag (`Device.tags`, `related_name="devices"`; проміжна таблиця `monitoring_device_tags` з унікальною парою).
- **1:1** Passport → Device (`OneToOneField`, `related_name="passport"`, `CASCADE`).
- **1:N** Measurement → Device (`ForeignKey`, `related_name="measurements"`, `PROTECT`).

### Пояснення рішень
- **CASCADE vs PROTECT.** Паспорт — допоміжний опис конкретного пристрою, без нього безглуздий, тому видаляється разом із пристроєм (перевірено на тимчасовому `DEMO`-пристрої: паспорта після видалення немає). Вимірювання — історія; випадкове видалення пристрою не повинно стерти її, тому `PROTECT`: `device.delete()` кидає `ProtectedError`, пристрій і 5 вимірювань лишаються.
- **Валідатор vs CheckConstraint.** `MinValueValidator/MaxValueValidator` працюють у `full_clean()`, форми й адмінці (дають зрозуміле повідомлення). `save()` / `objects.create()` `full_clean()` **не викликають**, тому останній рубіж — `CheckConstraint` у БД (`CHECK ("temperature" >= '-80' AND "temperature" <= '150')` у `sqlmigrate`).
- **aggregate vs annotate.** `aggregate` — один підсумок для всієї вибірки (`{'mean': 35.5, 'n': 10}`); `annotate` додає значення кожному об'єкту (`n`, `mean` для кожного пристрою за один запит із `LEFT JOIN … GROUP BY`). Для порожньої множини `Avg` дає `None`, не 0.
- **Лінощі QuerySet.** Створення `Measurement.objects.filter(...)` — 0 запитів, `list(qs)` — 1 (перевірено `assertNumQueries`).
- **get vs filter.** `get` очікує рівно один об'єкт (`DoesNotExist`/`MultipleObjectsReturned`), `filter` повертає QuerySet (може бути порожнім).
- **distinct.** Фільтр за кількома мітками (`tags__name__in=[Роботика, Живлення]`) повертає V21-A двічі: 3 рядки без `distinct()`, 2 з `distinct()`.
- **Повторне вставлення блоку з методички.** `Device.objects.create(serial="T-01")` вдруге порушить `UNIQUE`, тобто `IntegrityError`; якщо ж змінити serial або використати `get_or_create`, а вимірювання додавати знову, кількість зросте, а середнє лишиться тим самим — результат залежить від поточного стану БД (пояснення міркуванням, повторно блок із методички я не запускав).

## Очікувані й фактичні результати
Очікування обчислено незалежно від ORM (`Decimal` з JSON) і зафіксовано в тестах.

| Перевірка | Очікувано | Фактично |
|---|---|---|
| Кількості | 3 Device, 2 Passport, 3 Tag, 10 Measurement | 3, 2, 3, 10 |
| V21-A: кількість / середнє | 5 / (30+32+31+41+33)/5 = 33.40 | 5 / 33.40 |
| V21-B: кількість / середнє | 5 / (36+35+38+42+37)/5 = 37.60 | 5 / 37.60 |
| V21-C | 0 / `None` («немає даних») | 0 / `None` |
| Загальне aggregate | n=10, середнє 35.50 | n=10, 35.5 |
| Перевищення `temperature > 40` | A: 41.00; B: 42.00 (разом 2) | ті самі 2 |
| Мітка Роботика | V21-A, V21-B | V21-A, V21-B |
| Мітка Резерв | V21-C | V21-C |
| Діапазон 33…37 для A | 1 (значення 33) | 1 |
| Дата 2026-10-21 / 2026-10-22 | 10 / 0 | 10 / 0 |
| Оновлення 20→22, `refresh_from_db` | у БД 22.00; зміна в пам'яті на 99 скасовується | 22.00 |
| Видалення одного вимірювання | кількість −1 | 12 → 11 (у демо) |
| Головна `/` | A: 5, 33,40 °C; B: 5, 37,60 °C; C: 0, «немає даних» | так, 1 SQL-запит |
| Детальна V21-A | від найновішого: 13:00, 12:30, 12:00, 11:30, 11:00 (Kyiv) | так |
| Детальна V21-C | паспорт немає, мітка Резерв, «немає даних» | 200, так |
| `/devices/999/` | 404 | 404 |

Введення даних: **shell/команда** (`load_profile`, `demo_lr17`) і **admin** (форми додавання вимірювання перевірено автотестами через тестовий клієнт Django: 151 відхилено з помилкою поля, 25.50 збережено).

## Негативні перевірки
| Випадок | Рівень, на якому відхилено | Результат |
|---|---|---|
| `full_clean()` для 151.00 | модель (валідатор) | `ValidationError: … менше чи дорівнює 150` |
| `Measurement.objects.create(…151.00)` без `full_clean` | БД (`CheckConstraint`) | `IntegrityError: CHECK constraint failed: measurement_temperature_range` |
| −80.01 і 150.01 | БД | відхилено (перевірено напряму) |
| −80 і 150 | дозволено | збережено |
| Форма адмінки, 151.00 | форма/валідатор | помилка поля `temperature`, запису немає |
| Видалення пристрою з вимірюваннями | `PROTECT` | `ProtectedError`, дані збережені (5 вимірювань) |
| Видалення пристрою без вимірювань, з паспортом | `CASCADE` | паспорт видалено разом із пристроєм |
| Видалення паспорта | — | пристрій лишається |
| Другий паспорт тому самому пристрою | `UNIQUE` (1:1) | `IntegrityError` |
| Дубль `Tag.name` | `UNIQUE` | `IntegrityError` |
| 41 °C (більше порогу 40, менше межі 150) | дозволено | зберігається: поріг ≠ межа |

## Невиконані перевірки та причини
- Адмінку перевірено автотестами через тестовий клієнт, **не вручну в браузері**: для звіту додайте скриншоти додавання вимірювання (наприклад, 151 → помилка) та перегляд міток/паспортів у `/admin/`.
- Комплект `original_code.zip` не використовувався: моделі написано самостійно за описом методички (поля й `on_delete` відповідають вимогам, але `max_length` для `Tag.name` = 40 і `Passport.location` = 120 обрано мною).
- Блок із методички для `T-01` (крок 5) дослівно не запускався; його відтворено через `load_profile`/`demo_lr17` на даних профілю.
- Скрипт `demo_lr17` кладе результати в консоль; для звіту його вивід наведено в таблицях вище, а не окремим файлом.
- Посилання на коміт у GitHub: **ЗАМІНІТЬ** після `git push`.

## Висновок і джерела
Реалізовано три типи зв'язків, нову міграцію без редагування застосованої, CRUD, фільтри й агрегування; сторінки показують кількість і середню (пристрій без вимірювань — «немає даних»), цілісність підтверджено на рівнях моделі та БД; усі 54 автотести проходять. Джерела: [51] за методичкою; документація Django 6.1 (Models, QuerySet API, Constraints).
