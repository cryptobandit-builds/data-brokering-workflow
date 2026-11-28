# Standing Rules (template)
Owner: YOUR_NAME_OR_TEAM
Last refreshed: YYYY-MM-DD

These are the never-break rules. Do not copy them into plan.md, handoff.md or runbook.md; link here instead.
Change a rule only on the owner's explicit, written instruction, and record the date and the wording here.

1. **No data, no PII, no resale.** We never hold, store, copy or resell any customer dataset or personal information.
   We make introductions and keep metadata only (company, domain, stage, dates).
2. **Keep other businesses' data out.** Never use data from any other business, product, lending/CRM/SMS/call system or
   personal account you run. Outreach lists come only from public sources listed in `docs/lead-sourcing.md`.
3. **Tracked link or agreement before any introduction.** Every outbound email carries the program's tracked referral
   link. No link, no send. If a program has no link, use a signed NCNDA/partner agreement before any intro, never a bare email.
4. **Human approval.** Drafts only. Nothing goes out until the owner approves the batch (`approve_queue.py --yes`).
   Replies to prospects who answered are drafted for the owner and approved one at a time.
5. **Sender identity.** Send only from inboxes created for this workflow. Never send from your main business domain or
   a personal address. Every email carries an honest sender name, a referral disclosure, a working opt-out line and a
   valid postal address.
6. **Honor opt-outs immediately.** Any "stop", unsubscribe, complaint or angry reply -> suppress address and domain the
   same day and cancel remaining steps. Keep `suppression.csv` and send logs forever.
7. **Anyone who replies leaves the automated sequence.** Humans take it from there.
8. **Caps.** Max N emails per inbox per day (all steps combined). Ramp slowly. Skip holidays (and weekends if configured).
9. **Deliverability guardrail.** Review any inbox with bounce rate over 3% or any spam complaint before more sends.
   Fix list quality; pause the inbox if complaints continue.
10. **No unsourced claims.** No invented statistics, no promised prices, outcomes or timelines, no naming of programs
    you have no tracked link for, no implying past deals you do not have.
11. **Repo hygiene.** Docs carry company names or domains only, never contact emails or person names. Never paste
    lead PII into chat, issues or commits.
12. **Buyer scope.** Use only the programs enabled in `config.yaml`. Re-verify each program's terms (and whether it
    allows third-party referral outreach) before each campaign.
