"""Tests for agent loop and grounding. No API key needed: uses fake HTTP."""

import json
import pytest
import agent.agent as _mod
from agent.agent import ask
from agent.grounding import extract_numbers, check_numbers


@pytest.fixture(autouse=True)
def _fake_api_key():
    """Set a dummy API key so the agent loop does not bail out early."""
    old = _mod.API_KEY
    _mod.API_KEY = "sk-test-fake"
    yield
    _mod.API_KEY = old


# ---------------------------------------------------------------------------
# Grounding tests
# ---------------------------------------------------------------------------

class TestExtractNumbers:
    def test_integers(self):
        assert extract_numbers("got 97 gold back per 100") == ["97", "100"]

    def test_decimals(self):
        assert extract_numbers("ratio is 0.577") == ["0.577"]

    def test_negative(self):
        assert extract_numbers("change was -3") == ["-3"]

    def test_commas(self):
        assert extract_numbers("revenue 1,234.50") == ["1234.5"]

    def test_dedup(self):
        assert extract_numbers("97 and 97 again") == ["97"]

    def test_dates_not_split(self):
        """Dates like 2026-09-01 should extract as 2026, not -09 or -01."""
        nums = extract_numbers("sales cover 2026-09-01 to 2026-09-29")
        assert "-9" not in nums
        assert "-1" not in nums
        assert "2026" in nums


class TestCheckNumbers:
    def test_all_verified(self):
        answer = "Conjured returns 97 gold back per 100 invested"
        outputs = ['[{"gold_back_per_100": 97}]']
        assert check_numbers(answer, outputs) == []

    def test_unverified_number(self):
        answer = "The profit is 42 gold"
        outputs = ['[{"gold_back_per_100": 97}]']
        assert "42" in check_numbers(answer, outputs)

    def test_skips_filler(self):
        """0, 1, and 100 are common filler and should not be flagged."""
        answer = "0 out of 1 categories scored 100"
        assert check_numbers(answer, []) == []

    def test_number_in_any_output(self):
        answer = "sell-through is 42 per 100"
        outputs = ['{"x": 10}', '{"sell_through_per_100": 42}']
        assert check_numbers(answer, outputs) == []

    def test_number_from_question_is_known(self):
        """Numbers from the question should not be flagged."""
        answer = "For lots with quality 35 and up, gold back per 100 is 97."
        outputs = ['{"gold_back_per_100": 97}']
        known = ["What about quality 35 and up?"]
        assert check_numbers(answer, outputs, known) == []

    def test_number_from_tool_input_is_known(self):
        """Numbers from tool inputs (like floor=35) should not be flagged."""
        answer = "With a floor of 35, you get 97 gold back per 100."
        outputs = ['{"gold_back_per_100": 97}']
        known = ['{"floor": 35, "category": "Conjured"}']
        assert check_numbers(answer, outputs, known) == []

    def test_absolute_value_match(self):
        """Answer says 'loses 32' but tool output has -32. Should pass."""
        answer = "Conjured loses 32 per 100 in value."
        outputs = ['{"value_change_per_100": -32}']
        assert check_numbers(answer, outputs) == []

    def test_negative_in_answer_matches_positive_in_output(self):
        """Answer says -5 but tool output has 5. Should also pass."""
        answer = "The change was -5 per 100."
        outputs = ['{"change_per_100": 5}']
        assert check_numbers(answer, outputs) == []

    def test_rounded_decimal_matches(self):
        """Answer says 0.33 but tool output has 0.3278. Should pass."""
        answer = "The rate is 0.33 per unit."
        outputs = ['{"rate": 0.3278}']
        assert check_numbers(answer, outputs) == []

    def test_rounded_integer_matches(self):
        """Answer says 4326 but tool output has 4326.4. Should pass."""
        answer = "The total was 4326 gold."
        outputs = ['{"total": 4326.4}']
        assert check_numbers(answer, outputs) == []

    def test_rounded_one_decimal_matches(self):
        """Answer says 0.17 but tool output has 0.1653. Should pass."""
        answer = "About 0.17 per unit."
        outputs = ['{"val": 0.1653}']
        assert check_numbers(answer, outputs) == []

    def test_rounded_no_false_match(self):
        """Answer says 0.5 should not match 0.3278."""
        answer = "The rate is 0.5."
        outputs = ['{"rate": 0.3278}']
        assert "0.5" in check_numbers(answer, outputs)


