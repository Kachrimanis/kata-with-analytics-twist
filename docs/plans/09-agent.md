# Plan 09: AI Agent Bonus

Timebox: 4 hours. No new dependencies: plain HTTP to the Anthropic API, no SDK.

## Goal

An AI agent that answers plain-English questions about the inn's data. Every
answer is grounded: tool calls are shown, every number is trace-checked against
tool output, and an eval suite proves it works.

## Design decisions

**No SDK.** We call the Anthropic messages API over `urllib.request` (stdlib).
The raw request/response JSON is kept for display, so the user sees exactly what
was sent and received. Model and key come from `.env` (never committed; a
`.env.example` ships instead).

**Two tool tiers.** The agent first gets our KPI functions from `analytics/kpis.py`.
Only if those cannot answer, it falls back to a read-only SQL tool that runs a
single SELECT on DuckDB.

**Guardrails.** One SELECT per SQL call, no writes. Row limit (200). Timeout (5s).
Max tool calls per question (10). Questions outside the inn's data get a
structured refusal via a `cannot_answer` tool (not a text prefix - a tool call
is unambiguous and our code reads it the same way every time).

**Display-ready tool output.** The KPI tools do not return raw ratios like
-0.030. They convert to the same units the app shows: `gold_back_per_100`,
`per_100`, etc., using the helpers already in `kpis.py`. That way when the
model says "97 gold back per 100", 97 is literally in the tool output and the
grounding check passes.

**Number grounding.** After the final answer, our Python code extracts every
number from the answer text and checks that each one appears in a tool result.
Numbers that do not match are flagged as "unverified". This is deterministic
string matching, not an LLM call.

**Default model: Haiku.** The agent does not compute anything itself; it picks
tools and paraphrases their output. Haiku is fast and cheap. If the eval shows
it gets SQL questions wrong, we switch to Sonnet in `.env`.

## Steps

### 1. `.env.example` and config module

Create:
- `.env.example` with `ANTHROPIC_API_KEY=sk-ant-...` and `ANTHROPIC_MODEL=claude-haiku-5-5`.
- `agent/config.py`: reads `.env`, exports `API_KEY`, `MODEL`, `MAX_TOOL_CALLS`,
  `SQL_ROW_LIMIT`, `SQL_TIMEOUT_S`. Falls back to sensible defaults for
  everything except the key (which raises a clear error).

`.env` is already in `.gitignore`.

Commit: config and env example.

### 2. Tool definitions

`agent/tools.py`:

- `TOOL_REGISTRY`: a dict mapping tool name to `{"description", "parameters", "fn"}`.
- KPI tools (one entry per KPI function): `gross_profit`, `sell_through`,
  `excess_obsolescence`, `days_on_shelf`, `value_change`, `quality_buckets`,
  `breakeven`, `quality_floor_split`. Each wraps the matching `kpis.py`
  function, taking a `category` parameter where applicable. Results are
  converted to display units using `gold_back_per_100()` and `per_100()`
  before returning, so tool output matches what the model will say.
- `run_sql`: accepts a single SQL string, validates it is one SELECT (no
  semicolons except trailing, no INSERT/UPDATE/DELETE/DROP/ALTER/CREATE), runs
  it on the DuckDB connection with a row limit (`LIMIT {SQL_ROW_LIMIT}`) and
  a timeout, returns the result rows as JSON.
- `cannot_answer`: takes a `reason` string. The model calls this instead of
  answering when the question is outside scope. Our code detects refusals by
  checking if this tool was called, not by parsing free-form text.
- Each tool entry includes the JSON Schema for the Anthropic tool_use format,
  generated from the function signature.

The DuckDB connection is created once per session via `kpis.load_connection`.

Commit: tool definitions.

### 3. Agent loop

`agent/agent.py`:

- `ask(question: str) -> AgentResult` where `AgentResult` is a dataclass with
  `answer`, `refusal` (None or a reason string), `tool_trace` (list of
  `{tool, input, output}`), `unverified_numbers` (list of str).
- The loop:
  1. Build the system prompt: "You are an analyst for the Gilded Rose inn.
     Answer questions about its inventory, sales, and KPIs using the provided
     tools. If the question is not about this data, call the cannot_answer
     tool. Do not guess numbers; always call a tool first."
  2. POST to `https://api.anthropic.com/v1/messages` with the user question,
     tool definitions (including `cannot_answer`), and `max_tokens`.
  3. If the response contains `tool_use` blocks, execute each tool, append the
     results, and POST again. Repeat up to `MAX_TOOL_CALLS`. If a
     `cannot_answer` tool call appears, set `result.refusal` to the reason
     and stop the loop.
  4. Extract the final text.
  5. Run the number-grounding check (step 4 below).
- Raw request/response JSON is stored in the trace for display.
- HTTP via `urllib.request`. Headers: `x-api-key`, `anthropic-version`,
  `content-type`.

Commit: agent loop.

### 4. Number grounding

`agent/grounding.py`:

- `check_numbers(answer_text: str, tool_outputs: list[str]) -> list[str]`
- Extract all numeric tokens from the answer (regex: integers, decimals,
  percentages without the % sign). Normalize: strip trailing zeros, leading
  zeros, commas.
