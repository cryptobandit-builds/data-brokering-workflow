#!/usr/bin/env python3
"""Send today's APPROVED queue rows through AgentMail. DRY RUN by default.

  python scripts/send_daily.py --offline --today 2027-01-04     # plan only, no network
  python scripts/send_daily.py --today 2027-01-04               # dry run, checks replies via API
  python scripts/send_daily.py --live                           # really sends (needs AGENTMAIL_API_KEY)

Safety gates (all enforced before every send):
  - only rows with status APPROVED (a human approved them)
  - email and domain not in the suppression list; the lead has not replied (any reply stops the sequence)
  - the row's program has an enabled tracked referral link and the body contains it
  - inbox is active and under the daily cap (all steps combined, counting today's log)
  - after sending, the message is read back and the recipient verified before it counts as SENT
"""
import argparse
import datetime as dt
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (EMAIL_RE, LOG_FIELDS, QUEUE_FIELDS, AgentMail, Suppression, append_csv, data_path,  # noqa: E402
                    enabled_programs, is_send_day, load_config, queue_files, read_csv, sender_address, write_csv)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--today", default=dt.date.today().isoformat())
    ap.add_argument("--live", action="store_true", help="actually send (default is a dry run)")
    ap.add_argument("--offline", action="store_true", help="no network at all (dry run only; skips reply check)")
    ap.add_argument("--config")
    ap.add_argument("--max", type=int, default=0, help="stop after N sends (smoke tests)")
    ap.add_argument("--queue", nargs="*", help="queue files (default: data/send_queue*.csv)")
    a = ap.parse_args()
    if a.live and a.offline:
        sys.exit("--live and --offline cannot be combined")

    cfg = load_config(a.config)
    today = dt.date.fromisoformat(a.today)
    mode = "LIVE" if a.live else "DRY RUN"
    print(f"== send_daily {today} [{mode}] ==")
    if not is_send_day(cfg, today):
        print("Not a send day (weekend/holiday per config). Nothing to do.")
        return

    programs = enabled_programs(cfg)
    sup = Suppression(cfg)
    active = [i for i in cfg["inboxes"] if i not in cfg.get("paused_inboxes", [])]
    cap = int(cfg.get("daily_cap_per_inbox", 10))
    if a.live:
        bad = [n for n, link in programs.items() if not link.startswith("https://")]
        if bad:
            sys.exit(f"Refusing to send live: program(s) {bad} have a placeholder or non-https referral_link.")
    client = None if a.offline else AgentMail(cfg)
    files = [Path(p) for p in a.queue] if a.queue else queue_files(cfg)
    if not files:
        sys.exit("No queue files found. Run scripts/build_queue.py first.")
    data = {f: read_csv(f) for f in files}

    # 1. Anyone who replied to any inbox is removed from the sequence.
    replied = set()
    if client:
        for inbox in cfg["inboxes"]:
            for m in client.list_received(inbox):
                s = sender_address(m.get("from"))
                if s and s not in {i.lower() for i in cfg["inboxes"]} and not any(b in s for b in ("mailer-daemon", "postmaster")):
                    replied.add(s)
        print(f"replied senders: {len(replied)}")
    else:
        print("WARNING: reply check skipped (offline). Never send live without it.")

    # 2. Today's log (resume-safe) and per-inbox usage.
    log_path = data_path(cfg, f"send_log_{today}.csv")
    done = {}
    if log_path.exists():
        for l in read_csv(log_path)[1]:
            if l["status"] == "SENT":
                done[(l["email"].lower(), l["step"])] = l
    used = defaultdict(int)
    for l in done.values():
        used[l["inbox"]] += 1

    prior = defaultdict(list)  # sent rows per lead, for threading
    for _, (_, rows) in data.items():
        for r in rows:
            if r["status"] == "SENT" and r.get("message_id"):
                prior[r["email"].lower()].append(r)

    # 3. Select due rows and apply gates.
    cancel, due, skipped = set(), [], defaultdict(int)
    for f, (_, rows) in data.items():
        for r in rows:
            if r["status"] != "APPROVED" or r["send_date"] > today.isoformat():
                continue
            e = r["email"].strip().lower()
            if sup.hit(e) or e in replied:
                cancel.add(e)
                continue
            if (e, r["step"]) in done:
                l = done[(e, r["step"])]
                r.update(status="SENT", sent_at=l["sent_at"], message_id=l["message_id"], thread_id=l["thread_id"])
                continue
            link = programs.get(r["program"])
            if not link or link not in r["body"]:
                r["status"] = "CANCELLED_NO_LINK"
                skipped["no tracked link"] += 1
                continue
            if r["step"] == "1" and not cfg.get("send_first_emails", True):
                skipped["first emails paused"] += 1
                continue
            if r["inbox"] not in active:
                skipped["inbox paused/unknown"] += 1
                continue
            due.append((f, r))
    for _, (_, rows) in data.items():
        for r in rows:
            if r["email"].lower() in cancel and r["status"] in ("APPROVED", "PENDING_APPROVAL"):
                r["status"] = "CANCELLED"
                r["note"] = (r.get("note", "") + f"; cancelled {today} suppressed/replied").strip("; ")
    due.sort(key=lambda x: (int(x[1]["step"]), x[1]["send_date"]))  # follow-ups before new first emails
    print(f"due: {len(due)}  cancelled leads: {len(cancel)}  skipped: {dict(skipped)}")

    # 4. Send (or just report).
    stats, errors, plan = defaultdict(int), [], defaultdict(int)
    for f, r in due:
        inbox, e = r["inbox"], r["email"].strip()
        if used[inbox] >= cap:
            stats["cap_skip"] += 1
            continue
        if a.max and sum(v for k, v in stats.items() if k.startswith("sent")) >= a.max:
            break
        if not a.live:
            plan[inbox] += 1
            used[inbox] += 1
            continue
        prev = sorted((p for p in prior.get(e.lower(), []) if p["inbox"] == inbox), key=lambda p: p.get("sent_at", ""))
        try:
            if r["step"] != "1" and prev:
                res = client.reply(inbox, prev[-1]["message_id"], e, r["body"], r["html"])
                kind = "sent_reply"
            else:
                res = client.send(inbox, e, r["subject"], r["body"], r["html"])
                kind = "sent_new"
        except Exception as ex:  # noqa: BLE001
            msg = str(ex)
            errors.append((inbox, e, r["step"], msg[:200]))
            print("SEND ERROR", inbox, e, msg[:200])
            if "suppressed" in msg.lower() or "blocked" in msg.lower():
                sup.add(e, "provider_blocked", f"send_daily {today}")
                r["status"] = "CANCELLED"
            time.sleep(float(cfg.get("send_delay_seconds", 3.3)))
            continue
        stats[kind] += 1
        used[inbox] += 1
        mid, tid = res.get("message_id"), res.get("thread_id")
        verified = ""
        try:  # read the sent message back and confirm the recipient
            m = client.get_message(inbox, mid)
            tos = [EMAIL_RE.findall(x)[-1].lower() for x in (m.get("to") or []) if EMAIL_RE.findall(x)]
            if tos == [e.lower()]:
                verified = e
        except Exception as ex:  # noqa: BLE001
            print("verify error", ex)
        now = dt.datetime.now().astimezone().isoformat(timespec="seconds")
        row = dict(sent_at=now, lead=r["lead"], email=e, inbox=inbox, step=r["step"], subject=r["subject"],
                   program=r["program"], message_id=mid, thread_id=tid, verified_to=verified)
        if verified:
            r.update(status="SENT", sent_at=now, message_id=mid, thread_id=tid, verified_to=verified)
            prior[e.lower()].append(dict(r))
            append_csv(log_path, LOG_FIELDS, {**row, "status": "SENT"})
            stats["verified_ok"] += 1
        else:
            errors.append((inbox, e, r["step"], "RECIPIENT NOT VERIFIED " + str(mid)))
            append_csv(log_path, LOG_FIELDS, {**row, "status": "UNVERIFIED"})
            print("STOP: recipient could not be verified; halting the run so a human can look.")
            break
        if sum(stats[k] for k in ("sent_new", "sent_reply")) % 20 == 0:
            for ff, (h, rows) in data.items():
                write_csv(ff, h or QUEUE_FIELDS, rows)
        time.sleep(float(cfg.get("send_delay_seconds", 3.3)))

    if a.live:
        for ff, (h, rows) in data.items():
            write_csv(ff, h or QUEUE_FIELDS, rows)
        print("DONE", dict(stats), "per inbox:", dict(used), "errors:", errors)
    else:
        print("Would send per inbox:", dict(plan), f"(cap {cap}/inbox)")
        print("Dry run: nothing sent, nothing written. Use --live to send.")


if __name__ == "__main__":
    main()
