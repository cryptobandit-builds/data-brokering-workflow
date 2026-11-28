# Examples (all fake)

Every company, person-less contact, domain and message here is invented. Domains use `example.com`, which is reserved
for documentation and cannot receive mail. Do not replace these with real data inside this repo; keep real files under
`data/` (git-ignored).

| File | Used by |
|---|---|
| `leads.example.csv` | `scripts/build_queue.py` |
| `signals.example.csv` | `scripts/qualify.py` |
| `roster.example.csv`, `sizes.example.csv` | `scripts/crosswalk.py` |
| `messages.example.json` | `scripts/scan_inbox.py --from-json` |
| `send_log_2027-01-04.csv` | `scripts/daily_report.py --logs-dir examples` |

See the README "Try it offline" section for the commands.
