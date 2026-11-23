# Bonus: RDF (Strong Bonus Points)

Handle the data and/or the business rules as RDF (Resource Description Framework).

Ideas, from light to heavy:
1. Load `data/` (or your corrected data) into an RDF graph using `schema.ttl`, extended where
   you need it, and calculate your KPIs with **SPARQL**.
2. Use `rdf_store.py` as the storage backend for the engine.
3. Implement the update rules themselves as SPARQL UPDATE queries.

Starting points:
- `schema.ttl`: an ontology with `Item`, `ItemType`, `name`, `sellIn`, `quality`, and
  `itemType`. Conjured items, suppliers, sales and daily snapshots are not modelled yet.
- `rdf_store.py`: an `RDFItemStore` skeleton with TODO methods.
- `rdflib` is already a dependency.

Resources: [RDF Primer](https://www.w3.org/TR/rdf11-primer/),
[SPARQL 1.1](https://www.w3.org/TR/sparql11-query/), [rdflib](https://rdflib.readthedocs.io/).
