"""Deterministic evaluator: one verdict per scored case, recomputed from raw data.

Independent of the planner: reads the SQLite files directly and imports nothing from
code/agent. Its rules are deliberately simpler and stated here, so a disagreement
with the planner is visible rather than shared:

  E1 budget       sum(allocations) + unallocated == budget_usd, unallocated >= 0.
  E2 eligibility  every funded scope belongs to the case and has eligible = 1.
  E3 scope cap    total funded per scope <= case_scopes.max_spend_usd.
  E4 ad limit     each allocation <= the largest visible (effective_on and reported_on
                  <= as_of) ad_limits.max_spend_usd for that ad and scope; WARN if it
                  exceeds the most recently reported visible limit.
  E5 secondary    each funded (ad, scope): pooled over its deliveries, the latest visible
                  row of the requested secondary metric per delivery; pending -> FAIL;
                  rate must satisfy the operator and limit.
  E6 primary      each funded (ad, scope) has a visible, non-null count of the success
                  event (stage outcome) on at least one delivery.
  E7 cutoff       every cited report / limit / comparison id exists and was reported by as_of.
  E8 decision metrics  pending secondary values are null, never 0.
  FLAG            the question restricts markets or defines its own booking options
                  (text patterns, plus the parsed scope_restriction / booking_options types):
                  the LLM judge reviews these first against the question text.
  CHECK           (v2b) a parsed condition has a number that is not in its own quote
                  (agent/parse/question_constraints_check.json, read as data). The planner
                  skipped that condition, so the case needs human review. Not sent to the judge.

Verdict: FAIL if any E-check fails; REVIEW if flagged, warned or CHECK; else PASS.
Usage: python code/evaluation/main.py [output.csv]   -> code/evaluation/evaluation.md
"""
from __future__ import annotations

import csv
import json
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = REPO / "dataset"
PARSED = HERE.parent / "agent" / "parse" / "question_constraints.json"   # data, not planner logic
CHECKS = PARSED.with_name("question_constraints_check.json")               # data, written by own_quote.py

MARKET_PATTERNS = [r"\bis closed\b", r"\bclosed for\b", r"\bexclude", r"\bonly (in|the|for)\b", r"\bnot eligible\b",
                   r"\bother market", r"\bapproved markets?\b", r"\bcannot (run|book)\b", r"\bout of scope\b",
                   r"\bonly one (market|placement)\b"]
BOOKING_PATTERNS = [r"booking options?", r"\bbundle\b", r"fixed booking", r"\breservations?\b",
                    r"complete block", r"\bblocks?\b", r"cannot be prorated", r"each option at most once"]


def rows(db, table):
    con = sqlite3.connect(DATA / db)
    con.row_factory = sqlite3.Row
    out = [dict(r) for r in con.execute(f"select * from {table}")]
    con.close()
    return out


def load():
    D = {"scopes": {r["scope_id"]: r for r in rows("case_scopes.sqlite", "case_scopes")}}
    D["deliv"] = rows("delivery_report.sqlite", "delivery_report")
    D["by_scope_ad"] = defaultdict(list)
    for d in D["deliv"]:
        D["by_scope_ad"][(d["scope_id"], d["ad_id"])].append(d)
    D["out"], D["sec"], D["lim"] = defaultdict(list), defaultdict(list), defaultdict(list)
    for r in rows("outcome_reports.sqlite", "outcome_reports"):
        D["out"][r["delivery_id"]].append(r)
    for r in rows("secondary_reports.sqlite", "secondary_reports"):
        D["sec"][r["delivery_id"]].append(r)
    for r in rows("ad_limits.sqlite", "ad_limits"):
        D["lim"][(r["scope_id"], r["ad_id"])].append(r)
    D["reported"] = {}
    for db, t, k in (("outcome_reports.sqlite", "outcome_reports", "report_id"),
                     ("secondary_reports.sqlite", "secondary_reports", "report_id"),
                     ("ad_limits.sqlite", "ad_limits", "limit_id"),
                     ("ab_tests.sqlite", "ab_tests", "comparison_id"),
                     ("video_segment_metrics.sqlite", "video_segment_metrics", "segment_report_id")):
        for r in rows(db, t):
            D["reported"][r[k]] = max(D["reported"].get(r[k], ""), r["reported_on"])
    D["other_ids"] = {r["ad_id"] for r in rows("ads.sqlite", "ads")} | set(D["scopes"]) | {d["delivery_id"] for d in D["deliv"]}
    return D


