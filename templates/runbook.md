# Runbook (template)
Scope: this workflow only. Rules live in standing-rules.md.

## Files (all under data/, git-ignored)
- `leads.csv` company-level leads: matched_program, contact_email (published on the company's own site), hc_verdict
- `send_queue.csv` rendered emails: lead, email, inbox, step, send_date, subject, body, html, program, status
- `suppression.csv` never-email list: email, domain, reason, date_added, source
- `send_log_YYYY-MM-DD.csv` one row per send, written after the recipient is verified

## 0. Gate
Nothing sends until the owner approves a batch: `PENDING_APPROVAL -> APPROVED` via `approve_queue.py --yes`.

## 1. Build
`build_queue.py --leads data/leads.csv --start YYYY-MM-DD --out data/send_queue.csv`, then `validate_queue.py`.
Drops: suppressed, role addresses (support@, help@...), security-gateway MX, not QUALIFIED, no tracked link.

## 2. Daily send (business days, recipient morning)
1. `scan_inbox.py --since <last check>` and handle everything (see 3). Apply suppression first.
2. `send_daily.py` (dry run). Check due count, per-inbox counts, skips.
3. `send_daily.py --live`. Each send is read back; if the recipient does not match, the run stops.
4. `daily_report.py`.

## 3. Reply handling (check every inbox at least twice a day)
- Interested / questions -> stage interested, sequence stops, draft a reply that re-shares the tracked link.
  Never promise prices or terms. Owner approves the reply.
- Stop / unsubscribe / angry / complaint -> suppress email + domain, stage closed_lost. Same day.
- Hard bounce -> suppress the address, stage needs_contact. Soft bounce: retry once after 2 days, then treat as hard.
- Out of office -> pause that address; resume after the return date if you choose.
- Wrong person -> thank them; email a colleague only if they gave a business address; log "referred by reply".
- Already talking to a buyer -> note it; do not register them with another program; stage closed_conflict.
- Regulated data concerns (health, financial, call recordings without consent) -> do not proceed; escalate to the owner.

## 4. Follow-ups
Cadence comes from `followup_offsets_days`. Skip remaining steps on any reply, bounce, suppression hit or closed lead.

## 5. Weekly
Review bounce rate per inbox and per mail host, complaint count, reply rate, yield per lead source. Re-verify program
terms. Summarize to the owner.

## 6. Backups
Before any bulk edit of a queue, copy it to `data/bak_<date>/`. Keep suppression and send history.
