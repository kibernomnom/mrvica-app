import logging
import time
from collections import deque

import httpx

log = logging.getLogger(__name__)

TURNSTILE_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


class SlidingWindowLimiter:
    """In-memory per-key limiter. Fine for a single worker; use Redis for multi-instance."""

    def __init__(self, limit: int, window_s: int, max_keys: int = 50_000) -> None:
        self.limit = limit
        self.window = window_s
        self.max_keys = max_keys
        self._hits: dict[str, deque[float]] = {}

    def _prune(self, now: float) -> None:
        cutoff = now - self.window
        for key in [k for k, q in self._hits.items() if not q or q[-1] < cutoff]:
            del self._hits[key]

    def hit(self, key: str) -> tuple[bool, int]:
        """Register a hit. Returns (allowed, retry_after_seconds)."""
        now = time.monotonic()
        if len(self._hits) > self.max_keys:
            self._prune(now)
        q = self._hits.setdefault(key, deque())
        cutoff = now - self.window
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= self.limit:
            return False, int(q[0] + self.window - now) + 1
        q.append(now)
        return True, 0


async def verify_turnstile(client: httpx.AsyncClient, secret: str, token: str, ip: str | None) -> bool:
    if not secret:
        log.warning("Turnstile secret not set: verification skipped")
        return True
    if not token or len(token) > 2048:
        return False
    data = {"secret": secret, "response": token}
    if ip:
        data["remoteip"] = ip
    try:
        r = await client.post(TURNSTILE_URL, data=data)
        r.raise_for_status()
        return bool(r.json().get("success"))
    except (httpx.HTTPError, ValueError) as e:
        log.error("Turnstile verification failed: %s", e)
        return False
