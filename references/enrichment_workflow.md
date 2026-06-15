# Enrichment Workflow (per company)

The single-company sub-flow the agent repeats for every row. Driven through a
browser automation MCP (e.g. Claude in Chrome) against tools the operator is
already logged into. Nothing here bypasses a login or a paywall — the human
provides authenticated sessions; the agent only navigates and reads.

## Step 1 — Company match (LinkedIn Sales Navigator or any company directory)

1. Search the company name (+ city if available).
2. If exactly one confident match: continue.
3. If fuzzy / multiple candidates: pick the best by city + website, and write
   `fuzzy_name_verify` into `notes` so a human double-checks later.
4. If zero matches: write a row with `notes: "no_directory_match"` and stop for
   this company.

## Step 2 — Decision-maker selection

Pull people at the matched company whose titles fall in the target set for this
run (the operator defines the target titles up front — e.g. founder, owner,
head of <function>, VP, C-level). Take up to N per company (default 2–3).

If the company exists but has no target-role people: write a row with
`notes: "no_target_roles"`.

## Step 3 — Email enrichment (Apollo / Hunter / pattern)

For each selected contact, resolve a work email and a confidence score:

- Apollo numeric score → use directly (0–100).
- Hunter categorical → map: `high=85, medium=60, low=35, unknown=null`.
- Website-scraped or pattern-guessed → cap confidence at 50 and set
  `email_source` accordingly.

`email_confidence < 60` means **validate before sending, not send blind.**

## Step 4 — Website check

Visit the company's branded domain (not social, not a directory page) and record:
- `has_website` = Y/N
- `website_url`
- `software_mentions` = only brands **literally visible** on the site. Never infer
  a stack from industry assumptions.

## Step 5 — Write row(s)

Emit one row per contact using the schema in `output_schema.md`. A company with
no contact still emits one row so nothing is silently dropped.

## Email confidence mapping (reference)

| Source | Confidence written |
|---|---|
| Apollo numeric | use as-is (0–100) |
| Hunter high | 85 |
| Hunter medium | 60 |
| Hunter low | 35 |
| Hunter unknown | null |
| Website scrape / pattern guess | ≤ 50 |
