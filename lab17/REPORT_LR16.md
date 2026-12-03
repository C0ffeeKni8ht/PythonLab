# Лабораторна робота 16 — Застосунок Django та інтерфейс адміністратора

## Номер варіанта
21 — «Кімната робототехніки» (як у ЛР15, 17, 18).

## Мета власними словами
З'єднати маршрути, представлення й шаблони в застосунку `monitoring`, описати модель `Device`, створити та застосувати міграцію, підключити модель до адмінки й перевірити коди 200/404/405, пошук, унікальність `serial` та різницю між автентифікацією й правами доступу.

## Фактичні версії та команди
Python 3.12.3 (окреме `.venv`), Django 6.1.2, asgiref 3.13.0, sqlparse 0.6.1, SQLite 3.45.1; Flask 3.1.3 лише для порівняння.
```
.venv/bin/python manage.py makemigrations monitoring
.venv/bin/python manage.py migrate
.venv/bin/python manage.py showmigrations
.venv/bin/python manage.py check          # System check identified no issues (0 silenced).
.venv/bin/python manage.py load_devices   # три Device варіанта 21
.venv/bin/python manage.py test monitoring -v 2   # 21 тест, OK
.venv/bin/python inspect_schema.py
```
(Windows: `.venv\Scripts\python.exe` замість `.venv/bin/python`.)

## Початкові дані й обмеження
Три Device із `data/profile_variant21.json`: Робот стенд (V21-A), Робот батарея (V21-B), Офіс (V21-C). Пошук: q=`Робот`, очікувані V21-A, V21-B; `неіснуючий-зразок` — порожньо. Паспорти, мітки, вимірювання, поріг 40 °C — ЛР17–18, зараз не додані. Усі дані вигадані.

## Власні файли та пояснення
- `monitoring/models.py` — `Device(name CharField(80), serial CharField(40, unique=True))`.
- `monitoring/migrations/0001_initial.py` — `CreateModel Device`: таблиця `monitoring_device` (id BigAutoField PK, name varchar(80) NOT NULL, serial varchar(40) NOT NULL UNIQUE).
- `monitoring/admin.py` — `list_display=["name","serial"]`, `search_fields=["name","serial"]`.
- `monitoring/urls.py` — `app_name="monitoring"`; `index` (`""`), `detail` (`devices/<int:pk>/`). `config/urls.py` — `include("monitoring.urls")`, `admin/` збережено.
- `monitoring/views.py` — `@require_safe`; `get_object_or_404`; пошук `name__icontains` за GET `q` (після `strip()`).
- `monitoring/templates/monitoring/{index,detail}.html` — `lang="uk"`, UTF-8, `{% for %}…{% empty %}`, `{% url %}`, без `safe`.
- `monitoring/management/commands/load_devices.py` — ідемпотентне створення трьох Device із профілю.
- `monitoring/tests.py` — автоматичні тести.
- `framework_examples/flask_app.py`, `templates/devices.html` — порівняння з Flask. `inspect_schema.py` — перегляд схеми.

Шлях пошукового запиту: `GET /?q=Робот` → `config/urls.py` (include) → `monitoring/urls.py` (name `index`) → CSRF/інші middleware → `require_safe` → `index()`: `q.strip()`, `Device.objects.filter(name__icontains=q).order_by("serial")` (SELECT … LIKE, лише читання) → контекст `{devices, q}` → `index.html` → HTML 200.

## Очікувані й фактичні результати
| Запит | Очікувано | Фактично | Як перевірено |
|---|---|---|---|
| GET `/` (порожня БД) | 200, «Пристроїв немає» | 200, так | автотест |
| GET `/` (3 пристрої) | 200, три назви | 200 | автотест + curl |
| GET `/devices/1/` | 200, назва й serial | 200 | автотест + curl |
| GET `/devices/999/` | 404 | 404 | автотест + curl |
| GET `/devices/wrong/` | 404 (не `int`) | 404 | автотест + curl |
| POST `/` з CSRF-токеном | 405 | 405 | автотест |
| GET `/?q=Робот` | V21-A, V21-B | V21-A, V21-B | автотест + curl |
| GET `/?q=` і `?q=   ` | усі три | усі три | автотест |
| GET `/?q=неіснуючий-зразок` | порожньо | «Пристроїв немає» | автотест + curl |
| GET `/?q=батарея` (укр. підрядок) | V21-B | V21-B | автотест |
| Пошук не змінює записи | так | так | автотест |
| HTTP-коди/Content-Type | `text/html; charset=utf-8` | так | curl |

