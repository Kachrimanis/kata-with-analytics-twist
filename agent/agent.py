"""AI agent loop: question in, grounded answer out, plain HTTP only."""

import json
import urllib.request
from dataclasses import dataclass, field

from agent.config import API_KEY, API_URL, API_VERSION, MODEL, MAX_TOKENS, MAX_TOOL_CALLS
from agent.tools import anthropic_tool_definitions, call_tool
from agent.grounding import check_numbers

SYSTEM_PROMPT = (
    "You are an analyst for the Gilded Rose inn. Answer questions about its "
    "inventory, sales, and KPIs using the provided tools. Rules:\n"
    "- Use the KPI tools first. Only use run_sql when no KPI tool fits.\n"
    "- Only use the units the tools return (gold_back_per_100, "
    "sold_per_100, days_per_sale, gained_or_lost_per_100, etc.). "
    "Never convert them to other units like ratios or fractions.\n"
    "- Do not guess numbers: always call a tool first.\n"
    "- Never do arithmetic yourself. If you need to combine, divide, or "
    "subtract numbers from tool output, use run_sql so the math is "
    "done by code and shown in the trace.\n"
    "- If the question is unclear, state what you assumed.\n"
    "- If the question is not about this data, call the cannot_answer tool.\n"
    "- For decision questions (should we renew, should we buy, etc.), "
    "present the options with the numbers and leave the decision to "
    "the reader. Do not recommend yes or no.\n"
    "- Keep answers short. Do not offer follow-up questions: "
    "each question is independent, there is no conversation history."
)


@dataclass
class ToolCall:
    tool: str
    input: dict
    output: str


@dataclass
class AgentResult:
    answer: str = ""
    refusal: str | None = None
    tool_trace: list[ToolCall] = field(default_factory=list)
    unverified_numbers: list[str] = field(default_factory=list)
    raw_requests: list[dict] = field(default_factory=list)
    raw_responses: list[dict] = field(default_factory=list)


def _post(body):
    """POST to the Anthropic messages API. Returns parsed JSON."""
    data = json.dumps(body).encode()
    req = urllib.request.Request(
        API_URL,
        data=data,
        headers={
            "x-api-key": API_KEY,
            "anthropic-version": API_VERSION,
            "content-type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def ask(question, _post_fn=None):
    """Ask a question, return an AgentResult with grounded answer.

    _post_fn is for testing: inject a fake HTTP handler.
    """
    if not API_KEY:
        result = AgentResult()
        result.refusal = "No API key configured. Add ANTHROPIC_API_KEY to .env."
        return result

    post_fn = _post_fn or _post
    result = AgentResult()
    messages = [{"role": "user", "content": question}]
    tools = anthropic_tool_definitions()
    tool_call_count = 0

    for iteration in range(MAX_TOOL_CALLS + 1):
        body = {
            "model": MODEL,
            "max_tokens": MAX_TOKENS,
            "system": SYSTEM_PROMPT,
            "tools": tools,
            "messages": messages,
        }
        # Force a tool call on the first request so every answer starts
        # from our data or from cannot_answer, never from the model alone.
        if iteration == 0:
            body["tool_choice"] = {"type": "any"}
        result.raw_requests.append(body)
        response = post_fn(body)
        result.raw_responses.append(response)

        # Extract text and tool_use blocks from the response.
        content = response.get("content", [])
        text_parts = []
        tool_uses = []
        for block in content:
            if block.get("type") == "text":
                text_parts.append(block["text"])
            elif block.get("type") == "tool_use":
                tool_uses.append(block)

        # If no tool calls, we have the final answer.
        if not tool_uses:
            result.answer = "\n".join(text_parts)
            break

        # Process each tool call.
        tool_results = []
        for tu in tool_uses:
            name = tu["name"]
            args = tu.get("input", {})
            tool_call_count += 1

            # Check for cannot_answer before executing.
            if name == "cannot_answer":
                reason = args.get("reason", "Cannot answer this question.")
                result.refusal = reason
                result.tool_trace.append(ToolCall(
                    tool=name, input=args, output=json.dumps({"refused": True, "reason": reason}),
                ))
                result.answer = reason
                return result

            output = call_tool(name, args)
            result.tool_trace.append(ToolCall(tool=name, input=args, output=output))
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tu["id"],
                "content": output,
            })

            if tool_call_count >= MAX_TOOL_CALLS:
                break

        # Append assistant message and tool results to conversation.
        messages.append({"role": "assistant", "content": content})
        messages.append({"role": "user", "content": tool_results})

        if tool_call_count >= MAX_TOOL_CALLS:
            result.answer = "\n".join(text_parts) if text_parts else "(max tool calls reached)"
            break
    else:
        if not result.answer:
            result.answer = "(no answer produced)"

    # Number grounding check.
    if result.answer and not result.refusal:
        tool_outputs = [tc.output for tc in result.tool_trace]
        # The question and tool inputs are known context, not invented numbers.
        known = [question] + [json.dumps(tc.input) for tc in result.tool_trace]
        result.unverified_numbers = check_numbers(result.answer, tool_outputs, known)

    return result
