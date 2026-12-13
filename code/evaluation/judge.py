"""LLM judge for flagged cases (market restrictions / question-defined booking options).

Independent of the planner: it sees the question text, the submitted plan, and the
case's scopes from the raw dataset (market, eligible, cap). It checks first whether the
plan respects the markets the question allows and any booking options the question
defines, then whether the explanation answers the question. 5 cases per call, cached.
Output: code/evaluation/judge_verdicts.json, merged into evaluation.md by main.py.
Usage: python code/evaluation/judge.py [output.csv]
"""
from __future__ import annotations

import csv
import json
import os
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from llm.client import LLMError, generate_json, get_api_key  # noqa: E402

OUT = HERE / "judge_verdicts.json"
# Used only when the default model's call is refused (daily guard): a model the key was
# verified to call (code/llm/model_probe.json). Recorded per model in usage.jsonl.
FALLBACK_MODEL = os.environ.get("JUDGE_FALLBACK_MODEL", "gemini-3.1-flash-lite")
VERDICTS = ["consistent", "concern", "cannot_tell"]
SYSTEM = "You audit media-buying plans against the client's request. Be strict and literal."
PROMPT = """[j2] For each case decide, in this order:
1. Markets: does the plan fund only markets the question allows? Note any market the question
   closes, excludes or restricts, and whether a funded scope is in it.
2. Booking options: if the question defines its own booking options, blocks, bundles or
   reservations, does the plan book only allowed options, complete and within the allowed count?
3. Does the rationale answer what the question asks, without contradicting the plan?
"visible_ad_limits" are the raw spend-limit records for each funded ad and scope at the cutoff
(signed block prices, clearances, caps); "claimed_metrics" are the plan's own numbers, to check
for consistency, not proof. Judge "concern" only for a real conflict with the question or records.
Return verdict "consistent", "concern" or "cannot_tell", the step that drove it (1, 2 or 3), and a
one-sentence reason citing the question's words. Use only the case data given.

Cases:
{cases}
"""
SCHEMA = {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
    "case_id": {"type": "STRING"}, "verdict": {"type": "STRING", "enum": VERDICTS},
    "step": {"type": "INTEGER"}, "reason": {"type": "STRING"}},
    "required": ["case_id", "verdict", "step", "reason"]}}


def main() -> None:
    out_csv = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "output.csv"
    flagged = json.loads((HERE / "flagged_cases.json").read_text(encoding="utf-8"))
    reqs = {r["case_id"]: r for r in csv.DictReader(open(REPO / "dataset" / "marketing_requests.csv", encoding="utf-8"))}
    rows = {r["case_id"]: r for r in csv.DictReader(open(out_csv, encoding="utf-8"))}
    lcon = sqlite3.connect(REPO / "dataset" / "ad_limits.sqlite")
    limits = {}
    for lid, sid, ad, cap, eff, rep, reason in lcon.execute(
            "select limit_id, scope_id, ad_id, max_spend_usd, effective_on, reported_on, reason from ad_limits"):
        limits.setdefault((sid, ad), []).append({"limit_id": lid, "max_spend_usd": cap, "effective_on": eff,
                                                 "reported_on": rep, "reason": reason})
    con = sqlite3.connect(REPO / "dataset" / "case_scopes.sqlite")
    scopes = {}
    for sid, cid, country, region, ch, el, cap in con.execute(
            "select scope_id, case_id, country, region, channel, eligible, max_spend_usd from case_scopes where case_id is not null"):
        scopes.setdefault(cid, []).append({"scope_id": sid, "market": region or country, "channel": ch,
                                           "eligible": el == 1, "cap_usd": cap})
    parsed = json.loads((HERE.parent / "agent" / "parse" / "question_constraints.json").read_text(encoding="utf-8"))
    verdicts = {}
    key = get_api_key()
    ids = sorted(flagged, key=lambda c: int(c.split("_")[1]))
    for i in range(0, len(ids), 5):
        chunk = ids[i:i + 5]
        items = []
        for c in chunk:
            booking = [x["quote"] for x in parsed.get(c, {}).get("constraints", [])
                       if x.get("type") in ("booking_options", "block_booking", "single_option", "scope_restriction")]
            items.append(json.dumps({"case_id": c, "flags": flagged[c], "question": reqs[c]["question"],
                                     "budget_usd": reqs[c]["budget_usd"], "scopes": scopes.get(c, []),
                                     "question_conditions": booking,
                                     "plan": json.loads(rows[c]["allocations_json"]),
                                     "visible_ad_limits": {
                                         f"{a['ad_variant_id']}@{a['scope']['scope_id']}": [
                                             x for x in limits.get((a["scope"]["scope_id"], a["ad_variant_id"]), [])
                                             if x["effective_on"] <= reqs[c]["as_of"] and x["reported_on"] <= reqs[c]["as_of"]]
                                         for a in json.loads(rows[c]["allocations_json"])},
                                     "claimed_metrics": [
                                         {"ad": m["ad_variant_id"], "scope": m["scope"]["scope_id"],
                                          "spend": m.get("spend_usd"), "outcomes": m.get("qualifying_outcomes"),
                                          "primary": m["primary"].get("value"), "secondary": m["secondary"].get("value"),
                                          "meets_limit": m["secondary"].get("meets_limit")}
                                         for m in json.loads(rows[c]["decision_metrics_json"])][:12],
                                     "unallocated_usd": rows[c]["unallocated_budget_usd"],
                                     "rationale": rows[c]["rationale"]}, ensure_ascii=False))
        res = None
        for model in [None] + ([FALLBACK_MODEL] if FALLBACK_MODEL else []):
            try:
                res = generate_json(PROMPT.format(cases="\n".join(items)), api_key=key, system=SYSTEM, schema=SCHEMA,
                                    purpose="judge_flagged_case", max_output_tokens=4096, model=model,
                                    validate=lambda r, ch=set(chunk): isinstance(r, list) and {x.get("case_id") for x in r} >= ch)
                break
            except LLMError as e:
                print(f"judge batch {i // 5 + 1} ({model or 'default model'}): {e}", flush=True)
        if res is None:
            continue
        for x in res:
            if x["case_id"] in chunk:
                verdicts[x["case_id"]] = {"verdict": x["verdict"], "step": x["step"], "reason": x["reason"]}
        OUT.write_text(json.dumps(verdicts, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(f"judge batch {i // 5 + 1}/{(len(ids) + 4) // 5}", flush=True)
    from collections import Counter
    print(dict(Counter(v["verdict"] for v in verdicts.values())))


if __name__ == "__main__":
    main()
