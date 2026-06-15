"""Generate a tiny example input file for smoke-testing.

Names are fictional placeholders, not real company data. Swap with your
own prospect rows before the first real run.
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook

SAMPLE_ROWS = [
    # (company_name, city, state, source_list)
    ("Acme Analytics, Inc.", "New York", "NY", "sample_list"),
    ("Northwind Software Ltd.", "London", "", "sample_list"),
    ("Globex Data GmbH", "Berlin", "", "sample_list"),
    ("Initech Cloud LLC", "Austin", "TX", "sample_list"),
    ("Umbrella Robotics S.A.", "Madrid", "", "sample_list"),
]


def main() -> None:
    here = Path(__file__).parent.parent
    out = here / "inputs" / "example_input.xlsx"
    out.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "companies"
    ws.append(["company_name", "city", "state", "source_list"])
    for row in SAMPLE_ROWS:
        ws.append(list(row))
    wb.save(out)
    print(f"Example input written to: {out}")


if __name__ == "__main__":
    main()
