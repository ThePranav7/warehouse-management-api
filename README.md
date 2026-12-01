# Warehouse Management API

Django REST Framework API for the Warehouse Management System.

- Frontend source: https://github.com/ThePranav7/warehouse-management-ui
- API source: https://github.com/ThePranav7/warehouse-management-api
- Hosted website and API: not deployed

## Runtime and setup

- Python 3.10 or newer
- SQLite for local evaluation; SQLITE_PATH selects the database file
- Set DATABASE_URL to use a persistent relational database in a hosted deployment

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    Copy-Item .env.example .env
    python manage.py migrate --noinput

Replace the example EVAL_*_PASSWORD values with your own local disposable passwords before seeding; each must be 12–128 characters with no spaces. Use the same values in the UI repository's local .env file for Playwright. Then run:

    python manage.py seed_demo
    python manage.py runserver 127.0.0.1:8000 --noreload

The command works with another chosen local port as well. Python's SQLite support is included with its standard installation.

## Seed behavior

seed_demo creates or updates the three evaluator usernames/passwords, all 25 location records, the SH-01 shuttle, six reproducible sample history dates, and today's current occupancy. It is safe to run repeatedly and does not reset pallets or remove other users.

Usernames default to demo_admin, demo_auditor, and demo_technician; EVAL_*_USERNAME can override them. Passwords are read only from EVAL_*_PASSWORD. There is no universal default password.

## API routes

| Method | Route | Access |
| --- | --- | --- |
| GET | /health/ | Public readiness check |
| POST | /api/auth/login/ | Public; returns token and user |
| POST | /api/auth/logout/ | Signed in |
| GET | /api/auth/me/ | Signed in |
| GET | /api/warehouse/map/ | Any signed-in role |
| POST | /api/warehouse/load/ | Admin or technician |
| POST | /api/warehouse/unload/ | Admin or technician |
| GET | /api/shuttle/ | Any signed-in role |
| GET | /api/dashboard/ | Admin or auditor |
| GET, POST | /api/users/ | Admin |
| PATCH, DELETE | /api/users/<id>/ | Admin |
| POST | /api/users/<id>/reset-password/ | Admin |

Authenticated requests use Authorization: Token <token>.

## Configuration

- SQLITE_PATH: local SQLite database file path; defaults to db.sqlite3 next to manage.py.
- DATABASE_URL: optional PostgreSQL or other supported database URL; takes precedence over SQLite.
- DJANGO_SECRET_KEY: required when DJANGO_DEBUG=false.
- DJANGO_ALLOWED_HOSTS: comma-separated host names.
- CORS_ALLOWED_ORIGINS: comma-separated UI origins.
- DJANGO_DEBUG: defaults to false. The supplied local .env example and evaluation.json set it to true for local evaluation.
- TIME_ZONE: defaults to Asia/Kolkata.

For hosted operation, use a persistent database and keep the secret key and demo passwords in the provider's private environment settings. Configure the CORS origin to match the deployed UI. No hosting provider or persistent database is configured from this workspace, so the API is not live yet.

## Hosted preview setup

This repository includes `render.yaml`, a Render Blueprint that connects this Django API to the public UI repository and a PostgreSQL database. [Open the Blueprint setup in Render](https://render.com/deploy?repo=https://github.com/ThePranav7/warehouse-management-api) to review and deploy the three services. The UI root URL is also the browser login page.

The Blueprint generates the Django secret and the three demo passwords as private service environment values; none are stored in GitHub. The usernames are `demo_admin`, `demo_auditor`, and `demo_technician`. Free Render Postgres expires 30 days after creation, so this setup is for a 30-day evaluation window; a longer-lived deployment needs a persistent database plan. Free web services can sleep when idle and take time to wake.

## Tests

Run the backend checks and tests with:

    python manage.py check
    python manage.py test

These commands use Django's isolated test database; they do not modify the configured warehouse database.

Verification on December 1, 2026: Django check passed, migration drift check passed, and all 5 backend tests passed. See the UI repository's TEST_RESULTS.md for the combined record.
