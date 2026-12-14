# Plan 10: Pre-submission audit

Read-only audit with fresh eyes. Nothing was changed.

Three parallel reviews: code quality, docs/reviewer perspective, strict assignment checklist.

## Scorecard

| Requirement | Status | Gaps |
|---|---|---|
| 1. Fix the engine | DONE | None |
| 2. Trusted dataset | DONE | None |
| 3. KPIs | DONE | None |
| 4. Dashboard | DONE | No screenshots |
| 5. Memo | DONE | None |
| 6. Bonus: RDF | DONE | 1 of 5 KPIs in SPARQL (fine) |
| 7. Bonus: AI agent | DONE | None |
| 8. Bonus: Hygiene | PARTIAL | No CI, no pre-commit, lint stub |
| 9. AI conversation history | MISSING | Files exist on disk but not committed |
| Item class untouched | VERIFIED | |
| All 136 tests pass | VERIFIED | |

---

## Top 10 findings

### 1. AI conversation history is not in the submission

- **What:** The assignment says "Please include your AI conversation history." 19 files exist in `docs/ai-conversation/` but are not committed because they contain personal email in the header.
- **Where:** `docs/ai-conversation/*.txt`, `.gitignore` (line 36-38)
- **Why it matters:** This is the only required deliverable that is clearly missing. A hiring manager checking the repo will not see it.
- **Fix size:** Small
- **Recommendation:** Strip the email header from every file (a one-liner with sed) and commit them. The AGENTS.md rule says "Remove the header before submission", not "never submit."

### 2. ~~Expected-pattern table in docs/kpis.md~~ FALSE POSITIVE

The audit agent hallucinated a summary table that does not exist. The KPI sections themselves correctly explain the counterintuitive directions for KPI 3 (lines 78-80) and KPI 4 (line 103). No fix needed.

### 3. No CI pipeline, no pre-commit hooks, lint target is a TODO stub

- **What:** `.github/workflows/` does not exist. `.pre-commit-config.yaml` does not exist. `Makefile:22-23` lint target prints "TODO". `pyproject.toml` has config for ruff, black, isort, pylint, flake8, autopep8 but none are in dependencies.
- **Where:** `Makefile:22-23`, `pyproject.toml`
- **Why it matters:** The assignment lists "CI pipeline, pre-commit hooks" as bonus examples. Having dead linter config with no way to run it looks unfinished.
- **Fix size:** Small
- **Recommendation:** Either (a) add ruff to dev deps and wire up `gmake lint`, or (b) remove the dead config from pyproject.toml and drop the lint target. A one-file GitHub Actions workflow would check the CI box too but is not mandatory.

### 4. No reviewer entry point in the README

- **What:** A reviewer opening the repo sees README.md (the original assignment), MEMO.md, AGENTS.md, and a docs/ folder. There is no pointer saying "If you are reviewing this submission, start here."
- **Where:** Top-level `README.md`
- **Why it matters:** First impressions. The reviewer should land on `docs/approach.md` and `MEMO.md` immediately. `docs/approach.md` is a good overview but it is buried.
- **Fix size:** Trivial
- **Recommendation:** Add a short "Reviewer guide" section at the top of README.md (or a new SUBMISSION.md) pointing to MEMO.md, docs/approach.md, and `gmake dashboard`.

### 5. No dashboard screenshots

- **What:** The assignment says "if your tool produces a binary file, also add screenshots or an export." Streamlit is not binary, but it does require `gmake dashboard` to view. A reviewer who cannot run the code (or reviews on GitHub first) sees nothing.
- **Where:** `app/`
- **Why it matters:** Low severity since Streamlit is code, but screenshots would let a reviewer see the dashboard in seconds.
- **Fix size:** Small
- **Recommendation:** Take 2-4 screenshots (one per tab) and put them in `docs/screenshots/`. Reference them from approach.md or the reviewer guide.

### 6. Unused `tool_must_use` field in eval_questions.json is dead metadata

- **What:** Seven eval questions specify `"tool_must_use"` but `eval.py` never reads or checks it. The eval only verifies numbers, refusals, and open-ended answers.
- **Where:** `agent/eval_questions.json`, `agent/eval.py`
- **Why it matters:** An interviewer may ask "how do you verify the agent picked the right tool?" The honest answer is: you don't, you only check the numbers. The dead field suggests you intended to but didn't finish.
- **Fix size:** Small
- **Recommendation:** Either implement the check (look for the tool name in the tool trace) or remove the field. Removing is simpler and more honest.
- **Status:** FIXED. Removed `tool_must_use` from all 8 questions. Added one-line rationale in eval.py docstring.

### 7. Chart helper duplication between measures.py and charts.py

