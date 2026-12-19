#!/usr/bin/env python3
"""Daily SQLite backup: consistent online snapshot, integrity check, gzip, retention.

Usage: python scripts/backup_db.py [--db data/orders.db] [--dest data/backups] [--keep 14]
Safe to run while the app is up (uses the SQLite online backup API, WAL-aware).
"""
from __future__ import annotations

import argparse
import gzip
import logging
import os
import shutil
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PREFIX = "orders-"
SUFFIX = ".db.gz"
log = logging.getLogger("backup")


def make_backup(db: Path, dest: Path, now: datetime | None = None) -> Path:
    if not db.is_file():
        raise FileNotFoundError(f"database not found: {db}")
    now = now or datetime.now(timezone.utc)
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / f"{PREFIX}{now:%Y%m%d-%H%M%S}{SUFFIX}"

    with tempfile.TemporaryDirectory(dir=dest, prefix=".tmp-") as tmp:
        snap = Path(tmp) / "snapshot.db"
        src = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=30)
        dst = sqlite3.connect(snap)
        try:
            src.backup(dst)
            if (res := dst.execute("PRAGMA integrity_check").fetchone()[0]) != "ok":
                raise RuntimeError(f"integrity check failed: {res}")
        finally:
            dst.close()
            src.close()

        partial = Path(tmp) / "out.gz"
        with snap.open("rb") as f_in, gzip.open(partial, "wb", compresslevel=6) as f_out:
            shutil.copyfileobj(f_in, f_out)
        os.chmod(partial, 0o600)
        os.replace(partial, target)  # same filesystem (tmp lives in dest): atomic publish
    return target


def prune(dest: Path, keep: int) -> list[Path]:
    old = sorted(dest.glob(f"{PREFIX}*{SUFFIX}"), reverse=True)[keep:]
    for p in old:
        p.unlink(missing_ok=True)
    return old


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=BASE_DIR / "data" / "orders.db")
    ap.add_argument("--dest", type=Path, default=BASE_DIR / "data" / "backups")
    ap.add_argument("--keep", type=int, default=14, help="number of newest backups to retain")
    a = ap.parse_args(argv)
    if a.keep < 1:
        ap.error("--keep must be >= 1")

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        out = make_backup(a.db, a.dest)
    except (OSError, sqlite3.Error, RuntimeError) as e:
        log.error("Backup failed: %s", e)
        return 1
    removed = prune(a.dest, a.keep)
    log.info("Backup written: %s (%d bytes), pruned %d old", out, out.stat().st_size, len(removed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