# ---------------------------------------------------------------------------
# Agent loop tests with fake HTTP
# ---------------------------------------------------------------------------

def _make_text_response(text):
    """Fake API response with just a text block."""
    return {
        "content": [{"type": "text", "text": text}],
        "stop_reason": "end_turn",
    }


def _make_tool_use_response(tool_name, tool_input, tool_id="toolu_01"):
    """Fake API response requesting a tool call."""
    return {
        "content": [
            {"type": "tool_use", "id": tool_id, "name": tool_name, "input": tool_input},
        ],
        "stop_reason": "tool_use",
    }


class TestAgentLoop:
    def test_first_request_forces_tool_call(self):
        """The first API request must include tool_choice=any."""
        calls = []

        def fake_post(body):
            calls.append(body)
            if len(calls) == 1:
                return _make_tool_use_response(
                    "cannot_answer", {"reason": "test"})
            return _make_text_response("done")

        ask("anything", _post_fn=fake_post)
        assert calls[0]["tool_choice"] == {"type": "any"}

    def test_second_request_no_forced_tool(self):
        """After the first request, tool_choice is not forced."""
        calls = []

        def fake_post(body):
            calls.append(body)
            if len(calls) == 1:
                return _make_tool_use_response("gross_profit", {"category": "Conjured"})
            return _make_text_response("Conjured returns 97 gold back per 100.")

        ask("How does Conjured do?", _post_fn=fake_post)
        assert "tool_choice" not in calls[1]

    def test_tool_call_then_answer(self):
        """Model calls a tool, gets result, then answers."""
        calls = []

        def fake_post(body):
            calls.append(body)
            if len(calls) == 1:
                return _make_tool_use_response("gross_profit", {"category": "Conjured"})
            else:
                return _make_text_response("Conjured returns 97 gold back per 100.")

        result = ask("How does Conjured do?", _post_fn=fake_post)
        assert "97" in result.answer
        assert len(result.tool_trace) == 1
        assert result.tool_trace[0].tool == "gross_profit"
        # 97 should be in the tool output, so verified
        assert "97" not in result.unverified_numbers

    def test_cannot_answer_refusal(self):
        """Model calls cannot_answer tool, loop stops immediately."""
        def fake_post(body):
            return _make_tool_use_response(
                "cannot_answer", {"reason": "Not about the inn's data."}
            )

        result = ask("What is the weather?", _post_fn=fake_post)
        assert result.refusal == "Not about the inn's data."
        assert len(result.tool_trace) == 1
        assert result.tool_trace[0].tool == "cannot_answer"

    def test_max_tool_calls_enforced(self):
        """Loop stops after MAX_TOOL_CALLS tool calls."""
        old = _mod.MAX_TOOL_CALLS
        _mod.MAX_TOOL_CALLS = 2
        call_count = [0]

        def fake_post(body):
            call_count[0] += 1
            return _make_tool_use_response(
                "gross_profit", {}, tool_id=f"toolu_{call_count[0]:02d}"
            )

        try:
            result = ask("loop forever", _post_fn=fake_post)
            assert len(result.tool_trace) == 2
        finally:
            _mod.MAX_TOOL_CALLS = old

    def test_no_api_key(self):
        """Without an API key, returns a refusal without calling the API."""
        _mod.API_KEY = ""
        result = ask("anything")
        assert result.refusal is not None
        assert "API key" in result.refusal

    def test_unverified_number_flagged(self):
        """A number in the answer not in any tool output is flagged."""
        calls = []

        def fake_post(body):
            calls.append(body)
            if len(calls) == 1:
                return _make_tool_use_response("gross_profit", {})
            else:
                return _make_text_response("The profit is 999 gold.")

        result = ask("profit?", _post_fn=fake_post)
        assert "999" in result.unverified_numbers

    def test_sql_tool_call(self):
        """Model calls run_sql, gets real data back."""
        calls = []

        def fake_post(body):
            calls.append(body)
            if len(calls) == 1:
                return _make_tool_use_response(
                    "run_sql", {"sql": "SELECT COUNT(*) AS n FROM items"}
                )
            else:
                return _make_text_response("There are 200 items.")

        result = ask("How many items?", _post_fn=fake_post)
        assert result.tool_trace[0].tool == "run_sql"
        output = json.loads(result.tool_trace[0].output)
        assert output[0]["n"] == 200
