# ops-backup-verifier

Automated SQLite/archive backup tester verifying restore integrity, checksums, and retention.
A Python package for DevOps, observability, and release operations that runs locally, with a test suite designed to pass completely offline.

## Problem

Untested backups are hopes, not backups. This verifier opens SQLite copies read-only, checks archive CRCs, records SHA-256 fingerprints, and lists retention expiries.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Verify a database backup:

```bash
ops-backup-verifier verify backups/app-2026-01-01.db --json
```

3. Check retention for a backup directory:

```bash
ops-backup-verifier retention backups/ --keep-last 5 --max-age-days 30
```

## Architecture

SQLite verification copies the file, runs `PRAGMA integrity_check`, and counts rows per table without touching the original. Zip verification uses `testzip()`; tar archives enumerate members. Retention keeps the newest N files and flags older ones past the age cutoff.

## Usage

```python
from ops_backup_verifier import verify_backup

print(verify_backup("backups/app.db"))
```

CLI commands: `verify PATH [--json]` (exit `1` on failure) and `retention DIR [--keep-last N] [--max-age-days N] [--json]`.

## License

Apache-2.0. See [LICENSE](LICENSE).
