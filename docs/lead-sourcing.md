# Lead sourcing from public rosters

The workflow finds companies, not people. It starts from public records and only ever contacts a business address the
company itself publishes.

## Typical sources (all public, no login)
- **Professional and trade license rosters** published by state boards (contractor, electrical, plumbing, mechanical
  boards and similar). They list business names and license types, often with a city and sometimes a business domain.
- **Size proxies** to cross-reference by name and state: retirement-plan (Form 5500 style) participant counts,
  dated pandemic-loan job counts, workplace injury-log establishment sizes. These are ceilings or rough estimates, not desk counts.
- **Company websites** for the contact page, team page and the software they mention.

Check each source's terms of use. Do not scrape behind a login, do not bypass rate limits or access controls, and do not
buy or enrich contact data before a company passes qualification.

## Funnel
1. **Roster** -> normalized company list (`name`, `state`, `license_type`).
2. **Crosswalk** against a size source: `scripts/crosswalk.py --min 20 --max 500`. Output is a candidate list only.
3. **Website + contact**: find the company's own site; use an address published on that site, on the company's own domain.
   Prefer a general business inbox; drop role addresses (support, help, dispatch, careers, billing).
4. **Mail host check**: look up the MX host. Drop security-gateway hosts (they often reject cold mail and are a sign of
   a different buyer persona). Tag Google / Microsoft / other and compare bounce and reply rates by host.
5. **Qualification**: `templates/qualification-checklist.md`, `scripts/qualify.py`.
6. **Match one program** that has a tracked referral link and whose published criteria the company plausibly meets.
7. **Dedupe** against leads, queue, dropped leads and suppression before every build.

## Exclusions
Drop companies that are government contractors or serve government, collections firms, suppliers/resellers, software
vendors (not operators), and anything the target program excludes (regulated sectors such as health or financial
services are common exclusions; read the program's rules).

## Record the source
Keep `contact_source` (the page URL) for every lead so you can answer "how did you get my address?" truthfully.
Keep source URLs in your private data files, not in this repo.

## Yield expectations
Most roster rows fall out at each step. Track yield per source (roster rows -> sized -> site found -> qualified) and
retire a source when it stops producing. Do not lower the qualification bar to hit a volume target.
