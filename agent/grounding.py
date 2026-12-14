"""Number grounding: check that every number in the answer appears in tool output."""

import re

# Match integers, decimals, and percentages (captures the numeric part).
# The lookbehind prevents matching -09 in dates like 2026-09-01.
_NUM_RE = re.compile(r"(?<!\d)-?\d[\d,]*\.?\d*")


def _normalize(s):
    """Strip commas, trailing zeros after decimal, leading zeros."""
    s = s.replace(",", "")
    neg = s.startswith("-")
    if neg:
        s = s[1:]
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    # Strip leading zeros but keep at least one digit before the dot.
    parts = s.split(".", 1)
    parts[0] = parts[0].lstrip("0") or "0"
    s = ".".join(parts)
    return ("-" + s) if neg else s


def extract_numbers(text):
    """Return deduplicated normalized numbers from text."""
    raw = _NUM_RE.findall(text)
    seen = set()
    result = []
    for n in raw:
        norm = _normalize(n)
        if norm not in seen:
            seen.add(norm)
            result.append(norm)
    return result


def check_numbers(answer_text, tool_outputs, known_texts=None):
    """Return list of numbers in the answer that do not appear in any tool output.

    Both answer and tool outputs are normalized before comparison. Numbers like
    100 that are common filler (e.g. "per 100 gold") are skipped.

    known_texts: extra strings whose numbers count as verified (the question
    and the tool inputs). E.g. if the user asked about quality >= 35, the
    number 35 is known and should not be flagged.
    """
    answer_nums = extract_numbers(answer_text)
    # Build a set of all numbers present in tool outputs, inputs, and question.
    known_nums = set()
    for output in tool_outputs:
        known_nums.update(extract_numbers(output))
    for text in (known_texts or []):
        known_nums.update(extract_numbers(text))

    # Numbers that are almost always filler, not data.
    skip = {"0", "1", "100"}

    # Also index the absolute values so "32" matches "-32" from tool output.
    abs_known = set()
    for n in known_nums:
        abs_known.add(n.lstrip("-"))

    # Build a list of known floats for rounding checks.
    known_floats = set()
    for n in known_nums:
        try:
            known_floats.add(float(n))
        except ValueError:
            pass

    unverified = []
    for n in answer_nums:
        if n in skip:
            continue
        bare = n.lstrip("-")
        if n in known_nums or bare in abs_known:
            continue
        # Check if this number is a rounded version of a known number.
        # E.g. 0.33 matches 0.3278, 4326 matches 4326.4.
        try:
            val = float(n)
            decimals = len(n.split(".")[-1]) if "." in n else 0
            if any(round(k, decimals) == val or round(abs(k), decimals) == abs(val)
                   for k in known_floats):
                continue
        except ValueError:
            pass
        unverified.append(n)
    return unverified
