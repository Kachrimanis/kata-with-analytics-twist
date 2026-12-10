# Plan: Step 1 - Fix the Engine

## Sub-steps and commits

1. Lock the approval baseline: run the approval test, rename received to approved, commit.
2. Write unit tests for Normal, Aged Brie, Backstage passes, and Sulfuras (current behaviour only). Commit.
3. Refactor `update_quality`. Approval test must still pass. Commit.
4. Write Conjured tests (they will fail), add the Conjured rule (tests now pass), re-approve (only Conjured Mana Cake lines change), add `docs/decisions/01-conjured-recognition.md`. Commit.

---

## Unit tests

The placeholder test in `test_gilded_rose.py` will be replaced. Tests use `pytest` style
(no `unittest.TestCase`), one function per scenario.

### Normal items (e.g. "+5 Dexterity Vest")

| Scenario | sell_in in | quality in | sell_in out | quality out |
|---|---|---|---|---|
| Normal decay before sell-by | 5 | 10 | 4 | 9 |
| Normal decay on last day (sell_in=0, still before expiry) | 0 | 10 | -1 | 8 |
| Double decay after sell-by | -1 | 10 | -2 | 8 |
| Quality never below 0 (quality=0) | 5 | 0 | 4 | 0 |
| Quality never below 0 after sell-by (quality=1) | -1 | 1 | -2 | 0 |
| Quality never below 0 after sell-by (quality=0) | -1 | 0 | -2 | 0 |

Note on sell_in=0: the engine decrements sell_in first (to -1) then checks `sell_in < 0`,
so quality loses 2. The test must reflect actual engine behaviour, not what one might
intuitively expect from "last day".

### Aged Brie

| Scenario | sell_in in | quality in | sell_in out | quality out |
|---|---|---|---|---|
| Increases before sell-by | 5 | 10 | 4 | 11 |
| Increases faster after sell-by | -1 | 10 | -2 | 12 |
| Quality cap at 50 | 5 | 50 | 4 | 50 |
| Quality cap at 50 after sell-by | -1 | 49 | -2 | 50 |
| Quality cap at 50 (would exceed after sell-by) | -1 | 50 | -2 | 50 |

### Backstage passes

| Scenario | sell_in in | quality in | sell_in out | quality out |
|---|---|---|---|---|
| More than 10 days: +1 | 15 | 20 | 14 | 21 |
| Exactly 11 days: +1 | 11 | 20 | 10 | 21 |
| 10 days or fewer: +2 | 10 | 20 | 9 | 22 |
| 5 days or fewer: +3 | 5 | 20 | 4 | 23 |
| Exactly 6 days: +2 | 6 | 20 | 5 | 22 |
| Quality cap at 50 in the +2 range | 10 | 49 | 9 | 50 |
| Quality cap at 50 in the +3 range | 5 | 49 | 4 | 50 |
| Quality cap at 50 (would exceed in +3 range) | 5 | 48 | 4 | 50 |
| Concert passed: quality = 0 | 0 | 20 | -1 | 0 |
| Concert passed: already 0 stays 0 | 0 | 0 | -1 | 0 |

### Sulfuras

| Scenario | sell_in in | quality in | sell_in out | quality out |
|---|---|---|---|---|
| Never changes | 0 | 80 | 0 | 80 |
| sell_in -1 never changes | -1 | 80 | -1 | 80 |

### Conjured items (e.g. "Conjured Mana Cake") - commit 4

| Scenario | sell_in in | quality in | sell_in out | quality out |
|---|---|---|---|---|
| Loses 2 before sell-by | 5 | 10 | 4 | 8 |
| Loses 4 after sell-by | -1 | 10 | -2 | 6 |
| Quality never below 0 (quality=1 before sell-by) | 5 | 1 | 4 | 0 |
| Quality never below 0 (quality=3 after sell-by) | -1 | 3 | -2 | 0 |
| Quality never below 0 (quality=0) | 5 | 0 | 4 | 0 |
| Quality never below 0 (quality=0 after sell-by) | -1 | 0 | -2 | 0 |

