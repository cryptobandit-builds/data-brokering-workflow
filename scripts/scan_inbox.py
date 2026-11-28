#!/usr/bin/env python3
"""Triage replies, bounces and opt-outs. Read-only unless --apply is given.

  python scripts/scan_inbox.py --since 2027-01-04T00:00:00Z                 # live, via AgentMail
  python scripts/scan_inbox.py --from-json examples/messages.example.json   # offline, fake data

Classes: bounce | stop | auto (out-of-office) | interested | human.
  --apply then (1) adds suppression rows (bounce: address only; stop: address + domain if configured;
  auto: address if configured), and (2) cancels every remaining queue row for that address. For anyone who replied
  at all, the rest of the sequence is cancelled. 'interested' and 'human' replies are NEVER auto-answered:
  they are listed for a person to handle (draft a reply, get approval, then send).
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (EMAIL_RE, QUEUE_FIELDS, AgentMail, Suppression, classify, load_config, queue_files,  # noqa: E402
                    read_csv, sender_address, write_csv)


def sent_addresses(cfg):
    from common import ROOT
    d = ROOT / cfg.get("data_dir", "data")
    out = {}
    for p in d.glob("send_log_*.csv"):
        for l in read_csv(p)[1]:
            if l.get("status") == "SENT":
                out[l["email"].lower()] = l
    return out


def failed_recipient(msg, sent):
    """A bounce names the failed address in its body; match against addresses we actually sent to."""
    blob = " ".join(str(msg.get(k) or "") for k in ("subject", "preview", "text")).lower()
    hits = {e for e in EMAIL_RE.findall(blob) if e in sent}
    return next(iter(hits)) if len(hits) == 1 else ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", default="", help="ISO timestamp; only newer messages")
    ap.add_argument("--from-json", help="read messages from a JSON file instead of the API")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--config")
    a = ap.parse_args()
    cfg = load_config(a.config)
    sup = Suppression(cfg)
    inboxes = {i.lower() for i in cfg["inboxes"]}
    sent = sent_addresses(cfg)

    msgs = []
    if a.from_json:
        msgs = json.load(open(a.from_json))["messages"]
    else:
        client = AgentMail(cfg)
        for inbox in cfg["inboxes"]:
            for m in client.list_received(inbox, a.since):
                m["inbox"] = inbox
                msgs.append(m)

    buckets = defaultdict(list)
    for m in msgs:
        if a.since and m.get("timestamp", "") < a.since:
            continue
        frm = m.get("from") or ""
        addr = sender_address(frm)
        if not addr or addr in inboxes:
            continue
        text = m.get("preview") or m.get("text") or ""
        kind = classify(frm, m.get("subject"), text)
        target = failed_recipient(m, sent) if kind == "bounce" else addr
        buckets[kind].append((m, addr, target))

    for kind in ("interested", "human", "stop", "auto", "bounce"):
        items = buckets.get(kind, [])
        print(f"== {kind.upper()} ({len(items)}) ==")
        for m, addr, target in items:
            who = target or "(unresolved)"
            print(f"  {m.get('timestamp', '')}  {who}  | {m.get('subject', '')[:70]}")

    if not a.apply:
        print("\nRead-only. Re-run with --apply to suppress and cancel remaining queue rows.")
        return

    cancel = set()
    for kind, items in buckets.items():
        for m, addr, target in items:
            if not target:
                continue
            if kind == "bounce":
                sup.add(target, "bounce", "scan_inbox")
            elif kind == "stop":
                sup.add(target, "opt_out", "scan_inbox", domain_level=bool(cfg.get("suppress_domain_on_stop", True)))
            elif kind == "auto" and cfg.get("suppress_on_auto_reply", True):
                sup.add(target, "auto_reply", "scan_inbox")
            cancel.add(target.lower())
    n = 0
    for f in queue_files(cfg):
        h, rows = read_csv(f)
        for r in rows:
            if r["email"].lower() in cancel and r["status"] in ("APPROVED", "PENDING_APPROVAL"):
                r["status"] = "CANCELLED"
                r["note"] = (r.get("note", "") + "; cancelled by scan_inbox").strip("; ")
                n += 1
        write_csv(f, h or QUEUE_FIELDS, rows)
    print(f"\napplied: {len(cancel)} addresses handled, {n} queue rows cancelled.")
    print("Reminder: 'interested' / 'human' replies need a person. Draft a reply, get approval, then send.")


if __name__ == "__main__":
    main()
