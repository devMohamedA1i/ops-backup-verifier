import os
import sqlite3
import time
import zipfile

from ops_backup_verifier import retention_candidates, verify_backup, verify_sqlite
from ops_backup_verifier.cli import main


def make_db(path):
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE users (id INTEGER)")
    conn.executemany("INSERT INTO users VALUES (?)", [(1,), (2,)])
    conn.commit()
    conn.close()


def test_sqlite_ok(tmp_path):
    db = tmp_path / "app.db"
    make_db(db)
    result = verify_sqlite(db)
    assert result["ok"] is True
    assert result["row_counts"] == {"users": 2}


def test_archive_and_retention(tmp_path):
    archive = tmp_path / "dump.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("data.txt", "hello")
    assert verify_backup(archive)["ok"] is True
    old = tmp_path / "old.db"
    old.write_bytes(b"x")
    past = time.time() - 40 * 86400
    os.utime(old, (past, past))
    report = retention_candidates(tmp_path, keep_last=1, max_age_days=30, now=time.time())
    assert str(old) in report["delete"]


def test_cli(tmp_path, capsys):
    db = tmp_path / "app.db"
    make_db(db)
    assert main(["verify", str(db), "--json"]) == 0
    assert '"ok": true' in capsys.readouterr().out
