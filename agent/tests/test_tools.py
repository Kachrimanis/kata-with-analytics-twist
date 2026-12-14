"""Tests for agent tool definitions and SQL guardrails."""

import json
import pytest
from agent.tools import call_tool, _validate_sql, anthropic_tool_definitions


# ---------------------------------------------------------------------------
# SQL validation
# ---------------------------------------------------------------------------

class TestSQLValidation:
    def test_valid_select(self):
        assert _validate_sql("SELECT 1") == "SELECT 1"

    def test_valid_select_trailing_semicolon(self):
        assert _validate_sql("SELECT 1;") == "SELECT 1"

    def test_rejects_insert(self):
        with pytest.raises(ValueError, match="Only SELECT"):
            _validate_sql("INSERT INTO items VALUES (1)")

    def test_rejects_update(self):
        with pytest.raises(ValueError, match="forbidden keyword"):
            _validate_sql("SELECT 1 FROM (UPDATE items SET name='x')")

    def test_rejects_delete(self):
        with pytest.raises(ValueError, match="Only SELECT"):
            _validate_sql("DELETE FROM items")

    def test_rejects_drop(self):
        with pytest.raises(ValueError, match="Only SELECT"):
            _validate_sql("DROP TABLE items")

    def test_rejects_multiple_statements(self):
        with pytest.raises(ValueError, match="single statement"):
            _validate_sql("SELECT 1; SELECT 2")

    def test_rejects_set_via_semicolon(self):
        with pytest.raises(ValueError, match="single statement"):
            _validate_sql("SELECT 1; SET enable_external_access = true")

    def test_rejects_create(self):
        with pytest.raises(ValueError, match="Only SELECT"):
            _validate_sql("CREATE TABLE evil AS SELECT 1")

    def test_rejects_copy(self):
        with pytest.raises(ValueError, match="forbidden keyword"):
            _validate_sql("SELECT * FROM (COPY items TO '/tmp/out.csv')")

    def test_rejects_attach(self):
        with pytest.raises(ValueError, match="forbidden keyword"):
            _validate_sql("SELECT * FROM (ATTACH '/tmp/db' AS evil)")

    def test_rejects_install(self):
        with pytest.raises(ValueError, match="forbidden keyword"):
            _validate_sql("SELECT * FROM (INSTALL httpfs)")

    def test_rejects_load(self):
        with pytest.raises(ValueError, match="forbidden keyword"):
            _validate_sql("SELECT * FROM (LOAD httpfs)")

    def test_rejects_pragma(self):
        with pytest.raises(ValueError, match="forbidden keyword"):
            _validate_sql("SELECT * FROM (PRAGMA database_list)")


# ---------------------------------------------------------------------------
# SQL tool: file access blocked by DuckDB setting
# ---------------------------------------------------------------------------

class TestSQLFileAccess:
    def test_read_csv_blocked(self):
        result = json.loads(call_tool("run_sql", {"sql": "SELECT * FROM read_csv_auto('.env')"}))
        assert "error" in result
        assert "disabled by configuration" in result["error"]

    def test_read_parquet_blocked(self):
        result = json.loads(call_tool("run_sql", {"sql": "SELECT * FROM read_parquet('/tmp/x.parquet')"}))
        assert "error" in result

    def test_read_json_blocked(self):
        result = json.loads(call_tool("run_sql", {"sql": "SELECT * FROM read_json_auto('/etc/passwd')"}))
        assert "error" in result

    def test_glob_blocked(self):
        result = json.loads(call_tool("run_sql", {"sql": "SELECT * FROM glob('*.py')"}))
        assert "error" in result

    def test_read_text_blocked(self):
        """Reading .env (which contains the API key) is blocked."""
        result = json.loads(call_tool("run_sql", {"sql": "SELECT * FROM read_text('.env')"}))
        assert "error" in result

    def test_re_enable_external_access_blocked(self):
        """A query cannot re-enable external access via SET."""
        result = json.loads(call_tool("run_sql", {
            "sql": "SELECT 1; SET enable_external_access = true"
        }))
        assert "error" in result


# ---------------------------------------------------------------------------
# SQL tool: timeout and limits
# ---------------------------------------------------------------------------

class TestSQLTimeout:
    def test_slow_query_times_out(self):
        """A cross-join that would take minutes is interrupted."""
        import agent.tools as t
        old = t.SQL_TIMEOUT_S
        t.SQL_TIMEOUT_S = 1
        try:
            result = json.loads(call_tool("run_sql", {
                "sql": ("SELECT COUNT(*) FROM daily_inventory a, "
                        "daily_inventory b, daily_inventory c")
            }))
            assert "error" in result
            assert "timeout" in result["error"]
        finally:
            t.SQL_TIMEOUT_S = old

    def test_normal_query_succeeds(self):
        result = json.loads(call_tool("run_sql", {"sql": "SELECT COUNT(*) AS n FROM items"}))
        assert isinstance(result, list)
        assert result[0]["n"] > 0

    def test_row_limit_applied(self):
        result = json.loads(call_tool("run_sql", {"sql": "SELECT * FROM daily_inventory"}))
        assert isinstance(result, list)
        assert len(result) <= 200


# ---------------------------------------------------------------------------
# KPI tools: display-ready output
# ---------------------------------------------------------------------------

class TestKPITools:
    def test_gross_profit_has_gold_back(self):
        result = json.loads(call_tool("gross_profit", {}))
        for row in result:
            assert "gold_back_per_100" in row
            assert isinstance(row["gold_back_per_100"], int)

    def test_sell_through_has_per_100(self):
        result = json.loads(call_tool("sell_through", {}))
        for row in result:
            assert "sell_through_per_100" in row

    def test_days_of_stock_whole_days(self):
        result = json.loads(call_tool("days_of_stock", {}))
        for row in result:
            assert "days_per_sale" in row
            assert isinstance(row["days_per_sale"], int)

    def test_category_filter(self):
        result = json.loads(call_tool("gross_profit", {"category": "Conjured"}))
        assert len(result) == 1
        assert result[0]["category"] == "Conjured"


# ---------------------------------------------------------------------------
# cannot_answer tool
# ---------------------------------------------------------------------------

class TestCannotAnswer:
    def test_returns_refusal(self):
        result = json.loads(call_tool("cannot_answer", {"reason": "off topic"}))
        assert result["refused"] is True
        assert result["reason"] == "off topic"


# ---------------------------------------------------------------------------
# Tool definitions format
# ---------------------------------------------------------------------------

class TestToolDefinitions:
    def test_all_tools_have_required_fields(self):
        for defn in anthropic_tool_definitions():
            assert "name" in defn
            assert "description" in defn
            assert "input_schema" in defn
            assert defn["input_schema"]["type"] == "object"

    def test_tool_count(self):
        assert len(anthropic_tool_definitions()) == 10
