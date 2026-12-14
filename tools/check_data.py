#!/usr/bin/env python3
"""Validate a raw data export: profile, clean, profile again.

Usage: python tools/check_data.py [folder]
Default folder: data/

Exit code 0 if the only remaining issues after cleaning are date gaps
(which cleaning cannot fill). Exit code 1 if anything else remains.
Always prints which dates are missing so a human can verify.
"""

import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

import duckdb

from clean_data import clean
from profile_data import run_checks

# These two rules are allowed to have violations after cleaning.
# Both are caused by missing dates (e.g. Sep 18 outage) which cleaning
# cannot fill without guessing.
ALLOWED_AFTER_CLEANING = {
    "inv: no gap in date sequence",
    "inv: each item appears on every date present in the file",
}


def _missing_dates(folder: Path) -> list[date]:
    """Find all missing dates in the inventory by looking at gaps."""
    con = duckdb.connect()
    inv_path = str(folder / "daily_inventory.csv")
    con.execute(f"CREATE VIEW inventory AS SELECT * FROM read_csv_auto('{inv_path}')")
    rows = con.execute("""
        WITH ordered AS (
            SELECT DISTINCT CAST(date AS DATE) AS d,
                   LAG(CAST(date AS DATE)) OVER (ORDER BY date) AS prev_d
            FROM inventory
        )
        SELECT d, prev_d
        FROM ordered
        WHERE prev_d IS NOT NULL
          AND datediff('day', prev_d, d) > 1
        ORDER BY d
    """).fetchall()

    missing = []
    for next_date, prev_date in rows:
        d = prev_date + timedelta(days=1)
        while d < next_date:
            missing.append(d)
            d += timedelta(days=1)
    return missing


def check(folder: Path) -> tuple[list[tuple[str, int, str]], list[date]]:
    """Profile, clean, profile again. Return (unexpected_violations, missing_dates).

    unexpected_violations: list of (rule, count, example) for rules that still
    have violations after cleaning and are not in ALLOWED_AFTER_CLEANING.
    missing_dates: dates absent from the inventory after cleaning.
    """
    # Step 1: profile raw data
    print(f"=== Profiling raw data: {folder}/ ===\n")
    raw_results = run_checks(folder)
    raw_violations = [(r, c) for r, c, _ in raw_results if c > 0]
    if raw_violations:
        print(f"  {len(raw_violations)} rules violated in raw data (expected).\n")
    else:
        print("  No violations in raw data. Nothing to clean.\n")

    # Step 2: clean into a temp directory
    with tempfile.TemporaryDirectory() as tmp:
        cleaned = Path(tmp)
        print(f"=== Cleaning {folder}/ -> temp dir ===\n")
        clean(folder, cleaned)

        # Step 3: profile cleaned data
        print("\n=== Profiling cleaned data ===\n")
        cleaned_results = run_checks(cleaned)

        # Step 4: check for unexpected violations
        unexpected = []
        for rule, count, example in cleaned_results:
            if count > 0 and rule not in ALLOWED_AFTER_CLEANING:
                unexpected.append((rule, count, example))

        # Step 5: report missing dates (always, even if allowed)
        missing = _missing_dates(cleaned)

    return unexpected, missing


def main() -> int:
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data")
    if not folder.exists():
        print(f"folder not found: {folder}", file=sys.stderr)
        return 1

    unexpected, missing = check(folder)

    if missing:
        print(f"\n  Missing dates ({len(missing)}):")
        for d in missing:
            print(f"    {d}")
    else:
        print("\n  No missing dates.")

    if unexpected:
        print(f"\n  FAIL: {len(unexpected)} rules still violated after cleaning:\n")
        for rule, count, example in unexpected:
            print(f"    {rule}: {count} rows (e.g. {example})")
        return 1

    print("\n  OK: all rules pass after cleaning (except allowed date gaps).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
