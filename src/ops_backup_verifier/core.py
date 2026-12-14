"""Backup integrity verification for SQLite databases and archives, plus retention."""

from __future__ import annotations

import hashlib
import shutil
import sqlite3
import tarfile
import tempfile
import time
import zipfile
from pathlib import Path


def file_sha256(path):
    hasher = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(64 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def verify_sqlite(path):
    target = Path(path)
    if not target.exists():
        return {"ok": False, "kind": "sqlite", "reason": "missing"}
    tmp = Path(tempfile.mkdtemp()) / target.name
    try:
        shutil.copyfile(target, tmp)
        conn = sqlite3.connect(f"file:{tmp}?mode=ro", uri=True)
        try:
            row = conn.execute("PRAGMA integrity_check").fetchone()
            integrity = row[0] if row else "unknown"
            tables = [
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            ]
            counts = {}
            for table in tables:
                try:
                    counts[table] = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
                except sqlite3.Error:
                    counts[table] = None
        finally:
            conn.close()
    except sqlite3.Error as exc:
        return {"ok": False, "kind": "sqlite", "reason": str(exc), "sha256": file_sha256(target)}
    finally:
        tmp.unlink(missing_ok=True)
    return {
        "ok": integrity == "ok",
        "kind": "sqlite",
        "integrity": integrity,
        "tables": tables,
        "row_counts": counts,
        "sha256": file_sha256(target),
    }


def verify_archive(path):
    target = Path(path)
    name = target.name.lower()
    try:
        if name.endswith(".zip"):
            with zipfile.ZipFile(target) as archive:
                bad = archive.testzip()
                members = [i.filename for i in archive.infolist()]
            return {
                "ok": bad is None,
                "kind": "zip",
                "members": members,
                "bad_member": bad,
                "sha256": file_sha256(target),
            }
        if name.endswith((".tar.gz", ".tgz", ".tar")):
            with tarfile.open(target) as archive:
                members = [m.name for m in archive.getmembers()]
            return {"ok": True, "kind": "tar", "members": members, "sha256": file_sha256(target)}
    except Exception as exc:
        return {"ok": False, "kind": "archive", "reason": str(exc), "sha256": file_sha256(target)}
    return {"ok": False, "kind": "unknown", "reason": "unsupported archive type"}


def verify_backup(path):
    target = Path(path)
    lowered = target.name.lower()
    if lowered.endswith((".db", ".sqlite", ".sqlite3")):
        return verify_sqlite(target)
    if lowered.endswith((".zip", ".tar", ".tar.gz", ".tgz")):
        return verify_archive(target)
    return {"ok": False, "kind": "unknown", "reason": "unsupported backup type"}


def retention_candidates(directory, keep_last=5, max_age_days=30, now=None):
    base = Path(directory)
    stamp = time.time() if now is None else float(now)
    files = sorted(
        (p for p in base.iterdir() if p.is_file()), key=lambda p: p.stat().st_mtime, reverse=True
    )
    keep = {str(p) for p in files[:keep_last]}
    cutoff = stamp - max_age_days * 86400
    return {
        "keep": sorted(keep),
        "delete": [str(p) for p in files if str(p) not in keep and p.stat().st_mtime < cutoff],
        "total": len(files),
    }
