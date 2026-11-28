#!/usr/bin/env python3
"""Manage the never-email list.

  python scripts/suppression.py check someone@example.com
  python scripts/suppression.py add someone@example.com --reason opt_out --domain
Keep this file and your send logs forever; they are your proof that opt-outs were honored.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Suppression, load_config  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["check", "add"])
    ap.add_argument("email")
    ap.add_argument("--reason", default="manual")
    ap.add_argument("--domain", action="store_true", help="suppress the whole domain")
    ap.add_argument("--config")
    a = ap.parse_args()
    s = Suppression(load_config(a.config))
    if a.action == "check":
        print("SUPPRESSED" if s.hit(a.email) else "ok")
    else:
        print("added" if s.add(a.email, a.reason, "manual", domain_level=a.domain) else "already present")


if __name__ == "__main__":
    main()
