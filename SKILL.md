---
name: b2b-prospect-enrichment
description: Turn a raw list of B2B company names into a clean prospect file with decision-maker contacts, emails, and LinkedIn URLs. Use this skill whenever the user shares a list of companies and asks to "enrich", "find decision makers", "build a prospect list", "add emails and LinkedIn URLs", or wants to discover companies in a segment and then enrich them. Two modes — Mode 1 enriches an existing xlsx/csv of company names (+ optional city); Mode 2 discovers companies in a target segment from public directories, then runs Mode 1 enrichment on each.
---

# B2B Prospect Enrichment

Turns raw company lists into a clean prospect file with decision-maker contacts,
emails, and LinkedIn URLs. Built for SDRs, founders, and PMMs running targeted
outreach. Region- and industry-agnostic — you define the target titles and the
source lists.

> This is a portfolio / demo version of an agent I originally built for a live
> go-to-market motion. All client-specific data, target lists, and credentials
> have been removed. It documents the **architecture and operating discipline**,
> not a turnkey scraper.

## When to use

- Enrich an existing company list with decision-maker contacts
- Find decision makers at companies in a given segment
- Add emails and LinkedIn URLs to a company list
- Refresh an existing prospect sheet (re-stamp `last_seen_date`, add new finds)

Two modes:
- **Mode 1 (primary)**: input is a list of company names (+ optional city) → enriched contacts
- **Mode 2 (secondary)**: no input list → discover companies from public directories, then enrich

Always confirm which mode before starting. If the user dropped a file with
company names, it is almost certainly Mode 1.

## Preflight checklist

Before touching any data, confirm these. If any are missing, stop and say so.

1. **Input file** (Mode 1). xlsx or csv in `inputs/` with at minimum a
   `company_name` column. `city` strongly recommended for match quality.
2. **Authenticated browser sessions.** The operator must be logged into whatever
   tools the run uses (e.g. LinkedIn Sales Navigator, Apollo) in a browser the
   automation MCP can see. Verify you land on the app, not a login screen. The
   agent never logs in or bypasses auth — the human supplies the session.
3. **Master file** in `master/`. The deduplicated cumulative file. If missing,
   create it from `assets/output_template.xlsx`.
4. **Batch size.** Default 25 companies per run. See anti-ban discipline before
   going higher.
5. **Target titles.** The operator defines which roles count as decision makers
   for this run. Do not assume.

## Mode 1: enrich existing list

1. `scripts/validate_input.py <file>` — checks columns, dedups within file.
2. `scripts/dedup.py <file> <master>` — drops anything already in master.
3. For each remaining company, run the per-company sub-flow in
   `references/enrichment_workflow.md` (match → decision makers → email → website).
4. Every 10 companies, `scripts/merge_output.py <batch> <master>` (crash safety).
5. On completion, save `outputs/batch_<YYYY-MM-DD>.xlsx` and summarize.

## Mode 2: discover companies

1. Pull a public directory / source the operator names (web fetch or browser).
2. Filter by the operator's criteria (funding, size, active LinkedIn presence, etc.).
3. Deduplicate against master.
4. Feed survivors into the Mode 1 sub-flow.

Mode 2 target roles are usually broader (C-level, VP Operations, Head of <function>).

## Anti-ban discipline (non-negotiable)

LinkedIn and similar tools actively detect automation. These rules protect the
operator's account.

- Random 3–7s delay between page loads (`time.sleep(random.uniform(3, 7))`).
- Never more than one Sales Nav tab at once.
- On any captcha / "unusual activity" / checkpoint: **stop immediately, do not
  retry, wait 4+ hours.**
- Hard cap per seat per day: ~40 company searches + ~120 profile views.
- Respect each tool's separate reveal/credit limits; track usage per run.
- If asked for >40 in a batch, push back — do not quietly run it sequentially.

## Deduplication rules

Company-level dedup happens **before** enrichment. See `scripts/normalize.py`.

- Lowercase, strip accents, strip legal suffixes (Inc, Ltd, GmbH, S.A., …),
  strip punctuation, collapse whitespace.
- Primary key: `normalized_name + city_lowercase`.
- Secondary: LinkedIn company URL if present.
- Contact-level dedup: unique on `linkedin_url`, then `email`.

## Output schema

Exact columns in `references/output_schema.md`. Downstream tooling expects those
names — do not deviate.

## What this skill does NOT do

Hard rules — these are human work, not the agent's:
- No lead qualification / scoring / fit-guessing
- No company size / revenue / portfolio estimation
- No guessing the software stack beyond what is literally on the website
- No sending outreach, DMs, or emails
- No writing personalized copy — data collection only

## Failure handling

- Flush to master every 10 companies. A crash on company 23 of 25 loses ≤2 rows.
- Zero directory match → row with `notes: "no_directory_match"`.
- Company found, no target roles → `notes: "no_target_roles"`.
- Email lookup fails on a valid profile → `email: null, notes: "apollo_failed"`.
- Never skip a company silently — every input row yields ≥1 output row.

## Realistic performance (set expectations up front)

- Contact discovery: ~40–60% of names yield ≥1 decision maker (smaller firms
  often have no LinkedIn presence at all).
- Email enrichment: ~25–40% on mid-market non-US/EU; higher for US/EU enterprise.
- ~45–60 min per batch of 25, including delays.
- Sustainable ~40–60 enriched contacts/week per seat. 100+/week needs two seats
  or quality drops.

## Bundled scripts

- `scripts/validate_input.py <input>` — column checks + in-file dedup
- `scripts/dedup.py <input> <master>` — drop rows already in master
- `scripts/merge_output.py <batch> <master>` — append batch, update last_seen
- `scripts/normalize.py` — importable name/city/URL normalization helpers
- `scripts/build_example_input.py` — regenerate the fictional sample input
