"""Run the planner over a requests CSV and write the 8-column output CSV.

Usage:
  python code/main.py                       # scored run -> output.csv at repo root
  python code/main.py --requests dataset/sample_marketing_requests.csv --out <path>
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))

from agent.evidence.data import REPO, load, read_requests  # noqa: E402
from agent.evidence.definitions import load_labels  # noqa: E402
from agent.evidence.metrics import ad_scope_metrics  # noqa: E402
from agent.evidence.limit_labels import load_limit_labels  # noqa: E402
from agent.planner.allocate import Context, allocate, evaluate  # noqa: E402

PARSED = CODE / "agent" / "parse" / "question_constraints.json"


def load_conditions() -> dict:
    import json as _json
    return _json.loads(PARSED.read_text(encoding="utf-8")) if PARSED.exists() else {}

HEADER = ["case_id", "allocations_json", "unallocated_budget_usd", "decision_metrics_json",
          "creative_recommendations_json", "comparisons_json", "evidence_refs_json", "rationale"]


def _j(x) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def _num_out(x: float):
    return int(x) if float(x).is_integer() else x


def plan(data, req: dict, labels: dict, limit_labels: dict | None = None,
         conditions: dict | None = None) -> dict:
    ctx = Context(limit_labels=limit_labels if limit_labels is not None else load_limit_labels(),
                  conditions=(conditions or {}).get(req["case_id"]))
    metrics = ad_scope_metrics(data, req, labels)
    cands = evaluate(data, req, metrics, ctx)
    allocs, unalloc = allocate(data, req, cands, ctx)
    limit = float(req["secondary_limit_pct"])
    dm = []
    for c in cands:
        dm.append({
            "ad_variant_id": c.m.ad_id,
            "scope": {"scope_id": c.m.scope_id},
            "spend_usd": c.m.spend_usd,
            "qualifying_outcomes": c.m.outcomes,
            "primary": {"name": req["objective"], "value": c.primary,
                        "unit": "count" if req["objective"] == "max_confirmed_outcomes" else "USD",
                        "status": c.p_status},
            "secondary": {"name": req["secondary_metric"], "value": c.secondary, "unit": "percent",
                          "status": c.s_status, "operator": req["secondary_operator"],
                          "limit": _num_out(limit), "meets_limit": c.meets},
        })
    refs = sorted({r for c in cands for r in c.m.report_ids})
    return {
        "case_id": req["case_id"],
        "allocations_json": _j(allocs),
        "unallocated_budget_usd": _num_out(unalloc),
        "decision_metrics_json": _j(dm),
        "creative_recommendations_json": "[]",
        "comparisons_json": "[]",
        "evidence_refs_json": _j([{"source_id": r, "detail": "report used for metrics"} for r in refs]),
        "_rules": sorted(ctx.rules),
        "rationale": "Baseline: funded confirmed (ad, scope) results that meet the secondary limit, "
                     "best first, within scope and ad caps."
                     + (" Flags: " + "; ".join(ctx.flags) if ctx.flags else ""),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--requests", default=str(REPO / "dataset" / "marketing_requests.csv"))
    ap.add_argument("--out", default=str(REPO / "output.csv"))
    args = ap.parse_args()
    data = load()
    labels, ll, conds = load_labels(), load_limit_labels(), load_conditions()
    rows = [plan(data, r, labels, ll, conds) for r in read_requests(Path(args.requests))]
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    trace = Path(args.out).with_suffix(".rules.json")
    trace.write_text(json.dumps({r["case_id"]: r["_rules"] for r in rows}), encoding="utf-8", newline="\n")
    print(f"wrote {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()
