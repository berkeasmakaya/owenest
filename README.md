# OweNest

Track shared debts with flatmates and friends (rent, bills, trips), plus a private income/expense ledger. Installable as a PWA.

## Stack

| Layer | Tech |
|---|---|
| `owenest-app` | Python 3.14, Django 5.2 LTS, Django REST Framework, PostgreSQL 18 |
| `owenest-web` | Node 26 LTS, Vue 3.5, Vite 8, Tailwind CSS 4, Pinia, vite-plugin-pwa |
| `owenest-infra` | Docker Compose, nginx 1.30 (stable), Redis 8, Celery 5.7 worker and beat |

## Setup

One database (`owenest` in Docker Postgres) and one env file (`owenest-infra/.env`) serve both Docker and local development.

```bash
cd owenest-infra
cp .env.example .env   # fill in secrets
docker compose -f docker-compose.yml -f compose.dev.yml up -d --build
```

The app runs on http://localhost. `compose.dev.yml` also exposes Postgres on `127.0.0.1:5432`, so local tools can use the same database.

Optional hot-reload development:

```bash
cd owenest-app && uv sync && uv run python manage.py runserver   # :8000
cd owenest-web && npm install && npm run dev                     # :5173
```

Tests: `cd owenest-app && uv run python manage.py test`

In production, run without `compose.dev.yml` and add TLS before going public.

## Services

| Container | Role |
|---|---|
| `web` | nginx: static app, security headers, rate limits, proxy to the API |
| `app` | Django API (gunicorn); runs migrations on start |
| `worker` | Celery worker: notification delivery, recurring expenses, reminders |
| `scheduler` | Celery beat: daily recurring expenses (06:00), weekly debt reminders (Monday 10:00) |
| `db` | PostgreSQL 18 |
| `redis` | Cache (db 0) and Celery broker (db 1) |

## Concepts

- **Nest**: a shared group, either a home or an event. Members join with an invite code.
- **Expense**: paid by one member, split equally or by custom amounts.
- **Settlement**: a real payment that reduces debt.
- **Balances**: per-member net plus a simplified list of who pays whom.
- **Ledger**: private income/expense records per user, with budgets and your share of group expenses.
- **Recurring expense**: a template added automatically every month on a chosen day (1-28).
- **Notifications**: in-app notification center with per-topic preferences; push delivery plugs in as a channel.
