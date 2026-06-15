"""Validate an input file before enrichment.

Checks columns, dedups within file, prints a summary.

Usage:
    python validate_input.py <input_file.xlsx|csv>

Exits non-zero if required columns are missing or file is unreadable.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from normalize import dedup_key  # noqa: E402

REQUIRED_COLUMNS = ["company_name"]
RECOMMENDED_COLUMNS = ["city", "state", "source_list"]


def load_file(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, dtype=str, keep_default_na=False)
    if path.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(path, dtype=str, keep_default_na=False)
    raise ValueError(f"Unsupported file type: {path.suffix}")


def validate(path: Path) -> int:
    if not path.exists():
        print(f"ERROR: file not found: {path}", file=sys.stderr)
        return 2

    try:
        df = load_file(path)
    except Exception as e:
        print(f"ERROR: failed to read {path}: {e}", file=sys.stderr)
        return 2

    print(f"Loaded {len(df)} rows from {path.name}")
    print(f"Columns: {list(df.columns)}")
    print()

    # Normalize column names - lowercase, strip, replace spaces/dashes with underscore
    df.columns = [
        c.strip().lower().replace(" ", "_").replace("-", "_") for c in df.columns
    ]

    missing_required = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_required:
        print(f"ERROR: missing required columns: {missing_required}", file=sys.stderr)
        print(f"Required: {REQUIRED_COLUMNS}", file=sys.stderr)
        return 3

    missing_recommended = [c for c in RECOMMENDED_COLUMNS if c not in df.columns]
    if missing_recommended:
        print(f"WARNING: missing recommended columns: {missing_recommended}")
        print("  city is highly recommended - directory match quality drops ~30% without it")
        print()

    # Fill missing optional columns so downstream code doesn't break
    for col in RECOMMENDED_COLUMNS:
        if col not in df.columns:
            df[col] = ""

    # Check for empty company names
    empty_names = df[df["company_name"].str.strip() == ""]
    if len(empty_names) > 0:
        print(f"WARNING: {len(empty_names)} rows have empty company_name - will be dropped")
        df = df[df["company_name"].str.strip() != ""]

    # Dedup within file
    df["_dedup_key"] = df.apply(
        lambda r: dedup_key(r["company_name"], r.get("city", "")), axis=1
    )
    before = len(df)
    df_deduped = df.drop_duplicates(subset=["_dedup_key"], keep="first")
    after = len(df_deduped)
    if before != after:
        print(f"Deduplicated within file: {before} -> {after} (dropped {before - after} duplicates)")

    # Save cleaned file next to original
    out_path = path.with_name(path.stem + "__validated.xlsx")
    df_deduped.drop(columns=["_dedup_key"]).to_excel(out_path, index=False)
    print()
    print(f"OK: {after} unique companies ready for enrichment")
    print(f"Cleaned file written to: {out_path}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate a prospect input file")
    ap.add_argument("input_file", type=Path, help="Path to input xlsx or csv")
    args = ap.parse_args()
    return validate(args.input_file)


if __name__ == "__main__":
    sys.exit(main())
