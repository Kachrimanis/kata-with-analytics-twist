*Superseded by 06-redesign.md.*

# Step 4: Dashboard

## Goal

Build a Streamlit app that presents the KPI analysis as a small product for Allison.
Every number comes from `analytics/kpis.py` and the comparison results, called once
at startup and passed to each tab. The app runs with one command: `gmake dashboard`.

---

## New dependency

Streamlit. Add to `pyproject.toml` before any implementation work.

---

## File structure

```
app/
  main.py            - loads data once at startup, passes it to each tab's render()
  tabs/
    decision.py      - render(data) for the first tab (verdict + delivery check)
    kpis.py          - render(data) for the KPI tab
    data_quality.py  - render(data) for the data tab
    simulator.py     - render_delivery_check(data) helper, called by decision.py
.streamlit/
  config.toml        - theme colors (inn/ledger look, see UI section)
```

Each tab module exposes one function: `render(data)`. `main.py` calls `analytics/kpis.py`
once at startup, assembles a `data` dict, then drives tabs from a list of `(label, module)`
pairs. No tab ever calls `analytics/kpis.py` directly.

Adding a future tab: create `app/tabs/newtab.py` with `render(data)`, add one import and
one entry to the `_TABS` list in `main.py`. Nothing else changes.

The AI agent (step 7) goes in the sidebar via `st.sidebar`, not a tab. The sidebar is
visible from every tab, so Allison can ask a question from anywhere without switching views.

---

## Numbers come from code, never from the plan

The plan describes what to show. No number is hardcoded in app code. Every value -
the profit/gold figures, the crossover quality, the break-even cost, the comparison B
row counts - is read from the return values of `analytics/kpis.py` and the comparison
tool at startup. If the data changes, the app updates automatically.

---

## gmake dashboard

The `dashboard` target in the Makefile:

1. Checks whether `data_corrected/` exists; if not, runs `gmake data` to build it.
2. Checks whether `data_legacy_clean/` exists; if not, runs `gmake data-legacy` to build it.
3. Runs `streamlit run app/main.py`.

No machine-specific paths. Both data directories are in `.gitignore`, so a clean clone
triggers the build automatically on first run.

---

## UX: answer first, tabs as questions

Allison should see the answer without clicking. The first tab is the default view and
opens to the verdict, not a menu.

Three tabs. The delivery check (quality input and bucket result) moves to the bottom
of the first tab - Allison reads the answer, then checks the lot that just arrived
without switching tabs.

Tab names are her questions, not technical labels:

| File | Tab label |
|---|---|
| tabs/decision.py | Should we renew? |
| tabs/kpis.py | How do the categories compare? |
| tabs/data_quality.py | Can we trust the numbers? |

---

## Tab: "Should we renew?"

Three sections.

**Section 1 - Verdict box.** A bordered container at the top, before any numbers.
States in plain language: did Conjured make or lose money (from kpi1_corrected),
the profit/gold figure, and the quality condition that changes the outcome.

**Section 2 - Four key numbers.** Each is an `st.metric` with the legacy value shown
as a delta, so Allison sees at a glance what the engine bug was hiding:
- KPI 1 profit per gold (corrected), delta = corrected minus legacy
- KPI 2 obsolescence per gold (corrected), delta = corrected minus legacy
- Break-even unit cost vs actual unit cost (from conjured_breakeven)
- Crossover quality: the minimum initial_quality at which Conjured makes money

**Section 3 - Delivery check.** The crossover rule phrased as a negotiation floor
("Lots above quality X made money in September"), then a number input for the
arriving lot's initial_quality. The app looks up the matching kpi5 bucket and shows
a plain-language verdict: accept or decline, with the bucket's profit/gold and lot count.

No chart on this tab. Numbers, verdict, and delivery check only, plus MEMO.md if it exists.

If `MEMO.md` exists at the repo root, render it in a column next to the key numbers.
If it does not exist (before step 5), show the numbers only with no error.

---

## Tab: "How do the categories compare?"

All 4 lagging KPIs for all categories. A toggle switches between corrected and legacy
engine data. Only Conjured numbers change; all other categories are identical in both
datasets. Label the toggle clearly.

KPI 5 (quality buckets) is at the bottom of this tab, corrected engine only.

### Toggle behaviour

KPI 1 always shows both engines simultaneously - that is the point of the dumbbell.
The toggle does not apply to it.

KPI 2, KPI 3, and KPI 4 follow the toggle. Each shows one dataset at a time, and
only the Conjured row changes when the toggle switches.

KPI 5 is corrected engine only (the leading indicator predicts under the correct
engine; the legacy dataset does not apply).

A note at the top of the tab states this: "KPI 1 always shows both engines.
KPI 2, 3, and 4 follow the toggle below."

### Charts

**KPI 1 - Dumbbell chart, one row per category.**
Two dots per row: legacy profit/gold and corrected profit/gold, connected by a line.
No toggle - both datasets always visible.
Why: the story is the gap between the two values, especially the flip for Conjured.
A bar chart of one dataset hides this.

**KPI 2 - Stacked horizontal bar, one row per category.**
Two stacks: obsolescence/gold and excess/gold. Toggle updates the bar lengths.
Why: shows what killed the profit - permanent write-offs vs capital still on the shelf.
The composition matters, not just the total.

