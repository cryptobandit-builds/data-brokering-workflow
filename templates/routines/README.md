# Routine prompt templates

Four recurring jobs. Paste each prompt into whatever scheduler or agent runner you use (cron plus an LLM agent, a
hosted agent scheduler, etc.). Suggested times are local to the sending region. Replace the `YOUR_*` placeholders.

| Routine | When | Default state |
|---|---|---|
| `daily-send-and-replies.md` | weekday mornings (about 08:45) | enabled |
| `lead-build.md` | before the send (about 07:00) | enabled only while you are adding new first emails |
| `daily-report.md` | mid-morning (about 09:30) | enabled |
| `afternoon-reply-check.md` | afternoon (about 14:15) | enabled, silent if nothing is new |

All four inherit `standing-rules.md`. If a routine and a standing rule disagree, the standing rule wins.
