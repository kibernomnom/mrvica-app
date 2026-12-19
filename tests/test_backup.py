import gzip
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from scripts import backup_db as bk


@pytest.fixture()
def db(tmp_path):
    p = tmp_path / "orders.db"
    c = sqlite3.connect(p)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("CREATE TABLE orders (no TEXT)")
    c.execute("INSERT INTO orders VALUES ('MR-1')")
    c.commit()  # leave connection open: data may still sit in the WAL
    yield p
    c.close()


def _restore(gz, tmp_path):
    out = tmp_path / "restored.db"
    out.write_bytes(gzip.decompress(gz.read_bytes()))
    return sqlite3.connect(out)


def test_backup_contains_wal_data(db, tmp_path):
    out = bk.make_backup(db, tmp_path / "bk")
    assert out.name.startswith("orders-") and out.name.endswith(".db.gz")
    assert _restore(out, tmp_path).execute("SELECT no FROM orders").fetchall() == [("MR-1",)]
    assert oct(out.stat().st_mode)[-3:] == "600"
    assert [p.name for p in (tmp_path / "bk").iterdir()] == [out.name]  # no temp leftovers


def test_missing_db_fails_cleanly(tmp_path):
    assert bk.main(["--db", str(tmp_path / "nope.db"), "--dest", str(tmp_path / "bk")]) == 1


def test_retention_keeps_newest(db, tmp_path):
    dest = tmp_path / "bk"
    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for i in range(5):
        bk.make_backup(db, dest, now=base + timedelta(days=i))
    removed = bk.prune(dest, keep=2)
    left = sorted(p.name for p in dest.iterdir())
    assert len(removed) == 3 and left == ["orders-20260104-000000.db.gz", "orders-20260105-000000.db.gz"]


def test_cli_ok(db, tmp_path):
    assert bk.main(["--db", str(db), "--dest", str(tmp_path / "bk"), "--keep", "3"]) == 0
    assert len(list((tmp_path / "bk").glob("*.db.gz"))) == 1


def test_cli_rejects_bad_keep(db, tmp_path):
    with pytest.raises(SystemExit):
        bk.main(["--db", str(db), "--keep", "0"])
