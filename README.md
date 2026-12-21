# Mrvica — Custom Cake Order App

A production-minded order system for a small bakery: a single-page storefront plus a compact FastAPI backend. Customers choose a cake, date, weight and inscription, optionally attach a reference photo, and submit. The owner instantly receives a structured order in Telegram and/or Viber.

The business model is built into the design: an order is binding only after the advance payment, so a fake or abusive order costs the shop one message, not a cake. The engineering goal was to keep that cost low without an admin panel, a login system or any other attack surface to maintain.

## Highlights

- **Zero-build frontend** — one self-contained HTML page, Serbian/English toggle, graceful demo mode when the API is unavailable.
- **Server-authoritative pricing** — the catalog (`catalog.json`) is the single source of truth; client-side totals are ignored and recomputed on the server.
- **Layered abuse protection** — Cloudflare Turnstile, honeypot, per-IP rate limiting in the app and at the reverse proxy.
- **Hardened image uploads** — streaming size cap, format allowlist, decompression-bomb guard, full re-encode.
- **Never loses an order** — persisted to SQLite *before* notifying; a failed notification is recorded, not fatal.
- **Operationally complete** — Docker hardening, nginx config, verified daily SQLite backups via systemd timer, token-protected status endpoint.

## Screenshots

| Landing & catalog | Order form | Owner notification |
|---|---|---|
| ![Landing page](docs/screenshots/landing.png) | ![Order form](docs/screenshots/order-form.png) | ![Telegram message](docs/screenshots/telegram.png) |

## Architecture

```
 Browser (static/index.html)
      │  GET /api/config      → catalog, delivery fee, Turnstile sitekey
      │  POST /api/order      → multipart form + optional photo
      ▼
 nginx  ── TLS, HSTS, CSP, body-size limit, limit_req
      ▼
 FastAPI (app/main.py)  — single worker, non-root container
      ├─ rate limiter (sliding window, per IP)         app/security.py
      ├─ honeypot check → fake success for bots
      ├─ Turnstile verification (server-side)          app/security.py
      ├─ validation + sanitization, price recomputation
      ├─ photo pipeline (size cap → Pillow → JPEG)
      ├─ persist order (aiosqlite)                     app/db.py
      └─ notify Telegram / Viber (httpx, timeouts)     app/notify.py
```

**Request flow for `POST /api/order`:** rate limit → honeypot → Turnstile → field validation → price computation from the catalog → photo processing → database insert → notification. The order number is returned to the customer; the owner message includes totals, the advance amount and the reference photo (Telegram).

**Key design choices**

