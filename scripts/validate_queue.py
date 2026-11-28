#!/usr/bin/env python3
"""Validate queue rows before approval/sending. Exit 1 if any error.

Checks: tracked link present exactly once, program has a link, footer + stop line + postal address,
not suppressed, inbox active, per-inbox daily cap, no weekend/holiday dates, step order per lead.
"""
import argparse
import datetime as dt
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Suppression, enabled_programs, is_send_day, load_config, read_csv  # noqa: E402

LIVE = {"PENDING_APPROVAL", "APPROVED"}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("queue", nargs="+")
    ap.add_argument("--config")
    ap.add_argument("--show", type=int, default=0, help="print N sample rendered emails")
    a = ap.parse_args()
    cfg = load_config(a.config)
    programs = enabled_programs(cfg)
    sup = Suppression(cfg)
    active = set(cfg["inboxes"]) - set(cfg.get("paused_inboxes", []))
    cap = int(cfg.get("daily_cap_per_inbox", 10))
    addr = cfg["sender"]["postal_address"]
    errors, per_day, steps = [], defaultdict(int), defaultdict(list)
    shown = 0
    for q in a.queue:
        _, rows = read_csv(q)
        for i, r in enumerate(rows, 2):
            if r["status"] not in LIVE:
                continue
            tag = f"{q}:{i} {r['email']} step {r['step']}"
            link = programs.get(r["program"])
            if not link:
                errors.append(f"{tag}: program '{r['program']}' has no enabled tracked link")
            elif r["body"].count(link) != 1:
                errors.append(f"{tag}: tracked link must appear exactly once in body (found {r['body'].count(link)})")
            if "http" in r["body"] and r["body"].count("http") != 1:
                errors.append(f"{tag}: more than one URL in body")
            if addr not in r["body"]:
                errors.append(f"{tag}: postal address footer missing")
            if "Reply \"stop\"" not in r["body"]:
                errors.append(f"{tag}: stop line missing")
            if "referral fee" not in r["body"]:
                errors.append(f"{tag}: referral disclosure missing")
            if sup.hit(r["email"]):
                errors.append(f"{tag}: suppressed")
            if r["inbox"] not in active:
                errors.append(f"{tag}: inbox '{r['inbox']}' not active")
            d = dt.date.fromisoformat(r["send_date"])
            if not is_send_day(cfg, d):
                errors.append(f"{tag}: send_date {d} is a weekend/holiday")
            per_day[(r["inbox"], r["send_date"])] += 1
            steps[(r["email"], r["inbox"])].append((int(r["step"]), r["send_date"]))
            if shown < a.show:
                shown += 1
                print(f"--- sample ({r['inbox']} -> {r['email']}, {r['send_date']}) ---\nSubject: {r['subject']}\n\n{r['body']}")
    for (inbox, day), n in per_day.items():
        if n > cap:
            errors.append(f"{inbox} on {day}: {n} rows > cap {cap}")
    for key, lst in steps.items():
        lst.sort()
        if [s for s, _ in lst] != sorted(s for s, _ in lst) or [d for _, d in lst] != sorted(d for _, d in lst):
            errors.append(f"{key[0]}: step dates out of order")
    print(f"{len(errors)} errors")
    for e in errors[:50]:
        print("  ERROR", e)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
