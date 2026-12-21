import sqlite3
import tarfile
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


@pytest.fixture()
def uploads(tmp_path):
    d = tmp_path / "uploads"
    d.mkdir()
    (d / "MR-1.jpg").write_bytes(b"jpeg-bytes")
    (d / "sub").mkdir()
    (d / "sub" / "MR-2.jpg").write_bytes(b"more")
    return d


def _restore(archive, tmp_path):
    out = tmp_path / "restored"
    with tarfile.open(archive) as tar:
        tar.extractall(out, filter="data")
    return sqlite3.connect(out / "orders.db"), out


def test_backup_contains_wal_data_and_uploads(db, uploads, tmp_path):
    out = bk.make_backup(db, tmp_path / "bk", uploads)
    assert out.name.startswith("orders-") and out.name.endswith(".tar.gz")
    conn, root = _restore(out, tmp_path)
    assert conn.execute("SELECT no FROM orders").fetchall() == [("MR-1",)]
    assert (root / "uploads" / "MR-1.jpg").read_bytes() == b"jpeg-bytes"
    assert (root / "uploads" / "sub" / "MR-2.jpg").read_bytes() == b"more"
    assert oct(out.stat().st_mode)[-3:] == "600"
    assert [p.name for p in (tmp_path / "bk").iterdir()] == [out.name]  # no temp leftovers


def test_missing_uploads_dir_still_backs_up_db(db, tmp_path):
    out = bk.make_backup(db, tmp_path / "bk", tmp_path / "no-uploads")
    conn, root = _restore(out, tmp_path)
    assert conn.execute("SELECT count(*) FROM orders").fetchone() == (1,)
    assert not (root / "uploads").exists()


def test_symlinks_in_uploads_are_not_followed(db, uploads, tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("x")
    (uploads / "link.jpg").symlink_to(secret)
    out = bk.make_backup(db, tmp_path / "bk", uploads)
    with tarfile.open(out) as tar:
        assert "uploads/link.jpg" not in tar.getnames()


def test_missing_db_fails_cleanly(tmp_path):
    assert bk.main(["--db", str(tmp_path / "nope.db"), "--dest", str(tmp_path / "bk")]) == 1


def test_retention_keeps_newest(db, tmp_path):
    dest = tmp_path / "bk"
    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for i in range(5):
        bk.make_backup(db, dest, now=base + timedelta(days=i))
    removed = bk.prune(dest, keep=2)
    left = sorted(p.name for p in dest.iterdir())
    assert len(removed) == 3 and left == ["orders-20260104-000000.tar.gz", "orders-20260105-000000.tar.gz"]


def test_cli_ok(db, uploads, tmp_path):
    args = ["--db", str(db), "--uploads", str(uploads), "--dest", str(tmp_path / "bk"), "--keep", "3"]
    assert bk.main(args) == 0
    assert len(list((tmp_path / "bk").glob("*.tar.gz"))) == 1


def test_cli_rejects_bad_keep(db, tmp_path):
    with pytest.raises(SystemExit):
        bk.main(["--db", str(db), "--keep", "0"])
