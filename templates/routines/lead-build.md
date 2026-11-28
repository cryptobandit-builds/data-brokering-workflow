# Routine: lead build

Goal: add newly qualified companies to the pipeline. Sends nothing. Read `standing-rules.md` and `docs/lead-sourcing.md`.
Skip this routine entirely while the owner has paused first emails.

1. Pull candidates from the public rosters and size sources in use (`scripts/crosswalk.py`). Work only on companies
   not already in leads, the queue, dropped leads or the suppression list.
2. Find each company's website and a contact address that is **published on the company's own site, on its own
   domain**. No guessing addresses, no purchased contact lists, nothing behind a login.
3. Drop role addresses (support, help, dispatch, careers), security-gateway mail hosts, regulated or excluded industries,
   and anything suppressed.
4. Run the qualification check (`templates/qualification-checklist.md`, `scripts/qualify.py`). Only QUALIFIED leads proceed.
5. Match each lead to exactly one enabled program that has a tracked referral link. No link, no lead.
6. Write the new leads to `data/leads.csv`, run `scripts/build_queue.py`, then `scripts/validate_queue.py`. Rows stay
   `PENDING_APPROVAL`. Never run `approve_queue.py --yes` yourself.
7. Update `handoff.md` with yield per source (sourced -> sized -> found site -> qualified). If a source is exhausted, say so.
8. Message the owner only if the build failed or the pipeline will run dry within N days.
