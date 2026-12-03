# Лабораторна робота 15 — Вебфреймворк Django та налаштування середовища розроблення

> Перед здачею замініть версії та результати на фактичні зі СВОГО комп'ютера, додайте скриншоти DevTools і посилання на репозиторій (відзначено «ЗАМІНІТЬ»).

## Номер варіанта
21 — «Кімната робототехніки». Пристрої: Робот стенд; Робот батарея; Офіс. Пошук q = `Робот`, поріг 40 °C. Номер не змінюється в ЛР15–18.

## Мета власними словами
Підготувати ізольоване середовище Python для Django, зафіксувати залежності, створити порожній проєкт `config` із застосунком `monitoring`, переконатися, що локальний сервер відповідає на HTTP-запити, зрозуміти призначення основних файлів і зберегти все в Git так, щоб проєкт можна було відтворити з нуля без `.venv`, бази даних і секретів.

## Фактичні версії та команди
Версії (ЗАМІНІТЬ на свої, якщо відрізняються): Python 3.12.3, Django 6.1.2, asgiref 3.13.0, sqlparse 0.6.1 (у прикладі методички 0.6.0 — записано фактичну), Flask 3.1.3 (лише для порівняння), SQLite 3.45.1. Основний Python 3.15.1 курсу не використовувався: Django встановлено лише у `.venv` на Python 3.12.

```
python3.12 -m venv .venv                        # Windows: py -3.12 -m venv .venv
.venv/bin/python -VV                            # Windows: .venv\Scripts\python.exe
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m django --version            # 6.1.2
.venv/bin/python -c "import sqlite3, ctypes; print(sqlite3.sqlite_version)"   # 3.45.1
.venv/bin/python -m django startproject config .
.venv/bin/python manage.py startapp monitoring
.venv/bin/python manage.py migrate
.venv/bin/python manage.py check
.venv/bin/python manage.py runserver 127.0.0.1:8000
.venv/bin/python -m pip freeze > requirements-lock.txt
```
Зовнішній сервер БД не потрібний; сервер слухає лише `127.0.0.1`, не `0.0.0.0`; пакети не встановлювалися від адміністратора.

## Початкові дані й обмеження
- Профіль варіанта 21 (3 пристрої, 2 паспорти, 3 мітки, 10 вимірювань) лише записано в README як план. Моделі, паспорти й вимірювання на цьому етапі **не** додавалися.
- Усі назви й коди вигадані; реальних серійних номерів, персональних даних, паролів і токенів немає.
- `SECRET_KEY` у `settings.py` — автоматично згенерований навчальний (`django-insecure-…`); у звіті й репозиторії для реальних проєктів його слід виносити в `.env`.
- `runserver` — сервер розроблення, не для публічного розгортання.

## Власні файли та пояснення
**Структура:** `manage.py`; `config/` (`settings.py`, `urls.py`, `wsgi.py`, `asgi.py`); `monitoring/` (`apps.py`, `models.py`, `views.py`, `admin.py`, `tests.py`, `migrations/`); `framework_examples/flask_app.py`; `requirements.txt`; `requirements-lock.txt`; `README.md`; `SETTINGS.md`; `.gitignore`.

**Проєкт і застосунок.** `config` — проєкт зі спільною конфігурацією; `monitoring` — застосунок, який згодом реалізує предметну функцію.

**Файли проєкту.**
- `manage.py` — точка входу для команд (`migrate`, `check`, `runserver`, `startapp`); виставляє `DJANGO_SETTINGS_MODULE=config.settings`.
- `settings.py` — уся конфігурація (таблиця нижче).
- `urls.py` — URLconf: зіставляє адресу з представленням. Зараз містить лише `admin/`.
- `wsgi.py` / `asgi.py` — точки входу для серверів за інтерфейсами WSGI (синхронний) і ASGI (допускає асинхронність). `runserver` і звичайні `def`-представлення працюють через WSGI, `WSGI_APPLICATION = 'config.wsgi.application'`.

**Файли застосунку `monitoring`** (згенеровані `startapp`, поки порожні за задумом лабораторної): `apps.py` — клас конфігурації застосунку; `models.py` — майбутні моделі; `views.py` — майбутні представлення; `admin.py` — реєстрація моделей в адмінці; `tests.py` — автотести; `migrations/` — історія змін схеми. Застосунок ще не в `INSTALLED_APPS` і не має маршрутів — це наступна робота.

**Словник налаштувань `settings.py`** (значення без секретів):

| Налаштування | Значення | Призначення |
|---|---|---|
| BASE_DIR | корінь проєкту | база для відносних шляхів |
| SECRET_KEY | згенерований, не наводиться | підпис сесій, токенів, CSRF |
| DEBUG | True | детальні сторінки помилок, лише для розроблення |
| ALLOWED_HOSTS | [] | дозволені хости; при DEBUG допускає localhost |
| INSTALLED_APPS | admin, auth, contenttypes, sessions, messages, staticfiles | підключені застосунки |
| MIDDLEWARE | Security, Session, Common, Csrf, Authentication, Message, XFrameOptions | ланцюг обробників запиту/відповіді |
| ROOT_URLCONF | config.urls | кореневий модуль маршрутів |
| TEMPLATES | DjangoTemplates, APP_DIRS=True, context processors request/auth/messages | рушій шаблонів |
| WSGI_APPLICATION | config.wsgi.application | вхід для WSGI |
| DATABASES | SQLite, `db.sqlite3` у BASE_DIR | БД без окремого сервера |
| AUTH_PASSWORD_VALIDATORS | 4 валідатори | перевірка складності паролів |
| LANGUAGE_CODE | "uk" | мова інтерфейсу |
| TIME_ZONE | "Europe/Kyiv" | часовий пояс відображення |
| USE_I18N | True | система перекладів |
| USE_TZ | True | дати зберігаються як aware (UTC) |
| STATIC_URL | static/ | префікс статичних файлів |
| MAILERS | console EmailBackend | пошта (листи виводяться в консоль); присутній у згенерованому файлі Django 6.1 |

