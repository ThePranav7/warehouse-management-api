# Warehouse Management API

Django REST Framework API for the Warehouse Management System.

- Frontend repository: https://github.com/ThePranav7/warehouse-management-ui
- API repository: https://github.com/ThePranav7/warehouse-management-api
- Hosted UI and browser login: https://warehouse-management-ui.onrender.com
- Hosted API base: https://warehouse-management-api-bk71.onrender.com
- API health check: https://warehouse-management-api-bk71.onrender.com/health/

The public health endpoint has been verified and returns {"status": "ok"}. Free Render services may sleep while idle, and the free PostgreSQL database expires after 30 days. Demo passwords and the Django secret stay private in Render settings.

## Local setup

Requirements: Python 3.10 or newer. SQLite is used for local evaluation; set DATABASE_URL to use a hosted relational database.

In PowerShell, from this repository:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate --noinput
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000 --noreload
```

Set your own local EVAL_*_PASSWORD values in .env before running seed_demo. Each password must be 12–128 characters with no spaces. There are no default passwords. The UI's local .env needs the same values for the Playwright demo accounts.

seed_demo creates or updates the three accounts, all 25 warehouse locations, the SH-01 shuttle, six sample history dates, and today's current occupancy. It is safe to run repeatedly and does not reset pallet positions or remove other users.

Default usernames are demo_admin, demo_auditor, and demo_technician. EVAL_*_USERNAME can override them.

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

- SQLITE_PATH: local SQLite file path; defaults to db.sqlite3 next to manage.py.
- DATABASE_URL: optional PostgreSQL or other supported database URL; takes precedence over SQLite.
- DJANGO_SECRET_KEY: required when DJANGO_DEBUG=false.
- DJANGO_ALLOWED_HOSTS: comma-separated host names.
- CORS_ALLOWED_ORIGINS: comma-separated UI origins.
- DJANGO_DEBUG: defaults to false. The local .env example and evaluation.json enable it for local evaluation.
- TIME_ZONE: defaults to Asia/Kolkata.

For hosted operation, use a persistent database and keep the secret key and demo passwords in the provider's private settings. Set the CORS origin to the deployed UI. The current Render service uses the linked live endpoints above.

## Render deployment

This repository includes render.yaml, which defines the Django API, React UI, and PostgreSQL database. The live deployment links are listed at the top of this README. The Blueprint generates the secret and demo passwords in private service environment values; none are included in GitHub.

Free Render Postgres expires 30 days after creation. Use a persistent database plan for a longer-lived deployment. Free web services can sleep while idle and take time to wake.

## Tests

```powershell
python manage.py check
python manage.py test
```

Django check, migration consistency, and all 5 backend tests passed on December 1, 2026. See the UI repository's TEST_RESULTS.md for the combined verification record.

Deployed revisions: UI 8944c8cf9d5e69518bee7f83c5b1ac4ce1dd7c03; API 48c9891730e170f3e087de99e41db40350cffc8f.
