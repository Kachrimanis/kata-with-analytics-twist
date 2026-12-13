# -*- coding: utf-8 -*-
"""RDF Store for Gilded Rose inventory management.

Items live as triples in an rdflib Graph. Quality updates are expressed as
SPARQL UPDATE queries, one per business rule.
"""

from pathlib import Path

from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.namespace import RDF, RDFS, XSD

GR = Namespace("http://example.org/gilded-rose#")

_SCHEMA_PATH = Path(__file__).parent / "schema.ttl"

# -- SPARQL UPDATE templates, one per rule -----------------------------------
# Each query deletes the old quality triple and inserts the new one.
# Sulfuras is never touched (no query needed).

_AGED_BRIE_BEFORE = """
DELETE { ?item gr:quality ?q }
INSERT { ?item gr:quality ?newQ }
WHERE {
  ?item gr:itemType gr:AgedBrie ;
        gr:quality  ?q ;
        gr:sellIn   ?s .
  FILTER (?s > 0)
  BIND (?q + 1 AS ?newQ)
}
"""

_AGED_BRIE_AFTER = """
DELETE { ?item gr:quality ?q }
INSERT { ?item gr:quality ?newQ }
WHERE {
  ?item gr:itemType gr:AgedBrie ;
        gr:quality  ?q ;
        gr:sellIn   ?s .
  FILTER (?s <= 0)
  BIND (?q + 2 AS ?newQ)
}
"""

_BACKSTAGE_GT10 = """
DELETE { ?item gr:quality ?q }
INSERT { ?item gr:quality ?newQ }
WHERE {
  ?item gr:itemType gr:BackstagePass ;
        gr:quality  ?q ;
        gr:sellIn   ?s .
  FILTER (?s > 10)
  BIND (?q + 1 AS ?newQ)
}
"""

_BACKSTAGE_6_10 = """
DELETE { ?item gr:quality ?q }
INSERT { ?item gr:quality ?newQ }
WHERE {
  ?item gr:itemType gr:BackstagePass ;
        gr:quality  ?q ;
        gr:sellIn   ?s .
  FILTER (?s > 5 && ?s <= 10)
  BIND (?q + 2 AS ?newQ)
}
"""

_BACKSTAGE_1_5 = """
DELETE { ?item gr:quality ?q }
INSERT { ?item gr:quality ?newQ }
WHERE {
  ?item gr:itemType gr:BackstagePass ;
        gr:quality  ?q ;
        gr:sellIn   ?s .
  FILTER (?s > 0 && ?s <= 5)
  BIND (?q + 3 AS ?newQ)
}
"""

_BACKSTAGE_AFTER = """
DELETE { ?item gr:quality ?q }
INSERT { ?item gr:quality 0 }
WHERE {
  ?item gr:itemType gr:BackstagePass ;
        gr:quality  ?q ;
        gr:sellIn   ?s .
  FILTER (?s <= 0)
}
"""

_CONJURED_BEFORE = """
DELETE { ?item gr:quality ?q }
INSERT { ?item gr:quality ?newQ }
WHERE {
  ?item gr:itemType gr:ConjuredItem ;
        gr:quality  ?q ;
        gr:sellIn   ?s .
  FILTER (?s > 0)
  BIND (?q - 2 AS ?newQ)
}
"""

_CONJURED_AFTER = """
DELETE { ?item gr:quality ?q }
INSERT { ?item gr:quality ?newQ }
WHERE {
  ?item gr:itemType gr:ConjuredItem ;
        gr:quality  ?q ;
        gr:sellIn   ?s .
  FILTER (?s <= 0)
  BIND (?q - 4 AS ?newQ)
}
"""

_NORMAL_BEFORE = """
DELETE { ?item gr:quality ?q }
INSERT { ?item gr:quality ?newQ }
WHERE {
  ?item gr:itemType gr:NormalItem ;
        gr:quality  ?q ;
        gr:sellIn   ?s .
  FILTER (?s > 0)
  BIND (?q - 1 AS ?newQ)
}
"""

