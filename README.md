# OweNest

Track shared debts with flatmates and friends (rent, bills, trips), plus a private income/expense ledger. Installable as a PWA.

## Stack

| Layer | Tech |
|---|---|
| `owenest-app` | Python 3.14, Django 5.2 LTS, Django REST Framework, PostgreSQL 18 |
| `owenest-web` | Node 26 LTS, Vue 3.5, Vite 8, Tailwind CSS 4, Pinia, vite-plugin-pwa |
| `owenest-infra` | Docker Compose, nginx 1.30 (stable) |

## Local development

```bash
# Backend (http://127.0.0.1:8000)
cd owenest-app
cp .env.example .env   # set SECRET_KEY, DEBUG=True, remove DATABASE_URL for SQLite
uv sync
uv run python manage.py migrate
uv run python manage.py runserver

# Frontend (http://localhost:5173, proxies /api to Django)
cd owenest-web
npm install
npm run dev
```

Tests: `cd owenest-app && uv run python manage.py test`

## Docker

```bash
cd owenest-infra
cp .env.example .env   # fill in secrets
docker compose up -d --build
```

The app is served on port 80. Add TLS (e.g. certbot or a TLS-terminating proxy) before going public.

## Concepts

- **Nest**: a shared group, either a home or an event. Members join with an invite code.
- **Expense**: paid by one member, split equally or by custom amounts.
- **Settlement**: a real payment that reduces debt.
- **Balances**: per-member net plus a simplified list of who pays whom.
- **Ledger**: private income/expense records per user.
