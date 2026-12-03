# Лабораторна робота 18

**Номер варіанта:** 21 — «Кімната робототехніки» (пошук `Робот`, поріг 40 °C)
**Виконавець / група / посилання на підсумковий коміт:** _заповніть_

## Мета власними словами
_Перепишіть своїми словами (чернетка):_ завершити застосунок ЛР15–17: додати форму
вимірювання, яка пускає лише власника пристрою, і довести автоматичними тестами, що
дані не зберігаються без прав, без CSRF-токена та при некоректних значеннях.

## Фактичні версії та команди
| Що | Значення |
|---|---|
| ОС | Linux 6.18.44 (середовище виконання) |
| Python | 3.12.3 (main, Aug 31 2026) |
| Django / asgiref / sqlparse | 6.1.2 / 3.13.0 / 0.6.1 |
| SQLite | 3.45.1 |
| Flask / FastAPI / httpx | 3.1.3 / 0.165.0 / 0.29.0 (окреме середовище) |

Команди (чисте середовище, без db.sqlite3, `pip install -r requirements.lock`):

| Команда | Код завершення |
|---|---|
| `python manage.py migrate` | 0 |
| `python manage.py check` | 0 («no issues») |
| `python manage.py makemigrations --check --dry-run` | 0 («No changes detected») |
| `python manage.py test monitoring -v 2` | 0 — **Ran 46 tests, OK** |
| `python -m unittest framework_examples.test_frameworks -v` | **Ran 6 tests, OK** |

## Початкові дані й обмеження
Профіль 21 з `profiles_15_18.json` (скопійовано без змін до `data/profile_21.json`):
3 пристрої, 2 паспорти, 3 мітки, 10 вимірювань (UTC), `threshold = 40`.
Власників у JSON немає; їх задано окремо в `monitoring/tests/base.py`:
`student_a → V21-A`, `student_b → V21-B`, `V21-C` — owner=NULL.
Проєкт ЛР15–17 мені не надсилали, тому базову частину (моделі, список, деталі, пошук,
агрегування, видалення) відтворено за описом методички; перенесіть код у свій проєкт.

## Еволюція проєкту та міграція owner
`0001_initial` — стан до власності. `0002_device_owner` залежить від `0001_initial` та
`swappable_dependency(AUTH_USER_MODEL)` і містить лише `AddField owner`
(`PROTECT`, `null=True`, `related_name="devices"`). Перевірено на навчальній базі:
до/після призначення власників — 3 пристрої, 10 вимірювань; owner: V21-A→1, V21-B→2, V21-C→NULL.

## Власні файли та пояснення
| Файл | Призначення |
|---|---|
| `monitoring/models.py` | Device(owner), Passport, Tag, Measurement (валідатори −80…150), `exceeds_threshold` |
| `monitoring/forms.py` | `MeasurementForm(user=...)`, queryset `Device.objects.filter(owner=user)` |
| `monitoring/views.py` | список+пошук+Avg, деталі, `measurement_create` (login_required, GET/POST), захищене видалення |
| `monitoring/templates/monitoring/*` | шаблони, `csrf_token`, позначка ПЕРЕВИЩЕННЯ |
| `monitoring/management/commands/load_profile.py` | завантаження профілю без власників |
| `monitoring/tests/*` | 46 тестів |
| `framework_examples/*` | порівняння Flask/FastAPI |

**Індивідуальний критерій (extra_criterion):** на сторінці пристрою позначати
`temperature > 40`; 40.00 не є перевищенням. Реалізовано у моделі (`exceeds_threshold`,
поріг у `settings.TEMPERATURE_THRESHOLD = Decimal("40")`) та шаблоні; обґрунтування:
логіка порогу в одному місці, порівняння через Decimal, а не float.

