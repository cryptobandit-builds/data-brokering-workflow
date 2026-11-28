# Email sequence templates

One file per step. The first line is `Subject: ...`, then a blank line, then the body.
Steps 2 and later are sent as replies in the same thread, so their subject is only used if no earlier message exists.

Placeholders (filled by `scripts/build_queue.py` from your leads file and `config.yaml`):

| Placeholder | Meaning |
|---|---|
| `{company}`, `{company_poss}` | short company name (corporate suffix removed) and its possessive |
| `{label}` | segment label, e.g. "field service" |
| `{records}` | the kinds of records typical for the segment |
| `{systems}` | the software those records usually live in |
| `{program}` | the buyer / referral program name |
| `{referral_link}` | YOUR tracked referral link for that program |
| `{signoff}` | sign-off from config |

The footer (disclosure, stop line, postal address) is appended automatically to every email and is not optional.

Rules the copy follows (keep them if you edit):

- One program and one tracked link per email. Never name a program you have no tracked link for.
- Never promise a price, outcome or timeline, and do not invent statistics. Say what the program itself publishes, or nothing.
- You are an independent referral partner, not the buyer's agent. Say so.
- Plain text plus a simple HTML copy. One link. No attachments, no tracking pixels.
- Short: 40-100 words for step 1.
