#!/usr/bin/env python3
"""Daily backup: consistent SQLite snapshot + uploads folder in one .tar.gz, with retention.

Usage: python scripts/backup_db.py [--db data/orders.db] [--uploads data/uploads]
                                   [--dest data/backups] [--keep 14]
Archive layout: orders.db and uploads/... (extract with `tar -xzf <file> -C data/`).
Safe to run while the app is up (uses the SQLite online backup API, WAL-aware).
"""
from __future__ import annotations

import argparse
import logging
import os
import tarfile
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PREFIX = "orders-"
SUFFIX = ".tar.gz"
log = logging.getLogger("backup")


def make_backup(db: Path, dest: Path, uploads: Path | None = None, now: datetime | None = None) -> Path:
    if not db.is_file():
        raise FileNotFoundError(f"database not found: {db}")
    now = now or datetime.now(timezone.utc)
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / f"{PREFIX}{now:%Y%m%d-%H%M%S}{SUFFIX}"

    with tempfile.TemporaryDirectory(dir=dest, prefix=".tmp-") as tmp:
        snap = Path(tmp) / "orders.db"
        src = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=30)
        dst = sqlite3.connect(snap)
        try:
            src.backup(dst)
            if (res := dst.execute("PRAGMA integrity_check").fetchone()[0]) != "ok":
                raise RuntimeError(f"integrity check failed: {res}")
        finally:
            dst.close()
            src.close()

        partial = Path(tmp) / "out.tar.gz"
        with tarfile.open(partial, "w:gz", compresslevel=6) as tar:
            tar.add(snap, arcname="orders.db")
            _add_uploads(tar, uploads)
        os.chmod(partial, 0o600)
        os.replace(partial, target)  # same filesystem (tmp lives in dest): atomic publish
    return target


def _add_uploads(tar: tarfile.TarFile, uploads: Path | None) -> None:
    if uploads is None or not uploads.is_dir():
        log.warning("Uploads directory not found, archive contains the database only: %s", uploads)
        return
    tar.add(uploads, arcname="uploads", recursive=False)
    for p in sorted(uploads.rglob("*")):
        if p.is_symlink():  # never follow links out of the uploads tree
            continue
        try:
            tar.add(p, arcname=f"uploads/{p.relative_to(uploads).as_posix()}", recursive=False)
        except FileNotFoundError:  # file removed while the app is running
            log.warning("Skipped vanished file: %s", p)


def prune(dest: Path, keep: int) -> list[Path]:
    old = sorted(dest.glob(f"{PREFIX}*{SUFFIX}"), reverse=True)[keep:]
    for p in old:
        p.unlink(missing_ok=True)
    return old


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=BASE_DIR / "data" / "orders.db")
    ap.add_argument("--uploads", type=Path, default=BASE_DIR / "data" / "uploads")
    ap.add_argument("--dest", type=Path, default=BASE_DIR / "data" / "backups")
    ap.add_argument("--keep", type=int, default=14, help="number of newest backups to retain")
    a = ap.parse_args(argv)
    if a.keep < 1:
        ap.error("--keep must be >= 1")

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        out = make_backup(a.db, a.dest, a.uploads)
    except (OSError, sqlite3.Error, RuntimeError) as e:
        log.error("Backup failed: %s", e)
        return 1
    removed = prune(a.dest, a.keep)
    log.info("Backup written: %s (%d bytes), pruned %d old", out, out.stat().st_size, len(removed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
