# Mrvica — custom cake order page

Single-page order form for a small bakery plus a minimal FastAPI backend.
Customers pick a cake, date, weight, inscription and optional reference photo; the owner
receives a structured order in Telegram and/or Viber. An order is binding only after the
advance payment, so fake orders cost the shop one message, not a cake.

## Stack
- `static/index.html` — self-contained page (no build step). Falls back to demo mode when `/api/config` is unavailable.
- `app/` — FastAPI, aiosqlite, httpx, Pillow.
- `catalog.json` — cakes and prices per kg (`n_en`/`d_en` = English texts); single source of truth for page and server.
- Serbian/English toggle (SR/EN) in the header; choice is remembered in localStorage, default follows the browser language. Dictionary lives in `static/index.html` (`I18N`); the order message sent to the owner stays Serbian.

## Security
- Cloudflare Turnstile on submit, verified server-side.
- Per-IP sliding-window rate limit in the app (5 / 10 min) + `limit_req` in nginx.
- Honeypot field; bots get a fake success and nothing is sent.
- All prices recomputed server-side; client totals are ignored.
- Strict input validation, Unicode normalization, control/bidi characters stripped.
- Uploads: size-capped streaming read, format allowlist, decompression-bomb guard,
  full re-encode to JPEG (drops EXIF and any appended payload). Files are never served publicly.
- No admin panel, no auth surface. Orders are persisted to SQLite before notifying, so a failed
  notification never loses an order.
- Container: non-root, read-only rootfs, all capabilities dropped, bound to localhost.
- nginx: HSTS, CSP, frame-deny, body size limit.

## Run locally
```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
# http://127.0.0.1:8000
pytest -q
```

## Deploy (VPS)
```bash
cp .env.example .env            # fill tokens
mkdir -p data && sudo chown 10001:10001 data
docker compose up -d --build
sudo cp deploy/nginx.conf /etc/nginx/sites-available/mrvica
sudo ln -s /etc/nginx/sites-available/mrvica /etc/nginx/sites-enabled/
sudo certbot --nginx -d torte.example.rs && sudo nginx -t && sudo systemctl reload nginx
```

## Order status endpoint
No admin panel; instead a read-only endpoint for the owner's own tooling. Set `STATUS_TOKEN` in `.env` (empty = disabled, returns 404):
```bash
curl -H "Authorization: Bearer $STATUS_TOKEN" https://torte.example.rs/api/orders/MR-261220-AB12/status
```
Returns `no, status, total, advance, created_at, notified` only (no customer data). Constant-time token check, 30 req/min per IP.

## Backups
`scripts/backup_db.py` takes a consistent online snapshot of `data/orders.db` (SQLite backup API, safe with WAL and a running app), verifies it with `PRAGMA integrity_check`, gzips it to `data/backups/orders-YYYYmmdd-HHMMSS.db.gz` (mode 600) and keeps the newest 14.
```bash
.venv/bin/python scripts/backup_db.py --keep 14
# daily via systemd (03:30): copy deploy/mrvica-backup.{service,timer} to /etc/systemd/system/ (adjust paths), then
sudo systemctl enable --now mrvica-backup.timer
# or cron: 30 3 * * * cd /opt/mrvica && .venv/bin/python scripts/backup_db.py
```
Restore: stop the app, `gunzip -c data/backups/<file>.db.gz > data/orders.db`, remove stale `orders.db-wal`/`-shm`, start the app. Copy `data/backups/` off the server too (rsync/rclone); uploads in `data/uploads/` are not included.

## Notifications
- **Telegram**: create a bot with @BotFather, add it to the owner's chat, set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`. Reference photos are attached.
- **Viber**: create a bot (Viber Partner / Bot API), the owner subscribes to it, set `VIBER_AUTH_TOKEN` and `VIBER_RECEIVER_ID`. Viber accepts images only by public URL, so the message notes that a photo is stored in `data/uploads/`.

## Adapting for a new client
Edit `catalog.json`, shop name and texts in `static/index.html`, `DELIVERY_FEE` / `ADVANCE_RATIO` in `.env`.

## Limits
The rate limiter is in-memory: run a single worker, or move it to Redis before scaling out.
