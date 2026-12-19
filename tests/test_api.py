import io
from datetime import date, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import main
from app.config import get_settings

calls: list[httpx.Request] = []


def tg_handler(request: httpx.Request) -> httpx.Response:
    calls.append(request)
    if "turnstile" in request.url.host or "challenges" in request.url.host:
        return httpx.Response(200, json={"success": b"good" in request.content})
    return httpx.Response(200, json={"ok": True, "result": {}})


@pytest.fixture()
def client(tmp_path, monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "data_dir", tmp_path)
    monkeypatch.setattr(s, "telegram_bot_token", "123:abc")
    monkeypatch.setattr(s, "telegram_chat_id", "-100")
    monkeypatch.setattr(s, "turnstile_secret", "secret")
    calls.clear()
    with TestClient(main.app) as c:
        main.app.state.http = httpx.AsyncClient(transport=httpx.MockTransport(tg_handler))
        yield c


def jpeg(w=400, h=300, extra=b"") -> bytes:
    b = io.BytesIO()
    Image.new("RGB", (w, h), (200, 50, 90)).save(b, "JPEG")
    return b.getvalue() + extra


def form(**over):
    d = {"cake": "pistac", "date": (date.today() + timedelta(days=3)).isoformat(), "time": "10:00",
         "kg": "2", "name": "Ana Petrović", "phone": "064 123 4567", "del": "pick",
         "text": "Srećan rođendan", "cf-turnstile-response": "good"}
    d.update(over)
    return d


def test_config(client):
    r = client.get("/api/config")
    assert r.status_code == 200 and len(r.json()["cakes"]) == 6


def test_order_ok_with_photo(client):
    r = client.post("/api/order", data=form(), files={"photo": ("a.jpg", jpeg(extra=b"<?php evil ?>"), "image/jpeg")})
    j = r.json()
    assert r.status_code == 200, j
    assert j["total"] == 8400 and j["advance"] == 2520
    assert "Pistać, 2 kg" in j["message"]
    sent = [c for c in calls if "telegram" in c.url.host]
    assert sent and sent[0].url.path.endswith("/sendPhoto")
    assert b"evil" not in sent[0].content  # re-encoded, trailing payload dropped


def test_server_side_price_and_delivery(client):
    r = client.post("/api/order", data=form(kg="1.5", cake="medovik", **{"del": "ship"}, addr="Bulevar 1, stan 3"))
    assert r.json()["total"] == 3200 * 1.5 + 500


def test_validation(client):
    r = client.post("/api/order", data=form(date=date.today().isoformat(), phone="123", cake="x", kg="7", time="03:00", name=""))
    e = r.json()["errors"]
    assert r.status_code == 422 and set(e) >= {"date", "phone", "cake", "kg", "time"}


def test_ship_requires_address(client):
    r = client.post("/api/order", data=form(**{"del": "ship"}))
    assert r.status_code == 422 and "addr" in r.json()["errors"]


def test_bad_image(client):
    r = client.post("/api/order", data=form(), files={"photo": ("a.jpg", b"<?php system($_GET[1]); ?>", "image/jpeg")})
    assert r.status_code == 422 and "photo" in r.json()["errors"]


def test_turnstile_reject(client):
    r = client.post("/api/order", data=form(**{"cf-turnstile-response": "bad"}))
    assert r.status_code == 403


def test_honeypot_silent(client):
    r = client.post("/api/order", data=form(website="http://spam"))
    assert r.status_code == 200 and not [c for c in calls if "telegram" in c.url.host]


def test_control_chars_stripped(client):
    r = client.post("/api/order", data=form(name="Ana\x00\x1b[31m Petrović", text="Hi\u202eevil"))
    assert "\x00" not in r.json()["message"] and "\u202e" not in r.json()["message"]


def test_rate_limit(client):
    codes = [client.post("/api/order", data=form()).status_code for _ in range(7)]
    assert codes[:5] == [200] * 5 and codes[5] == 429


def test_body_limit(client):
    big = b"x" * (7 * 1024 * 1024)
    r = client.post("/api/order", data=form(), files={"photo": ("a.jpg", big, "image/jpeg")})
    assert r.status_code == 413


def _place(client) -> str:
    return client.post("/api/order", data=form()).json()["no"]


def test_status_disabled_without_token(client):
    no = _place(client)
    assert client.get(f"/api/orders/{no}/status").status_code == 404


def test_status_auth_and_payload(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "status_token", "s3cret-token")
    no = _place(client)
    url = f"/api/orders/{no}/status"
    assert client.get(url).status_code == 401
    assert client.get(url, headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert client.get(url, headers={"Authorization": "Basic s3cret-token"}).status_code == 401
    r = client.get(url, headers={"Authorization": "Bearer s3cret-token"})
    j = r.json()
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    assert j["no"] == no and j["status"] == "awaiting_advance" and j["notified"] is True
    assert j["total"] == 8400 and j["advance"] == 2520
    assert "phone" not in j and "name" not in j  # no PII


def test_status_unknown_and_malformed(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "status_token", "s3cret-token")
    h = {"Authorization": "Bearer s3cret-token"}
    assert client.get("/api/orders/MR-000000-0000/status", headers=h).status_code == 404
    assert client.get("/api/orders/%27%20OR%201=1--/status", headers=h).status_code == 404


def test_status_rate_limited(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "status_token", "s3cret-token")
    codes = [client.get("/api/orders/MR-000000-0000/status").status_code for _ in range(32)]
    assert codes[:30] == [401] * 30 and codes[30] == 429
