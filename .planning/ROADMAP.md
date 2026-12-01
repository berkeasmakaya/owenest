# OweNest Roadmap

Status: Phase 0-6 done (2026-12-02). Next: Phase 7, production.

## Goals

1. Money math is always correct: every split adds up to the cent, every balance nets to zero.
2. No data leaks: a user only ever sees nests they belong to and their own ledger.
3. Secure by default from day one, not bolted on before launch.
4. Fast on a cheap VPS and on a mid-range phone.
5. Distinct mobile and desktop experiences, both polished.

## Architecture

**Modular monolith + worker services**, not microservices.

| Container | Role |
|---|---|
| `web` | nginx: TLS, static files, security headers, rate limits, proxy |
| `api` | Django + DRF (gunicorn), the only service touching Postgres |
| `worker` | Celery: notifications, recurring expenses, emails |
| `scheduler` | Celery beat: monthly rent, reminders |
| `db` | PostgreSQL 18 |
| `redis` | Celery broker, cache, rate-limit counters |

Why not microservices: the domains share one transactional invariant (an expense, its shares and
balances must change atomically). Splitting them across services adds network calls, distributed
transactions, more attack surface and more ops for a small user base. Domains stay isolated as
Django apps with service-layer boundaries, so one can be extracted later if real load demands it.

### Backend domains (`owenest-app/apps/`)

| App | Owns |
|---|---|
| `accounts` | users, profile, IBAN (with mod-97 check), sessions, 2FA (later) |
| `nests` | nests, memberships, roles, invite links |
| `expenses` | expenses, items, payers, shares, settlements, split engine |
| `balances` | balance computation, debt simplification, caching |
| `ledger` | personal income/expense, categories, budgets |
| `activity` | append-only audit log of money changes |
| `notifications` | web push, email, reminders |

Rule: views stay thin; business logic lives in `services.py`, queries in `selectors.py`.

## Money and split engine

- Amounts stored as integer minor units (`amount_minor`, kuruş/cent) plus a currency per nest. No floats anywhere.
- One allocation function: `allocate(total_minor, weights) -> {user: minor}` using largest-remainder rounding with a deterministic tie-break. Every method reduces to it.
- Split methods:
  - `equal`: weight 1 per participant
  - `exact`: amounts given; must sum to total
  - `percent`: weights = percentages; must sum to 100
  - `shares`: weights = units (e.g. 2 nights vs 3 nights)
  - `itemized`: line items, each with its own participants and split; total = sum of items
- Multiple payers per expense: `payers` must sum to total.
- Invariants enforced in one transaction: `sum(shares) == sum(payers) == total`, and for a nest `sum(net) == 0`.
- Settlements support partial payments; only the payer or the receiver may record one.
- Debt simplification: greedy min-cash-flow on integer minor units; result verified to settle every net exactly.
- Tests: unit tests per method plus property-based tests (Hypothesis) over random splits.

## API

- Versioned under `/api/v1/`, OpenAPI schema via drf-spectacular, generated docs in dev only.
- One error shape: `{"error": {"code", "message", "fields"}}`.
- Cursor pagination on all lists.
- `Idempotency-Key` header on money-creating POSTs (no double expense on a double tap).
- Optimistic concurrency on expense edits (`version` field, 409 on conflict).
- Responses never include emails or IBANs of non-members; serializers are per audience.

## Security baseline (OWASP ASVS L2 as checklist)

- Auth: HttpOnly + Secure + SameSite=Lax session cookie, CSRF, Argon2 hashing, login throttling and lockout, optional TOTP 2FA.
- Authorization: every queryset scoped by membership in one place; IDOR tests for every endpoint.
- Input: strict serializers, length limits, IBAN checksum, decimal bounds.
- Transport: TLS only, HSTS, CSP, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, no server tokens.
- Rate limits at nginx (per IP) and DRF (per user and per endpoint scope).
- Admin: secret path from env, staff-only, 2FA, optional IP allowlist.
- Secrets in env/Docker secrets, never in images or git; `.env` guarded.
- Containers: non-root, read-only root FS where possible, minimal images, pinned versions.
- Supply chain: `pip-audit`, `npm audit`, Dependabot, Trivy image scan, ruff + bandit in CI.
- Privacy: logs without PII or IBANs, data export and account deletion.
- Audit log of every money change (who, when, before/after).

## Performance

- Balance reads are aggregate queries (O(members)), cached in Redis per nest, invalidated on write.
- `select_related`/`prefetch_related` everywhere; query-count assertions in tests.
- DB indexes on `(nest, date)`, share/payer `user`, settlement `nest`.
- gzip/brotli and immutable caching for hashed assets; route-level code splitting.
- Targets: API p95 < 150 ms, Lighthouse mobile performance >= 90, LCP < 2.5 s on 4G.

## Frontend

- Product and design records via impeccable (`PRODUCT.md`, `DESIGN.md`) before UI work.
- Mobile: app shell, bottom navigation, bottom sheets, thumb-reach actions, balance-first home.
- Desktop: sidebar + multi-pane workspace, tables, keyboard shortcuts, side drawers.
- Shared design tokens, light and dark themes, WCAG 2.2 AA.
- Expense composer supporting all five split methods with live per-person preview.
- Settle-up: IBAN copy, amount copy, share sheet, partial payment.
- PWA: installable, offline read cache, web push.
- Tests: Vitest for logic, Playwright e2e plus screenshots at 390 px and 1440 px.

