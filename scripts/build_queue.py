#!/usr/bin/env python3
"""Build a send queue from a leads CSV. Sends nothing; every row starts as PENDING_APPROVAL.

Usage:
  python scripts/build_queue.py --leads examples/leads.example.csv --start 2027-01-04 --out data/send_queue.csv

Leads CSV columns (see examples/leads.example.csv):
  company, niche, city_state, website, size_band, contact_role, contact_email, contact_source,
  email_status, mx_host, matched_program, hc_verdict
"""
import argparse
import datetime as dt
import html
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (QUEUE_FIELDS, ROOT, Suppression, enabled_programs, is_send_day, load_config,  # noqa: E402
                    possessive, read_csv, render, short_name, write_csv)

SEQ_DIR = ROOT / "templates" / "sequences"


def load_sequence():
    steps = []
    for p in sorted(SEQ_DIR.glob("step*.txt")):
        raw = p.read_text()
        first, _, rest = raw.partition("\n")
        if not first.startswith("Subject:"):
            sys.exit(f"{p.name}: first line must be 'Subject: ...'")
        steps.append((first[len("Subject:"):].strip(), rest.lstrip("\n").rstrip() + "\n"))
    return steps


def footer(cfg, company, program):
    return (
        f"\nDisclosure: we are an independent referral partner. If {company} licenses data through {program}, "
        f"{program} pays us a referral fee. It costs you nothing and you are never obligated.\n"
        'Not interested? Reply "stop" and we will not email again.\n'
        f"{cfg['sender']['postal_address']}\n"
    )


def to_html(text, link, anchor):
    esc = html.escape(text)
    esc = esc.replace(html.escape(link), f'<a href="{html.escape(link, quote=True)}">{html.escape(anchor)}</a>')
    paras = [p.replace("\n", "<br>") for p in esc.strip().split("\n\n")]
    return "".join(f"<p>{p}</p>" for p in paras)


def next_open_day(cfg, day, inbox, load, cap):
    while not is_send_day(cfg, day) or load[(inbox, day)] >= cap:
        day += dt.timedelta(days=1)
    return day


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--leads", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--start", required=True, help="first possible step-1 date (YYYY-MM-DD)")
    ap.add_argument("--config")
    ap.add_argument("--allow-unqualified", action="store_true",
                    help="skip the hc_verdict filter (not recommended)")
    a = ap.parse_args()

    cfg = load_config(a.config)
    programs = enabled_programs(cfg)
    if not programs:
        sys.exit("No enabled program with a referral_link in config. No link = no send.")
    sup = Suppression(cfg)
    seq = load_sequence()
    offsets = cfg.get("followup_offsets_days", [0, 3, 7, 14, 30])
    if len(offsets) > len(seq):
        sys.exit("followup_offsets_days has more entries than templates/sequences/step*.txt files")
    inboxes = [i for i in cfg["inboxes"] if i not in cfg.get("paused_inboxes", [])]
    cap = int(cfg.get("daily_cap_per_inbox", 10))
    start = dt.date.fromisoformat(a.start)
    segs = cfg.get("segments", {})
    default_seg = cfg.get("default_segment")

    _, leads = read_csv(a.leads)
    load = defaultdict(int)
    rows, dropped, seen = [], defaultdict(int), set()
    n = 0
    for lead in leads:
        email = (lead.get("contact_email") or "").strip().lower()
        company = (lead.get("company") or "").strip()
        why = None
        if not email or not company:
            why = "missing company/email"
        elif email in seen:
            why = "duplicate"
        elif sup.hit(email):
            why = "suppressed"
        elif email.split("@")[0] in cfg.get("blocked_local_parts", []):
            why = "role/support address"
        elif any(g in (lead.get("mx_host") or "").lower() for g in cfg.get("blocked_mx_hosts", [])):
            why = "security-gateway MX"
        elif lead.get("matched_program") not in programs:
            why = "no enabled program / no referral link"
        elif not a.allow_unqualified and (lead.get("hc_verdict") or "") != cfg.get("require_verdict", "QUALIFIED"):
            why = "not qualified"
        if why:
            dropped[why] += 1
            continue
        seen.add(email)
        program = lead["matched_program"]
        link = programs[program]
        seg = segs.get((lead.get("niche") or "").lower()) or segs.get(default_seg) or {}
        co = short_name(company)
        inbox = inboxes[n % len(inboxes)]  # round-robin; the lead stays on this inbox for every step
        n += 1
        d0 = None
        for i, off in enumerate(offsets):
            subject_t, body_t = seq[i]
            want = (d0 or start) if i == 0 else d0 + dt.timedelta(days=off)
            day = next_open_day(cfg, want, inbox, load, cap)
            if i == 0:
                d0 = day
            load[(inbox, day)] += 1
            fields = dict(company=co, company_poss=possessive(co), label=seg.get("label", "business"), records=seg.get("records", "business records"),
                          systems=seg.get("systems", "your business software"), program=program,
                          referral_link=link, signoff=cfg["sender"]["signoff"])
            body = render(body_t, **fields) + footer(cfg, co, program)
            anchor = render(cfg.get("link_anchor_text", "see if {company} qualifies"), company=co)
            rows.append(dict(
                lead=company, email=email, inbox=inbox, step=i + 1, send_date=day.isoformat(),
                subject=render(subject_t, **fields), body=body, html=to_html(body, link, anchor),
                program=program, status="PENDING_APPROVAL"))
    write_csv(a.out, QUEUE_FIELDS, rows)
    print(f"wrote {len(rows)} rows for {n} leads -> {a.out}")
    for k, v in dropped.items():
        print(f"  dropped {v}: {k}")
    print("Rows are PENDING_APPROVAL. Review them, then run scripts/approve_queue.py. Nothing has been sent.")


if __name__ == "__main__":
    main()
