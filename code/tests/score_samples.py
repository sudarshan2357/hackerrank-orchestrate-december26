"""Score a planner run against the 37 worked samples.

Usage: python code/tests/score_samples.py [--run <csv>]   (default: runs main.plan in-process)

Per case it reports:
  alloc_exact   the set of (ad, scope, amount) equals the worked answer
  pairs_tp/fp/fn (ad, scope) pairs funded vs the worked answer, ignoring amounts
  amount_diffs  pairs funded on both sides with different amounts
  unalloc_ok    unallocated_budget_usd equals the worked answer
  dm_*          worked decision_metrics entries, keyed by (ad, scope): found, and
                primary value/status, secondary value/status/meets_limit agreement
A JSON detail file is written next to the summary for grouping mismatches.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
DATA = CODE.parent / "dataset"


def _close(a, b, tol=0.011):
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= tol


def _alloc(cell):
    return {(a["ad_variant_id"], a["scope"]["scope_id"]): float(a["allocation_usd"]) for a in json.loads(cell)}


def score_case(got: dict, exp: dict) -> dict:
    ga, ea = _alloc(got["allocations_json"]), _alloc(exp["allocations_json"])
    res = {
        "alloc_exact": ga == ea,
        "pairs_tp": len(ga.keys() & ea.keys()),
        "pairs_fp": sorted(ga.keys() - ea.keys()),
        "pairs_fn": sorted(ea.keys() - ga.keys()),
        "amount_diffs": {f"{k[0]}@{k[1]}": (ga[k], ea[k]) for k in ga.keys() & ea.keys() if ga[k] != ea[k]},
        "unalloc_ok": _close(got["unallocated_budget_usd"], exp["unallocated_budget_usd"]),
        "unalloc": (got["unallocated_budget_usd"], exp["unallocated_budget_usd"]),
    }
    gm = {(m["ad_variant_id"], (m.get("scope") or {}).get("scope_id")): m
          for m in json.loads(got["decision_metrics_json"])}
    checks = {"dm_found": 0, "dm_p_value": 0, "dm_p_status": 0, "dm_s_value": 0,
              "dm_s_status": 0, "dm_meets": 0}
    dm_diffs = []
    em_list = json.loads(exp["decision_metrics_json"])
    for em in em_list:
        key = (em.get("ad_variant_id"), (em.get("scope") or {}).get("scope_id"))
        g = gm.get(key)
        if g is None:
            dm_diffs.append({"key": key, "issue": "missing"})
            continue
        checks["dm_found"] += 1
        ep, gp = em.get("primary") or {}, g.get("primary") or {}
        es, gs = em.get("secondary") or {}, g.get("secondary") or {}
        row = {}
        for name, ok, pair in [
            ("dm_p_value", _close(gp.get("value"), ep.get("value")), (gp.get("value"), ep.get("value"))),
            ("dm_p_status", gp.get("status") == ep.get("status"), (gp.get("status"), ep.get("status"))),
            ("dm_s_value", _close(gs.get("value"), es.get("value")), (gs.get("value"), es.get("value"))),
            ("dm_s_status", gs.get("status") == es.get("status"), (gs.get("status"), es.get("status"))),
            ("dm_meets", gs.get("meets_limit") == es.get("meets_limit"),
             (gs.get("meets_limit"), es.get("meets_limit"))),
        ]:
            checks[name] += ok
            if not ok:
                row[name] = pair
        if row:
            dm_diffs.append({"key": key, **row})
    res.update(checks)
    res["dm_total"] = len(em_list)
    res["dm_diffs"] = dm_diffs
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", help="CSV produced by main.py on the sample requests")
    ap.add_argument("--detail", default=str(CODE / "tests" / "last_sample_score.json"))
    args = ap.parse_args()
    exp = {r["case_id"]: r for r in csv.DictReader(open(DATA / "sample_output.csv", encoding="utf-8"))}
    if args.run:
        got = {r["case_id"]: r for r in csv.DictReader(open(args.run, encoding="utf-8"))}
    else:
        from agent.evidence.data import load, read_requests
        from agent.evidence.definitions import load_labels
        from main import load_conditions, plan
        from agent.evidence.limit_labels import load_limit_labels
        data, labels, ll, conds = load(), load_labels(), load_limit_labels(), load_conditions()
        got = {r["case_id"]: plan(data, r, labels, ll, conds)
               for r in read_requests(DATA / "sample_marketing_requests.csv")}

    per = {cid: score_case(got[cid], exp[cid]) for cid in exp if cid in got}
    missing = sorted(set(exp) - set(got))
    n = len(per)
    tot = lambda k: sum(r[k] for r in per.values())  # noqa: E731
    tp = tot("pairs_tp")
    fp = sum(len(r["pairs_fp"]) for r in per.values())
    fn = sum(len(r["pairs_fn"]) for r in per.values())
    dm_total = tot("dm_total")
    print(f"cases scored: {n}  missing: {missing}")
    print(f"allocation exact match: {tot('alloc_exact')}/{n}")
    print(f"unallocated match:      {tot('unalloc_ok')}/{n}")
    print(f"funded pairs: tp={tp} fp={fp} fn={fn}  precision={tp/max(1,tp+fp):.2f} recall={tp/max(1,tp+fn):.2f}")
    print(f"amount diffs on shared pairs: {sum(len(r['amount_diffs']) for r in per.values())}")
    print(f"decision_metrics entries found: {tot('dm_found')}/{dm_total}")
    for k in ("dm_p_value", "dm_p_status", "dm_s_value", "dm_s_status", "dm_meets"):
        print(f"  {k:12s} {tot(k)}/{tot('dm_found')}")
    Path(args.detail).write_text(json.dumps(per, indent=1, default=str), encoding="utf-8", newline="\n")
    print(f"detail: {args.detail}")


if __name__ == "__main__":
    main()
