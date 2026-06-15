"""Merge batch output into master file.

Appends new rows, updates last_seen_date on already-present rows (matched by
linkedin_url or email), preserves dedup invariants.

Usage:
    python merge_output.py <batch_file.xlsx> <master_file.xlsx>

If master does not exist, creates it from the batch.
"""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from normalize import dedup_key, normalize_linkedin_url  # noqa: E402

# Canonical column order from references/output_schema.md
CANONICAL_COLUMNS = [
    "company_name",
    "city",
    "state",
    "source_list",
    "company_type",
    "contact_name",
    "contact_title",
    "linkedin_url",
    "email",
    "email_confidence",
    "email_source",
    "has_website",
    "website_url",
    "software_mentions",
    "phone",
    "notes",
    "enriched_date",
    "last_seen_date",
    "batch_id",
]


def load_if_exists(path: Path) -> pd.DataFrame | None:
    if not path.exists():
        return None
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, dtype=str, keep_default_na=False)
    return pd.read_excel(path, dtype=str, keep_default_na=False)


def ensure_columns(df: pd.DataFrame) -> pd.DataFrame:
    for col in CANONICAL_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    # Reorder + drop unknown columns
    return df[CANONICAL_COLUMNS]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("batch_file", type=Path)
    ap.add_argument("master_file", type=Path)
    args = ap.parse_args()

    batch = load_if_exists(args.batch_file)
    if batch is None:
        print(f"ERROR: batch file not found: {args.batch_file}", file=sys.stderr)
        return 2

    batch.columns = [c.strip().lower() for c in batch.columns]
    batch = ensure_columns(batch)

    today = date.today().isoformat()
    # Stamp dates on any blanks
    batch["enriched_date"] = batch["enriched_date"].replace("", today)
    batch["last_seen_date"] = batch["last_seen_date"].replace("", today)

    master = load_if_exists(args.master_file)
    if master is None or len(master) == 0:
        args.master_file.parent.mkdir(parents=True, exist_ok=True)
        batch.to_excel(args.master_file, index=False)
        print(f"Created new master with {len(batch)} rows at {args.master_file}")
        return 0

    master.columns = [c.strip().lower() for c in master.columns]
    master = ensure_columns(master)

    # Build lookup sets from master
    def contact_key(row) -> str:
        lu = normalize_linkedin_url(row.get("linkedin_url", "") or "")
        if lu:
            return f"linkedin:{lu}"
        email = (row.get("email", "") or "").strip().lower()
        if email:
            return f"email:{email}"
        # Company with no contact - key on company + notes variant
        return f"company_only:{dedup_key(row.get('company_name', ''), row.get('city', ''))}:{row.get('notes', '')}"

    master["_key"] = master.apply(contact_key, axis=1)
    batch["_key"] = batch.apply(contact_key, axis=1)

    master_keys = set(master["_key"].tolist())

    # Split batch
    update_mask = batch["_key"].isin(master_keys)
    to_update = batch[update_mask]
    to_append = batch[~update_mask]

    # Update last_seen_date on master rows that reappeared
    if len(to_update) > 0:
        updated_keys = set(to_update["_key"].tolist())
        master.loc[master["_key"].isin(updated_keys), "last_seen_date"] = today

    # Append new rows
    combined = pd.concat(
        [master.drop(columns=["_key"]), to_append.drop(columns=["_key"])],
        ignore_index=True,
    )

    args.master_file.parent.mkdir(parents=True, exist_ok=True)
    combined.to_excel(args.master_file, index=False)

    print(f"Batch: {len(batch)} rows")
    print(f"  Appended: {len(to_append)}")
    print(f"  Already present (last_seen updated): {len(to_update)}")
    print(f"Master now: {len(combined)} rows")
    print(f"Written: {args.master_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
