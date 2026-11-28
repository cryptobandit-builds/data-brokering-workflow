#!/usr/bin/env python3
"""Match a public license roster against a public size source to find companies in your size band.

  python scripts/crosswalk.py --roster examples/roster.example.csv --sizes examples/sizes.example.csv --min 20 --max 500

roster CSV:  name, state, license_type            (e.g. a state contractor-license board export)
sizes CSV:   name, state, employees, source        (e.g. retirement-plan participant counts, PPP jobs, OSHA 300A)
Output (stdout CSV): company, state, license_type, employees, size_source, match_key

Matching is by normalized name + state only. It is a candidate generator, not a verdict: every match still needs
human review, a contact address published on the company's own site, and the qualification check.
Size sources are proxies (participants, dated loans, injury logs), so treat the number as a rough ceiling.
"""
import argparse
import csv
import re
import sys

NOISE = re.compile(r"\b(inc|llc|llp|pllc|pc|pa|corp|corporation|co|company|ltd|the|and|of)\b")


def norm(name):
    n = re.sub(r"[^a-z0-9 ]", " ", (name or "").lower().replace("&", " and "))
    n = NOISE.sub(" ", n)
    return " ".join(n.split())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--roster", required=True)
    ap.add_argument("--sizes", required=True)
    ap.add_argument("--min", type=int, default=20)
    ap.add_argument("--max", type=int, default=500)
    a = ap.parse_args()
    sizes = {}
    with open(a.sizes, newline="") as f:
        for r in csv.DictReader(f):
            try:
                n = int(float(r["employees"]))
            except (ValueError, KeyError):
                continue
            key = (norm(r["name"]), (r.get("state") or "").upper())
            if key not in sizes or n > sizes[key][0]:
                sizes[key] = (n, r.get("source", ""))
    w = csv.writer(sys.stdout)
    w.writerow(["company", "state", "license_type", "employees", "size_source", "match_key"])
    seen = set()
    with open(a.roster, newline="") as f:
        for r in csv.DictReader(f):
            key = (norm(r["name"]), (r.get("state") or "").upper())
            if key in seen or key not in sizes:
                continue
            n, src = sizes[key]
            if a.min <= n <= a.max:
                seen.add(key)
                w.writerow([r["name"], key[1], r.get("license_type", ""), n, src, key[0]])


if __name__ == "__main__":
    main()
