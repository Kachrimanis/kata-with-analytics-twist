"""Tool definitions for the AI agent.

Each tool has a JSON Schema (for the Anthropic API), a Python function, and a
description. KPI tools return display-ready units (gold_back_per_100, per_100)
so the grounding check can match numbers in the answer directly.
"""

import json
import re
import threading
import sys
import os

_repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_analytics = os.path.join(_repo, "analytics")
if _analytics not in sys.path:
    sys.path.insert(0, _analytics)

import kpis
from agent.config import DATA_DIR, SQL_ROW_LIMIT, SQL_TIMEOUT_S

_conn = None
_sql_conn = None


def _get_conn():
    """Connection for KPI functions (needs file access to load CSVs)."""
    global _conn
    if _conn is None:
        _conn = kpis.load_connection(DATA_DIR)
    return _conn


def _get_sql_conn():
    """Locked-down connection for the SQL tool. No file or network access."""
    global _sql_conn
    if _sql_conn is None:
        _sql_conn = kpis.load_connection(DATA_DIR)
        _sql_conn.execute("SET enable_external_access = false")
    return _sql_conn


# ---------------------------------------------------------------------------
# KPI tool wrappers - return display-ready numbers
# ---------------------------------------------------------------------------

CATEGORIES = ["Aged Brie", "Backstage Pass", "Conjured", "Legendary", "Normal"]

_CATEGORY_SCHEMA = {
    "type": "object",
    "properties": {
        "category": {
            "type": "string",
            "description": "Item category to filter by. Omit for all categories.",
            "enum": CATEGORIES,
        }
    },
    "required": [],
}


def _replace_with_display(rows, ratio_key, display_key, converter):
    """Replace a raw ratio field with a display-unit field."""
    for r in rows:
        if ratio_key in r:
            r[display_key] = converter(r[ratio_key])
            del r[ratio_key]
    return rows


def _keep(rows, keys):
    """Keep only the listed keys in each row dict."""
    return [{k: r[k] for k in keys if k in r} for r in rows]


def tool_gross_profit(category: str | None = None) -> list[dict]:
    """Gross profit per gold spent, by category. Returns gold_back_per_100 and lost_per_100."""
    rows = kpis.kpi1_gross_profit(_get_conn())
    rows = _replace_with_display(rows, "profit_per_gold", "gold_back_per_100",
                               kpis.gold_back_per_100)
    for r in rows:
        if "gold_back_per_100" in r:
            r["lost_per_100"] = 100 - r["gold_back_per_100"]
    if category:
        rows = [r for r in rows if r["category"] == category]
    return _keep(rows, ["category", "total_cost", "revenue",
                        "gold_back_per_100", "lost_per_100"])


def tool_sell_through(category: str | None = None) -> list[dict]:
    """Sell-through rate (units sold / units purchased), by category. Returns sold_per_100."""
    rows = kpis.sell_through(_get_conn())
    rows = _replace_with_display(rows, "sell_through", "sold_per_100",
                               kpis.per_100)
    if category:
        rows = [r for r in rows if r["category"] == category]
    return _keep(rows, ["category", "units_purchased", "units_sold",
                        "sold_per_100"])


def tool_unsellable_stock(category: str | None = None) -> list[dict]:
    """Unsellable and excess stock per gold spent, by category. Returns per-100 figures."""
    rows = kpis.kpi2_excess_obsolescence(_get_conn())
    rows = _replace_with_display(rows, "obsolescence_per_gold",
                               "unsellable_per_100", kpis.per_100)
    rows = _replace_with_display(rows, "excess_per_gold",
                               "excess_per_100", kpis.per_100)
    if category:
        rows = [r for r in rows if r["category"] == category]
    return _keep(rows, ["category", "total_cost", "unsellable_per_100",
                        "excess_per_100"])


def tool_days_of_stock(category: str | None = None) -> list[dict]:
    """Days of stock per sale, by category. Returns whole days."""
    rows = kpis.kpi3_days_on_shelf(_get_conn())
    for r in rows:
        if "days_per_unit_sold" in r and r["days_per_unit_sold"] is not None:
            r["days_per_sale"] = round(r["days_per_unit_sold"])
    if category:
        rows = [r for r in rows if r["category"] == category]
    return _keep(rows, ["category", "days_per_sale"])


