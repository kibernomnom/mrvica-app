import json
from datetime import datetime, timezone
from pathlib import Path

import aiosqlite

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    no          TEXT NOT NULL UNIQUE,
    created_at  TEXT NOT NULL,
    ip          TEXT,
    total       INTEGER NOT NULL,
    advance     INTEGER NOT NULL,
    payload     TEXT NOT NULL,
    photo_path  TEXT,
    status      TEXT NOT NULL DEFAULT 'awaiting_advance',
    notified    INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_orders_created ON orders(created_at);
"""


class OrderStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._db: aiosqlite.Connection | None = None

    async def open(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._db = await aiosqlite.connect(self.path, timeout=10)
        await self._db.execute("PRAGMA journal_mode=WAL")
        await self._db.executescript(SCHEMA)
        await self._db.commit()

    async def close(self) -> None:
        if self._db:
            await self._db.close()

    async def insert(self, *, no: str, ip: str | None, total: int, advance: int,
                     payload: dict, photo_path: str | None) -> None:
        assert self._db
        await self._db.execute(
            "INSERT INTO orders (no, created_at, ip, total, advance, payload, photo_path) VALUES (?,?,?,?,?,?,?)",
            (no, datetime.now(timezone.utc).isoformat(), ip, total, advance,
             json.dumps(payload, ensure_ascii=False), photo_path),
        )
        await self._db.commit()

    async def mark_notified(self, no: str, ok: bool) -> None:
        assert self._db
        await self._db.execute("UPDATE orders SET notified=? WHERE no=?", (1 if ok else 0, no))
        await self._db.commit()

    async def get_status(self, no: str) -> dict | None:
        """Non-PII order summary for the status endpoint."""
        assert self._db
        async with self._db.execute(
            "SELECT no, status, total, advance, created_at, notified FROM orders WHERE no=?", (no,)
        ) as cur:
            row = await cur.fetchone()
        if not row:
            return None
        return {"no": row[0], "status": row[1], "total": row[2], "advance": row[3],
                "created_at": row[4], "notified": bool(row[5])}
