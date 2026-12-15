"""V2f: deleting a parsed text-only condition must stop the evaluator from returning PASS.

Uses the real dataset, parsed conditions and the v2 output (output_v2.csv, else output.csv);
no model calls. The plan row is kept as it is: the test checks that the evaluator notices the
parse lost a condition (E9 coverage), not that the planner changes.

  1. Example: the first PASS case (by case number) with a min_confirmed_outcomes condition.
     PASS with the full parse; not PASS once that condition is deleted.
  2. Sweep: for every PASS case, delete each planner-read condition that carries a number
     and whose quote is unique in the case, one at a time. None may still PASS.

Run: python code/tests/test_evaluator_missing_condition.py
"""
from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
REPO = CODE.parent
PLANNER_READ = {"min_confirmed_outcomes", "single_option", "block_booking", "booking_options", "spend_limit",
                "scope_restriction", "outcome_value", "test_min_media_per_arm", "test_price", "test_fee"}
NUMERIC = ("count", "amount_usd", "percent", "days")


def _evaluator():
    # load by path: code/main.py and code/evaluation/main.py share the module name "main"
    spec = importlib.util.spec_from_file_location("evaluator_main", CODE / "evaluation" / "main.py")
    em = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(em)
    return em


def _inputs():
    out = REPO / "output_v2.csv"
    out = out if out.exists() else REPO / "output.csv"
    if not (REPO / "dataset" / "marketing_requests.csv").exists() or not out.exists():
        return None
    reqs = {r["case_id"]: r for r in csv.DictReader(open(REPO / "dataset" / "marketing_requests.csv", encoding="utf-8"))}
    rows = {r["case_id"]: r for r in csv.DictReader(open(out, encoding="utf-8"))}
    parsed = json.loads((CODE / "agent" / "parse" / "question_constraints.json").read_text(encoding="utf-8"))
    checks = json.loads((CODE / "agent" / "parse" / "question_constraints_check.json").read_text(encoding="utf-8"))
    return reqs, rows, parsed, checks


def _without(parsed_case: dict, i: int) -> dict:
    cons = parsed_case["constraints"]
    return {**parsed_case, "constraints": cons[:i] + cons[i + 1:]}


def main() -> int:
    got = _inputs()
    if got is None:
        print("SKIP: dataset/ or the output CSV is missing")
        return 0
    reqs, rows, parsed, checks = got
    em = _evaluator()
    D = em.load()

    def verdict(cid, p):
        return em.evaluate_case(D, reqs[cid], rows[cid], p, checks.get(cid))[0]

    order = sorted(reqs, key=lambda c: int(c.split("_")[1]))
    passing = [c for c in order if verdict(c, parsed.get(c, {"constraints": []})) == "PASS"]

    # 1. example
    ex = next(c for c in passing if any(x["type"] == "min_confirmed_outcomes" for x in parsed[c]["constraints"]))
    i = next(k for k, x in enumerate(parsed[ex]["constraints"]) if x["type"] == "min_confirmed_outcomes")
    after = verdict(ex, _without(parsed[ex], i))
    print(f"example {ex}: deleted \"{parsed[ex]['constraints'][i]['quote'][:80]}\" -> {after}")
    assert after != "PASS", ex

    # 2. sweep
    tried, still = 0, []
    for c in passing:
        cons = parsed[c]["constraints"]
        for k, x in enumerate(cons):
            if x["type"] not in PLANNER_READ or not any(x.get(f) is not None for f in NUMERIC):
                continue
            if sum(1 for y in cons if y.get("quote") == x.get("quote")) > 1:
                continue   # a duplicate quote: the condition is still in the parse
            tried += 1
            if verdict(c, _without(parsed[c], k)) == "PASS":
                still.append((c, x["type"], x.get("quote", "")[:80]))
    print(f"sweep: {tried} deletions over {len(passing)} PASS cases, still PASS: {len(still)}")
    assert not still, still
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