def flags_for(req, parsed):
    q = req["question"]
    f = []
    if any(re.search(p, q, re.I) for p in MARKET_PATTERNS) or \
            any(c.get("type") == "scope_restriction" for c in parsed.get("constraints", [])):
        f.append("question restricts markets")
    if any(re.search(p, q, re.I) for p in BOOKING_PATTERNS) or \
            any(c.get("type") in ("booking_options", "block_booking", "single_option") for c in parsed.get("constraints", [])):
        f.append("question defines booking options")
    return f


def needs_review(check: dict) -> list[str]:
    """CHECK: parsed conditions the planner skipped because a number is not in their own quote."""
    return [f"needs review: parsed condition {i} skipped ({why})" for i, why in check.get("values_not_in_own_quote", [])]


def evaluate_case(D, req, row, parsed, check=None):
    fails, warns = [], []
    as_of = req["as_of"]
    al = json.loads(row["allocations_json"])
    un = float(row["unallocated_budget_usd"])
    tot = sum(a["allocation_usd"] for a in al)
    if abs(tot + un - float(req["budget_usd"])) > 0.01 or un < -1e-9:
        fails.append(f"E1 budget: {tot} + {un} != {req['budget_usd']}")
    per_scope = defaultdict(float)
    for a in al:
        sid, ad, amt = a["scope"]["scope_id"], a["ad_variant_id"], a["allocation_usd"]
        s = D["scopes"].get(sid)
        if not s or s["case_id"] != req["case_id"] or s["eligible"] != 1:
            fails.append(f"E2 {ad}@{sid}: scope not an eligible scope of this case")
            continue
        per_scope[sid] += amt
        vis = [r for r in D["lim"].get((sid, ad), []) if r["effective_on"] <= as_of and r["reported_on"] <= as_of
               and r["max_spend_usd"] is not None]
        if vis:
            if amt > max(r["max_spend_usd"] for r in vis) + 1e-9:
                fails.append(f"E4 {ad}@{sid}: ${amt} above every visible ad limit")
            latest = max(vis, key=lambda r: (r["reported_on"], r["limit_id"]))
            if amt > latest["max_spend_usd"] + 1e-9:
                warns.append(f"E4 {ad}@{sid}: ${amt} above latest visible limit {latest['limit_id']} (${latest['max_spend_usd']})")
        dls = [d for d in D["by_scope_ad"].get((sid, ad), []) if d["delivery_date"] <= as_of]
        num = den = 0
        pending = False
        seen_sec = False
        has_outcome = False
        for d in dls:
            sr = sorted([r for r in D["sec"][d["delivery_id"]] if r["metric"] == req["secondary_metric"]
                         and r["reported_on"] <= as_of], key=lambda r: r["reported_on"])
            if sr:
                seen_sec = True
                if sr[-1]["numerator"] is None:
                    pending = True
                else:
                    num += sr[-1]["numerator"]
                    den += sr[-1]["denominator"]
            orows = [r for r in D["out"][d["delivery_id"]] if r["event"] == req["success_event"]
                     and r["stage"] == "outcome" and r["reported_on"] <= as_of and r["count"] is not None]
            has_outcome |= bool(orows)
        if not has_outcome:
            fails.append(f"E6 {ad}@{sid}: no visible confirmed outcome count")
        if pending or not seen_sec:
            fails.append(f"E5 {ad}@{sid}: secondary {'pending' if pending else 'missing'} at as_of")
        elif den:
            rate = 100.0 * num / den
            lim = float(req["secondary_limit_pct"])
            ok = rate <= lim + 1e-9 if req["secondary_operator"] == "<=" else rate >= lim - 1e-9
            if not ok:
                fails.append(f"E5 {ad}@{sid}: secondary {rate:.2f}% fails {req['secondary_operator']} {lim}%")
    for sid, amt in per_scope.items():
        cap = D["scopes"][sid]["max_spend_usd"]
        if cap is not None and amt > cap + 1e-9:
            fails.append(f"E3 {sid}: ${amt} above scope cap ${cap}")
    for ref in json.loads(row["evidence_refs_json"]):
        sid = ref["source_id"]
        if sid in D["reported"]:
            if D["reported"][sid] > as_of:
                fails.append(f"E7 {sid}: reported {D['reported'][sid]} after as_of {as_of}")
        elif sid not in D["other_ids"]:
            fails.append(f"E7 {sid}: cited id does not exist")
    for m in json.loads(row["decision_metrics_json"]):
        s = m.get("secondary") or {}
        if s.get("status") == "pending" and s.get("value") is not None:
            fails.append(f"E8 {m.get('ad_variant_id')}: pending secondary has value {s.get('value')}")
    fl = flags_for(req, parsed)
    nr = needs_review(check or {})
    verdict = "FAIL" if fails else ("REVIEW" if fl or warns or nr else "PASS")
    return verdict, fails, warns + nr, fl


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "output.csv"
    reqs = {r["case_id"]: r for r in csv.DictReader(open(DATA / "marketing_requests.csv", encoding="utf-8"))}
    got = {r["case_id"]: r for r in csv.DictReader(open(out, encoding="utf-8"))}
    parsed = json.loads(PARSED.read_text(encoding="utf-8")) if PARSED.exists() else {}
    judge = {}
    jf = HERE / "judge_verdicts.json"
    if jf.exists():
        judge = json.loads(jf.read_text(encoding="utf-8"))
    checks = json.loads(CHECKS.read_text(encoding="utf-8")) if CHECKS.exists() else {}
    D = load()
    res = {c: evaluate_case(D, reqs[c], got[c], parsed.get(c, {}), checks.get(c)) for c in reqs if c in got}
    cnt = defaultdict(int)
    for v, *_ in res.values():
        cnt[v] += 1
    L = ["# Evaluation", "",
         f"Run: `{out.name}`, {len(res)} of {len(reqs)} scored cases. "
         f"Deterministic checks E1-E8 recompute budget, eligibility, scope caps, ad limits, secondary limit, "
         f"primary evidence and the date cutoff from the raw dataset (see code/evaluation/main.py). "
         f"FLAG marks questions that restrict markets or define their own booking options; the LLM judge "
         f"reviews those first. CHECK (needs review) marks cases where the planner skipped a parsed "
         f"condition whose number is not in its own quote.", "",
         f"Summary: PASS {cnt['PASS']}, REVIEW {cnt['REVIEW']}, FAIL {cnt['FAIL']}. "
         f"Flagged: {sum(1 for r in res.values() if r[3])}. "
         f"Needs review (CHECK): {sum(1 for r in res.values() if any(x.startswith('needs review') for x in r[2]))}. "
         f"LLM judge verdicts: {len(judge)}.", "",
         "| case_id | verdict | deterministic checks | flags | judge |", "|---|---|---|---|---|"]
    for c in sorted(res, key=lambda x: int(x.split("_")[1])):
        v, f, w, fl = res[c]
        detail = "; ".join(f + [x if x.startswith("needs review") else f"WARN {x}" for x in w]) or "E1-E8 pass"
        j = judge.get(c, {})
        jt = f"{j.get('verdict', '')}: {j.get('reason', '')}" if j else ""
        L.append(f"| {c} | {v} | {detail.replace('|', '/')} | {', '.join(fl)} | {jt.replace('|', '/')} |")
    (HERE / "evaluation.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    (HERE / "flagged_cases.json").write_text(json.dumps({c: r[3] for c, r in res.items() if r[3]}, indent=1),
                                             encoding="utf-8", newline="\n")
    nrc = [c for c, r in res.items() if any(x.startswith("needs review") for x in r[2])]
    print(f"PASS {cnt['PASS']}  REVIEW {cnt['REVIEW']}  FAIL {cnt['FAIL']}  flagged {sum(1 for r in res.values() if r[3])}"
          f"  needs-review {len(nrc)}: {' '.join(sorted(nrc, key=lambda x: int(x.split('_')[1])))}")
    for c, (v, f, w, fl) in res.items():
        if f:
            print(" ", c, f[:3])


if __name__ == "__main__":
    main()
