import pytest

from gilded_rose import Item, GildedRose
from bonus.rdf.rdf_store import RDFItemStore


def _run_python(name, sell_in, quality):
    item = Item(name, sell_in, quality)
    GildedRose([item]).update_quality()
    return item


def _run_rdf(name, sell_in, quality):
    item = Item(name, sell_in, quality)
    store = RDFItemStore()
    uris = store.load_items([item])
    store.update_quality()
    store.sync_back([item], uris)
    return item


@pytest.fixture(params=["python", "rdf"])
def run_engine(request):
    if request.param == "python":
        return _run_python
    return _run_rdf
