# Output Schema

Exact column spec for the master file and per-batch outputs. Do not deviate — scripts and downstream tools depend on these names.

## Columns (in order)

| Column | Type | Required | Allowed values / notes |
|---|---|---|---|
| `company_name` | string | yes | As written on LinkedIn if found there, otherwise from input |
| `city` | string | no | Use value from input. If the directory shows a different city for the matched office, keep input value, note mismatch in `notes` |
| `state` | string | no | State / region |
| `source_list` | string | yes | Origin of the lead: e.g. "directory_x", "crunchbase", "linkedin_search", "manual" — or semicolon-joined if multi-source |
| `company_type` | string | no | Free-form segment label, e.g. "agency", "fintech", "other" |
| `contact_name` | string | no | Full name. Empty if company found but no target-role contact found |
| `contact_title` | string | no | Exact title from LinkedIn — do not paraphrase |
| `linkedin_url` | string | no | Public URL form `https://www.linkedin.com/in/<handle>`. If only Sales Nav URL available, prefix with `salesnav:` |
| `email` | string | no | Single email only, lowercase. Never concatenate |
| `email_confidence` | integer | no | 0-100. Null if no email. See mapping in `enrichment_workflow.md` |
| `email_source` | string | no | "apollo", "hunter", "guessed_pattern", "website_scrape", or null |
| `has_website` | string | yes | "Y" or "N" |
| `website_url` | string | no | Company's branded domain only. No directory pages, no social media |
| `software_mentions` | string | no | Comma-separated list of software brands literally found on the website. Empty string if none found. Do not infer |
| `phone` | string | no | E.164-ish format if available. Null if not |
| `notes` | string | no | Free text for flags: "no_directory_match", "fuzzy_name_verify", "location_mismatch_verify", "no_target_roles", "apollo_failed", "apollo_ambiguous", "apollo_no_email", "personal_email_only", "daily_limit_hit", etc. |
| `enriched_date` | date | yes | ISO date (YYYY-MM-DD) when this row was enriched |
| `last_seen_date` | date | yes | ISO date — updated on every re-enrichment. Equals `enriched_date` on first write |
| `batch_id` | string | yes | Identifier like "batch_2026-04-23_01" linking rows to a run |

## Row granularity

One row per contact. A company with 3 decision makers produces 3 rows, sharing company-level fields.

A company with no contact found still produces 1 row — company fields filled, contact fields empty, `notes` explains why.

## Dedup invariants

In the master file:
- `linkedin_url` must be unique across all non-null values (contacts dedup key)
- `(company_name_normalized, city_lowercased)` combo should not repeat UNLESS the rows represent different contacts at the same company
- `email` must be unique across all non-null values (catches the same person listed under multiple firms)
