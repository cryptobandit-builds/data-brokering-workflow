"""Shared helpers: config, CSV IO, suppression list, AgentMail client, reply classification."""
import csv
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

QUEUE_FIELDS = [
    "lead", "email", "inbox", "step", "send_date", "subject", "body", "html", "program",
    "status", "sent_at", "message_id", "thread_id", "verified_to", "note",
]
LOG_FIELDS = [
    "sent_at", "lead", "email", "inbox", "step", "subject", "program",
    "status", "message_id", "thread_id", "verified_to",
]
SUPPRESSION_FIELDS = ["email", "domain", "reason", "date_added", "source"]
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


# ---------------------------------------------------------------- config
def load_env(path=None):
    """Tiny .env loader (no dependency). Real environment variables win."""
    p = Path(path) if path else ROOT / ".env"
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_config(path=None):
    import yaml  # PyYAML

    load_env()
    candidates = [path, os.environ.get("DB_CONFIG"), ROOT / "config.yaml", ROOT / "config.example.yaml"]
    for c in candidates:
        if c and Path(c).exists():
            cfg = yaml.safe_load(Path(c).read_text())
            cfg["_path"] = str(c)
            if Path(c).name == "config.example.yaml":
                print("NOTE: using config.example.yaml (placeholders). Copy it to config.yaml.", file=sys.stderr)
            return cfg
    sys.exit("No config found. Copy config.example.yaml to config.yaml.")


def data_path(cfg, name):
    d = ROOT / cfg.get("data_dir", "data")
    d.mkdir(parents=True, exist_ok=True)
    return d / name


def enabled_programs(cfg):
    """Programs that are enabled AND have a real (non-placeholder) tracked link."""
    out = {}
    for p in cfg.get("programs", []):
        link = (p.get("referral_link") or "").strip()
        if p.get("enabled") and link:
            out[p["name"]] = link
    return out


# ---------------------------------------------------------------- csv
def read_csv(path):
    with open(path, newline="") as f:
        rd = csv.DictReader(f)
        return list(rd.fieldnames or []), list(rd)


def write_csv(path, fields, rows):
    tmp = str(path) + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def append_csv(path, fields, row):
    new = not Path(path).exists()
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerow(row)


def queue_files(cfg, pattern="send_queue*.csv"):
    d = ROOT / cfg.get("data_dir", "data")
    return sorted(p for p in d.glob(pattern) if ".bak" not in p.name)


# ---------------------------------------------------------------- dates
def parse_date(s):
    return dt.date.fromisoformat(s)


def is_send_day(cfg, day):
    if day.isoformat() in {str(h) for h in cfg.get("holidays", [])}:
        return False
    if not cfg.get("send_weekends", False) and day.weekday() >= 5:
        return False
    return True


# ---------------------------------------------------------------- suppression
class Suppression:
    def __init__(self, cfg):
        self.path = ROOT / cfg.get("suppression_file", "data/suppression.csv")
        self.emails, self.domains = set(), set()
        if self.path.exists():
            _, rows = read_csv(self.path)
            for r in rows:
                if r.get("email"):
                    self.emails.add(r["email"].strip().lower())
                if r.get("domain"):
                    self.domains.add(r["domain"].strip().lower())

    def hit(self, email):
        e = (email or "").strip().lower()
        return e in self.emails or e.split("@")[-1] in self.domains

    def add(self, email, reason, source, domain_level=False):
        e = email.strip().lower()
        d = e.split("@")[-1]
        if e in self.emails and (not domain_level or d in self.domains):
            return False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        append_csv(self.path, SUPPRESSION_FIELDS, {
            "email": e, "domain": d if domain_level else "", "reason": reason,
            "date_added": dt.date.today().isoformat(), "source": source,
        })
        self.emails.add(e)
        if domain_level:
            self.domains.add(d)
        return True


# ---------------------------------------------------------------- text helpers
CORP_SUFFIX = re.compile(r",?\s+(Inc\.?|LLC|L\.L\.C\.|LLP|PLLC|PC|P\.C\.|P\.A\.|Corp\.?|Corporation|Co\.?|Company|Ltd\.?)$", re.I)


