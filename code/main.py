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
from agent.planner.allocate import allocate, evaluate  # noqa: E402

HEADER = ["case_id", "allocations_json", "unallocated_budget_usd", "decision_metrics_json",
          "creative_recommendations_json", "comparisons_json", "evidence_refs_json", "rationale"]


def _j(x) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def _num_out(x: float):
    return int(x) if float(x).is_integer() else x


def plan(data, req: dict, labels: dict) -> dict:
    metrics = ad_scope_metrics(data, req, labels)
    cands = evaluate(data, req, metrics)
    allocs, unalloc = allocate(data, req, cands)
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
        "rationale": "Baseline: funded confirmed (ad, scope) results that meet the secondary limit, "
                     "best first, within scope and ad caps.",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--requests", default=str(REPO / "dataset" / "marketing_requests.csv"))
    ap.add_argument("--out", default=str(REPO / "output.csv"))
    args = ap.parse_args()
    data = load()
    labels = load_labels()
    rows = [plan(data, r, labels) for r in read_requests(Path(args.requests))]
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()
