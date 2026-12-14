"""Cross-check: SPARQL gold-back-per-100 matches DuckDB on data_corrected/."""

from pathlib import Path

import pytest

from kpis import load_connection, kpi1_gross_profit, gold_back_per_100
from bonus.rdf.rdf_kpis import kpi_gold_back_per_100

_DATA_DIR = str(Path(__file__).resolve().parents[2] / "data_corrected")


@pytest.fixture(scope="module")
def expected():
    conn = load_connection(_DATA_DIR)
    rows = kpi1_gross_profit(conn)
    return {
        r["category"]: gold_back_per_100(r["profit_per_gold"]) for r in rows
    }


def test_sparql_gold_back_matches_duckdb(expected):
    sparql_rows = kpi_gold_back_per_100(_DATA_DIR)
    sparql = {r["category"]: r["gold_back_per_100"] for r in sparql_rows}
    assert sparql == expected
