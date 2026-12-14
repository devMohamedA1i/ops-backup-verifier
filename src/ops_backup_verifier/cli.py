"""CLI for ops-backup-verifier."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import retention_candidates, verify_backup


def build_parser():
    p = argparse.ArgumentParser(
        prog="ops-backup-verifier", description="Verify backups and retention."
    )
    sub = p.add_subparsers(dest="command", required=True)
    verify = sub.add_parser("verify", help="verify one backup file")
    verify.add_argument("path", type=Path)
    verify.add_argument("--json", action="store_true")
    retention = sub.add_parser("retention", help="list backups past the retention policy")
    retention.add_argument("directory", type=Path)
    retention.add_argument("--keep-last", type=int, default=5)
    retention.add_argument("--max-age-days", type=int, default=30)
    retention.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "verify":
            result = verify_backup(args.path)
            print(
                json.dumps(result, indent=2)
                if args.json
                else (
                    f"ok={result['ok']} kind={result.get('kind')} "
                    f"sha256={result.get('sha256', '')[:12]}"
                )
            )
            return 0 if result["ok"] else 1
        report = retention_candidates(args.directory, args.keep_last, args.max_age_days)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"total={report['total']} delete={len(report['delete'])}")
            for path in report["delete"]:
                print(f"delete: {path}")
        return 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
