"""LLM writer: comparisons, rationale and creative recommendations from computed facts.

The model receives only facts the code computed (plan, metrics, completed A/B arms,
test cost, media descriptions, segments, ad copy) and returns text fields only. It
cannot change allocations: those are never part of its output. Every response is
validated before it is accepted:
  - every ID mentioned must be one of the case's fact IDs;
  - every number must be one of the fact numbers (or a rounding of one);
  - every mm:ss timestamp must come from a media scene or a video segment bound;
  - every completed comparison must be covered, with its recorded comparison ID;
  - the rationale must name every funded ad.
A case that fails is retried once alone with the errors listed; if it still fails it
keeps the templated text (recorded as writer_fallback).
"""
from __future__ import annotations

import json
import re

from agent.writer import template as T
from agent.writer.media import needs_media
from llm.client import LLMError, generate_json

BATCH = 5
PROMPT_VERSION = "w2"
ID_RE = re.compile(r"\b(?:ad|scope|delivery|arm|case|campaign)_\d+\b|\b(?:outcome-report|secondary-report|ab-test|"
                   r"video-segment|ad-limit)_\d+\b")
CITABLE = re.compile(r"(?:outcome-report|secondary-report|ab-test|video-segment|ad-limit)_\d+|ad_\d+")
TS_RE = re.compile(r"\b\d{1,2}:\d{2}(?:\.\d+)?\b")
DATE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
NUM_RE = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")

SYSTEM = ("You write the explanation part of a media-buying plan. The allocation is final and computed by "
          "code; never propose different dollar amounts. Use only the numbers, IDs, dates and timestamps "
          "given in the facts, copied exactly. Be specific and brief.")

INSTRUCTIONS = """[{ver}] For each case, return:
- "case_id".
- "rationale": 2-4 sentences: how the funded plan fits the client's objective, budget and secondary
  limit, why the main alternatives were not funded, and what result would change the plan. Name
  every funded ad_id. Explain an unfunded option ONLY with its "not_funded_reason" from the facts;
  never compare numbers to justify a choice unless the comparison is true for those numbers. Answer what the question asks where the facts support it.
- "comparisons": one entry per completed comparison in the facts (same comparison_id) with
  "varied" and "held_fixed" (short phrases from the recorded design) and "finding": both arms'
  primary and secondary results with the counts behind them, which arms meet the limit, what is
  pending, and whether the result changes today's plan. Give an element credit only if the design
  isolates it. Then, if the question asks for a test or the facts give test_cost, add at most one
  proposed test with comparison_id null, "arms" (two short names), "varied", "held_fixed" and
  "decision_rule" (which primary and secondary result would make you switch).
- "creative_recommendations": what to keep, edit or make for the funded ads (or ad_variant_id null
  for a new idea): "element", "proposed_change", "reference" (exact timestamp mm:ss, image detail or
  quoted line of copy from the facts, else null) and "source_id" (a video-segment, ad or report ID
  from the facts, else null). Use media only when it is in the facts.

Facts:
{facts}
"""

SCHEMA = {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
    "case_id": {"type": "STRING"},
    "rationale": {"type": "STRING"},
    "comparisons": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
        "comparison_id": {"type": "STRING", "nullable": True},
        "arms": {"type": "ARRAY", "items": {"type": "STRING"}},
        "varied": {"type": "ARRAY", "items": {"type": "STRING"}},
        "held_fixed": {"type": "ARRAY", "items": {"type": "STRING"}},
        "finding": {"type": "STRING", "nullable": True},
        "decision_rule": {"type": "STRING", "nullable": True}},
        "required": ["comparison_id", "varied", "held_fixed"]}},
    "creative_recommendations": {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
        "ad_variant_id": {"type": "STRING", "nullable": True},
        "element": {"type": "STRING"}, "proposed_change": {"type": "STRING"},
        "reference": {"type": "STRING", "nullable": True}, "source_id": {"type": "STRING", "nullable": True}},
        "required": ["element", "proposed_change"]}}},
    "required": ["case_id", "rationale", "comparisons", "creative_recommendations"]}}