The near-zero cases (quality=1 before sell-by, quality=3 after sell-by) are the key edge
cases: Conjured wants to subtract 2 or 4, but must clamp to 0.

These tests go in commit 4. They describe the new rule, so they would fail on the current
engine and must not be committed until the rule is in place.

---

## Refactoring options

### Option A: big if/elif chain

One block per item type. Each block handles its own full logic and nothing else.

```python
def update_quality(self):
    for item in self.items:
        if item.name == "Sulfuras, Hand of Ragnaros":
            pass  # never changes

        elif item.name == "Aged Brie":
            item.quality = min(50, item.quality + (2 if item.sell_in <= 0 else 1))
            item.sell_in -= 1

        elif item.name == "Backstage passes to a TAFKAL80ETC concert":
            if item.sell_in <= 0:
                item.quality = 0
            elif item.sell_in <= 5:
                item.quality = min(50, item.quality + 3)
            elif item.sell_in <= 10:
                item.quality = min(50, item.quality + 2)
            else:
                item.quality = min(50, item.quality + 1)
            item.sell_in -= 1

        elif item.name.startswith("Conjured"):
            rate = 4 if item.sell_in <= 0 else 2
            item.quality = max(0, item.quality - rate)
            item.sell_in -= 1

        else:  # Normal
            rate = 2 if item.sell_in <= 0 else 1
            item.quality = max(0, item.quality - rate)
            item.sell_in -= 1
```

Trade-offs: very readable, one place per rule, easy to explain and modify live. Slightly
repetitive (rate / max(0 / min(50 pattern appears multiple times), but that is acceptable
because each block is independent.

### Option B: extract helper functions

Keep the same imperative flow but pull out `_degrade(item, rate)`, `_increase(item, rate)`,
`_is_conjured(item)` etc. The top-level loop stays a single if/elif chain but calls helpers.

Trade-offs: cleaner line-by-line, but more indirection. For 40 lines of engine code the
helpers add more navigation than they save. Harder to show the full picture in an interview
in one scroll.

### Option C: strategy / dispatch table

A dict mapping item type to a handler function or class. Very extensible, good for a
production codebase with 20+ item types.

Trade-offs: overkill for five types. Requires explaining dict lookups and callable patterns
in an interview, which adds cognitive overhead for no benefit here.

### Choice: Option A

Option A is the right fit. The engine is small. The goal is clarity and interview
explainability. Each if/elif block maps one-to-one to a paragraph in the requirements, so
anyone can read the code alongside the spec. If a new item type is added, the interviewer
can see exactly where to add an elif.

The sell_in boundary: the old code decrements sell_in first, then checks `sell_in < 0`.
Option A checks `sell_in <= 0` before decrementing. These are equivalent: both treat an
item as expired when its original sell_in is 0 or below (`x <= 0` before decrement is
the same condition as `x - 1 < 0`).

---

## Recognising Conjured items

**What the fixture uses:** "Conjured Mana Cake"

**What the data uses:** "Conjured Healing Draught", "Conjured Mana Cake"

Both names start with "Conjured". No item in either source has "Conjured" anywhere except
at the start of the name.

**Decision: `item.name.startswith("Conjured")`.**

**Assumption:** all Conjured items from this supplier will continue to be named with
"Conjured" as the first word. This is true for every item in the fixture and the data.

**Why not `"Conjured" in item.name`:** a name like "Backstage passes to the Conjured
Echoes concert" would match by mistake. The contains check is riskier and no vaguer name
pattern exists in the data to justify it.

**What changes if names change:** one line in the engine (the startswith check) plus
the corresponding test. The decision note in `docs/decisions/01-conjured-recognition.md`
documents this assumption so future maintainers know where to look.

This section is committed in commit 4, together with the Conjured rule and tests.
