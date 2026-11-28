# Data Brokering Outreach Workflow

An open-source, human-approved cold-outreach pipeline for introducing businesses to AI-data buyer programs through
tracked referral links, for a finder's fee.

> Most companies are sitting on a goldmine they don't know about: years of support tickets, SOPs and work orders.
> AI labs need exactly that real-world data. This workflow connects the two, and the business owner gets paid for
> records they already have.

**What it does:** it connects US businesses with roughly 20-500 employees, and years of rights-cleared operational
records (support tickets, SOPs, work orders, job notes), to AI-data buyers through public referral programs that pay
partners a finder's fee. Programs of this kind include micro1, Mode, HUMXN, Grepped, Ventra and DataOffer. They are
named here only as examples of publicly advertised programs. This repo contains no codes, accounts or endorsements,
and program terms change, so verify them yourself.

**What it never does:** hold, copy or resell data or PII; send without a tracked referral link; send without human
approval; email anyone who opted out.

## Get started with micro1

Sign up as a micro1 data partner here: [micro1 Company sign-up](https://company.micro1.ai/register/?referralCode=9643a150-310c-4d48-8027-b65ec05e52f3&utm_source=referral&utm_medium=share&utm_campaign=job_referral).
That is the maintainer's referral link and is the default in `config.example.yaml`; using it supports this project.

## How the pipeline works

```
public rosters --> crosswalk --> contact + qualify --> build queue --> human approval
                                                                          |
        daily report <-- reply triage + suppression <-- multi-inbox send (daily caps, follow-up cadence)
```

1. **Lead sourcing from public rosters** (`docs/lead-sourcing.md`, `scripts/crosswalk.py`). Start from public license
   rosters and size proxies; keep only companies in your size band. Contacts must be addresses the company publishes on
   its own site.
2. **Qualification** (`templates/qualification-checklist.md`, `scripts/qualify.py`). Score evidence for full-time desk
   headcount, years of records and tools holding them. Only QUALIFIED leads get emailed.
3. **Queue build** (`scripts/build_queue.py`). Renders a multi-step sequence per lead, assigns each lead to one inbox,
   respects per-inbox daily caps, holidays and weekends, drops suppressed addresses, role inboxes, security-gateway
   hosts and any lead with no tracked link. Every row starts as `PENDING_APPROVAL`.
4. **Human approval** (`scripts/approve_queue.py`). A person reviews samples (`validate_queue.py --show 3`) and
   approves by date range. Only `APPROVED` rows can be sent.
5. **Multi-inbox sending with daily caps** (`scripts/send_daily.py`), via [AgentMail](https://docs.agentmail.to).
   Dry run by default. Live mode re-checks suppression and replies, enforces caps, threads follow-ups as replies, and
   reads every sent message back to verify the recipient before logging it as sent.
6. **Follow-up cadence**: `followup_offsets_days` in config (default day 0, 3, 7, 14, 30). Any reply, bounce or opt-out
   cancels the rest of that lead's sequence.
7. **Reply triage** (`scripts/scan_inbox.py`). Classifies bounce / stop / out-of-office / interested / human. `--apply`
   suppresses and cancels queued rows. Interested and human replies are never auto-answered.
8. **Suppression, bounce and opt-out handling** (`scripts/suppression.py`, `data/suppression.csv`). Opt-outs suppress the
   address and (by default) the domain the same day. Keep this file forever.
9. **Daily reporting** (`scripts/daily_report.py`). Totals from the send logs, queue status, suppression by reason.

The `templates/routines/` folder has prompts for the four recurring jobs (daily send + replies, lead build, daily
report, afternoon reply check) if you want an agent or scheduler to run the loop for you. They keep the human approval
gate: an agent can build and validate a queue, but a person approves it.

## Repo layout

```
config.example.yaml     all settings, placeholders only
.env.example            AGENTMAIL_API_KEY=
scripts/                build_queue, approve_queue, validate_queue, send_daily, scan_inbox, daily_report,
                        qualify, crosswalk, suppression, common
templates/              plan.md, handoff.md, runbook.md, standing-rules.md, qualification-checklist.md,
                        sequences/ (email steps), routines/ (4 routine prompts)
examples/               tiny FAKE data (example.com) for trying everything offline
docs/                   lead-sourcing.md, ethics-and-compliance.md
```

## Setup

Requirements: Python 3.9+ and `pip install -r requirements.txt` (PyYAML only; everything else is the standard library).

```bash
cp config.example.yaml config.yaml    # git-ignored; edit it
cp .env.example .env                  # git-ignored; add AGENTMAIL_API_KEY
mkdir -p data                         # your real leads, queues, logs, suppression (git-ignored)
```

## Configuration

Everything lives in `config.yaml` (see `config.example.yaml`, which documents each key):

| Key | What it controls |
|---|---|
| `sender.*` | From name, sign-off, and the postal address CAN-SPAM requires |
| `inboxes`, `paused_inboxes` | AgentMail inboxes you own; a lead stays on one inbox for all steps |
| `daily_cap_per_inbox` | Max sends per inbox per day, all steps combined. Start low and ramp |
| `send_weekends`, `holidays` | Send-day calendar |
| `send_first_emails` | `false` pauses new step-1 emails while follow-ups continue |
| `followup_offsets_days` | Days after step 1 for each step (one `templates/sequences/stepN.txt` per entry) |
| `programs[]` | Buyer programs: `name`, `referral_link` (YOUR tracked link), `enabled`. No link = no send |
| `require_verdict`, `blocked_local_parts`, `blocked_mx_hosts` | Lead filters |
| `segments` | Niche-specific wording used by the templates |
| `suppress_domain_on_stop`, `suppress_on_auto_reply` | Opt-out handling |
| `data_dir`, `suppression_file` | Where private working files live (git-ignored) |

Secrets only come from the environment or `.env`: `AGENTMAIL_API_KEY`. Never put keys, links or inbox addresses in
tracked files.

## Try it offline (fake data, nothing is sent)

```bash
python scripts/qualify.py examples/signals.example.csv --threshold 20
python scripts/crosswalk.py --roster examples/roster.example.csv --sizes examples/sizes.example.csv
mkdir -p data
python scripts/build_queue.py --leads examples/leads.example.csv --start 2027-01-04 --out data/send_queue.csv
python scripts/validate_queue.py data/send_queue.csv --show 1
python scripts/approve_queue.py data/send_queue.csv --through 2027-01-08 --yes
python scripts/send_daily.py --offline --today 2027-01-04        # dry run, no network
python scripts/scan_inbox.py --from-json examples/messages.example.json
python scripts/daily_report.py --logs-dir examples --date 2027-01-04
```

`send_daily.py --live` refuses to run while any program's `referral_link` is a placeholder or not `https://`.

## Going live (checklist)

1. Create dedicated sending inboxes (never your main domain or a personal address). Warm up and ramp slowly.
2. Put your tracked referral link(s) in `config.yaml` and confirm the program allows third-party referral outreach.
3. Fill in a real postal address and a clear sign-off.
4. Build your first batch small (tens, not thousands). Read every sample. Run `validate_queue.py`.
5. Approve a short date range. Run `send_daily.py` (dry run), then `--live`.
6. Run `scan_inbox.py --apply` at least twice a day. Handle interested replies yourself.
7. Watch bounce rate and complaints per inbox; fix list quality before adding volume.

## Ethics and compliance

Read `docs/ethics-and-compliance.md` before sending anything. In short:

- **Never hold or resell data or PII.** The company keeps its records. The buyer program handles intake, consent and
  contracts. You only make an introduction and keep outreach metadata.
- **Only send with a tracked referral link** and an honest disclosure that you are paid a referral fee.
- **Honor opt-outs** immediately and permanently; keep the suppression list and send logs.
- **CAN-SPAM**: accurate headers and subjects, a valid postal address, a working opt-out in every email. Other laws may
  apply outside US B2B (state law, CASL, GDPR/PECR). This is not legal advice.
- **Human approval** for batches and for every reply to a prospect.
- **No promises** about prices, outcomes or timelines, and no invented statistics.
- Regulated or sensitive records (health, financial, call recordings without consent): stop and escalate.

## Status and expectations

This is a workflow, not a guarantee. Cold outreach for an unfamiliar offer converts rarely; measure honestly and treat
a low response as information about your list and offer. Buyer programs change their rules and payouts without notice.

## License

MIT, see `LICENSE`. Copyright The Contributors.
