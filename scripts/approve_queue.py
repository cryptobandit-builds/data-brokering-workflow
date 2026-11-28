#!/usr/bin/env python3
"""Human approval gate: mark PENDING_APPROVAL rows as APPROVED. Only APPROVED rows can ever be sent.

  python scripts/approve_queue.py data/send_queue.csv --through 2027-01-08 --yes

Without --yes it only shows what it would approve. Review sample emails first
(for example: python scripts/validate_queue.py data/send_queue.csv --show 3).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import QUEUE_FIELDS, read_csv, write_csv  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("queue")
    ap.add_argument("--through", required=True, help="approve rows with send_date <= this date")
    ap.add_argument("--yes", action="store_true", help="actually write the approval")
    a = ap.parse_args()
    fields, rows = read_csv(a.queue)
    todo = [r for r in rows if r["status"] == "PENDING_APPROVAL" and r["send_date"] <= a.through]
    print(f"{len(todo)} rows would be approved (send_date <= {a.through}).")
    if not a.yes:
        print("Dry run. Re-run with --yes after a human has reviewed the copy.")
        return
    for r in todo:
        r["status"] = "APPROVED"
    write_csv(a.queue, fields or QUEUE_FIELDS, rows)
    print("approved.")


if __name__ == "__main__":
    main()