## Deployment

- Environments: local (compose + dev override), staging, production.
- CI (GitHub Actions): lint, tests, audits, build images, Trivy scan, push to GHCR.
- CD: SSH deploy to a VPS, run migrations, health-checked restart.
- TLS via Let's Encrypt (certbot) on nginx.
- Daily encrypted `pg_dump` backups off-site, monthly restore drill.
- Monitoring: container health checks, uptime check, error tracking (Sentry EU, optional).

## Phases

Each phase ships working, tested software and ends with a short review.

| # | Phase | Delivers |
|---|---|---|
| 0 | Foundation | API v1, error format, OpenAPI, settings split, security baseline, CI pipeline, ruff/bandit/audits |
| 1 | Split engine | minor-unit money, five split methods, multi-payer, items, settlements, audit log, Hypothesis tests |
| 2 | Design system | PRODUCT.md, DESIGN.md, tokens, fonts, mobile and desktop shells, auth screens |
| 3 | Groups and expenses UI | nest screens, expense composer, expense detail, settle-up, invite links/QR |
| 4 | Personal ledger | transactions, categories, budgets, charts, own group shares in the ledger |
| 5 | Background services | Celery worker + beat on Redis, recurring expenses (monthly rent), debt reminders, in-app notification center, notification preferences |
| 6 | Firebase push | FCM web push to installed PWA and browsers: device tokens, opt-in UX, per-event pushes (new expense, payment, reminder), token cleanup, CSP and privacy review |
| 7 | Production | prod compose, TLS, nginx hardening, backups, CI/CD, staging, security review |
| 8 | Polish | accessibility and performance audits, offline mode, contrast scan in CI, final UX pass |

### Phase 6 notes (Firebase)

- Owner request (2026-12-01): push notifications via Firebase Cloud Messaging, as its own phase.
- Phase 5 builds the notification model and delivery queue; Phase 6 adds FCM as a delivery channel, so in-app notifications work without Firebase.
- Owner provides: a Firebase project, the web app config (public), a Web Push VAPID key (public) and a service account JSON (secret, server only, never in git).
- Server sends through the FCM HTTP v1 API with `google-auth` from the Celery worker (lighter than `firebase-admin`); invalid tokens are removed on send errors.
- Frontend: only `@firebase/app` and `@firebase/messaging`, bundled and lazy-loaded (the `firebase` umbrella package pulls Firestore and vulnerable gRPC); push handled in our own injectManifest service worker.
- Done 2026-12-02: verified FCM auth and delivery (200) to a registered Chrome device; in-app install guide per platform.
- CSP `connect-src` gains only the FCM and Firebase Installations endpoints.
- iOS: web push works only for the PWA added to the home screen (iOS 16.4+); the UI explains this.
- Payloads carry no amounts or IBANs; the app shows details after opening.

### Phase 7 plan (production)

Work that needs nothing from the owner comes first:

1. `compose.prod.yml`: images from GHCR, no dev ports, resource limits, log rotation.
2. TLS: nginx on 443 with Let's Encrypt (certbot webroot, auto renew), HTTP to HTTPS redirect, HSTS, `HTTPS=True`.
3. CI/CD: build and scan images, push to GHCR on `main`; deploy job over SSH runs migrations and a health-checked restart; rollback by previous image tag.
4. Backups: nightly `pg_dump`, encrypted with `age`, copied off-site, 14 daily + 6 monthly kept; restore script and a tested restore drill.
5. Server hardening runbook: non-root deploy user, SSH keys only, ufw (22/80/443), unattended security upgrades, fail2ban, Docker log limits.
6. Staging: same VPS, separate compose project and subdomain, own database.
7. Monitoring: container health checks, an external uptime check, optional Sentry EU.
8. Security review before launch: headers, CSP, cookies, rate limits, admin path, secrets handling.

Owner decisions needed: VPS provider and region, domain name, off-site backup storage, uptime check service.

Owner's server (2026-12-02): Ubuntu 24.04, Docker 29.9 + Compose 5.7, host nginx + certbot already serving static sites behind Cloudflare. OweNest runs on 127.0.0.1:8081 behind host nginx. The owner deploys by hand, step by step, starting with an empty database.

Deferred to the end of Phase 7 (owner wants to discuss server security first):
- ufw: the `Nginx Full ALLOW Anywhere` rule cancels the Cloudflare-only 80/443 rules; remove once every site is proxied.
- SSH: password and root password login are effectively on (50-cloud-init.conf wins); verify key login, then key-only.
- Host nginx: restore the client IP from `CF-Connecting-IP` for Cloudflare ranges, or rate limits see Cloudflare IPs.

## Decisions (2026-11-30)

| Topic | Decision | Consequence |
|---|---|---|
| Audience | Public sign-up, mostly used by a close circle | Abuse controls from Phase 0: rate limits, throttled sign-up and join |
| Currency | One currency per nest | Balances never mix currencies; ledger totals grouped by currency |
| Edit rights | Expense creator and nest owner | Membership has a role; checks live in one permissions module |
| Hosting | Cheap VPS | Single-host Docker Compose, Phase 6 targets it |
| Email | Later | Password reset and verification deferred; design keeps a slot for it |
