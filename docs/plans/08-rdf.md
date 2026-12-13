# Plan 08: RDF Bonus

Timebox: 3 hours. No new dependencies (rdflib already installed). Item class untouched.

## Goal

Reimplement the Gilded Rose engine over RDF triples and SPARQL UPDATE queries,
prove it passes the same tests as the Python engine, and calculate one KPI in
SPARQL.

## Steps

### 1. Extend schema.ttl

Add:
- `gr:ConjuredItem` as a fifth `gr:ItemType`
- `gr:sellIn` already exists; no other properties needed for the engine

One small commit, schema only.

### 2. Implement rdf_store.py

Fill in the skeleton:

- `_load_schema`: parse `schema.ttl` into the graph.
- `_determine_item_type(name)`: same string matching as the Python engine
  (exact match for Sulfuras, Aged Brie, Backstage passes; `startswith("Conjured")`
  for Conjured; everything else is Normal).
- `item_to_rdf(item, item_id)`: create a URI `gr:item_{item_id}`, add name /
  sellIn / quality / itemType triples.
- `rdf_to_item(item_uri, item)`: read quality and sellIn back from the graph
  into the Item object.
- `load_items(items)` (new): convenience wrapper, calls `item_to_rdf` for each
  item and returns the URI list. This is the reusable entry point for loading
  data into a graph (agent bonus can call it later).
- `update_quality()`: run one SPARQL UPDATE per rule, in this order:
  1. Sulfuras: skip (no query needed, nothing changes).
  2. Aged Brie before sell date: quality + 1.
  3. Aged Brie after sell date: quality + 2.
  4. Backstage passes > 10 days: quality + 1.
  5. Backstage passes 6-10 days: quality + 2.
  6. Backstage passes 1-5 days: quality + 3.
  7. Backstage passes after concert (sellIn <= 0): quality = 0.
  8. Conjured before sell date: quality - 2.
  9. Conjured after sell date: quality - 4.
  10. Normal before sell date: quality - 1.
  11. Normal after sell date: quality - 2.
  12. Clamp quality to 0-50 (one query each for floor and ceiling).
  13. Decrement sellIn for all non-Sulfuras items.
- `sync_back(items, uris)` (new): calls `rdf_to_item` for each pair, so caller
  gets updated Item objects.

Each SPARQL UPDATE mirrors one rule from the requirements, keeping it auditable.

**Sulfuras and the 0-50 clamp:** the clamp queries explicitly exclude Sulfuras
(`FILTER (?type != gr:Sulfuras)`). Sulfuras quality is 80 and must never be
touched. The Python engine skips Sulfuras entirely with `pass`; the SPARQL
version does the same by filtering it out of every query.

### 3. Shared tests

Make the existing unit tests in `test_gilded_rose.py` run against both engines.
Approach:

- Add a `conftest.py` fixture or parametrize marker that provides two `run`
  functions: one using `GildedRose`, one using `RDFItemStore`.
- Each test receives the runner via fixture and calls `run(name, sell_in, quality)`.
- The RDF runner: creates a store, loads one item, calls `update_quality()`,
  syncs back, returns the item.
- All 30+ existing assertions apply to both engines with zero duplication.

If parametrizing the existing tests cleanly is too disruptive (they currently use
a module-level `run` helper), an alternative is a thin `test_rdf_engine.py` that
imports the same test cases via parametrize over a list of (name, sell_in, quality,
expected_quality, expected_sell_in) tuples extracted from the existing tests. Pick
whichever is simpler.

**Approval test too:** the approval test (`test_gilded_rose_approvals.py`) runs
9 items through 30 days and compares the printed output. We add a second approval
test that does the same loop using the RDF engine: load items into the store,
call `update_quality()`, sync back, print. Same approved file, same 30-day
output. The texttest fixture hard-codes `GildedRose`, so the RDF version gets
its own thin fixture function that feeds the same items into `RDFItemStore`
instead. If the output matches the existing approved file, we know the RDF
engine is a faithful reimplementation across 30 full cycles.

### 4. One KPI in SPARQL: gold back per 100 per category

Add a function `kpi_gold_back_per_100(data_dir)` to `rdf_store.py` (or a new
`bonus/rdf/rdf_kpis.py` if cleaner). It:

- Loads items.csv, sales.csv, daily_inventory.csv into the graph as triples
  (extend the schema with sale / inventory snapshot classes as needed, keeping
  additions minimal).
- Runs a SPARQL SELECT that computes the same profit-per-gold formula as
  `kpis.kpi1_gross_profit`, grouped by category.
- Converts to gold-back-per-100 using the same `gold_back_per_100()` helper.

Add a test that loads `data_corrected/`, runs both the DuckDB and SPARQL versions,
and asserts the numbers match.

### 5. Make data loading reusable

Ensure `load_items` (or a broader `load_data(data_dir)`) returns a graph that the
agent bonus can import and query later. Keep the function signature simple:
`graph = load_data("data_corrected/")` returning an rdflib Graph.

No agent code in this step, just the callable function.

## Out of scope

- Changes to the app / dashboard
- New dependencies
- Agent bonus (step 7 of overall plan, separate PR)
- Modelling the full data pipeline in RDF (keep it minimal)

## File changes

| File | Action |
|---|---|
| `bonus/rdf/schema.ttl` | Add ConjuredItem type, sale/inventory classes for KPI |
| `bonus/rdf/rdf_store.py` | Implement all TODO methods + load_items + sync_back |
| `bonus/rdf/rdf_kpis.py` | SPARQL KPI query (gold back per 100) |
| `python/tests/test_gilded_rose.py` | Parametrize to run against both engines |
| `python/tests/test_rdf_kpi.py` | Test SPARQL KPI matches DuckDB KPI |