## Негативні перевірки
- **Повторний serial:** `IntegrityError` на рівні моделі; у адмінці форма повертається з помилкою поля `serial`, другий запис не створюється (автотести, адмінку через браузер вручну не проходив).
- **Права (автотести):** анонім → 302 на `/admin/login/`; звичайний користувач (`is_staff=False`) → 302 на вхід, адмін-доступу немає; `is_staff=True` без прав моделі → `/admin/` 200, але `/admin/monitoring/device/` 403; з `view_device` → список 200, додавання 403; `is_active=False` → `login()` False.
- **Ролі:** `is_active` — чи може обліковий запис входити; `is_staff` — доступ до входу в адмінку; `is_superuser` — усі права без окремих дозволів. Автентифікація — хто це; авторизація — що дозволено. Суперкористувачем зроблено лише одного (через `createsuperuser`), решта — звичайні.
- **405 і CSRF:** POST без токена повертає **403** від CsrfViewMiddleware ще до `require_safe` (перевірено curl і тестом із `enforce_csrf_checks`). Звичайний тестовий клієнт CSRF не перевіряє, тому там 405. 405 отримуємо, коли токен коректний.

## Таблиці SQLite
Застосунку належить `monitoring_device`. Решта — Django: `auth_user`, `auth_group`, `auth_permission`, `auth_user_groups`, `auth_user_user_permissions`, `auth_group_permissions` (автентифікація й права), `django_admin_log`, `django_content_type`, `django_session`, `django_migrations` (журнал застосованих міграцій; містить `monitoring 0001_initial`), `sqlite_sequence`.

**makemigrations / migrate / showmigrations:** перша створює файл міграції за змінами `models.py`, друга застосовує його до БД, третя показує `[X]` для застосованих. Редагування `models.py` саме по собі таблицю не змінює.

**PostgreSQL/MySQL (теоретично, не встановлювалось):** у `DATABASES` змінюються `ENGINE` (`django.db.backends.postgresql`/`mysql`), `NAME`, `USER`, `PASSWORD`, `HOST`, `PORT` (секрети з `.env`). Обліковий запис застосунку має мати лише потрібні права (SELECT/INSERT/UPDATE/DELETE, для міграцій — DDL), без root/суперкористувача й `GRANT OPTION`: компрометація застосунку тоді не дає контролю над сервером БД.

**Порівняння з Flask:** `render` ↔ `render_template` (шаблон + словник контексту); `{% url 'monitoring:detail' pk=... %}` ↔ `url_for('device_detail', device_id=...)`; шаблони Django і Jinja схожі, але не взаємозамінні (`{% for id, d in devices.items() %}`, `{% else %}` замість `{% empty %}`). Flask `/devices/wrong` → 404, бо `<int:device_id>` не зіставляє нецілий сегмент (перевірено: `/devices/wrong` — 404, `/devices/1` — 200 JSON).

## Невиконані перевірки та причини
- Ручне створення пристроїв і двох навчальних облікових записів через браузер (`/admin/`, `createsuperuser`) не виконувалось у цьому середовищі: пристрої створено командою `load_devices`, облікові записи — лише в тестах (тестові паролі існують тільки в тестовій БД). Для здачі виконайте вручну і додайте скріншоти.
- **Регістр кирилиці:** `?q=робот` (з малої літери) на SQLite **не знаходить** «Робот стенд» (фактично порожня відповідь), бо `LIKE` у SQLite нечутливий до регістру лише для ASCII. Вимогу `q=Робот` це не порушує, але `icontains` для кирилиці на SQLite регістронезалежним не є. На PostgreSQL поведінка інша (не перевірялось).
- Перегляд у браузері / DevTools не проводився (curl).
- Посилання на коміт — вставте після `git push`.

## Висновок і джерела
Ланцюжок «модель — міграція — маршрут — представлення — шаблон — admin» працює; сторінки, 404, унікальність, права й пошук підтверджені автотестами (21 OK) і частково curl. Джерела: [50, 53, 54] за методичкою, документація Django 6.1.
