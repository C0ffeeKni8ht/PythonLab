# Звіт до ЛР15 (варіант 21 — Кімната робототехніки)

## Мета
Створити ізольоване середовище Python, зафіксувати залежності, запустити початковий Django-проєкт, виконати HTTP-запити та зберегти відтворюваний результат у Git.

## Фактичні версії
Python 3.12.3; Django 6.1.2; asgiref 3.13.0; sqlparse 0.6.1; Flask 3.1.3 (+ Werkzeug 3.1.9, Jinja2 3.1.6); SQLite 3.45.1; `import sqlite3, ctypes` — успішно.
(Версія sqlparse 0.6.1 відрізняється від прикладу методички 0.6.0 — взято фактичну.)

## Структура
manage.py, config/ (settings, urls, wsgi, asgi), monitoring/ (apps, models, views, admin, tests, migrations), framework_examples/flask_app.py, requirements.txt, requirements-lock.txt, README.md, SETTINGS.md, .gitignore. Словник налаштувань — `SETTINGS.md`.

## Команди та результати
| Перевірка | Результат |
|---|---|
| `python manage.py migrate` | усі початкові міграції admin/auth/contenttypes/sessions застосовано (OK) |
| `python manage.py check` | System check identified no issues (0 silenced). |
| GET `http://127.0.0.1:8000/` | 200 OK, `Content-Type: text/html; charset=utf-8` (стартова сторінка Django, DEBUG=True) |
| GET `/missing/` | 404 Not Found, `text/html; charset=utf-8` (технічна сторінка 404, бо немає такого маршруту в URLconf) |
| Flask `/` (тестовий клієнт) | 200, `text/html; charset=utf-8` |
| Flask `/devices/1` | 200, `application/json` |
| Flask `/devices/99` | 404, `application/json` |

Тип перевірки: HTTP до Django — ручний запит `curl` до `runserver`; Flask — перевірка Flask test client; автоматичних тестів `monitoring` у ЛР15 немає (не перевірялось).

## Пояснення
- **Інтерпретатор vs середовище:** інтерпретатор — програма Python; `.venv` — каталог із копією/посиланням на нього та власними пакетами. Це не ізоляція ОС.
- **manage.py** задає `DJANGO_SETTINGS_MODULE` і запускає команди; **settings.py** — конфігурація; **urls.py** — таблиця «адреса → view»; **wsgi.py/asgi.py** — вхід для сервера (синхронний/асинхронний інтерфейс).
- **Шлях запиту:** браузер → runserver (WSGI) → middleware → URLconf → view → відповідь. `/` обробляє вбудована сторінка вітання (у режимі DEBUG, бо маршрутів немає), `/missing/` не збігається з жодним маршрутом → 404.
- **Flask ↔ Django:** `@app.get("/")` відповідає `path("", view)` у `urls.py`.
- **Проєкт vs застосунок:** `config` — проєкт зі спільною конфігурацією; `monitoring` — застосунок предметної функції (маршрути й моделі — у ЛР16).

## Відтворення
Проєкт розгорнуто в порожній папці з вихідних файлів (`requirements-lock.txt`), `check` пройшов без помилок.

## Репозиторій
Посилання: _вставте посилання на ваш GitHub-репозиторій_ (потрібно створити самостійно й погодити з викладачем).

## Контрольні відповіді
Див. розділ 9 методички; ключове: `python -m pip` прив'язаний до обраного інтерпретатора; `pip freeze` перелічує версії, але не гарантує сумісність з іншою ОС/Python; `runserver` — лише для розроблення.

## Файли застосунку monitoring (згенеровані `startapp`)
- `apps.py` — клас конфігурації застосунку (`MonitoringConfig`), ім'я `monitoring`.
- `models.py` — тут будуть моделі (Device, Passport, Tag, Measurement); у ЛР15 порожній.
- `views.py` — тут будуть представлення (функції HttpRequest → HttpResponse); у ЛР15 порожній.
- `admin.py` — реєстрація моделей в адмінці; поки порожній.
- `tests.py` — місце для автотестів (`manage.py test monitoring`); поки порожній.
- `migrations/` — історія змін схеми БД; з'явиться після першої моделі.
Застосунок поки не доданий до `INSTALLED_APPS` і не має маршрутів — це робиться в ЛР16.