def _ms(ms: int) -> str:
    s = ms // 1000
    return f"{s // 60:02d}:{s % 60:02d}"


def build_facts(data, req, cands, allocs, unalloc, comps, feas, media_desc) -> dict:
    funded = {(a["ad_variant_id"], a["scope"]["scope_id"]): a["allocation_usd"] for a in allocs}
    opts = []
    for c in cands:
        s = data.scopes[c.m.scope_id]
        opts.append({"ad_id": c.m.ad_id, "scope_id": c.m.scope_id, "market": s.get("region") or s.get("country"),
                     "eligible": s["eligible"] == 1, "scope_cap_usd": s["max_spend_usd"],
                     "spend_usd": c.m.spend_usd, "qualifying_outcomes": c.m.outcomes,
                     "primary": c.primary, "primary_status": c.p_status,
                     "secondary_pct": c.secondary, "secondary_counts": [c.m.sec_num, c.m.sec_den],
                     "secondary_status": c.s_status, "meets_limit": c.meets,
                     "settles_on": sorted(set(c.m.settles_on)) or None,
                     "funded_usd": funded.get((c.m.ad_id, c.m.scope_id)),
                     "not_funded_reason": None if (c.m.ad_id, c.m.scope_id) in funded else
                     ("scope not eligible for this case" if s["eligible"] != 1 else T.why_not(c, req)),
                     "report_ids": c.m.report_ids, "limit_ids": c.gov.used,
                     "block_price_usd": c.gov.block_price, "projected_outcomes": c.projected})
    f = {"case_id": req["case_id"], "question": req["question"], "as_of": req["as_of"],
         "decision_deadline": req.get("decision_deadline"), "budget_usd": float(req["budget_usd"]),
         "objective": req["objective"], "success_event": req["success_event"],
         "secondary": {"metric": req["secondary_metric"], "operator": req["secondary_operator"],
                       "limit_pct": float(req["secondary_limit_pct"])},
         "allocations": allocs, "unallocated_usd": unalloc, "options": opts,
         "completed_comparisons": [{"comparison_id": x["comparison_id"], "reported_on": x["reported_on"], "arms": [
             {k: a[k] for k in ("arm_id", "spend_usd", "outcomes", "cost_per_outcome", "sec_rate_pct", "sec_numerator",
                                "sec_denominator", "meets_limit", "pending")}
             | {"deliveries": [d["delivery_id"] for d in a["deliveries"]],
                "changed_element": a["changed_element"][:400], "held_fixed": a["held_fixed"][:300]}
             for a in x["arms"]]} for x in comps],
         "test_cost": feas}
    if needs_media(req):
        ads = {a["ad_variant_id"] for a in allocs}
        f["creatives"] = []
        for ad in sorted(ads):
            a = data.ads.get(ad, {})
            entry = {"ad_id": ad, "ad_copy": a.get("ad_copy"), "cta": a.get("cta"), "media_path": a.get("media_path")}
            d = media_desc.get(a.get("media_path") or "")
            if d and "error" not in d:
                entry["media"] = {k: d.get(k) for k in ("kind", "summary", "scenes", "visible_text",
                                                         "product_first_shown", "cta_shown")}
            segs = []
            for (adx, sid) in funded:
                if adx != ad:
                    continue
                for dl in data.deliveries_by_scope.get(sid, []):
                    if dl["ad_id"] == ad:
                        for sg in data.segments_by_delivery.get(dl["delivery_id"], []):
                            if sg["reported_on"] <= req["as_of"]:
                                segs.append({"segment_report_id": sg["segment_report_id"], "delivery_id": dl["delivery_id"],
                                             "start": _ms(sg["segment_start_ms"]), "end": _ms(sg["segment_end_ms"]),
                                             "playbacks_at_start": sg["playbacks_at_start"],
                                             "playbacks_at_end": sg["playbacks_at_end"], "cta_clicks": sg["cta_clicks"]})
            if segs:
                entry["video_segments"] = segs[:12]
            f["creatives"].append(entry)
    return f


# ---------- validation ----------

