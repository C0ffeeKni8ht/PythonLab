# ЛР18, варіант 21 — «Кімната робототехніки»

Django 6.1.2, Python 3.12 (окреме середовище; не основний Python 3.15.1 курсу).
Синтетичні дані: serial `V21-A/B/C`, користувачі `student_a`, `student_b` (без паролів у коді).

## Запуск з нуля (без старої бази)
    python3.12 -m venv .venv && source .venv/bin/activate   # Windows: py -3.12 -m venv .venv
    pip install -r requirements.lock
    python manage.py migrate
    python manage.py check
    python manage.py makemigrations --check --dry-run
    python manage.py test monitoring -v 2        # очікується: Ran 46 tests ... OK

## Дані профілю та власники
    python manage.py load_profile                # data/profile_21.json, owner=NULL
Власників призначайте свідомо (admin або shell, див. OWNER_EVOLUTION_uk.txt):
`student_a -> V21-A`, `student_b -> V21-B`, `V21-C` лишається без власника.
Для входу: `python manage.py createsuperuser` (staff) і `/admin/login/`.

## Міграції
`0001_initial` — стан ЛР15–17; `0002_device_owner` — лише AddField owner
(PROTECT, null=True). У власному проєкті створіть міграцію поверх СВОЄЇ останньої.

## Flask/FastAPI (окреме середовище)
    pip install -r requirements-frameworks.txt
    python -m unittest framework_examples.test_frameworks -v
Не входить у `manage.py test monitoring`.