- **What:** `_plain_bar` and `_diverging_bar` in `measures.py` (lines 29-104) are near-identical to `bar_chart` in `charts.py` (lines 12-54). About 70 lines of overlap. The differences: `bar_chart` adds a break-even line, `_diverging_bar` adds a zero line, `_plain_bar` has neither.
- **Where:** `app/tabs/measures.py:29-104`, `app/charts.py:12-54`
- **Why it matters:** An obvious interview question: "could these be one function?" The answer is yes, with an optional reference_line parameter. Three similar charts is borderline.
- **Fix size:** Medium
- **Recommendation:** Merge into one function with an optional `reference_line` parameter, or be ready to explain why you kept them separate (each is short and readable on its own).
- **Status:** Kept as is. Each helper is short and readable on its own. An earlier attempt to merge them broke the value labels because each chart positions them differently. The duplication is the simpler option here.

### 8. Plan 04 describes a dashboard that no longer exists

- **What:** Plan 04-dashboard.md describes a three-tab layout with a toggle, a simulator tab, and dumbbell charts. Plan 06-redesign.md replaced all of that. Plan 04 reads as if it is current.
- **Where:** `docs/plans/04-dashboard.md`
- **Why it matters:** A reviewer reading plans in order will be confused when the actual app does not match plan 04.
- **Fix size:** Trivial
- **Recommendation:** Add one line at the top: "Superseded by 06-redesign.md."
- **Status:** FIXED.

### 9. Unused import and duplicated constant in app

- **What:** (a) `breakeven_rule` is imported but never used in `app/tabs/measures.py:5`. (b) `_CAT_ORDER` is defined identically in both `measures.py:8` and `trust.py:10`.
- **Where:** `app/tabs/measures.py:5,8`, `app/tabs/trust.py:10`
- **Why it matters:** Linting flags. Small but trivially fixable.
- **Fix size:** Trivial
- **Recommendation:** Remove the unused import. Move `_CAT_ORDER` to `theme.py`.
- **Status:** FIXED. Removed `breakeven_rule` import. Moved `CAT_ORDER` to `theme.py`, updated both tabs.

### 10. `altair` is an implicit transitive dependency

- **What:** `altair` is imported in 4 app files but is not listed in `pyproject.toml` dependencies. It works because streamlit pulls it in.
- **Where:** `pyproject.toml:7-11`
- **Why it matters:** If streamlit ever drops altair, the app breaks. An interviewer checking dependencies might notice.
- **Fix size:** Trivial
- **Recommendation:** Add `altair` to the dependency list.
- **Status:** FIXED.

---

## Other findings (not in the top 10 but worth knowing)

| # | What | Where | Fix size |
|---|---|---|---|
| 11 | `docs/kpis.md` and `docs/plans/03-kpis.md` overlap heavily | Both files | Small: add cross-reference |
| 12 | "break-even" not glossed in MEMO.md | `MEMO.md:31` | FIXED |
| 13 | 14 vs 15 missing-values count: 14 is correct (profiler confirmed), memory note was wrong | n/a | FALSE POSITIVE |
| 14 | SQL validation regex in agent is a heuristic, not a parser | `agent/tools.py:161-177` | Trivial: add a comment |
| 15 | `sys.path` manipulation in `app/main.py` and `agent/tools.py` | Both files | Kept: needs a package restructure, next step |
| 16 | `_int()` does `int(float(s))` - silent truncation | `tools/clean_data.py:44-46` | Trivial: be ready to explain |
| 17 | Stale Python 2 import in texttest_fixture.py | `python/texttest_fixture.py:2` | Trivial: original kata boilerplate |
| 18 | Plan 07 missing (numbering skips 06 to 08) | `docs/plans/` | Kept: renaming would break references in conversation history |
| 19 | `config.py` empty-string edge case in model fallback | `agent/config.py:28` | Trivial |
| 20 | `_make_items()` duplicated between fixture and approval test | Two files | Trivial |

---

## Positive highlights

The reviewers flagged these as strengths worth calling out in the interview:

- **Engine refactoring** is at the right level - simple if/elif, no over-engineering.
- **Data quality work** is exceptionally thorough: 10 issues, audit trail via changes.csv, the insight that the Conjured bug is not detectable by profiling alone.
- **Number grounding in the agent** is the novel part: extracts numbers from text, checks each against tool output, reports unverified numbers. 21/21 eval questions pass.
- **RDF engine passes the same approval test** as the Python engine, proving equivalence.
- **MEMO answers Allison's question clearly** with three actionable options and honest risks.
- **Numbers are consistent** across memo, kpis.md, and dashboard.
- **136 tests pass** across 7 test files in 4 directories.

---

## Suggested fix order (by impact-to-effort ratio)

1. Strip email headers from ai-conversation files and commit them (mandatory)
2. Add a reviewer guide section to README.md (5 min)
3. Fix the expected-pattern table in kpis.md (5 min)
4. Remove unused import and dead `tool_must_use` field (5 min)
5. Take dashboard screenshots (10 min)
6. Mark plan 04 as superseded (1 min)
7. Wire up `gmake lint` with ruff or remove dead config (15 min)
8. Move `_CAT_ORDER` to theme.py, add altair to deps (5 min)
9. Merge chart helpers if time permits (30 min)
