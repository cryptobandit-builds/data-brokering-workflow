# Routine: daily report

Produce the factual daily report for the owner. Do not spin. Include zeros.

1. Run `python scripts/daily_report.py --date <today>`.
2. Add what the script cannot see: interested replies (company/domain only), opt-outs and bounces since the last
   report, bounce rate per inbox, any spam complaint, anything waiting on an owner decision.
3. Check the program partner portal(s) for referrals/signups only through approved means (a person signs in; never store
   or request portal credentials in the repo). Report "not checked" if you could not.
4. Show all-time totals computed from the send logs, not from memory.
5. Deliver the report to the owner. Keep it short: totals, today's counts, what needs attention.
