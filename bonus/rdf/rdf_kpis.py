# -*- coding: utf-8 -*-
"""Load corrected data into an RDF graph and compute KPIs with SPARQL."""

import csv
from pathlib import Path

from rdflib import Graph, Namespace, Literal
from rdflib.namespace import RDF, XSD

GR = Namespace("http://example.org/gilded-rose#")
_SCHEMA_PATH = Path(__file__).parent / "schema.ttl"


def load_data(data_dir: str) -> Graph:
    """Load items, sales, and daily_inventory CSVs into an RDF graph.

    Returns the graph so callers (tests, agent) can query it.
    """
    g = Graph()
    g.bind("gr", GR)
    g.parse(str(_SCHEMA_PATH), format="turtle")

    data = Path(data_dir)
    _load_items(g, data / "items.csv")
    _load_sales(g, data / "sales.csv")
    _load_inventory(g, data / "daily_inventory.csv")
    return g


def _load_items(g: Graph, path: Path):
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            uri = GR[row["item_id"]]
            g.add((uri, RDF.type, GR.Item))
            g.add((uri, GR.itemId, Literal(row["item_id"])))
            g.add((uri, GR.name, Literal(row["name"])))
            g.add((uri, GR.category, Literal(row["category"])))
            g.add((uri, GR.unitsPurchased,
                   Literal(int(row["units_purchased"]), datatype=XSD.integer)))
            g.add((uri, GR.unitCost,
                   Literal(float(row["unit_cost"]), datatype=XSD.decimal)))


def _load_sales(g: Graph, path: Path):
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            uri = GR[row["sale_id"]]
            g.add((uri, RDF.type, GR.Sale))
            g.add((uri, GR.saleItem, GR[row["item_id"]]))
            g.add((uri, GR.units,
                   Literal(int(row["units"]), datatype=XSD.integer)))
            g.add((uri, GR.revenue,
                   Literal(float(row["revenue"]), datatype=XSD.decimal)))


def _load_inventory(g: Graph, path: Path):
    with open(path, newline="") as f:
        for i, row in enumerate(csv.DictReader(f)):
            uri = GR[f"snap_{i}"]
            g.add((uri, RDF.type, GR.DailySnapshot))
            g.add((uri, GR.snapshotItem, GR[row["item_id"]]))
            g.add((uri, GR.snapshotDate,
                   Literal(row["date"], datatype=XSD.date)))
            g.add((uri, GR.snapshotQuality,
                   Literal(int(row["quality"]), datatype=XSD.integer)))
            g.add((uri, GR.unitsOnHand,
                   Literal(int(row["units_on_hand"]), datatype=XSD.integer)))


def _max_date(g: Graph) -> str:
    """Find the latest snapshot date with a simple SPARQL query."""
    result = g.query("""
        PREFIX gr: <http://example.org/gilded-rose#>
        SELECT (MAX(?d) AS ?maxDate)
        WHERE { ?s a gr:DailySnapshot ; gr:snapshotDate ?d . }
    """)
    for row in result:
        return str(row.maxDate)


# -- SPARQL KPI: three focused queries instead of one giant join -------------

_TOTAL_COST_BY_CATEGORY = """
PREFIX gr: <http://example.org/gilded-rose#>
SELECT ?category (SUM(?up * ?uc) AS ?totalCost)
WHERE {
  ?item a gr:Item ;
        gr:category       ?category ;
        gr:unitsPurchased ?up ;
        gr:unitCost       ?uc .
}
GROUP BY ?category
"""

_SALES_BY_ITEM = """
PREFIX gr: <http://example.org/gilded-rose#>
SELECT ?item (SUM(?u) AS ?unitsSold) (SUM(?r) AS ?revenue)
WHERE {
  ?sale a gr:Sale ;
        gr:saleItem ?item ;
        gr:units    ?u ;
        gr:revenue  ?r .
}
GROUP BY ?item
"""

_WRITEOFFS_BY_ITEM = """
PREFIX gr: <http://example.org/gilded-rose#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?item (SUM(?woh) AS ?woUnits)
WHERE {
  ?snap a gr:DailySnapshot ;
        gr:snapshotItem    ?item ;
        gr:snapshotDate    "%s"^^xsd:date ;
        gr:snapshotQuality 0 ;
        gr:unitsOnHand     ?woh .
  FILTER (?woh > 0)
}
GROUP BY ?item
"""


def kpi_gold_back_per_100(data_dir: str) -> list[dict]:
    """Compute gold-back-per-100 per category using SPARQL.

    Same formula as kpis.kpi1_gross_profit + kpis.gold_back_per_100.
    Uses three focused queries and joins them in Python.
    rdflib is not fast enough for a single giant SPARQL join over 6000 triples.
    """
    g = load_data(data_dir)

    # item -> category, unit_cost
    item_info = {}
    for s, _, o in g.triples((None, RDF.type, GR.Item)):
        cat = str(g.value(s, GR.category))
        uc = float(g.value(s, GR.unitCost))
        item_info[s] = (cat, uc)

    # total cost by category
    cost_by_cat = {}
    for row in g.query(_TOTAL_COST_BY_CATEGORY):
        cost_by_cat[str(row.category)] = float(row.totalCost)

    # sales by item
    sales_by_item = {}
    for row in g.query(_SALES_BY_ITEM):
        sales_by_item[row.item] = (float(row.unitsSold), float(row.revenue))

    # write-offs on max date
    max_date = _max_date(g)
    wo_by_item = {}
    for row in g.query(_WRITEOFFS_BY_ITEM % max_date):
        wo_by_item[row.item] = float(row.woUnits)

    # aggregate per category: same formula as kpi1_gross_profit
    cats = sorted(cost_by_cat)
    rev_by_cat = {c: 0.0 for c in cats}
    cogs_by_cat = {c: 0.0 for c in cats}
    wo_cost_by_cat = {c: 0.0 for c in cats}

    for item_uri, (cat, uc) in item_info.items():
        if item_uri in sales_by_item:
            units_sold, revenue = sales_by_item[item_uri]
            rev_by_cat[cat] += revenue
            cogs_by_cat[cat] += units_sold * uc
        if item_uri in wo_by_item:
            wo_cost_by_cat[cat] += wo_by_item[item_uri] * uc

    results = []
    for cat in cats:
        tc = cost_by_cat[cat]
        if tc == 0:
            results.append({"category": cat, "gold_back_per_100": None})
            continue
        profit_per_gold = round(
            (rev_by_cat[cat] - cogs_by_cat[cat] - wo_cost_by_cat[cat]) / tc, 3
        )
        results.append({
            "category": cat,
            "gold_back_per_100": round(100 * (1 + profit_per_gold)),
        })
    return results