| Choice | Rationale |
|---|---|
| SQLite (WAL) | One small write-light service; zero ops overhead, trivially backed up with the online backup API. |
| Persist-then-notify | Notification channels are third-party and can fail; the order must not depend on them. |
| No admin panel | No auth surface to attack. The owner works from chat; a read-only status endpoint exists for their own tooling. |
| Catalog as JSON | Adapting the app to a new client is a data edit, not a code change. |
| Single worker | Keeps the in-memory limiter correct (see [Limitations](#limitations)). |

### Repository layout

```
app/            FastAPI app: main.py, config.py, db.py, notify.py, security.py
static/         index.html — the whole frontend
catalog.json    cakes and prices per kg (Serbian + English texts)
scripts/        backup_db.py — consistent SQLite snapshots
deploy/         nginx.conf, systemd backup service + timer
tests/          pytest suite (API, backup, i18n)
Dockerfile, docker-compose.yml, .env.example
```

## Security Decisions

**Abuse and bot resistance**
- Cloudflare Turnstile verified server-side; verification fails closed on network or parse errors.
- Per-IP sliding-window rate limit in the app (default 5 orders / 10 min) *plus* `limit_req` in nginx, so the app is protected even if one layer is misconfigured. The limiter prunes stale keys and caps memory.
- Honeypot field: bots receive a fake success response and nothing is sent, giving no signal to iterate on.

**Input handling**
- Prices, totals and the advance amount are always recomputed server-side from the catalog.
- Strict validation of every field, Unicode normalization, control and bidirectional override characters stripped (prevents spoofed or garbled messages in the owner's chat).
- Request body size enforced both in nginx and in an application middleware.

**Uploads**
- Size-capped streaming read (no unbounded buffering), format allowlist, decompression-bomb guard.
- Every image is fully decoded and re-encoded to JPEG, which drops EXIF metadata and any appended or polyglot payload.
- Uploaded files are never served publicly.

**Attack surface**
- No admin panel, no sessions, no user accounts.
- Optional `GET /api/orders/{no}/status` is disabled (404) unless `STATUS_TOKEN` is set; it uses a constant-time Bearer comparison, is rate limited (30 req/min per IP) and returns no customer data.

**Deployment hardening**
- Container runs as a non-root user with a read-only root filesystem, all Linux capabilities dropped, `no-new-privileges`, a memory limit, and is bound to `127.0.0.1` only.
- nginx sets HSTS, a restrictive CSP, `X-Frame-Options: DENY`, `nosniff`, a referrer policy and a permissions policy; server tokens are hidden.
- Secrets live in `.env` (not committed); `.env.example` documents every setting.

**Data safety**
- Daily backups use SQLite's online backup API (safe with WAL and a running app), are verified with `PRAGMA integrity_check`, written with mode `600`, and rotated. The archive also includes `data/uploads/`.

## Getting Started

Requirements: Python 3.11+ (developed on 3.13).

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # defaults work for local development
uvicorn app.main:app --reload
# open http://127.0.0.1:8000
```

With an empty `TURNSTILE_SECRET` verification is skipped (development only; a warning is logged). Leave notification tokens empty to run without Telegram/Viber.

### Configuration

All settings are environment variables (see `.env.example`):

| Variable | Purpose |
|---|---|
| `TURNSTILE_SITEKEY` / `TURNSTILE_SECRET` | Cloudflare Turnstile keys |
| `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | Telegram notifications (photo attached) |
| `VIBER_AUTH_TOKEN` / `VIBER_RECEIVER_ID` | Viber notifications |
| `STATUS_TOKEN` | Enables the read-only status endpoint |
| `DELIVERY_FEE`, `ADVANCE_RATIO`, `MIN_LEAD_DAYS` | Business rules |
| `RATE_LIMIT_COUNT`, `RATE_LIMIT_WINDOW_S` | App-level rate limit |

### Production deployment

```bash
cp .env.example .env                       # fill in tokens
mkdir -p data && sudo chown 10001:10001 data
docker compose up -d --build
sudo cp deploy/nginx.conf /etc/nginx/sites-available/mrvica
sudo ln -s /etc/nginx/sites-available/mrvica /etc/nginx/sites-enabled/
sudo certbot --nginx -d torte.example.rs && sudo nginx -t && sudo systemctl reload nginx
```

### Order status endpoint

```bash
curl -H "Authorization: Bearer $STATUS_TOKEN" https://torte.example.rs/api/orders/MR-261220-AB12/status
```

Returns `no, status, total, advance, created_at, notified` only.

### Backups

```bash
.venv/bin/python scripts/backup_db.py --keep 14
sudo systemctl enable --now mrvica-backup.timer   # daily at 03:30; see deploy/
```

Each run writes one `data/backups/orders-YYYYmmdd-HHMMSS.tar.gz` containing the SQLite snapshot (`orders.db`) and the whole `uploads/` folder (reference photos); the newest 14 archives are kept. To restore: stop the app, remove the stale `data/orders.db-wal` / `-shm`, run `tar -xzf data/backups/<file>.tar.gz -C data/`, start the app. Copy backups off the server as well. Archives from older versions (`orders-*.db.gz`, database only) are not rotated automatically; delete them by hand.

## Testing

```bash
pip install -r requirements.txt
pytest -q
```

The suite (26 tests) covers the order API (validation, server-side pricing, honeypot, rate limiting, image validation, body limit, status endpoint auth and rate limiting), the backup script (WAL-consistent snapshots, uploads included, retention, CLI errors) and the SR/EN dictionary consistency. Tests use a temporary data directory and do not touch external services.

## Limitations

- The rate limiter is in-memory: run a single worker, or move it to Redis before scaling horizontally.
- The owner message is Serbian by design; only the customer-facing UI is bilingual.
- Viber accepts images only by public URL, so Viber messages note that the photo is stored in `data/uploads/` instead of attaching it.

## Adapting for a New Client

Edit `catalog.json`, the shop name and texts in `static/index.html`, and `DELIVERY_FEE` / `ADVANCE_RATIO` in `.env`.