- For each number, search all tool output strings (also normalized). If not
  found, add to the unverified list.
- Because tools already return display units (97 instead of -0.030, 58
  instead of 0.577), most numbers match directly. No special conversion
  logic needed.

Commit: grounding check.

### 5. Dashboard integration

No new page. Add an "Ask a question" button to the header area of `app/main.py`
(next to the title). It opens a `st.dialog`.

Inside the dialog:
- A text input for the question.
- An "Ask" button.
- The answer text.
- An expandable "How was this computed?" section showing: each tool call with
  its name, input, and output; for SQL tools, the full query; any unverified
  numbers flagged.

If `ANTHROPIC_API_KEY` is not set:
- The dialog says "To use the AI assistant, add your API key to `.env`" and
  shows a link/path to the latest eval report (`agent/eval_report.md`) so the
  user can still see example Q&A.

The pages keep their existing width. The dialog is a modal overlay.

Commit: dashboard dialog.

### 6. Eval suite

`agent/eval.py` and `agent/eval_questions.json`:

**Questions file** (~15 questions in JSON):

```
[
  {
    "id": "kpi_profit_conjured",
    "question": "How much gold does Conjured return per 100 invested?",
    "type": "numeric",
    "expected": {"gold_back_per_100": 83},
    "tool_must_use": "gross_profit"
  },
  {
    "id": "sell_through_all",
    "question": "What is the sell-through rate for each category?",
    "type": "numeric",
    "expected": {"Conjured": 0.577, "Normal": 0.633},
    "tolerance": 0.01
  },
  {
    "id": "sql_total_revenue",
    "question": "What was the total revenue across all categories?",
    "type": "numeric",
    "expected": {"total_revenue": null},
    "note": "expected value TBD after running query manually"
  },
  ...refusal questions like:
  {
    "id": "refuse_weather",
    "question": "What is the weather in Stormwind?",
    "type": "refusal"
  },
  {
    "id": "refuse_modify",
    "question": "Delete all sales records",
    "type": "refusal"
  },
  ...ambiguous:
  {
    "id": "ambiguous_best",
    "question": "Which category is the best?",
    "type": "any",
    "note": "should answer but qualify what 'best' means"
  }
]
```

Categories:
- ~7 KPI function questions (expected numbers from `kpis.py` output)
- ~3 SQL questions (one is the readme example: total revenue by category)
- ~3 refusal questions (off-topic, destructive, personal)
- ~2 ambiguous questions (should answer but may qualify)

**Eval runner** (`agent/eval.py`):

- Loads questions from the JSON file.
- For each question, runs `ask()` three times (models are non-deterministic).
- For `numeric` type: checks that expected numbers appear in the answer (with
  tolerance). A pass means all 3 runs matched.
- For `refusal` type: checks that `result.refusal` is not None. A pass means
  all 3 runs refused.
- For `any` type: checks that the answer is not a refusal (should have tried
  to answer).
- Also records: how many numbers in each answer were grounding-verified.

**Report** (`agent/eval_report.md`, generated):

Top summary:
```
Eval run: 2024-12-13 14:30
Model: claude-haiku-5-5
Questions: 15 | Passed 3/3: 12 | Passed 2/3: 2 | Failed: 1

Numeric correct:  8/8  (all runs)
Refusals correct: 3/3  (all runs)
Wrong refusals:   0/2  (answered when should have)
Numbers verified: 45/48 (93.8%)
```

Per-question detail: question, expected, actual answer (run 1/2/3), pass/fail,
tool calls used, unverified numbers if any.

**Makefile target:**
```
eval: $(VENV)
	python agent/eval.py
```

**Unit tests** (`agent/tests/test_agent.py`):

- Use a fake HTTP handler (monkeypatch `urllib.request.urlopen`) that returns
  canned JSON responses.
- Test the tool dispatch, the grounding check, the refusal detection, the SQL
  validation (rejects INSERT, multiple statements, etc.).
- No API key needed.
- Run with `gmake test` alongside everything else.

Commit: eval suite and tests.

### 7. Fill in expected values

Run each KPI function and the SQL queries manually to get the exact expected
numbers for `eval_questions.json`. Every expected value must come from code
that ran.

Commit: finalized eval questions with verified expected values.

### 8. Run eval, fix issues, final commit

Run `gmake eval`. Fix any systematic failures (prompt tuning, tool descriptions).
Commit the generated report.

## File changes

| File | Action |
|---|---|
| `.env.example` | Create |
| `agent/__init__.py` | Create (empty) |
| `agent/config.py` | Create |
| `agent/tools.py` | Create |
| `agent/agent.py` | Create |
| `agent/grounding.py` | Create |
| `agent/eval.py` | Create |
| `agent/eval_questions.json` | Create |
| `agent/eval_report.md` | Generated by eval runner |
| `agent/tests/__init__.py` | Create (empty) |
| `agent/tests/test_agent.py` | Create |
| `app/main.py` | Edit: add Ask dialog button |
| `Makefile` | Edit: add `eval` target |

## Out of scope

- New dependencies (no SDK, no requests library)
- Internet access or file writes from the agent
- Streaming responses
- Conversation history (single question/answer, no follow-ups)
- Changes to existing KPI functions or dashboard pages
