"""Dedup input list against master file.

Outputs list of companies ready for enrichment (not already in master).

Usage:
    python dedup.py <input_file.xlsx> <master_file.xlsx>

If master does not exist, all input rows are considered new.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from normalize import dedup_key, normalize_linkedin_url  # noqa: E402


def load_if_exists(path: Path) -> pd.DataFrame | None:
    if not path.exists():
        return None
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, dtype=str, keep_default_na=False)
    return pd.read_excel(path, dtype=str, keep_default_na=False)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input_file", type=Path)
    ap.add_argument("master_file", type=Path)
    ap.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Where to write the de-duplicated input (default: <input>__todo.xlsx)",
    )
    args = ap.parse_args()

    input_df = load_if_exists(args.input_file)
    if input_df is None:
        print(f"ERROR: input file not found: {args.input_file}", file=sys.stderr)
        return 2

    # Normalize column names
    input_df.columns = [
        c.strip().lower().replace(" ", "_").replace("-", "_") for c in input_df.columns
    ]
    if "city" not in input_df.columns:
        input_df["city"] = ""

    input_df["_dedup_key"] = input_df.apply(
        lambda r: dedup_key(r["company_name"], r.get("city", "")), axis=1
    )

    master_df = load_if_exists(args.master_file)
    if master_df is None or len(master_df) == 0:
        print(f"Master file empty or missing: {args.master_file}")
        print(f"Treating all {len(input_df)} input rows as new")
        todo = input_df.drop(columns=["_dedup_key"])
    else:
        master_df.columns = [c.strip().lower() for c in master_df.columns]
        master_df["_dedup_key"] = master_df.apply(
            lambda r: dedup_key(
                r.get("company_name", ""), r.get("city", "")
            ),
            axis=1,
        )
        known_keys = set(master_df["_dedup_key"].tolist())
        # Also check by LinkedIn URL if both files have it
        known_linkedin = set()
        if "linkedin_url" in master_df.columns:
            known_linkedin = {
                normalize_linkedin_url(u)
                for u in master_df["linkedin_url"].tolist()
                if u
            }

        def is_new(row) -> bool:
            if row["_dedup_key"] in known_keys:
                return False
            if "linkedin_url" in row and row.get("linkedin_url"):
                if normalize_linkedin_url(row["linkedin_url"]) in known_linkedin:
                    return False
            return True

        mask = input_df.apply(is_new, axis=1)
        todo = input_df[mask].drop(columns=["_dedup_key"])
        already = len(input_df) - len(todo)
        print(f"Input: {len(input_df)} rows")
        print(f"Already in master: {already}")
        print(f"New to enrich: {len(todo)}")

    out_path = args.output or args.input_file.with_name(
        args.input_file.stem + "__todo.xlsx"
    )
    todo.to_excel(out_path, index=False)
    print(f"Written to: {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
