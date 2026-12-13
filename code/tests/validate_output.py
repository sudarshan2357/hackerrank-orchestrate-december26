"""Contract validator for output.csv (format only; the evaluator checks the decisions).

Usage: python code/tests/validate_output.py [output.csv] [requests.csv]
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HEADER = ["case_id", "allocations_json", "unallocated_budget_usd", "decision_metrics_json",
          "creative_recommendations_json", "comparisons_json", "evidence_refs_json", "rationale"]
STATUS = {"confirmed", "pending", "unavailable", "partial_window", "projected"}
JSON_COLS = [c for c in HEADER if c.endswith("_json")]


def _is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def check_row(r: dict, req: dict) -> list[str]:
    e = []
    cells = {}
    for c in JSON_COLS:
        v = r[c]
        if "\n" in v or "\r" in v:
            e.append(f"{c}: not single-line")
        try:
            cells[c] = json.loads(v)
        except json.JSONDecodeError as x:
            e.append(f"{c}: invalid JSON ({x})")
            continue
        if not isinstance(cells[c], list) or not all(isinstance(o, dict) for o in cells[c]):
            e.append(f"{c}: not an array of objects")
        elif v != json.dumps(cells[c], ensure_ascii=False, separators=(",", ":")):
            e.append(f"{c}: not compact JSON")
    try:
        un = float(r["unallocated_budget_usd"])
    except ValueError:
        return e + ["unallocated_budget_usd: not a number"]
    if un < -1e-9:
        e.append("unallocated_budget_usd negative")
    al = cells.get("allocations_json") or []
    tot = 0.0
    for a in al:
        if not isinstance(a.get("ad_variant_id"), str) or not isinstance((a.get("scope") or {}).get("scope_id"), str):
            e.append(f"allocation missing ad_variant_id/scope_id: {a}")
        if not _is_num(a.get("allocation_usd")) or a["allocation_usd"] <= 0:
            e.append(f"allocation_usd not a positive number: {a}")
        else:
            tot += a["allocation_usd"]
    if abs(tot + un - float(req["budget_usd"])) > 0.01:
        e.append(f"allocations {tot} + unallocated {un} != budget {req['budget_usd']}")
    for m in cells.get("decision_metrics_json") or []:
        for k in ("primary", "secondary"):
            x = m.get(k)
            if not isinstance(x, dict):
                e.append(f"decision_metrics {k} missing")
                continue
            for f in ("name", "value", "unit", "status"):
                if f not in x:
                    e.append(f"decision_metrics {k}.{f} missing")
            if x.get("status") not in STATUS:
                e.append(f"decision_metrics {k}.status {x.get('status')!r} not allowed")
            if x.get("status") == "pending" and x.get("value") is not None:
                e.append(f"decision_metrics {k}: pending with a value")
        s = m.get("secondary") or {}
        for f in ("operator", "limit", "meets_limit"):
            if f not in s:
                e.append(f"decision_metrics secondary.{f} missing")
        if s.get("meets_limit") not in (True, False, None):
            e.append("meets_limit not true/false/null")
    for c in cells.get("comparisons_json") or []:
        if c.get("status") not in ("analyzed", "proposed"):
            e.append(f"comparison status {c.get('status')!r}")
        for f in ("arms", "varied", "held_fixed"):
            if not isinstance(c.get(f), list) or not all(isinstance(s, str) for s in c[f]):
                e.append(f"comparison {f} not a list of strings")
        if c.get("status") == "proposed" and c.get("comparison_id") is not None:
            e.append("proposed comparison with a comparison_id")
        if c.get("status") == "analyzed" and not c.get("comparison_id"):
            e.append("analyzed comparison without comparison_id")
    for x in cells.get("evidence_refs_json") or []:
        if not x.get("source_id") or "detail" not in x:
            e.append(f"evidence ref missing source_id/detail: {x}")
    for x in cells.get("creative_recommendations_json") or []:
        for f in ("ad_variant_id", "element", "proposed_change"):
            if f not in x:
                e.append(f"creative recommendation missing {f}")
    if not r["rationale"].strip():
        e.append("empty rationale")
    return e


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "output.csv"
    reqf = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "dataset" / "marketing_requests.csv"
    raw = out.read_bytes()
    errs = []
    if b"\r" in raw:
        errs.append("file has CR characters (must be LF only)")
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError:
        errs.append("file is not UTF-8")
    reqs = {r["case_id"]: r for r in csv.DictReader(open(reqf, encoding="utf-8"))}
    with open(out, encoding="utf-8", newline="") as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != HEADER:
            errs.append(f"header {rd.fieldnames} != {HEADER}")
        rows = list(rd)
    ids = [r["case_id"] for r in rows]
    if len(ids) != len(set(ids)):
        errs.append("duplicate case_id rows")
    missing, extra = set(reqs) - set(ids), set(ids) - set(reqs)
    if missing:
        errs.append(f"missing {len(missing)} case_ids, e.g. {sorted(missing)[:5]}")
    if extra:
        errs.append(f"unknown case_ids {sorted(extra)[:5]}")
    bad = 0
    for r in rows:
        if r["case_id"] in reqs:
            e = check_row(r, reqs[r["case_id"]])
            if e:
                bad += 1
                errs += [f"{r['case_id']}: {x}" for x in e[:5]]
    print(f"{out.name}: {len(rows)} rows, {bad} rows with errors, {len(errs)} problems")
    for x in errs[:30]:
        print("  ", x)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
