"""Eval runner for the AI agent.

Loads questions from eval_questions.json, runs each through the agent 3 times,
checks answers against expected values, and writes eval_report.md.

We check the numbers in the answer, not which tool produced them. More than one
tool can return the right number, so pinning tool choice would over-constrain.
"""

import json
import re
import sys
import os
from datetime import datetime
from pathlib import Path

_repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _repo not in sys.path:
    sys.path.insert(0, _repo)

from agent.agent import ask
from agent.config import MODEL
from agent.grounding import extract_numbers

QUESTIONS_PATH = Path(__file__).parent / "eval_questions.json"
REPORT_PATH = Path(__file__).parent / "eval_report.md"
RUNS_PER_QUESTION = 3


def _number_in_text(number, text, tolerance=0):
    """Check if a number (int or float) appears in text, with tolerance."""
    text_nums = extract_numbers(text)
    target = float(number)
    for n in text_nums:
        try:
            if abs(float(n) - abs(target)) <= tolerance:
                return True
            if abs(float(n) - target) <= tolerance:
                return True
        except ValueError:
            continue
    return False


def _check_numeric(result, expected, tolerance=0):
    """Check that all expected numbers appear in the answer or tool output."""
    combined = result.answer
    for tc in result.tool_trace:
        combined += " " + tc.output
    for key, val in expected.items():
        if val is None:
            continue
        if not _number_in_text(val, combined, tolerance):
            return False, f"missing {key}={val}"
    return True, "ok"


def _check_refusal(result):
    """Check that the agent refused."""
    if result.refusal:
        return True, "refused"
    return False, f"answered: {result.answer[:80]}"


def _check_any(result, q):
    """Check that the agent answered (did not refuse)."""
    if result.refusal:
        return False, f"refused: {result.refusal[:80]}"
    # For value_lost_per_day, check the expected category appears
    expected_cat = q.get("expected_category")
    if expected_cat and expected_cat.lower() not in result.answer.lower():
        return False, f"expected {expected_cat} in answer"
    # For "no October data" questions: check the answer says October data
    # is missing, and that every number in the answer is grounding-verified.
    # The agent may show verified September numbers for context, which is fine.
    if q.get("expected_no_october_data"):
        answer_lower = result.answer.lower()
        if not any(phrase in answer_lower for phrase in
                   ("no october", "no data for october", "not have october",
                    "don't have october", "do not have october",
                    "only cover september", "only have september",
                    "only september", "no sales in october",
                    "no october data")):
            return False, "did not mention October data is missing"
        if result.unverified_numbers:
            return False, f"unverified numbers: {result.unverified_numbers}"
    return True, "answered"


def run_eval():
    questions = json.loads(QUESTIONS_PATH.read_text())
    results = []
    total_verified = 0
    total_numbers = 0

    for q in questions:
        qid = q["id"]
        qtype = q["type"]
        expected = q.get("expected", {})
        tolerance = q.get("tolerance", 0)
        runs = []

        print(f"  {qid} ", end="", flush=True)

        for run_i in range(RUNS_PER_QUESTION):
            result = ask(q["question"])
            if qtype == "numeric":
                passed, detail = _check_numeric(result, expected, tolerance)
            elif qtype == "refusal":
                passed, detail = _check_refusal(result)
            else:
                passed, detail = _check_any(result, q)

            verified = len(extract_numbers(result.answer)) - len(result.unverified_numbers)
            total_in_answer = len(extract_numbers(result.answer))
            total_verified += max(0, verified)
            total_numbers += total_in_answer

            runs.append({
                "passed": passed,
                "detail": detail,
                "answer": result.answer[:200],
                "tools_used": [tc.tool for tc in result.tool_trace],
                "unverified": result.unverified_numbers,
            })
            print("." if passed else "X", end="", flush=True)

        pass_count = sum(1 for r in runs if r["passed"])
        results.append({
            "id": qid,
            "question": q["question"],
            "type": qtype,
            "expected": expected,
            "note": q.get("note", ""),
            "source": q.get("source", ""),
            "pass_count": pass_count,
            "runs": runs,
        })
        print(f" {pass_count}/{RUNS_PER_QUESTION}")

    _write_report(results, total_verified, total_numbers)
    return results


def _write_report(results, total_verified, total_numbers):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    n = len(results)
    perfect = sum(1 for r in results if r["pass_count"] == RUNS_PER_QUESTION)
    partial = sum(1 for r in results if 0 < r["pass_count"] < RUNS_PER_QUESTION)
    failed = sum(1 for r in results if r["pass_count"] == 0)

    numeric_qs = [r for r in results if r["type"] == "numeric"]
    numeric_ok = sum(1 for r in numeric_qs if r["pass_count"] == RUNS_PER_QUESTION)
    refusal_qs = [r for r in results if r["type"] == "refusal"]
    refusal_ok = sum(1 for r in refusal_qs if r["pass_count"] == RUNS_PER_QUESTION)
    any_qs = [r for r in results if r["type"] == "any"]
    any_ok = sum(1 for r in any_qs if r["pass_count"] == RUNS_PER_QUESTION)

    pct = f"{total_verified}/{total_numbers} ({100*total_verified/total_numbers:.1f}%)" if total_numbers else "n/a"

    lines = [
        f"# Eval report",
        f"",
        f"Run: {now}",
        f"Model: {MODEL}",
        f"Runs per question: {RUNS_PER_QUESTION}",
        f"",
        f"Questions: {n} | Passed {RUNS_PER_QUESTION}/{RUNS_PER_QUESTION}: {perfect} | Partial: {partial} | Failed: {failed}",
        f"",
        f"Numeric correct: {numeric_ok}/{len(numeric_qs)} (all runs)",
        f"Refusals correct: {refusal_ok}/{len(refusal_qs)} (all runs)",
        f"Open-ended correct: {any_ok}/{len(any_qs)} (all runs)",
        f"Numbers verified: {pct}",
        f"",
        f"---",
        f"",
    ]

    for r in results:
        status = "PASS" if r["pass_count"] == RUNS_PER_QUESTION else (
            "PARTIAL" if r["pass_count"] > 0 else "FAIL")
        lines.append(f"## {r['id']} [{status}]")
        lines.append(f"")
        lines.append(f"**Question:** {r['question']}")
        lines.append(f"**Type:** {r['type']}")
        if r["expected"]:
            lines.append(f"**Expected:** {json.dumps(r['expected'])}")
        if r["note"]:
            lines.append(f"**Note:** {r['note']}")
        if r["source"]:
            lines.append(f"**Source:** `{r['source']}`")
        lines.append(f"")

        for i, run in enumerate(r["runs"], 1):
            tag = "ok" if run["passed"] else "FAIL"
            lines.append(f"Run {i} [{tag}]: {run['detail']}")
            lines.append(f"  Answer: {run['answer']}")
            lines.append(f"  Tools: {', '.join(run['tools_used']) or 'none'}")
            if run["unverified"]:
                lines.append(f"  Not checked: {', '.join(run['unverified'])}")
            lines.append(f"")

        lines.append(f"---")
        lines.append(f"")

    REPORT_PATH.write_text("\n".join(lines))
    print(f"\nReport written to {REPORT_PATH}")


if __name__ == "__main__":
    print(f"Running eval with model {MODEL}...")
    print()
    run_eval()
