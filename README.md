# B2B Prospect Enrichment Agent

A Claude skill that turns a raw list of company names into a clean, deduplicated
prospect file — decision-maker contacts, work emails, LinkedIn URLs, and website
signals — while staying inside the rate limits and account-safety rules that keep
a real sales motion alive.

I built the original version of this as a product marketer to take SDR busywork
off the table during a go-to-market launch. **This is the sanitized, region-agnostic
demo:** the architecture and operating discipline are intact; all client data,
target lists, and credentials are gone.

---

## Why a PMM built an agent

Product marketing lives or dies on how fast the team can reach the *right*
accounts with the *right* message. The bottleneck is rarely the message — it's the
hours lost turning messy company lists into something a rep can actually act on.

So I treated it as an ops problem and built an agent for it. What I cared about:

- **It has to be safe to run.** An enrichment bot that gets a Sales Nav seat banned
  is worse than no bot. Most of the design is restraint — delays, hard daily caps,
  immediate stop on any captcha.
- **It has to be honest about hit rates.** The README sets *realistic* expectations
  (40–60% contact discovery, 25–40% email match on mid-market) instead of promising
  magic. Stakeholder trust is a PMM deliverable too.
- **It has to never lose work.** State is flushed to a master file every 10 rows,
  so a crash costs minutes, not a morning.
- **It stays in its lane.** It collects data. It does not score, qualify, or send.
  Those are human decisions, and the skill refuses to make them.

## What it does

**Mode 1 — Enrich:** drop in an xlsx/csv of company names (+ optional city). Get
back the same list enriched with decision-maker contacts, emails, LinkedIn URLs,
and a website check.

**Mode 2 — Discover:** no list yet. The agent pulls companies in a target segment
from public directories, filters by your criteria, dedups, then runs Mode 1 on the
survivors.

## How it works

```
inputs/  ──▶  validate_input.py  ──▶  dedup.py  ──▶  per-company enrichment loop
   (xlsx)        (columns,            (vs. master)      (match ▸ decision makers
                  in-file dedup)                          ▸ email ▸ website)
                                                               │
                                          every 10 rows ▼
                                              merge_output.py ──▶ master/ (crash-safe)
                                                               │
                                                               ▼
                                                          outputs/batch_<date>.xlsx
```

The human stays in the loop where it matters: they supply authenticated browser
sessions, define the target titles, and approve batch sizes. The agent never logs
in, never bypasses a paywall, and never sends a message.

## Repo layout

```
b2b-prospect-enrichment-agent/
├── SKILL.md                       ← the skill definition Claude reads
├── README.md                      ← this file
├── references/
│   ├── enrichment_workflow.md     ← per-company sub-flow + email confidence mapping
│   └── output_schema.md           ← canonical columns, types, dedup invariants
├── scripts/
│   ├── normalize.py               ← name / city / URL normalization for dedup
│   ├── validate_input.py          ← column checks + in-file dedup
│   ├── dedup.py                   ← drop rows already in master
│   ├── merge_output.py            ← crash-safe append to master
│   └── build_example_input.py     ← regenerate the fictional sample input
├── inputs/                        ← drop your company lists here (gitignored)
├── outputs/                       ← per-batch enriched files (gitignored)
└── master/                        ← cumulative deduplicated file (gitignored)
```

## Quick start

```bash
pip install pandas openpyxl
python scripts/build_example_input.py          # writes inputs/example_input.xlsx
python scripts/validate_input.py inputs/example_input.xlsx
```

Then, inside Claude with a browser-automation MCP and your own logged-in sessions,
point the skill at the validated file and let it run the enrichment loop described
in `SKILL.md`.

## Design notes worth reading

- **`normalize.py`** is the quiet workhorse — accent stripping, iterative legal-suffix
  removal, and city aliasing so `Acme Analytics, Inc.` and `ACME ANALYTICS` collapse
  to one key. Extend `LEGAL_SUFFIXES` for your market.
- **Dedup is a three-layer net:** in-file → against master → contact-level on
  LinkedIn URL and email. The same person showing up under two firms gets caught.
- **`email_confidence < 60` means "validate before sending."** The schema carries the
  uncertainty forward instead of hiding it.

## What this is not

Not a turnkey scraper, and not a growth-hack that ignores platform limits. It's a
documented, restrained agent that shows how I think about putting AI to work inside
a real go-to-market — usefully, safely, and honestly.

---

*Built by [Alexandra Khomenok](https://www.linkedin.com/in/alexandra-khomenok/) —
product marketer working at the intersection of GTM and applied AI. MIT licensed.*