_NORMAL_AFTER = """
DELETE { ?item gr:quality ?q }
INSERT { ?item gr:quality ?newQ }
WHERE {
  ?item gr:itemType gr:NormalItem ;
        gr:quality  ?q ;
        gr:sellIn   ?s .
  FILTER (?s <= 0)
  BIND (?q - 2 AS ?newQ)
}
"""

# Clamp quality to 0-50 (excluding Sulfuras which stays at 80).
_CLAMP_FLOOR = """
DELETE { ?item gr:quality ?q }
INSERT { ?item gr:quality 0 }
WHERE {
  ?item gr:quality  ?q ;
        gr:itemType ?type .
  FILTER (?type != gr:Sulfuras)
  FILTER (?q < 0)
}
"""

_CLAMP_CEILING = """
DELETE { ?item gr:quality ?q }
INSERT { ?item gr:quality 50 }
WHERE {
  ?item gr:quality  ?q ;
        gr:itemType ?type .
  FILTER (?type != gr:Sulfuras)
  FILTER (?q > 50)
}
"""

# Decrement sellIn for every item except Sulfuras.
_DECREMENT_SELL_IN = """
DELETE { ?item gr:sellIn ?s }
INSERT { ?item gr:sellIn ?newS }
WHERE {
  ?item gr:sellIn   ?s ;
        gr:itemType ?type .
  FILTER (?type != gr:Sulfuras)
  BIND (?s - 1 AS ?newS)
}
"""

_PREFIXES = "PREFIX gr: <http://example.org/gilded-rose#>\n"

_UPDATE_QUERIES = [
    _AGED_BRIE_BEFORE,
    _AGED_BRIE_AFTER,
    _BACKSTAGE_GT10,
    _BACKSTAGE_6_10,
    _BACKSTAGE_1_5,
    _BACKSTAGE_AFTER,
    _CONJURED_BEFORE,
    _CONJURED_AFTER,
    _NORMAL_BEFORE,
    _NORMAL_AFTER,
    _CLAMP_FLOOR,
    _CLAMP_CEILING,
    _DECREMENT_SELL_IN,
]


class RDFItemStore:
    """Manages items as RDF triples; updates quality via SPARQL UPDATE."""

    def __init__(self):
        self.graph = Graph()
        self.graph.bind("gr", GR)
        self._load_schema()

    def _load_schema(self):
        self.graph.parse(str(_SCHEMA_PATH), format="turtle")

    # -- name to type mapping ------------------------------------------------

    @staticmethod
    def _determine_item_type(name: str) -> URIRef:
        if name == "Sulfuras, Hand of Ragnaros":
            return GR.Sulfuras
        if name == "Aged Brie":
            return GR.AgedBrie
        if name == "Backstage passes to a TAFKAL80ETC concert":
            return GR.BackstagePass
        if name.startswith("Conjured"):
            return GR.ConjuredItem
        return GR.NormalItem

    # -- Item <-> RDF --------------------------------------------------------

    def item_to_rdf(self, item, item_id: int) -> URIRef:
        uri = GR[f"item_{item_id}"]
        g = self.graph
        g.add((uri, RDF.type, GR.Item))
        g.add((uri, GR.name, Literal(item.name, datatype=XSD.string)))
        g.add((uri, GR.sellIn, Literal(item.sell_in, datatype=XSD.integer)))
        g.add((uri, GR.quality, Literal(item.quality, datatype=XSD.integer)))
        g.add((uri, GR.itemType, self._determine_item_type(item.name)))
        return uri

    def rdf_to_item(self, item_uri: URIRef, item):
        g = self.graph
        item.sell_in = int(g.value(item_uri, GR.sellIn))
        item.quality = int(g.value(item_uri, GR.quality))

    # -- bulk helpers --------------------------------------------------------

    def load_items(self, items):
        """Load a list of Item objects into the graph. Returns list of URIs."""
        return [self.item_to_rdf(item, i) for i, item in enumerate(items)]

    def sync_back(self, items, uris):
        """Write graph values back into the Item objects."""
        for uri, item in zip(uris, items):
            self.rdf_to_item(uri, item)

    # -- engine --------------------------------------------------------------

    def update_quality(self):
        """Run all SPARQL UPDATE rules in order."""
        for query in _UPDATE_QUERIES:
            self.graph.update(_PREFIXES + query)
