import asyncio
import io
import json
import logging
import hmac
import math
import re
import secrets
import unicodedata
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

import httpx
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps, UnidentifiedImageError

from .config import get_settings
from .db import OrderStore
from .notify import notify
from .security import SlidingWindowLimiter, verify_turnstile

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("mrvica")

s = get_settings()
TZ = ZoneInfo(s.timezone)
Image.MAX_IMAGE_PIXELS = 40_000_000

PHONE_RE = re.compile(r"^(\+381|0)6\d{7,8}$")
KG_STEPS = {x / 2 for x in range(2, 11)}  # 1.0 .. 5.0 step 0.5
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}


def load_catalog() -> dict[str, dict]:
    items = json.loads(s.catalog_path.read_text(encoding="utf-8"))
    return {i["id"]: i for i in items}


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.catalog = load_catalog()
    app.state.http = httpx.AsyncClient(timeout=s.http_timeout_s)
    app.state.store = OrderStore(s.data_dir / "orders.db")
    app.state.limiter = SlidingWindowLimiter(s.rate_limit_count, s.rate_limit_window_s)
    app.state.status_limiter = SlidingWindowLimiter(30, 60)
    (s.data_dir / "uploads").mkdir(parents=True, exist_ok=True)
    await app.state.store.open()
    log.info("Started with %d cakes in catalog", len(app.state.catalog))
    try:
        yield
    finally:
        await app.state.http.aclose()
        await app.state.store.close()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def body_limit(request: Request, call_next):
    cl = request.headers.get("content-length")
    if request.method == "POST" and (cl is None or not cl.isdigit() or int(cl) > s.max_body_mb * 1024 * 1024):
        return JSONResponse({"error": "Zahtev je prevelik."}, status_code=413)
    return await call_next(request)


def clean(value: str | None, max_len: int, multiline: bool = False) -> str:
    """Normalize, strip control characters, trim to length."""
    if not value:
        return ""
    value = unicodedata.normalize("NFC", value)
    allowed = {"\n"} if multiline else set()
    value = "".join(ch for ch in value if ch in allowed or unicodedata.category(ch)[0] != "C")
    value = re.sub(r"[ \t]+", " ", value).strip()
    return value[:max_len]


def human_date(d: date) -> str:
    return d.strftime("%d.%m.%Y.")


def fmt_rsd(n: int) -> str:
    return f"{n:,}".replace(",", ".") + " RSD"


def process_photo(raw: bytes) -> bytes:
    """Decode, verify and re-encode as JPEG. Drops EXIF/metadata and any trailing payload."""
    with Image.open(io.BytesIO(raw)) as probe:
        if probe.format not in ALLOWED_IMAGE_FORMATS:
            raise ValueError("format")
        probe.verify()
    with Image.open(io.BytesIO(raw)) as img:
        img = ImageOps.exif_transpose(img)
        img.thumbnail((2048, 2048))
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        out = io.BytesIO()
        img.save(out, "JPEG", quality=85, optimize=True)
        return out.getvalue()


async def read_limited(upload: UploadFile, limit: int) -> bytes | None:
    buf = bytearray()
    while chunk := await upload.read(64 * 1024):
        buf += chunk
        if len(buf) > limit:
            return None
    return bytes(buf)


@app.get("/api/config")
async def config(request: Request):
    return {
        "sitekey": s.turnstile_sitekey,
        "cakes": list(request.app.state.catalog.values()),
        "deliveryFee": s.delivery_fee,
        "advanceRatio": s.advance_ratio,
        "minLeadDays": s.min_lead_days,
        "maxDaysAhead": s.max_days_ahead,
        "openHour": s.open_hour,
        "closeHour": s.close_hour,
    }


