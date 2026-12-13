"""Summarise parsed question constraints and what the current planner does with each type.

Reads code/agent/parse/question_constraints.json (and its _check file). Prints, per type:
questions with it (scored / sample), total entries, and planner support.
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
PARSE = CODE / "agent" / "parse"
DATA = CODE.parent / "dataset"

# What planner/allocate.py + main.py do today with each type. Kept honest by hand:
# "column" = handled only through the structured CSV column, never from the text.
SUPPORT = {
    "budget": "column (budget_usd)",
    "outcome_value": "column only (outcome_value_usd); per-ad / dated text values ignored",
    "incentive_cost": "column only (incentive_cost_usd)",
    "secondary_limit": "column (secondary_operator, secondary_limit_pct)",
    "outcome_definition": "column (success_event exact match)",
    "objective_statement": "column (objective); text filters ignored",
    "evidence_requirement": "partial: cutoff + authoritative/provisional/planning rule; text ignored",
    "context": "n/a (no condition)",
}


def main() -> None:
    parsed = json.loads((PARSE / "question_constraints.json").read_text(encoding="utf-8"))
    check = json.loads((PARSE / "question_constraints_check.json").read_text(encoding="utf-8"))
    sample_ids = {r["case_id"] for r in csv.DictReader(open(DATA / "sample_marketing_requests.csv", encoding="utf-8"))}
    q_scored, q_sample, entries = Counter(), Counter(), Counter()
    for cid, p in parsed.items():
        types = {c["type"] for c in p["constraints"]}
        for t in types:
            (q_sample if cid in sample_ids else q_scored)[t] += 1
        for c in p["constraints"]:
            entries[c["type"]] += 1
    print(f"questions parsed: {len(parsed)} ({len(parsed) - len(sample_ids & set(parsed))} scored, "
          f"{len(sample_ids & set(parsed))} sample)\n")
    print(f"{'type':26s} {'scored Qs':>9s} {'sample Qs':>9s} {'entries':>7s}  planner support")
    for t, _ in sorted(entries.items(), key=lambda kv: -q_scored[kv[0]]):
        print(f"{t:26s} {q_scored[t]:9d} {q_sample[t]:9d} {entries[t]:7d}  {SUPPORT.get(t, 'NOT SUPPORTED')}")
    others = [(cid, o) for cid, p in parsed.items() for o in p["other_constraints"]]
    print(f"\nother_constraints: {len(others)} quotes in {len({c for c, _ in others})} questions")
    for cid, o in others[:40]:
        print(f"  {cid}: {o}")
    failed = [cid for cid, p in parsed.items() if p.get("parse_failed")]
    print(f"\nparse_failed (kept, whole question in other_constraints): {len(failed)} {failed}")
    agg = defaultdict(int)
    for v in check.values():
        for k, items in v.items():
            agg[k] += bool(items)
    print(f"\ncheck issues (questions): {dict(agg)}")


if __name__ == "__main__":
    main()
