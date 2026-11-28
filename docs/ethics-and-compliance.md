# Ethics and compliance

This tool sends commercial email to businesses. You are responsible for how you use it. Not legal advice.

## Principles
1. **You never hold the data.** The business keeps its records. The buyer program handles intake, valuation, consent and
   contracts. You make an introduction through the program's tracked referral link and keep only metadata about outreach.
2. **Never resell or copy PII or datasets**, and never use data from any other business or product you run.
3. **Honest outreach.** Real sender name, accurate subject lines, a plain statement that you are an independent referral
   partner who is paid a referral fee if the company licenses data through the program. No fake urgency, no fake replies, no invented stats.
4. **No promises.** Never quote prices, outcomes or timelines. Say "depends on volume, quality and the rights the owner can grant".
5. **Only with a tracked referral link.** An email without one earns nothing and invites the recipient to bypass you. Do not
   name programs you have no tracked link for.
6. **Check program terms.** Confirm the program permits third-party referral partners and cold outreach before sending. Terms change.
7. **Human approval.** A person approves each batch and every reply to a prospect who answered.
8. **Honor opt-outs immediately and permanently.** Keep the suppression list and logs.
9. **Respect the recipient's rights over their records.** Records may contain customer or employee personal information,
   health or financial data, or call recordings made without consent. If the owner mentions any of that, stop and escalate;
   do not proceed until a qualified person (legal counsel / the buyer's compliance team) has weighed in.

## CAN-SPAM checklist (US)
- Accurate From / Reply-To and subject lines.
- Identify the message as an advertisement where required, and disclose the relationship (this workflow adds a referral disclosure).
- Valid physical postal address in every email (`sender.postal_address`).
- A clear, working opt-out in every email, honored within 10 business days (this workflow honors it the same day).
- You remain responsible for what a vendor or program sends on your behalf.

Other rules may apply (state laws, CASL in Canada, GDPR/PECR in the EU and UK, which are stricter for B2B contacts in
some cases). This workflow is designed for US business-to-business outreach to published business addresses.

## Deliverability is part of ethics
- Use dedicated inboxes, ramp volume slowly, keep plain text with one link, no tracking pixels, no attachments.
- Do not email unverified addresses in bulk. Drop role addresses and security-gateway hosts.
- Review any inbox with high bounce rates or any spam complaint before sending more.
- Low or zero response is a signal about your offer or list, not a reason to raise volume.

## What the repo must never contain
Real leads, contact emails or names, send logs, suppression lists, referral links or codes, API keys, or inbox addresses.
`.gitignore` excludes working data and secrets; keep it that way.