## Матриця вимог
| Вимога | Вхід | Очікування | Тест |
|---|---|---|---|
| Головна сторінка | GET / | 200, 3 пристрої | `ListAndSearchTests.test_list_shows_all_devices_publicly` |
| Пошук | q=Робот | V21-A, V21-B, без «Офіс» | `test_search_returns_expected_serials` |
| Пошук без збігів | неіснуючий-зразок | «Пристроїв не знайдено.» | `test_search_without_match` |
| Порожній перелік | всі дані видалено | повідомлення | `test_empty_device_list` |
| Невідомий пристрій | pk=999999 | 404 | `DetailTests.test_unknown_device_returns_404` |
| Пристрій без вимірювань | V21-C | «Вимірювань немає.» | `test_device_without_measurements` |
| Унікальний serial | дубль V21-A | IntegrityError, нових записів немає | `test_duplicate_serial_rejected` |
| Діапазон температур | 151 / 150.01 / −80.01 | 200, помилка temperature, без запису | `test_151_rejected`, `test_just_outside_bounds_rejected` |
| Агрегування | Avg A, B | 33.40; 37.60 | `test_aggregate_average_per_device` |
| Захищене видалення | POST delete | GET 405; анонім 302; з вимірюваннями 409; чужий/нічий 404; власний без вимірювань 302 | `DeleteTests.*` |
| Анонімний доступ | GET/POST форми | 302 на /admin/login/, без запису | `AnonymousTests.*` |
| Власний POST | A → V21-A | 302, +1 запис | `test_own_post_creates_one_record_and_redirects` |
| **Чужий авторизований** | B → V21-A | 200, помилка device, **без INSERT** | `test_foreign_authorized_user_rejected_without_insert` |
| **owner=NULL** | A → V21-C | 200, помилка device, без запису | `test_ownerless_device_rejected_without_insert` |
| Порожній bound POST | {} | `is_bound`, помилки 3 полів | `test_empty_bound_post` |
| GET не змінює дані | GET з параметрами | кількість та сама, queryset=[V21-A] | `test_get_shows_only_own_devices_and_changes_nothing` |
| CSRF | enforce_csrf_checks=True | без токена 403; з токеном власний 302; токен + чужий device 200 | `CsrfTests.*` |
| Межі −80 / 150 | POST | 302, +1 запис | `test_lower_bound_...`, `test_upper_bound_...` |
| Метод PUT | PUT | 405 | `MethodTests.test_put_not_allowed` |
| Сортування часу | aware datetime з різними зсувами | порядок за UTC | `OrderingTests.*` |
| Критерій (позитив) | 40.01 | ПЕРЕВИЩЕННЯ ×1 | `test_positive_above_threshold_is_marked` |
| Критерій (негатив) | 40.00 | позначки немає | `test_negative_equal_to_threshold_not_marked` |
| Власник захищений | видалити user з пристроєм | ProtectedError | `test_user_with_devices_cannot_be_deleted` |

## Очікувані й фактичні результати
Фактично: `Ran 46 tests ... OK` (Django), `Ran 6 tests ... OK` (Flask/FastAPI). Усі вище
перелічені тести виконано автоматично.

## Негативні перевірки
Чужий користувач, нічийний пристрій, невідомий ID, підроблені поля `owner`/`user_id`,
порожній POST, відсутній CSRF-токен, 151 °C, 150.01, −80.01, нечислове значення,
PUT/DELETE на формі, анонім — усі відхиляються без нового `Measurement`.

## Діагностика дефектів
1. **AssertionError.** У `test_example.py` очікування 25.00 замінено на 26.00. Результат:
   `AssertionError: Decimal('25.00') != Decimal('26.00')` у рядку `assertEqual(...)`.
   Середнє (20+30)/2 = 25 — тест правильно виявив неправдиве очікування. Відновлено 25.00.
   *Додаткове спостереження:* після повернення 25.00 тест ще раз упав через застарілий
   `.pyc` (заміна 25→26 тієї ж довжини в межах однієї секунди не скинула кеш);
   `__pycache__` видалено — і тест пройшов. Це особливість середовища, не дефект коду.
2. **Помилка маршруту.** У `measurement_create` ім'я `monitoring:detail` змінено на
   `monitoring:details`. Traceback закінчується
   `NoReverseMatch: Reverse for 'details' not found`; кадри ведуть від тесту до
   `views.py`, `redirect(...)`, `reverse()`. Виправлено ім'я; повний набір — 46 OK.
Навмисних дефектів у фінальному коді немає.

## Flask / FastAPI: 404 проти 422
Flask: конвертер `<int:device_id>` не збігається з `wrong`, тому маршруту немає → **404**.
FastAPI: шлях `/devices/{device_id}` збігається, але анотація `int` не проходить
валідацію → **422** до виконання тіла функції. `/openapi.json` є лише у FastAPI.

## Невиконані перевірки та причини
- Ручний перегляд у браузері та запуск `uvicorn` на порту 8001 не виконувалися
  (перевірено лише через тестові клієнти).
- Пошук `icontains` на SQLite для кирилиці залежить від регістру (LIKE нечутливий лише
  до ASCII); регістронезалежність («робот») **не перевірялася**.
- Навантаження, доступність, безпека поза CSRF/власністю — не перевірялися.
- Основний Python 3.15.1 і Windows-команди (`py -3.12`) не запускалися.
- Посилання на підсумковий коміт і ОС студента — заповнити.

## Висновок і джерела
_Напишіть 2–3 речення своїми словами._ Джерела: методичка ЛР18, лекція 12,
`OWNER_EVOLUTION_uk.txt`, документація Django (тестування, ModelChoiceField, CSRF) —
посилання [52, 53, 55, 56, 77–79, 81] зі спільного списку курсу.
