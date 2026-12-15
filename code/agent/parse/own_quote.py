"""V2b: each number extracted from a question must appear in its own quote.

Deterministic, no model calls. A parsed condition carries a verbatim `quote` and numeric
fields (count, amount_usd, percent, days). v1 checked a value against every number in the
whole question, so a value copied from another sentence passed. Now a value passes only if
the same number (digits, or a number word such as "one") appears in that condition's quote.
A failing condition is marked; the planner skips marked conditions and the evaluator lists
the case as needs-review.

Usage: python code/agent/parse/own_quote.py   -> rewrites question_constraints_check.json
"""
from __future__ import annotations

import re

NUMERIC_FIELDS = ("count", "amount_usd", "percent", "days")
WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
WORDS.update({"single": 1, "once": 1, "both": 2, "twice": 2, "first": 1})


def numbers(text: str) -> set[float]:
    """Numbers written in text: digits (commas allowed) and the number words above."""
    out = {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
    out |= {float(v) for w, v in WORDS.items() if re.search(rf"\b{w}\b", text, re.I)}
    return out


def _in(value, nums: set[float]) -> bool:
    v = float(value)
    return any(abs(v - x) <= 1e-6 * max(1.0, abs(x)) for x in nums)


def failing_values(parsed_case: dict | None) -> dict[int, str]:
    """{condition index: reason} for conditions with a number missing from their own quote."""
    out = {}
    for i, c in enumerate((parsed_case or {}).get("constraints", [])):
        nums = numbers(c.get("quote") or "")
        bad = [f"{f} {c[f]}" for f in NUMERIC_FIELDS if c.get(f) is not None and not _in(c[f], nums)]
        if bad:
            out[i] = f"{c.get('type')}: {', '.join(bad)} not in its own quote"
    return out


def main() -> None:
    import json
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from agent.parse import questions as Q
    parsed = json.loads(Q.OUT.read_text(encoding="utf-8"))
    reqs = {r["case_id"]: r for r in Q.all_requests()}
    issues = {cid: Q.check(reqs[cid], p) for cid, p in parsed.items() if cid in reqs}
    bad = {k: v for k, v in issues.items() if any(v.values())}
    Q.OUT.with_name("question_constraints_check.json").write_text(
        json.dumps(bad, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    n = sum(1 for v in bad.values() if v["values_not_in_own_quote"])
    print(f"{len(bad)} questions with check issues; {n} with a value not in its own quote")


if __name__ == "__main__":
    main()