def tool_value_change(category: str | None = None) -> list[dict]:
    """Value gained or lost vs arrival price, by category. Returns gained_or_lost_per_100."""
    rows = kpis.kpi4_value_change(_get_conn())
    rows = _replace_with_display(rows, "value_change_per_gold",
                               "gained_or_lost_per_100", kpis.per_100)
    if category:
        rows = [r for r in rows if r["category"] == category]
    return _keep(rows, ["category", "gained_or_lost_per_100"])


def tool_quality_buckets(category: str = "Conjured", bucket_size: int = 5) -> list[dict]:
    """Gold back per 100 by initial-quality bucket. Returns gold_back_per_100."""
    rows = kpis.kpi5_quality_buckets(_get_conn(), bucket_size=int(bucket_size),
                                     category=category)
    rows = _replace_with_display(rows, "profit_per_gold", "gold_back_per_100",
                               kpis.gold_back_per_100)
    return _keep(rows, ["quality_min", "quality_max", "lots",
                        "gold_back_per_100"])


def tool_breakeven(category: str = "Conjured") -> list[dict]:
    """Price cut needed to break even for a category. Returns price_cut_per_100."""
    savings = kpis.breakeven_savings_per_100(_get_conn(), category=category)
    return [{"category": category, "price_cut_per_100": savings}]


def tool_quality_floor_split(category: str = "Conjured", floor: int = 40) -> dict:
    """Split lots above/below a quality floor. Returns gold_back_per_100 per side."""
    return kpis.quality_floor_split(_get_conn(), floor=int(floor),
                                    category=category)


# ---------------------------------------------------------------------------
# SQL tool
# ---------------------------------------------------------------------------

_FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|REPLACE|MERGE|GRANT|REVOKE"
    r"|ATTACH|DETACH|COPY|EXPORT|IMPORT|LOAD|INSTALL|PRAGMA|CALL|EXECUTE)\b",
    re.IGNORECASE,
)


def _validate_sql(sql: str) -> str:
    """Reject anything that is not a single read-only SELECT."""
    stripped = sql.strip().rstrip(";").strip()
    if not stripped.upper().startswith("SELECT"):
        raise ValueError("Only SELECT queries are allowed.")
    if ";" in stripped:
        raise ValueError("Only a single statement is allowed.")
    if _FORBIDDEN.search(stripped):
        raise ValueError("Query contains a forbidden keyword.")
    return stripped


def tool_run_sql(sql: str) -> list[dict]:
    """Run a read-only SQL SELECT on the inn's data (tables: items, sales, daily_inventory)."""
    cleaned = _validate_sql(sql)
    limited = f"SELECT * FROM ({cleaned}) _q LIMIT {SQL_ROW_LIMIT}"
    conn = _get_sql_conn()

    # Thread-safe timeout: interrupt the connection from a timer thread.
    timed_out = threading.Event()

    def _interrupt():
        timed_out.set()
        conn.interrupt()

    timer = threading.Timer(SQL_TIMEOUT_S, _interrupt)
    timer.start()
    try:
        cur = conn.execute(limited)
        cols = [d[0] for d in cur.description]
        rows = [dict(zip(cols, row)) for row in cur.fetchall()]
    except Exception:
        if timed_out.is_set():
            raise ValueError(f"Query exceeded {SQL_TIMEOUT_S}s timeout.")
        raise
    finally:
        timer.cancel()
    return rows


# ---------------------------------------------------------------------------
# cannot_answer tool
# ---------------------------------------------------------------------------

def tool_cannot_answer(reason: str) -> dict:
    """Call this when the question is not about the inn's data."""
    return {"refused": True, "reason": reason}


# ---------------------------------------------------------------------------
# Registry: name -> {description, input_schema, fn}
# ---------------------------------------------------------------------------