@app.post("/api/order")
async def create_order(
    request: Request,
    cake: Annotated[str, Form()] = "",
    date_: Annotated[str, Form(alias="date")] = "",
    time_: Annotated[str, Form(alias="time")] = "",
    kg: Annotated[str, Form()] = "",
    name: Annotated[str, Form()] = "",
    phone: Annotated[str, Form()] = "",
    del_: Annotated[str, Form(alias="del")] = "pick",
    text: Annotated[str, Form()] = "",
    addr: Annotated[str, Form()] = "",
    note: Annotated[str, Form()] = "",
    website: Annotated[str, Form()] = "",  # honeypot
    turnstile: Annotated[str, Form(alias="cf-turnstile-response")] = "",
    photo: Annotated[UploadFile | None, File()] = None,
):
    st = request.app.state
    ip = request.client.host if request.client else None

    allowed, retry = st.limiter.hit(ip or "unknown")
    if not allowed:
        return JSONResponse({"error": "Previše porudžbina. Pokušajte kasnije."}, status_code=429,
                            headers={"Retry-After": str(retry)})

    if website:
        log.info("Honeypot triggered from %s", ip)
        return {"ok": True, "no": "MR-" + secrets.token_hex(3).upper(), "message": ""}

    if not await verify_turnstile(st.http, s.turnstile_secret, turnstile, ip):
        return JSONResponse({"error": "Provera nije uspela. Osvežite stranicu i pokušajte ponovo."}, status_code=403)

    errors: dict[str, str] = {}
    item = st.catalog.get(cake)
    if not item:
        errors["cake"] = "Izaberite tortu."

    try:
        kg_v = float(kg)
        if kg_v not in KG_STEPS:
            raise ValueError
    except ValueError:
        errors["kg"] = "Neispravna težina."
        kg_v = 0.0

    today = datetime.now(TZ).date()
    try:
        d = date.fromisoformat(date_)
        if not (today + timedelta(days=s.min_lead_days) <= d <= today + timedelta(days=s.max_days_ahead)):
            errors["date"] = f"Najkraći rok je {s.min_lead_days * 24} sati, najduži {s.max_days_ahead} dana."
    except ValueError:
        errors["date"] = "Izaberite datum."
        d = today

    m = re.fullmatch(r"(\d{2}):00", time_)
    if not m or not (s.open_hour <= int(m.group(1)) <= s.close_hour):
        errors["time"] = "Neispravno vreme."

    name_c = clean(name, 80)
    if len(name_c) < 2:
        errors["name"] = "Unesite ime."

    phone_c = re.sub(r"[\s\-/().]", "", phone)[:20]
    if not PHONE_RE.fullmatch(phone_c):
        errors["phone"] = "Unesite mobilni broj, npr. 064 123 4567."

    ship = del_ == "ship"
    addr_c = clean(addr, 200)
    if ship and len(addr_c) < 5:
        errors["addr"] = "Unesite adresu dostave."

    text_c = clean(text, 40)
    note_c = clean(note, 500, multiline=True)

    photo_bytes: bytes | None = None
    if photo is not None and photo.filename:
        raw = await read_limited(photo, s.max_photo_mb * 1024 * 1024)
        if raw is None:
            errors["photo"] = f"Slika je veća od {s.max_photo_mb} MB."
        elif raw:
            try:
                photo_bytes = await asyncio.to_thread(process_photo, raw)
            except (UnidentifiedImageError, ValueError, OSError, Image.DecompressionBombError):
                errors["photo"] = "Slika mora biti JPG, PNG ili WebP."

    if errors:
        return JSONResponse({"errors": errors}, status_code=422)

    total = math.ceil(item["p"] * kg_v) + (s.delivery_fee if ship else 0)
    advance = math.ceil(total * s.advance_ratio / 10) * 10
    no = f"MR-{datetime.now(TZ):%y%m%d}-{secrets.token_hex(2).upper()}"

    photo_path = None
    if photo_bytes:
        path = s.data_dir / "uploads" / f"{no}.jpg"
        await asyncio.to_thread(path.write_bytes, photo_bytes)
        photo_path = str(path.relative_to(s.data_dir))

    kg_h = f"{kg_v:g}".replace(".", ",")
    lines = [
        f"Nova porudžbina {no}",
        f"Torta: {item['n']}, {kg_h} kg",
        f"Datum: {human_date(d)} u {time_}",
        f"Natpis: {text_c or 'bez natpisa'}",
        f"Slika primera: {'priložena' if photo_bytes else 'nema'}",
        f"Preuzimanje: {'dostava, ' + addr_c if ship else 'lično u radnji'}",
        f"Kupac: {name_c}, {phone_c}",
        f"Napomena: {note_c}" if note_c else "",
        f"Ukupno: {fmt_rsd(total)}, avans {fmt_rsd(advance)}",
        "Status: čeka avans",
    ]
    message = "\n".join(x for x in lines if x)

    payload = {"cake": cake, "kg": kg_v, "date": d.isoformat(), "time": time_, "text": text_c,
               "ship": ship, "addr": addr_c, "name": name_c, "phone": phone_c, "note": note_c}
    await st.store.insert(no=no, ip=ip, total=total, advance=advance, payload=payload, photo_path=photo_path)

    delivered = await notify(st.http, s, message, photo_bytes)
    await st.store.mark_notified(no, delivered)
    if not delivered:
        log.error("Order %s saved but notification failed", no)

    return {"ok": True, "no": no, "total": total, "advance": advance, "message": message}


ORDER_NO_RE = re.compile(r"MR-\d{6}-[0-9A-F]{4}")


def _bearer(request: Request) -> str:
    auth = request.headers.get("authorization", "")
    scheme, _, token = auth.partition(" ")
    return token.strip() if scheme.lower() == "bearer" else ""


@app.get("/api/orders/{no}/status")
async def order_status(no: str, request: Request):
    """Read-only order status for the owner's tooling. No admin UI; guarded by a static bearer token."""
    st = request.app.state
    if not s.status_token:
        return JSONResponse({"error": "Not found."}, status_code=404)

    ip = request.client.host if request.client else "unknown"
    allowed, retry = st.status_limiter.hit(ip)
    if not allowed:
        return JSONResponse({"error": "Too many requests."}, status_code=429, headers={"Retry-After": str(retry)})

    if not hmac.compare_digest(_bearer(request).encode(), s.status_token.encode()):
        return JSONResponse({"error": "Unauthorized."}, status_code=401, headers={"WWW-Authenticate": "Bearer"})

    row = await st.store.get_status(no) if ORDER_NO_RE.fullmatch(no) else None
    if not row:
        return JSONResponse({"error": "Not found."}, status_code=404)
    return JSONResponse(row, headers={"Cache-Control": "no-store"})


@app.get("/healthz")
async def healthz():
    return {"ok": True}


@app.get("/")
async def index():
    return FileResponse(s.static_dir / "index.html")


app.mount("/static", StaticFiles(directory=s.static_dir), name="static")
