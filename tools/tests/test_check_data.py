"""Tests for check_data: verify it catches unfixable problems and reports missing dates."""

import csv
from datetime import date
from pathlib import Path

from check_data import check

# Minimal valid items.csv row (one Normal item)
_ITEM = {
    "item_id": "GR-0001",
    "name": "Test Sword",
    "category": "Normal",
    "supplier": "Test",
    "purchase_date": "2026-09-01",
    "units_purchased": "10",
    "unit_cost": "8.0",
    "base_price": "20.0",
    "daily_demand": "1.0",
    "initial_sell_in": "10",
    "initial_quality": "30",
}


def _write_csv(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def _make_inv_row(dt: str, quality: int, units: int, sell_in: int) -> dict:
    """Build one daily_inventory row for GR-0001."""
    return {
        "date": dt,
        "item_id": "GR-0001",
        "name": "Test Sword",
        "category": "Normal",
        "sell_in": str(sell_in),
        "quality": str(quality),
        "unit_price": f"{20.0 * quality / 50:.2f}",
        "units_on_hand": str(units),
    }


def _build_dataset(tmp_path: Path, inv_rows: list[dict],
                   sales_rows: list[dict] | None = None) -> Path:
    """Write a minimal dataset to tmp_path and return the path."""
    _write_csv(tmp_path / "items.csv", [_ITEM])
    _write_csv(tmp_path / "daily_inventory.csv", inv_rows)
    if sales_rows is None:
        sales_rows = [{"sale_id": "S-000001", "date": "2026-09-01",
                        "item_id": "GR-0001", "units": "1",
                        "unit_price": "12.00", "revenue": "12.00"}]
    _write_csv(tmp_path / "sales.csv", sales_rows)
    return tmp_path


def test_unfixable_problem_fails(tmp_path):
    """A negative-revenue sale that cleaning cannot fix should cause a failure."""
    inv = [
        _make_inv_row("2026-09-01", 30, 10, 10),
        _make_inv_row("2026-09-02", 29, 9, 9),
    ]
    # Sale with negative units: cleaning does not fix this, and the profiler
    # rule "sales: units >= 1" will catch it.
    bad_sales = [
        {"sale_id": "S-000001", "date": "2026-09-01", "item_id": "GR-0001",
         "units": "-1", "unit_price": "12.00", "revenue": "-12.00"},
    ]
    folder = _build_dataset(tmp_path, inv, bad_sales)
    unexpected, missing = check(folder)

    assert len(unexpected) > 0, "should have at least one unexpected violation"
    rules_hit = {r for r, _, _ in unexpected}
    assert "sales: units >= 1" in rules_hit


def test_two_missing_days_reported(tmp_path):
    """Two non-consecutive gaps should report all missing dates."""
    # Days: 1, 2, (skip 3), 4, 5, (skip 6, 7), 8
    inv = [
        _make_inv_row("2026-09-01", 30, 10, 10),
        _make_inv_row("2026-09-02", 29, 10, 9),
        # skip 2026-09-03
        _make_inv_row("2026-09-04", 27, 10, 7),
        _make_inv_row("2026-09-05", 26, 10, 6),
        # skip 2026-09-06 and 2026-09-07
        _make_inv_row("2026-09-08", 23, 10, 3),
    ]
    folder = _build_dataset(tmp_path, inv)
    unexpected, missing = check(folder)

    assert len(unexpected) == 0, f"should pass, got: {unexpected}"
    assert missing == [
        date(2026, 9, 3),
        date(2026, 9, 6),
        date(2026, 9, 7),
    ]