**KPI 3 - Horizontal bar chart, one bar per category.**
Toggle updates the Conjured bar.
Why: days is a single value per category; a bar is the clearest comparison. Add a note
that for Aged Brie the direction is reversed (more days = more value gained, not lost).

**KPI 4 - Diverging horizontal bar chart, one bar per category, centered at zero.**
Positive bars go right (Aged Brie, Backstage Pass: value gained while waiting).
Negative bars go left (Normal, Conjured: value lost while waiting).
Toggle updates the Conjured bar.
Why: the story here is direction, not before/after. Conjured corrected is less negative
than legacy because the units that do sell, sell earlier at higher quality - but it is
still a loss. A dumbbell would make Conjured look like it improved, which misleads.
Bars around zero show every category's relationship to zero in one glance.

**KPI 5 - Scatter plot, one dot per Conjured lot.**
x = initial_quality, y = profit/gold for that lot. Vertical reference line at the
crossover quality (computed from the data, not hardcoded). Bucket boundaries shown as
background bands.
Why: individual lot spread shows the variance within each bucket, not just the average.
Allison can see that the crossover is consistent, not driven by one outlier.

---

## Tab: "Can we trust these numbers?"

Two sections plus one chart.

**Section 1 - Feed issues:** table of issues found in `data/` with issue type, row count,
and the cleaning rule applied. Numbers (row counts) come from the profiling output loaded
at startup, not from the docs.

**Section 2 - Engine error:** summary of Comparison B (`data_legacy_clean/` vs
`data_corrected/`). Shows the number of differing inventory rows, lost sales, gained
sales, and sales with differing price or quantity - all computed from the comparison
module at startup. States that all differences are Conjured only; zero for every other
category. This is what changed the KPI 1 result, not the feed issues.

The data tab only asserts what the comparison output shows. No unverified claims about
which categories the feed issues affected.

**Chart - quality decay for one Conjured lot.**
Line chart, x = day of September, y = quality. Two lines: old engine (1x decay) and
corrected engine (2x decay). Both lines start at the same initial quality and diverge
from day 1. The gap by end of month shows the size of the error in one look.

Use one Conjured Mana Cake lot that runs for most of the month so the divergence is
visible. The lot is selected at startup from the data (e.g. the first lot by item_id
with enough days); no lot id is hardcoded in the app.

---

## UI: inn/ledger theme

The goal is calm and readable, not flashy. The inn/ledger direction means:
- Warm off-white background (parchment), not the default grey or pure white
- Dark ink for text and borders, not Streamlit's default blue
- One accent color (muted amber/gold) for highlights and the crossover line

Implemented via `.streamlit/config.toml` for base colors and a small CSS block
(injected once in `main.py` via `st.markdown`) for font and table styling. No
third-party component libraries.

Page title and wide layout set via `st.set_page_config` (must be the first Streamlit
call in the script).

**Dark mode:** Streamlit 1.40 supports only one custom color palette in config.toml.
The built-in toggle (hamburger menu) switches to Streamlit's default dark colors,
ignoring the parchment palette. CSS `@media (prefers-color-scheme: dark)` overrides
work for elements we inject manually (verdict box, dividers) but not for `st.metric`,
`st.tabs`, etc. which Streamlit styles internally. App ships with one polished light
mode; the verdict container has dark-mode CSS so it stays readable if she toggles.

The Streamlit footer and "Made with Streamlit" badge are hidden via CSS.

---

## Testing

Each tab's `render(data)` function takes a plain dict. Tests pass fixture data
directly without needing a running Streamlit server or data folders.

Use `streamlit.testing.v1.AppTest` to test that the full app starts and all three
tabs render without raising an exception. `AppTest.from_file("app/main.py")` runs the
app in-process. The `kpis` module is replaced with a mock via `monkeypatch.setitem`
on `sys.modules` before `at.run()`. Because AppTest runs in the same process, Python's
import cache picks up the mock on the script's `import kpis` line.

Each tab's `render(data)` guards against empty data (returns early with an error
message) so the mock returning empty lists does not cause an exception.

These tests run under `gmake test` alongside the existing pytest suite.

---

## Implementation steps

1. Add Streamlit to `pyproject.toml`, run `uv sync`, confirm `gmake test` still passes.
2. Add `gmake dashboard` Makefile target with data-folder guards.
3. Create `.streamlit/config.toml` with theme colors.
4. Scaffold `app/main.py` and four tab stubs (each `render(data)` returns immediately).
   Add app tests: app starts, all tabs render, no exception.
5. Implement `tabs/decision.py`.
6. Implement `tabs/kpis.py` with toggle and all five charts.
7. Implement `tabs/data_quality.py`.
8. Implement `tabs/simulator.py`.
9. Inject CSS in `main.py` for font, table style, footer hide.
10. Smoke-test: `gmake dashboard` from clean state (no data folders).

**Commits:**
1. Add Streamlit dependency.
2. Add `gmake dashboard` Makefile target and `.streamlit/config.toml`.
3. Add app scaffold and app tests.
4. Implement all four tabs.
5. (Step 5) Add `MEMO.md`; decision tab renders it automatically.