def _collect(x, ids: set, nums: set, ts: set):
    if isinstance(x, dict):
        for v in x.values():
            _collect(v, ids, nums, ts)
    elif isinstance(x, list):
        for v in x:
            _collect(v, ids, nums, ts)
    elif isinstance(x, bool) or x is None:
        return
    elif isinstance(x, (int, float)):
        nums.add(round(float(x), 4))
    elif isinstance(x, str):
        ids.update(ID_RE.findall(x))
        ts.update(TS_RE.findall(x))
        rest = TS_RE.sub(" ", DATE_RE.sub(" ", ID_RE.sub(" ", x)))
        nums.update(round(float(n.replace(",", "")), 4) for n in NUM_RE.findall(rest))
        for d in DATE_RE.findall(x):
            ids.add(d)


def allowed(facts: dict):
    ids, nums, ts = set(), set(), set()
    _collect(facts, ids, nums, ts)
    variants = set(nums)
    for n in nums:
        variants.update({round(n), round(n, 1), round(n, 2), round(n * 100, 2), round(n / 100, 4)})
    variants.update(range(0, 11))
    return ids, variants, ts


def _check_text(text: str, ids, nums, ts) -> list[str]:
    errs = []
    for i in ID_RE.findall(text or ""):
        if i not in ids:
            errs.append(f"unknown id {i}")
    for d in DATE_RE.findall(text or ""):
        if d not in ids:
            errs.append(f"date {d} not in facts")
    for t in TS_RE.findall(text or ""):
        if t not in ts:
            errs.append(f"timestamp {t} not in facts")
    rest = TS_RE.sub(" ", DATE_RE.sub(" ", ID_RE.sub(" ", text or "")))
    for n in NUM_RE.findall(rest):
        v = round(float(n.replace(",", "")), 4)
        if not any(abs(v - a) <= 0.011 for a in nums):
            errs.append(f"number {n} not in facts")
    return errs


def validate(out: dict, facts: dict) -> list[str]:
    ids, nums, ts = allowed(facts)
    errs = []

    def chk(where, s):
        errs.extend(f"{where}: {e}" for e in _check_text(s, ids, nums, ts))
    chk("rationale", out.get("rationale", ""))
    for a in facts["allocations"]:
        if a["ad_variant_id"] not in out.get("rationale", ""):
            errs.append(f"rationale does not name funded {a['ad_variant_id']}")
    done = set()
    for c in out.get("comparisons", []):
        cid = c.get("comparison_id")
        for f in ("finding", "decision_rule"):
            chk(f"comparison {cid} {f}", c.get(f) or "")
        for f in ("varied", "held_fixed", "arms"):
            for s in c.get(f) or []:
                chk(f"comparison {cid} {f}", s)
        if cid is not None:
            if cid not in {x["comparison_id"] for x in facts["completed_comparisons"]}:
                errs.append(f"comparison id {cid} is not a completed comparison")
            elif not c.get("finding"):
                errs.append(f"comparison {cid} without finding")
            done.add(cid)
        elif not c.get("decision_rule") or len(c.get("arms") or []) != 2:
            errs.append("proposed test needs two arms and a decision_rule")
    for x in facts["completed_comparisons"]:
        if x["comparison_id"] not in done:
            errs.append(f"completed comparison {x['comparison_id']} not reported")
    case_ads = {o["ad_id"] for o in facts["options"]}
    for r in out.get("creative_recommendations", []):
        if r.get("ad_variant_id") and r["ad_variant_id"] not in case_ads:
            errs.append(f"creative rec for unknown ad {r['ad_variant_id']}")
        if r.get("source_id") and r["source_id"] not in ids:
            errs.append(f"creative source_id {r['source_id']} not in facts")

        for f in ("element", "proposed_change", "reference"):
            chk(f"creative {f}", r.get(f) or "")
    return errs


# ---------- calling ----------

def _prompt(facts_list: list[dict], feedback: str = "") -> str:
    body = "\n".join(json.dumps(f, ensure_ascii=False, separators=(",", ":")) for f in facts_list)
    p = INSTRUCTIONS.format(ver=PROMPT_VERSION, facts=body)
    if feedback:
        p += "\nYour previous answer was rejected for these reasons; fix them:\n" + feedback
    return p


