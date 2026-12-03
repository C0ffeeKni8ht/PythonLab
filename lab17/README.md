# ЛР15–16. Django (варіант 21)

**Номер варіанта:** 21 (не змінювати в ЛР15–18)
**Ситуація:** Кімната робототехніки
**Назви Device:** Робот стенд; Робот батарея; Офіс
**Пошук q:** `Робот` (очікувані пристрої: V21-A, V21-B; для `неіснуючий-зразок` — порожній результат)
**Поріг:** 40 °C
**Додатковий критерій:** на сторінці пристрою позначати `temperature > 40`; рівність порогу не є перевищенням.

## План даних (на майбутні ЛР, зараз НЕ реалізовано)
- 3 пристрої: Робот стенд (V21-A), Робот батарея (V21-B), Офіс (V21-C)
- 2 паспорти: V21-A «Стенд руху», V21-B «Стіл батарей»
- 3 мітки: Роботика, Живлення, Резерв; зв'язки: A — Роботика+Живлення, B — Роботика, C — Резерв
- 10 вимірювань (5 для A і B, 2026-10-21 08:00–10:00 UTC, з profile_variant21.json (лише варіант 21); A: 30,32,31,41,33; B: 36,35,38,42,37); `temperature` — через `Decimal`, не `float`

## Фактичні версії
- Python 3.12.3 (окреме `.venv`; основний Python 3.15.1 курсу не чіпали)
- Django 6.1.2, asgiref/sqlparse — див. `requirements-lock.txt`
- Flask 3.1.3 (лише порівняльний приклад)
- SQLite 3.45.1, модулі `sqlite3` і `ctypes` імпортуються

## Запуск (Linux/macOS)
```bash
python3.12 -m venv .venv
.venv/bin/python -VV
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py check
.venv/bin/python manage.py runserver 127.0.0.1:8000
```
Windows: `py -3.12 -m venv .venv`, далі `.venv\Scripts\python.exe` замість `.venv/bin/python`.

Flask-приклад:
```bash
.venv/bin/python -m flask --app framework_examples.flask_app run --host 127.0.0.1 --port 5000
```
Маршрути: `/` — HTML, `/devices/1` — JSON.

Точне відтворення: `pip install -r requirements-lock.txt`.

## Структура
- `manage.py` — точка входу команд (runserver, migrate, check…)
- `config/` — проєкт: `settings.py`, `urls.py`, `wsgi.py`, `asgi.py`
- `monitoring/` — застосунок (моделі й маршрути — у ЛР16+)
- `framework_examples/flask_app.py` — порівняння з Flask
- `SETTINGS.md` — словник налаштувань
- `REPORT_LR15.md` — звіт ЛР15

Не зберігаються в репозиторії: `.venv`, `db.sqlite3`, `.env`, кеші, секрети.

## ЛР16: додатково
```bash
.venv/bin/python manage.py migrate
.venv/bin/python manage.py load_devices        # створює 3 Device варіанта 21
.venv/bin/python manage.py createsuperuser     # пароль вводити інтерактивно
.venv/bin/python manage.py test monitoring -v 2
.venv/bin/python manage.py runserver 127.0.0.1:8000
```
Сторінки: `/` (пошук `/?q=Робот`), `/devices/<pk>/`, `/admin/`. Звіт: `REPORT_LR16.md`. `db.sqlite3` не зберігається в Git.

## ЛР17: додатково
```bash
.venv/bin/python manage.py migrate
.venv/bin/python manage.py load_profile      # паспорти, мітки, 10 вимірювань варіанта 21
.venv/bin/python manage.py demo_lr17         # демонстрація запитів (з відкотом)
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py test monitoring -v 2
```
Звіт: `REPORT_LR17.md`.
