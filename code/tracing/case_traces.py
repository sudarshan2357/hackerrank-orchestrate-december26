"""Write one trace per scored case to code/traces/cases/<case_id>.json. No model calls.

The trace is recorded while the planner runs: it calls the same functions as
main.plan() (ad_scope_metrics, evaluate, allocate) with the same inputs. The facts
come from the code itself: rejected reports and limits from the selectors' own
`ignored` lists, dropped deliveries from ad_scope_metrics(skipped=...), and skip
reasons and the caps applied from allocate()'s Context.decisions. The script asserts
that the traced allocation equals the row in output.csv, and stops if it does not.
The evaluator verdict is read from code/evaluation/evaluation.md, and writer
acceptance from code/traces/output.writer.json.

Usage: python code/tracing/case_traces.py [output.csv]
       python code/tracing/case_traces.py <plan.csv> --requests dataset/sample_marketing_requests.csv \
           --out-dir code/traces/samples        # worked samples, e.g. for the demo's case_01
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))

from agent.evidence.data import REPO, load, read_requests  # noqa: E402
from agent.evidence.definitions import load_labels  # noqa: E402
from agent.evidence.limit_labels import load_limit_labels  # noqa: E402
from agent.evidence.metrics import ad_scope_metrics  # noqa: E402
from agent.planner.allocate import allocate, evaluate  # noqa: E402
from agent.writer.facts import completed_comparisons  # noqa: E402
from main import load_conditions, make_context  # noqa: E402

OUT = CODE / "traces" / "cases"
REQ_KEYS = ["case_id", "campaign_id", "as_of", "objective", "success_event", "secondary_metric",
            "secondary_operator", "secondary_limit_pct", "budget_usd", "outcome_value_usd",
            "incentive_cost_usd", "decision_deadline", "question"]


def _eval_rows() -> dict[str, dict]:
    rows = {}
    for line in (CODE / "evaluation" / "evaluation.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("| case_"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            rows[c[0]] = {"verdict": c[1], "deterministic_checks": c[2], "flags": c[3] or None,
                          "llm_judge": c[4] or None}
    return rows


def _reason_kind(reason: str) -> str:
    if "after as_of" in reason or "not visible" in reason:
        return "after_cutoff"
    if "planning" in reason or reason.startswith("provisional;"):
        return "non_authoritative"
    if reason.startswith("superseded"):
        return "superseded"
    return "other"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out_csv", nargs="?", default=str(REPO / "output.csv"))
    ap.add_argument("--requests", default=str(REPO / "dataset" / "marketing_requests.csv"))
    ap.add_argument("--out-dir", default=str(OUT))
    args = ap.parse_args()
    out_csv, out_dir = Path(args.out_csv), Path(args.out_dir)
    got = {r["case_id"]: r for r in csv.DictReader(open(out_csv, encoding="utf-8"))}
    data = load()
    labels, ll, conds = load_labels(), load_limit_labels(), load_conditions()
    evals = _eval_rows()
    wfile = CODE / "traces" / f"{out_csv.stem}.writer.json"
    writer = json.loads(wfile.read_text(encoding="utf-8")) if wfile.exists() else {}
    out_dir.mkdir(parents=True, exist_ok=True)
    reqs = read_requests(Path(args.requests))
    for req in reqs:
        cid = req["case_id"]
        ctx = make_context(req, ll, conds)
        skipped: list = []
        metrics = ad_scope_metrics(data, req, labels, skipped=skipped)
        cands = evaluate(data, req, metrics, ctx)
        allocs, unalloc = allocate(data, req, cands, ctx)
        row = got[cid]
        assert json.loads(row["allocations_json"]) == allocs, f"{cid}: traced allocation differs from output.csv"
        assert float(row["unallocated_budget_usd"]) == float(unalloc), f"{cid}: unallocated differs"

        scopes = data.scopes_by_case.get(cid, [])
        t = {
            "case_id": cid,
            "request": {k: req.get(k) for k in REQ_KEYS if k in req},
            "cutoff": req["as_of"],
            "scopes": [dict(s) for s in scopes],
            "deliveries_left_out": [{"delivery_id": d, "reason": r} for d, r in skipped],
            "ad_scopes": [],
            "question_constraints_used": ctx.usable_conditions(),
            "question_constraints_skipped": [{"index": i, "reason": why, "condition": ctx.conditions["constraints"][i]}
                                             for i, why in sorted(ctx.skipped_conditions.items())],
            "planner_rules_fired": sorted(ctx.rules),
            "planner_flags": ctx.flags,
            "allocation_decisions": ctx.decisions,
            "allocations": allocs,
            "unallocated_budget_usd": unalloc,
            "completed_comparisons": [{"comparison_id": c["comparison_id"], "reported_on": c["reported_on"],
                                       "arms": [{k: a.get(k) for k in ("arm_id", "spend_usd", "outcomes",
                                                 "cost_per_outcome", "sec_rate_pct", "meets_limit", "pending")}
                                                for a in c["arms"]]}
                                      for c in completed_comparisons(data, req, labels)],
            "writer": writer.get(cid),
            "evaluator": evals.get(cid),
        }
        for c in cands:
            m, g = c.m, c.gov
            t["ad_scopes"].append({
                "ad_id": m.ad_id, "scope_id": m.scope_id, "deliveries": m.delivery_ids,
                "records_used": m.report_ids,
                "records_rejected": [{"record_id": rid, "reason": r, "kind": _reason_kind(r)} for rid, r in m.ignored],
                "pending_settles_on": m.settles_on,
                "metrics": {"spend_usd": m.spend_usd, "qualifying_outcomes": m.outcomes,
                            "outcome_status": m.outcome_status,
                            "secondary_numerator": m.sec_num, "secondary_denominator": m.sec_den,
                            "secondary_status": m.sec_status, "secondary_window_days": m.sec_window_days,
                            "primary_value": c.primary, "primary_status": c.p_status,
                            "secondary_pct": c.secondary, "secondary_check_status": c.s_status,
                            "meets_secondary_limit": c.meets,
                            "value_per_outcome": c.value_per_outcome, "projected_outcomes": c.projected},
                "ad_limits": {"used": g.used,
                              "rejected": [{"limit_id": lid, "reason": r, "kind": _reason_kind(r)} for lid, r in g.ignored],
                              "cap_usd": g.cap, "block_price_usd": g.block_price},
                "excluded_by": c.excluded_by,
            })
        (out_dir / f"{cid}.json").write_text(json.dumps(t, ensure_ascii=False, separators=(",", ":"), default=str),
                                         encoding="utf-8", newline="\n")
    print(f"wrote {len(reqs)} case traces to {out_dir}")


if __name__ == "__main__":
    main()
