# Routine: afternoon reply check

A second look at replies, so opt-outs are honored the same day.

1. Run `python scripts/scan_inbox.py --since <timestamp of the last scan>` over all active inboxes in `config.yaml`.
2. If nothing new arrived: log nothing, message nobody, stop.
3. Otherwise run with `--apply` to suppress opt-outs and bounces and cancel remaining queue rows for anyone who replied.
4. For `interested` or `human` replies, draft a reply for the owner's approval. Never send it yourself.
5. Update `handoff.md` and message the owner only about replies that need a decision.