Змінено лише `LANGUAGE_CODE` ("en-us" → "uk") і `TIME_ZONE` ("UTC" → "Europe/Kyiv").

**Шлях запиту.** Браузер → `runserver` (WSGI) → middleware (безпека, сесії, CSRF…) → URLconf (`config/urls.py`) → представлення → HTTP-відповідь. Для `/` власного маршруту немає, тому при `DEBUG=True` Django показує вбудовану стартову сторінку; для `/missing/` жоден маршрут не збігається → 404. Різні відповіді зумовлені саме таблицею маршрутів, а не інтерпретатором чи середовищем.

**Інтерпретатор і середовище.** Інтерпретатор — програма Python; `.venv` — каталог із власними пакетами проєкту (не ізоляція ОС). `python -m pip` встановлює пакети саме для вибраного інтерпретатора, на відміну від довільного `pip` у PATH.

**Порівняння з Flask.** Flask — мінімальний фреймворк без вбудованих ORM і адмінки. `@app.get("/")` відповідає `path("", view)` у Django: адреса → функція; `return` у Flask-функції визначає вміст відповіді, як `HttpResponse` у Django. Flask-приклад (`framework_examples/flask_app.py`): `/` повертає HTML, `/devices/<int:device_id>` — JSON; дані — вигадані пристрої варіанта 21 в пам'яті, SQLite не змінюється.

**Залежності.** `requirements.txt` — прямі залежності з точними версіями (Django==6.1.2, Flask==3.1.3); `requirements-lock.txt` — повний `pip freeze` (asgiref, blinker, click, Django, Flask, itsdangerous, Jinja2, MarkupSafe, sqlparse, Werkzeug). Він перевірений на відсутність токенів і приватних адрес, але не гарантує сумісності з іншими Python та ОС.

## Очікувані й фактичні результати
| Перевірка | Очікувано | Фактично | Як перевірено |
|---|---|---|---|
| `python -VV` у `.venv` | 3.12–3.14 | 3.12.3 | ручно |
| `django --version` | 6.1.2 | 6.1.2 | ручно |
| `sqlite3`, `ctypes` | імпортуються | так, SQLite 3.45.1 | ручно |
| `migrate` | початкові міграції застосовано | усі `OK` | ручно |
| `check` | без проблем | `System check identified no issues (0 silenced).` | ручно |
| GET `/` (Django) | 200, HTML | 200, `text/html; charset=utf-8` | `curl` (ЗАМІНІТЬ/додайте скриншот DevTools: метод, код, Content-Type) |
| Flask `/` | 200, HTML | 200, `text/html; charset=utf-8` | Flask test client |
| Flask `/devices/1` | 200, JSON | 200, `application/json` | Flask test client |
| Відтворення в порожній папці | `check` проходить | так, з `requirements-lock.txt` | ручно (`git archive` у нову папку) |

## Негативні перевірки
| Запит | Очікувано | Фактично | Пояснення |
|---|---|---|---|
| GET `/missing/` (Django) | 404 | 404, `text/html; charset=utf-8` | маршруту немає в URLconf |
| Flask `/devices/99` | 404, JSON | 404, `application/json` | пристрою немає в словнику |
| Flask `/devices/wrong` | 404 | 404 | сегмент не відповідає `<int:device_id>` |

## Невиконані перевірки та причини
- Перегляд у DevTools браузера не виконувався в моєму середовищі: коди й `Content-Type` зняті через `curl`. Додайте власні скриншоти для `/` і `/missing/`.
- Flask перевірено тестовим клієнтом, а не запуском `flask run` на порту 5000.
- Комплект `original_code.zip` (готові `requirements.txt` і `framework_examples/flask_app.py`) не використовувався: `requirements.txt` складено вручну з Django та Flask, Flask-приклад написано самостійно за описом методички. Інші порівняльні бібліотеки (FastAPI, HTTPX2, Uvicorn) не встановлювалися.
- Автоматичних тестів на цьому етапі немає (`monitoring/tests.py` порожній), тому результат підтверджується `check` і ручним HTTP-запитом.
- Посилання на GitHub-репозиторій: **ЗАМІНІТЬ** (`https://github.com/<ваш_акаунт>/<репозиторій>`). Репозиторій не містить `.venv`, `db.sqlite3`, `.env`, кешів і секретів (`.gitignore`).

## Висновок і джерела
Ізольоване середовище на Python 3.12 створено, Django 6.1.2 встановлено з точними версіями, проєкт `config` і застосунок `monitoring` створено, `migrate` і `check` проходять, локальний сервер повертає 200 для `/` і 404 для `/missing/`, проєкт відтворюється з порожньої папки. Відповіді відрізняються через таблицю маршрутів. Предметні моделі та маршрути — у ЛР16. Джерела: [49, 54] за методичкою; документація Django 6.1.
