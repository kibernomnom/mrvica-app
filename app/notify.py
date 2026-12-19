import logging

import httpx

from .config import Settings

log = logging.getLogger(__name__)

TG_CAPTION_LIMIT = 1024
VIBER_SEND_URL = "https://chatapi.viber.com/pa/send_message"


async def _telegram(client: httpx.AsyncClient, s: Settings, text: str, photo: bytes | None) -> bool:
    base = f"https://api.telegram.org/bot{s.telegram_bot_token}"
    try:
        if photo and len(text) <= TG_CAPTION_LIMIT:
            r = await client.post(
                f"{base}/sendPhoto",
                data={"chat_id": s.telegram_chat_id, "caption": text},
                files={"photo": ("primer.jpg", photo, "image/jpeg")},
            )
        else:
            r = await client.post(f"{base}/sendMessage", json={"chat_id": s.telegram_chat_id, "text": text})
            if r.is_success and photo:
                await client.post(
                    f"{base}/sendPhoto",
                    data={"chat_id": s.telegram_chat_id},
                    files={"photo": ("primer.jpg", photo, "image/jpeg")},
                )
        ok = r.is_success and r.json().get("ok") is True
        if not ok:
            log.error("Telegram error %s: %s", r.status_code, r.text[:300])
        return ok
    except (httpx.HTTPError, ValueError) as e:
        log.error("Telegram request failed: %s", e)
        return False


async def _viber(client: httpx.AsyncClient, s: Settings, text: str, has_photo: bool) -> bool:
    # Viber Bot API sends images only by public URL; the photo is referenced in text instead.
    if has_photo:
        text += "\n(Slika primera sačuvana uz porudžbinu.)"
    try:
        r = await client.post(
            VIBER_SEND_URL,
            headers={"X-Viber-Auth-Token": s.viber_auth_token},
            json={
                "receiver": s.viber_receiver_id,
                "min_api_version": 1,
                "sender": {"name": s.shop_name[:28]},
                "type": "text",
                "text": text[:7000],
            },
        )
        ok = r.is_success and r.json().get("status") == 0
        if not ok:
            log.error("Viber error %s: %s", r.status_code, r.text[:300])
        return ok
    except (httpx.HTTPError, ValueError) as e:
        log.error("Viber request failed: %s", e)
        return False


async def notify(client: httpx.AsyncClient, s: Settings, text: str, photo: bytes | None) -> bool:
    """Send to every configured channel. True if at least one delivered."""
    results: list[bool] = []
    if s.telegram_bot_token and s.telegram_chat_id:
        results.append(await _telegram(client, s, text, photo))
    if s.viber_auth_token and s.viber_receiver_id:
        results.append(await _viber(client, s, text, photo is not None))
    if not results:
        log.warning("No notification channel configured")
    return any(results)