TOOL_REGISTRY = {
    "gross_profit": {
        "description": (
            "Gross profit per gold spent, by category. "
            "Returns total_cost, revenue, gold_back_per_100 "
            "(gold returned for every 100 gold spent), and lost_per_100 "
            "(gold lost for every 100 gold spent). "
            "Categories: Aged Brie, Backstage Pass, Conjured, Legendary, Normal."
        ),
        "input_schema": _CATEGORY_SCHEMA,
        "fn": tool_gross_profit,
    },
    "sell_through": {
        "description": (
            "Sell-through rate: units sold out of units purchased, by category. "
            "Returns units_purchased, units_sold, and sold_per_100."
        ),
        "input_schema": _CATEGORY_SCHEMA,
        "fn": tool_sell_through,
    },
    "unsellable_stock": {
        "description": (
            "Unsellable (quality reached 0 before selling) and excess "
            "(unsold but still has quality) stock per gold spent, by category. "
            "Returns unsellable_per_100 and excess_per_100."
        ),
        "input_schema": _CATEGORY_SCHEMA,
        "fn": tool_unsellable_stock,
    },
    "days_of_stock": {
        "description": (
            "Days of stock per sale, by category (whole days). "
            "Higher means slower turnover (except Aged Brie, which gains value)."
        ),
        "input_schema": _CATEGORY_SCHEMA,
        "fn": tool_days_of_stock,
    },
    "value_change": {
        "description": (
            "Value gained or lost vs arrival price, by category. "
            "Negative means quality decay reduced sale prices. "
            "Returns gained_or_lost_per_100."
        ),
        "input_schema": _CATEGORY_SCHEMA,
        "fn": tool_value_change,
    },
    "quality_buckets": {
        "description": (
            "Gold back per 100 by initial-quality bucket for a category. "
            "Shows which quality ranges are profitable. "
            "Returns quality_min, quality_max, lots, gold_back_per_100."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Category to analyze.",
                    "enum": CATEGORIES,
                },
                "bucket_size": {
                    "type": "integer",
                    "description": "Width of each quality bucket (default 5).",
                },
            },
            "required": [],
        },
        "fn": tool_quality_buckets,
    },
    "breakeven": {
        "description": (
            "Price cut needed to break even for a category. "
            "Returns price_cut_per_100: how many gold less per 100 "
            "the inn would need to pay to stop losing money."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Category (default: Conjured).",
                    "enum": CATEGORIES,
                },
            },
            "required": [],
        },
        "fn": tool_breakeven,
    },
    "quality_floor_split": {
        "description": (
            "What if we only accept deliveries above a quality threshold? "
            "Splits lots above/below a quality floor for a category. "
            "Returns lots, profitable_lots, and gold_back_per_100 for each side. "
            "Use this for contract renewal and quality negotiation questions."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "description": "Category (default: Conjured).",
                    "enum": CATEGORIES,
                },
                "floor": {
                    "type": "integer",
                    "description": "Quality threshold (default 40).",
                },
            },
            "required": [],
        },
        "fn": tool_quality_floor_split,
    },
    "run_sql": {
        "description": (
            "Run a read-only SQL SELECT on the inn's DuckDB database. "
            "Tables: items (item_id, name, category, sell_in, initial_quality, "
            "units_purchased, unit_cost, base_price), "
            "sales (date, item_id, units, revenue), "
            "daily_inventory (date, item_id, units_on_hand, quality). "
            f"Maximum {SQL_ROW_LIMIT} rows returned. "
            "Only use this when the KPI tools above cannot answer the question."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "sql": {
                    "type": "string",
                    "description": "A single SELECT statement.",
                },
            },
            "required": ["sql"],
        },
        "fn": tool_run_sql,
    },
    "cannot_answer": {
        "description": (
            "Call this when the question is not about the Gilded Rose inn's "
            "inventory, sales, or KPI data. Provide a short reason."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "reason": {
                    "type": "string",
                    "description": "Why the question cannot be answered.",
                },
            },
            "required": ["reason"],
        },
        "fn": tool_cannot_answer,
    },
}


def anthropic_tool_definitions() -> list[dict]:
    """Return the tool list in the format the Anthropic messages API expects."""
    return [
        {
            "name": name,
            "description": t["description"],
            "input_schema": t["input_schema"],
        }
        for name, t in TOOL_REGISTRY.items()
    ]


def call_tool(name: str, arguments: dict) -> str:
    """Dispatch a tool call. Returns JSON string of the result."""
    if name not in TOOL_REGISTRY:
        return json.dumps({"error": f"Unknown tool: {name}"})
    fn = TOOL_REGISTRY[name]["fn"]
    try:
        result = fn(**arguments)
        return json.dumps(result, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})