def write_batch(facts_list: list[dict], api_key: str) -> dict[str, dict]:
    """Return {case_id: accepted output or {'writer_fallback': errors}}."""
    results: dict[str, dict] = {}
    try:
        res = generate_json(_prompt(facts_list), api_key=api_key, system=SYSTEM, schema=SCHEMA,
                            purpose="write_case_text", max_output_tokens=8192,
                            validate=lambda r: isinstance(r, list))
    except LLMError as e:
        res = []
        first_err = str(e)[:120]
    else:
        first_err = None
    got = {x.get("case_id"): x for x in res if isinstance(x, dict)}
    for f in facts_list:
        cid = f["case_id"]
        out = got.get(cid)
        errs = validate(out, f) if out else [first_err or "missing from batch response"]
        if not errs:
            results[cid] = out
            continue
        try:  # one retry, alone, with the errors listed (a new prompt, so never a cached repeat)
            r2 = generate_json(_prompt([f], "; ".join(errs[:12])), api_key=api_key, system=SYSTEM, schema=SCHEMA,
                               purpose="write_case_text_retry", max_output_tokens=4096,
                               validate=lambda r: isinstance(r, list))
            out2 = next((x for x in r2 if isinstance(x, dict) and x.get("case_id") == cid), None)
            errs2 = validate(out2, f) if out2 else ["missing from retry response"]
        except LLMError as e:
            out2, errs2 = None, [str(e)[:120]]
        results[cid] = out2 if not errs2 else {"writer_fallback": errs2[:8], "first_errors": errs[:8]}
    return results


def merge(req: dict, facts: dict, llm: dict, templ: dict, feas) -> dict:
    """Combine accepted LLM text with code-owned fields. Returns updated output columns."""
    if "writer_fallback" in llm:
        return templ
    arms_by = {x["comparison_id"]: [a["arm_id"] for a in x["arms"]] for x in facts["completed_comparisons"]}
    comps = []
    for c in llm.get("comparisons", []):
        if c.get("comparison_id"):
            comps.append({"status": "analyzed", "comparison_id": c["comparison_id"], "arms": arms_by[c["comparison_id"]],
                          "varied": c.get("varied") or [], "held_fixed": c.get("held_fixed") or [],
                          "finding": c.get("finding")})
    prop = [c for c in llm.get("comparisons", []) if not c.get("comparison_id")][:1]
    for c in prop:
        e = {"status": "proposed", "comparison_id": None, "arms": c.get("arms") or [], "varied": c.get("varied") or [],
             "held_fixed": c.get("held_fixed") or [], "decision_rule": c.get("decision_rule")}
        if feas is not None:
            e.update({"estimated_cost_usd": feas["estimated_cost_usd"], "available_for_test_usd": feas["available_for_test_usd"],
                      "fits_budget": feas["fits_budget"]})
        comps.append(e)
    if feas is not None and not prop:
        comps += [c for c in json.loads(templ["comparisons_json"]) if c["status"] == "proposed"]
    # Only citable records become sources: an arm, scope or delivery ID is a part of a record,
    # not a record, so it is dropped from source_id (the text that mentions it stays).
    recs = [{"ad_variant_id": r.get("ad_variant_id"), "element": r["element"], "proposed_change": r["proposed_change"],
             "reference": r.get("reference"),
             **({"source_id": r["source_id"]} if r.get("source_id") and CITABLE.fullmatch(r["source_id"]) else {})}
            for r in llm.get("creative_recommendations", [])]
    refs = json.loads(templ["evidence_refs_json"])
    have = {x["source_id"] for x in refs}
    for r in recs:
        sid = r.get("source_id")
        if sid and sid not in have:
            have.add(sid)
            refs.append({"source_id": sid, "detail": f"{r['element']}: {r.get('reference') or r['proposed_change']}"})
    j = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))  # noqa: E731
    return {**templ, "comparisons_json": j(comps), "creative_recommendations_json": j(recs),
            "evidence_refs_json": j(refs), "rationale": llm["rationale"]}
