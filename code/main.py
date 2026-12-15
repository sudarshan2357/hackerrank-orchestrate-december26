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
from agent.parse.own_quote import failing_values  # noqa: E402
from agent.planner.allocate import Context, allocate, evaluate  # noqa: E402
from agent.writer import template as T  # noqa: E402
from agent.writer.facts import completed_comparisons  # noqa: E402

PARSED = CODE / "agent" / "parse" / "question_constraints.json"
TRACES = CODE / "traces"


def load_conditions() -> dict:
    import json as _json
    return _json.loads(PARSED.read_text(encoding="utf-8")) if PARSED.exists() else {}

HEADER = ["case_id", "allocations_json", "unallocated_budget_usd", "decision_metrics_json",
          "creative_recommendations_json", "comparisons_json", "evidence_refs_json", "rationale"]


def _j(x) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def _num_out(x: float):
    return int(x) if float(x).is_integer() else x


LOW_EVIDENCE = 10   # v2e: a funded pair with fewer confirmed outcomes is flagged, never blocked


def low_evidence(cands, allocs) -> list[tuple[str, str, int]]:
    """v2e: (ad, scope, confirmed outcomes) for funded pairs with fewer than LOW_EVIDENCE outcomes."""
    funded = {(a["ad_variant_id"], a["scope"]["scope_id"]) for a in allocs}
    return [(c.m.ad_id, c.m.scope_id, int(c.m.outcomes or 0)) for c in cands
            if (c.m.ad_id, c.m.scope_id) in funded and (c.m.outcomes or 0) < LOW_EVIDENCE]


def low_evidence_note(pairs) -> str:
    """Fixed sentence appended to the rationale by code (not by the model)."""
    if not pairs:
        return ""
    items = "; ".join(f"{ad} in {sid} has {n} confirmed outcome{'s' if n != 1 else ''}" for ad, sid, n in pairs)
    return (f" Low evidence (flag only, allocation unchanged): {items}, fewer than {LOW_EVIDENCE}.")


def make_context(req: dict, limit_labels: dict, conditions: dict | None) -> Context:
    """Planner context for one case. Parsed conditions failing the own-quote check are marked (v2b)."""
    ctx = Context(limit_labels=limit_labels, conditions=(conditions or {}).get(req["case_id"]))
    ctx.skipped_conditions = failing_values(ctx.conditions)
    for i, why in sorted(ctx.skipped_conditions.items()):
        ctx.flags.append(f"parsed condition {i} skipped: {why}")
    return ctx


def plan(data, req: dict, labels: dict, limit_labels: dict | None = None,
         conditions: dict | None = None) -> dict:
    ctx = make_context(req, limit_labels if limit_labels is not None else load_limit_labels(), conditions)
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
    low = low_evidence(cands, allocs)
    for m in dm:
        for ad, sid, n in low:
            if m["ad_variant_id"] == ad and m["scope"]["scope_id"] == sid:
                m["low_evidence"] = {"confirmed_outcomes": n, "threshold": LOW_EVIDENCE}
    comps = completed_comparisons(data, req, labels)
    return {
        "case_id": req["case_id"],
        "allocations_json": _j(allocs),
        "unallocated_budget_usd": _num_out(unalloc),
        "decision_metrics_json": _j(dm),
        "creative_recommendations_json": _j(T.creative(allocs)),
        "comparisons_json": _j(T.comparisons(req, comps, unalloc, ctx.usable_conditions())),
        "evidence_refs_json": _j(T.evidence(req, cands, allocs, comps)),
        "_rules": sorted(ctx.rules),
        "rationale": T.rationale(req, cands, allocs, unalloc, ctx) + low_evidence_note(low),
        "_work": (cands, allocs, unalloc, comps, ctx),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--requests", default=str(REPO / "dataset" / "marketing_requests.csv"))
    ap.add_argument("--out", default=str(REPO / "output.csv"))
    ap.add_argument("--writer", choices=["template", "llm"], default="template")
    ap.add_argument("--limit", type=int, default=0, help="LLM-write only the first N cases (trial)")
    args = ap.parse_args()
    data = load()
    labels, ll, conds = load_labels(), load_limit_labels(), load_conditions()
    reqs = read_requests(Path(args.requests))
    rows = [plan(data, r, labels, ll, conds) for r in reqs]
    writer_trace = {}
    if args.writer == "llm":
        writer_trace = llm_write(data, reqs, rows, args.limit)
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    TRACES.mkdir(parents=True, exist_ok=True)
    (TRACES / f"{Path(args.out).stem}.rules.json").write_text(
        json.dumps({r["case_id"]: r["_rules"] for r in rows}), encoding="utf-8", newline="\n")
    if writer_trace:
        (TRACES / f"{Path(args.out).stem}.writer.json").write_text(
            json.dumps(writer_trace, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"wrote {len(rows)} rows to {args.out}")


def llm_write(data, reqs, rows, limit: int = 0) -> dict:
    """Replace templated text with validated LLM text, 5 cases per call. Allocations untouched."""
    from agent.planner.test_cost import test_feasibility
    from agent.writer import llm_writer as W
    from agent.writer.media import load_descriptions
    from llm.client import get_api_key
    key = get_api_key()
    media = load_descriptions()
    todo = []
    for req, row in zip(reqs, rows):
        cands, allocs, unalloc, comps, ctx = row["_work"]
        feas = test_feasibility(ctx.usable_conditions(), unalloc)
        todo.append((req, row, W.build_facts(data, req, cands, allocs, unalloc, comps, feas, media), feas))
    if limit:
        todo = todo[:limit]
    trace = {}
    for i in range(0, len(todo), W.BATCH):
        chunk = todo[i:i + W.BATCH]
        res = W.write_batch([f for _, _, f, _ in chunk], key)
        for req, row, facts, feas in chunk:
            out = res[req["case_id"]]
            before = row["allocations_json"], row["unallocated_budget_usd"]
            row.update(W.merge(req, facts, out, row, feas))
            note = low_evidence_note(low_evidence(row["_work"][0], row["_work"][1]))
            if note and note.strip() not in row["rationale"]:
                row["rationale"] = row["rationale"].rstrip() + note
            assert (row["allocations_json"], row["unallocated_budget_usd"]) == before, "writer changed allocations"
            trace[req["case_id"]] = {"accepted": "writer_fallback" not in out,
                                     **({k: out[k] for k in ("writer_fallback", "first_errors") if k in out})}
        print(f"writer batch {i // W.BATCH + 1}/{(len(todo) + W.BATCH - 1) // W.BATCH}: "
              f"{sum(v['accepted'] for v in trace.values())}/{len(trace)} accepted", flush=True)
    return trace


if __name__ == "__main__":
    main()