def short_name(company):
    n = re.sub(r"\s*\(.*?\)", "", company).strip()
    prev = None
    while prev != n:
        prev, n = n, CORP_SUFFIX.sub("", n).strip(" ,")
    return n or company


def possessive(name):
    return name if name.endswith(("'s", "s'")) else (name + "'" if name.endswith("s") else name + "'s")


class SafeDict(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def render(template, **kw):
    return template.format_map(SafeDict(**kw))


# ---------------------------------------------------------------- AgentMail client
class AgentMail:
    """Minimal REST client for AgentMail (https://docs.agentmail.to). Endpoints may change; check the docs."""

    def __init__(self, cfg):
        key = os.environ.get("AGENTMAIL_API_KEY", "").strip()
        if not key:
            sys.exit("AGENTMAIL_API_KEY is not set (see .env.example).")
        self.key = key
        self.base = cfg.get("agentmail", {}).get("base_url", "https://api.agentmail.to/v0").rstrip("/")

    def call(self, method, path, body=None, retries=3):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(
            self.base + path, data=data, method=method,
            headers={"Authorization": "Bearer " + self.key, "Content-Type": "application/json"},
        )
        for attempt in range(retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="replace")[:500]
                if e.code == 429 and attempt < retries:
                    time.sleep(30)
                    continue
                raise RuntimeError(f"HTTP {e.code}: {msg}")

    @staticmethod
    def q(s):
        return urllib.parse.quote(s, safe="")

    def send(self, inbox, to, subject, text, html):
        return self.call("POST", f"/inboxes/{self.q(inbox)}/messages/send",
                         {"to": [to], "subject": subject, "text": text, "html": html})

    def reply(self, inbox, message_id, to, text, html):
        return self.call("POST", f"/inboxes/{self.q(inbox)}/messages/{self.q(message_id)}/reply",
                         {"to": [to], "text": text, "html": html})

    def get_message(self, inbox, message_id):
        return self.call("GET", f"/inboxes/{self.q(inbox)}/messages/{self.q(message_id)}")

    def list_received(self, inbox, since_iso=""):
        """Yield received messages (newest first) newer than since_iso."""
        token = None
        while True:
            params = [("labels", "received"), ("limit", 100)] + ([("page_token", token)] if token else [])
            d = self.call("GET", f"/inboxes/{self.q(inbox)}/messages?" + urllib.parse.urlencode(params))
            for m in d.get("messages", []):
                if m.get("timestamp", "") >= since_iso:
                    yield m
            token = d.get("next_page_token")
            if not token:
                break


def sender_address(from_header):
    found = EMAIL_RE.findall(from_header or "")
    return found[-1].lower() if found else ""


# ---------------------------------------------------------------- reply classification
BOUNCE_SENDERS = ("mailer-daemon", "postmaster")
BOUNCE_SUBJECT = re.compile(r"delivery status|undeliverable|failure notice|mail delivery failed|returned mail", re.I)
STOP_RE = re.compile(
    r"\b(stop|unsubscribe|remove me|remove us|opt[- ]?out|do not (contact|email)|don'?t (contact|email)|"
    r"take me off|no longer (contact|email)|cease|spam)\b", re.I)
AUTO_RE = re.compile(
    r"automatic reply|auto-?reply|out of (the )?office|ooo\b|vacation|away from (the )?office|"
    r"no longer with|thank you for (contacting|reaching)|we will respond|mailbox (full|unavailable)", re.I)
INTEREST_RE = re.compile(r"\b(interested|tell me more|how does (this|it) work|call me|let'?s talk|send (me )?(more )?info|"
                         r"pricing|how much|sounds good)\b", re.I)


def classify(from_header, subject, text):
    """Return one of: bounce, stop, auto, interested, human. Always review 'human' and 'interested' by hand."""
    frm = (from_header or "").lower()
    subj = subject or ""
    blob = f"{subj}\n{text or ''}"
    if any(b in frm for b in BOUNCE_SENDERS) or BOUNCE_SUBJECT.search(subj):
        return "bounce"
    if AUTO_RE.search(blob):
        return "auto"
    if STOP_RE.search(blob):
        return "stop"
    if INTEREST_RE.search(blob):
        return "interested"
    return "human"
