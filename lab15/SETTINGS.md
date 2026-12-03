# Словник налаштувань config/settings.py (Django 6.1.2)

| Налаштування | Поточне значення | Призначення |
|---|---|---|
| BASE_DIR | корінь проєкту (`Path`) | База для відносних шляхів (БД, шаблони) |
| SECRET_KEY | згенерований `django-insecure-…` (не наводиться; лише навчальний, у реальному розгортанні виносити в `.env`) | Криптографічний підпис сесій, токенів, CSRF |
| DEBUG | True | Детальні сторінки помилок; лише для розроблення |
| ALLOWED_HOSTS | [] | Дозволені імена хостів; при DEBUG порожній список допускає localhost/127.0.0.1 |
| INSTALLED_APPS | admin, auth, contenttypes, sessions, messages, staticfiles | Підключені застосунки; `monitoring` буде додано в ЛР16 |
| MIDDLEWARE | Security, Session, Common, Csrf, Authentication, Message, XFrameOptions | Ланцюг обробників запиту/відповіді (безпека, сесії, захист від CSRF, clickjacking) |
| ROOT_URLCONF | config.urls | Модуль із кореневою таблицею маршрутів |
| TEMPLATES | DjangoTemplates, APP_DIRS=True, context processors request/auth/messages | Налаштування рушія шаблонів |
| WSGI_APPLICATION | config.wsgi.application | Точка входу для WSGI-серверів |
| DATABASES | SQLite, `BASE_DIR / db.sqlite3` | Підключення до БД; зовнішній сервер не потрібний |
| AUTH_PASSWORD_VALIDATORS | 4 валідатори (схожість, довжина, поширені, числові паролі) | Перевірка складності паролів |
| LANGUAGE_CODE | "uk" | Мова інтерфейсу Django |
| TIME_ZONE | "Europe/Kyiv" | Часовий пояс для відображення |
| USE_I18N | True | Увімкнено систему перекладів |
| USE_TZ | True | Дати зберігаються в UTC як aware datetime |
| STATIC_URL | static/ | URL-префікс статичних файлів |
| MAILERS | default → console EmailBackend | Налаштування надсилання пошти (листи виводяться в консоль); з'явилось у згенерованому файлі Django 6.1 |

Зв'язок файлів: `manage.py` → `DJANGO_SETTINGS_MODULE=config.settings` → `ROOT_URLCONF` (`config/urls.py`) → view. `wsgi.py` / `asgi.py` — входи для серверів; для runserver і звичайних `def`-представлень достатньо WSGI.
