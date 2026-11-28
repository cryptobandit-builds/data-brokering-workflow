#!/usr/bin/env python3
"""Score desk-headcount evidence per company and print a verdict. Read-only.

  python scripts/qualify.py examples/signals.example.csv --threshold 20

signals CSV columns: company, tier (A|B|C), signal (short id), family (source family for B-tier dedupe),
desk_low, desk_high, source_url, date_checked, owner_confirmed (yes|no),
plus optional hard-fail flags per company row: offshore, short_history, excluded_industry, few_tools (yes|no).

Scoring (see templates/qualification-checklist.md):
  owner-confirmed A signal at/above threshold = 10 (verdict); other A signal at/above threshold = 4;
  each independent B family at/above threshold = 2; C at/above threshold = 1 (max 1); any signal whose HIGH is
  below the threshold = -3.
Verdicts: QUALIFIED (owner-confirmed >= threshold, or score >= 6 with low estimate >= threshold),
          CONFIRM (score 3-5, or low estimate within 10 below threshold: ask the owner / program),
          UNCERTAIN (only tier C, or conflicting), FAIL (high < 75% of threshold, or any hard fail).
This is a screening aid. The owner's own count and the program's current rules are what matter.
"""
import argparse
import csv
import sys
from collections import defaultdict

YES = {"yes", "y", "true", "1"}


def num(x):
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return None


def verdict_for(rows, threshold):
    flags = {k: any((r.get(k) or "").lower() in YES for r in rows) for k in ("offshore", "short_history", "excluded_industry", "few_tools")}
    if any(flags.values()):
        return "FAIL", 0, [k for k, v in flags.items() if v]
    score, lows, highs, b_fam, c_pts, why, owner_ok = 0, [], [], set(), 0, [], False
    for r in rows:
        lo, hi = num(r.get("desk_low")), num(r.get("desk_high"))
        tier = (r.get("tier") or "").upper()
        if lo is None:
            continue
        hi = hi if hi is not None else lo
        highs.append(hi)
        if hi < threshold:
            score -= 3
            why.append(f"{r.get('signal')} below threshold")
            continue
        if tier == "A":
            if (r.get("owner_confirmed") or "").lower() in YES and lo >= threshold:
                score += 10
                owner_ok = True
            elif lo >= threshold:
                score += 4
            lows.append(lo)
        elif tier == "B" and lo >= threshold:
            fam = r.get("family") or r.get("signal")
            if fam not in b_fam:
                b_fam.add(fam)
                score += 2
            lows.append(lo)
        elif tier == "C" and lo >= threshold:
            c_pts = 1
    score += c_pts
    low_est = min(lows) if lows else None
    only_c = not lows and c_pts > 0
    if highs and max(highs) < 0.75 * threshold:
        return "FAIL", score, why
    if owner_ok or (score >= 6 and low_est is not None and low_est >= threshold):
        return "QUALIFIED", score, why
    if only_c or not lows:
        return "UNCERTAIN", score, why
    if score >= 3:
        return "CONFIRM", score, why
    return "UNCERTAIN", score, why


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("signals")
    ap.add_argument("--threshold", type=int, default=20, help="minimum full-time desk employees the program needs")
    a = ap.parse_args()
    by = defaultdict(list)
    with open(a.signals, newline="") as f:
        for r in csv.DictReader(f):
            by[r["company"]].append(r)
    print("company,verdict,score,notes")
    for co, rows in by.items():
        v, s, why = verdict_for(rows, a.threshold)
        print(f'"{co}",{v},{s},"{"; ".join(why)}"')


if __name__ == "__main__":
    main()
