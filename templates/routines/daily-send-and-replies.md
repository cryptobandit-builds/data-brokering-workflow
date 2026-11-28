# Routine: daily send + replies

You run the daily send for the data-brokering outreach workflow in YOUR_REPO_PATH. Read `standing-rules.md`,
`runbook.md` and `handoff.md` first. Never send anything that a human has not approved.

1. Run `python scripts/scan_inbox.py --since <timestamp of last scan>` across ALL active inboxes listed in
   `config.yaml` (do not rely on a hard-coded list in this prompt; new or removed inboxes must be picked up from config).
2. Apply opt-outs, bounces and out-of-office replies with `--apply`. List every `interested` or `human` reply for the
   owner and draft (do not send) a reply that re-shares the tracked referral link and promises no price or terms.
3. Dry run: `python scripts/send_daily.py`. Check due count, per-inbox counts (all <= cap) and skips. If the dry run
   shows anything unexpected (cap exceeded, missing link, suppressed rows due), stop and report instead of sending.
4. Live: `python scripts/send_daily.py --live`. If a send's recipient cannot be verified, the run halts: stop and report.
5. Append nothing to logs by hand. Update `handoff.md` (rewrite, do not append) with today's counts from the logs.
6. Report to the owner only if something is broken or a human reply needs a decision. Otherwise stay quiet.
