#!/usr/bin/env python3
"""Print a daily report from send logs, the queue and the suppression list (read-only).

  python scripts/daily_report.py --date 2027-01-04
  python scripts/daily_report.py --logs-dir examples --date 2027-01-04     # demo with fake log
"""
import argparse
import datetime as dt
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_config, queue_files, read_csv  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--logs-dir", help="directory containing send_log_*.csv (default: data_dir)")
    ap.add_argument("--config")
    a = ap.parse_args()
    cfg = load_config(a.config)
    ld = Path(a.logs_dir) if a.logs_dir else ROOT / cfg.get("data_dir", "data")
    if not ld.is_absolute():
        ld = ROOT / ld
    logs = []
    for p in sorted(ld.glob("send_log_*.csv")):
        logs += read_csv(p)[1]
    sent = [l for l in logs if l["status"] == "SENT"]
    today = [l for l in sent if l["sent_at"].startswith(a.date)]
    bad = [l for l in logs if l["status"] != "SENT" and l["sent_at"].startswith(a.date)]
    print(f"# Daily report {a.date}\n")
    print(f"- Sent today: {len(today)} ({sum(1 for l in today if l['step'] == '1')} first emails, "
          f"{sum(1 for l in today if l['step'] != '1')} follow-ups); unverified/errors: {len(bad)}")
    print(f"- All-time sent: {len(sent)} ({sum(1 for l in sent if l['step'] == '1')} first, "
          f"{sum(1 for l in sent if l['step'] != '1')} follow-ups)")
    per = Counter(l["inbox"] for l in today)
    print("- Per inbox today: " + (", ".join(f"{k}: {v}" for k, v in sorted(per.items())) or "none"))
    q = Counter()
    for f in queue_files(cfg):
        for r in read_csv(f)[1]:
            q[r["status"]] += 1
    print("- Queue by status: " + (", ".join(f"{k}: {v}" for k, v in sorted(q.items())) or "no queue"))
    sp = cfg.get("suppression_file", "data/suppression.csv")
    sp = ROOT / sp
    if sp.exists():
        reasons = Counter(r["reason"] for r in read_csv(sp)[1])
        print("- Suppression by reason: " + ", ".join(f"{k}: {v}" for k, v in sorted(reasons.items())))
    print("\nAdd by hand: interested replies, new opt-outs, bounce rate per inbox, anything needing a decision.")
    print("Keep it factual: report the real numbers, including zeros.")


if __name__ == "__main__":
    main()
