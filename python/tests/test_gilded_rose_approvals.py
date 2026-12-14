import io
import sys
from pathlib import Path

from approvaltests import verify
from texttest_fixture import main
from gilded_rose import Item
from bonus.rdf.rdf_store import RDFItemStore

_APPROVED_FILE = (
    Path(__file__).parent
    / "approved_files"
    / "test_gilded_rose_approvals.test_gilded_rose_approvals.approved.txt"
)


def test_gilded_rose_approvals():
    orig_sysout = sys.stdout
    try:
        fake_stdout = io.StringIO()
        sys.stdout = fake_stdout
        sys.argv = ["texttest_fixture.py", 30]
        main()
        answer = fake_stdout.getvalue()
    finally:
        sys.stdout = orig_sysout

    verify(answer)


def _make_items():
    return [
        Item(name="+5 Dexterity Vest", sell_in=10, quality=20),
        Item(name="Aged Brie", sell_in=2, quality=0),
        Item(name="Elixir of the Mongoose", sell_in=5, quality=7),
        Item(name="Sulfuras, Hand of Ragnaros", sell_in=0, quality=80),
        Item(name="Sulfuras, Hand of Ragnaros", sell_in=-1, quality=80),
        Item(name="Backstage passes to a TAFKAL80ETC concert", sell_in=15, quality=20),
        Item(name="Backstage passes to a TAFKAL80ETC concert", sell_in=10, quality=49),
        Item(name="Backstage passes to a TAFKAL80ETC concert", sell_in=5, quality=49),
        Item(name="Conjured Mana Cake", sell_in=3, quality=6),
    ]


def test_rdf_engine_approvals():
    """RDF engine must produce the same 30-day output as the Python engine."""
    items = _make_items()
    days = 31
    lines = []
    lines.append("OMGHAI!")
    for day in range(days):
        lines.append("-------- day %s --------" % day)
        lines.append("name, sellIn, quality")
        for item in items:
            lines.append(str(item))
        lines.append("")
        store = RDFItemStore()
        uris = store.load_items(items)
        store.update_quality()
        store.sync_back(items, uris)
    answer = "\n".join(lines) + "\n"
    expected = _APPROVED_FILE.read_text()
    assert answer == expected


if __name__ == "__main__":
    test_gilded_rose_approvals()
