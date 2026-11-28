# Qualification checklist (template)
Purpose: before any email goes out, decide whether a company plausibly meets the **program's** requirements, chiefly
enough **full-time desk employees** (people who work in software and email every day), years of retained records,
and several tools holding those records. Thresholds change; re-check them with each program for every campaign.
This is a screening aid, not legal or eligibility advice.

## 1. Definitions
- **Desk employee:** current, full-time, W-2 employee who works in software and email daily. Owners and executives,
  office managers, estimators, project managers, dispatchers, schedulers, CSRs, AP/AR, HR, purchasing, designers, marketing, IT.
- **Does not count:** field technicians, installers, crews, drivers, warehouse staff, part-timers, 1099 subs, offshore
  VAs, seasonal staff.
- **Team location:** count US-based staff only unless the program says otherwise.

## 2. Evidence tiers
- **A - direct (can decide):** (A1) the owner or ops lead confirms the desk count; (A2) a team page naming office roles;
  (A3) a people search at the company limited to current office titles and the right country.
- **B - leaked evidence (needs two independent families):** vendor case studies from their own software vendors; job
  ads that name the stack; registries (state license boards, retirement-plan filings, dated loan-program data, injury
  logs: size proxies and ceilings, not desk counts); org signals (several office locations, department inboxes).
- **C - physical (secondary only):** office floor plans or lease listings, satellite view of parking. Never the verdict.
- **Not evidence:** database "employee count" bands. They mix field and office staff and are often stale.

## 3. Scoring (implemented in `scripts/qualify.py`)
Owner-confirmed A at or above threshold = 10. Other A = 4. Each independent B family = 2. C = 1 (max 1).
Any signal whose high end is below threshold = -3.
Hard fails: team offshore; under ~3 years of history; excluded industry for that program; already applied with the
program; fewer than ~5 tools holding the records.

## 4. Verdicts
| Verdict | Rule | Action |
|---|---|---|
| QUALIFIED | owner-confirmed >= threshold, or score >= 6 with low estimate >= threshold | OK to email; still confirm the count with the owner before they submit |
| CONFIRM | score 3-5 | Email only with a question asking for the current desk count first |
| UNCERTAIN | only tier C, or conflicting signals | Do not email; research more |
| FAIL | high estimate far below threshold, or any hard fail | Do not email for this program |

## 5. Five answers to record before any handoff
1. Current full-time desk headcount (owner-confirmed). 2. Company and team location. 3. Years of retained records.
4. Tools holding the records and when each started. 5. Who owns the records and who can approve licensing them.

## 6. Guardrails
- Never quote a headcount back to the owner as fact ("we see you have 24 office staff"). Ask instead.
- Do not scrape behind logins, use sources that breach their terms, or buy contact data before the company passes the check.
- Keep an evidence URL for every signal.
- Contact addresses must be published on the company's own site, on its own domain.
