"""Templated (no-LLM) text for the output columns, from computed facts only.

This is the fallback writer: every sentence is filled from numbers and IDs the code
computed. The LLM writer may replace the text, never the numbers or allocations.
"""
from __future__ import annotations

import re

from agent.planner.test_cost import test_feasibility


def _usd(x):
    return "n/a" if x is None else (f"${x:,.0f}" if float(x).is_integer() else f"${x:,.2f}")


def _pct(x):
    return "pending" if x is None else f"{x:g}%"


def _first_sentence(text: str) -> str:
    parts = [p.strip() for p in re.split(r"(?<=[.])\s+", text or "") if p.strip()]
    return parts[0] if parts else (text or "")


def _last_sentence(text: str) -> str:
    parts = [p.strip() for p in re.split(r"(?<=[.])\s+", text or "") if p.strip()]
    return parts[-1] if parts else (text or "")


def metric_label(objective: str, c) -> str:
    if objective == "cost_per_outcome":
        return f"{_usd(c.primary)} per outcome"
    if objective == "max_confirmed_outcomes":
        return f"{c.primary} confirmed outcomes"
    return f"net value {_usd(c.primary)}"


def comparisons(req: dict, comps: list[dict], unalloc: float, conditions: dict | None) -> list[dict]:
    out = []
    lim = req["secondary_limit_pct"]
    for cmp in comps:
        arms = cmp["arms"]
        bits = []
        for a in arms:
            sec = (f"{req['secondary_metric']} {_pct(a['sec_rate_pct'])}"
                   + (f" ({a['sec_numerator']}/{a['sec_denominator']})" if a["sec_rate_pct"] is not None else ""))
            verdict = {True: "meets", False: "misses", None: "cannot yet be checked against"}[a["meets_limit"]]
            oc = "pending" if a["outcomes"] is None else a["outcomes"]
            bits.append(f"{a['arm_id']} ({', '.join(d['delivery_id'] for d in a['deliveries'])}): spend "
                        f"{_usd(a['spend_usd'])}, {oc} qualifying outcomes, {_usd(a['cost_per_outcome'])} per outcome; "
                        f"{sec} {verdict} the {req['secondary_operator']} {lim}% limit")
        out.append({"status": "analyzed", "comparison_id": cmp["comparison_id"],
                    "arms": [a["arm_id"] for a in arms],
                    "varied": [_last_sentence(arms[-1]["changed_element"])],
                    "held_fixed": [_first_sentence(arms[0]["held_fixed"]) if arms[0]["held_fixed"] else "as recorded"],
                    "finding": "; ".join(bits) + "."})
    feas = test_feasibility(conditions, unalloc)
    if feas is not None:
        out.append({"status": "proposed", "comparison_id": None,
                    "arms": ["current creative", "edited creative"],
                    "varied": ["one creative element"],
                    "held_fixed": ["audience", "placement", "offer", "spend per arm"],
                    "decision_rule": (f"Switch only if the edit improves {req['objective']} and "
                                      f"{req['secondary_metric']} stays {req['secondary_operator']} "
                                      f"{lim}% after both arms settle."),
                    "estimated_cost_usd": feas["estimated_cost_usd"],
                    "available_for_test_usd": feas["available_for_test_usd"],
                    "fits_budget": feas["fits_budget"]})
    return out


def creative(allocs: list[dict]) -> list[dict]:
    seen, out = set(), []
    for a in allocs:
        if a["ad_variant_id"] in seen:
            continue
        seen.add(a["ad_variant_id"])
        out.append({"ad_variant_id": a["ad_variant_id"], "element": "current creative",
                    "proposed_change": "Keep the funded creative unchanged for this booking.", "reference": None})
    return out


def evidence(req: dict, cands, allocs, comps) -> list[dict]:
    funded = {(a["ad_variant_id"], a["scope"]["scope_id"]) for a in allocs}
    refs, seen = [], set()

    def add(sid, detail):
        if sid and sid not in seen:
            seen.add(sid)
            refs.append({"source_id": sid, "detail": detail})
    for c in sorted(cands, key=lambda c: ((c.m.ad_id, c.m.scope_id) not in funded, c.m.scope_id, c.m.ad_id)):
        tag = f"{c.m.ad_id} in {c.m.scope_id}"
        for rid in c.m.report_ids:
            kind = "outcome" if rid.startswith("outcome") else "secondary"
            if kind == "outcome":
                add(rid, f"{tag}: {c.m.outcomes if c.m.outcomes is not None else 'pending'} qualifying outcomes "
                         f"on {_usd(c.m.spend_usd)} spend ({c.p_status}).")
            else:
                add(rid, f"{tag}: {req['secondary_metric']} {_pct(c.secondary)} ({c.s_status}).")
        for lid in c.gov.used:
            add(lid, f"{tag}: governing ad limit (cap {_usd(c.gov.cap)}"
                     + (f", indivisible block {_usd(c.gov.block_price)}" if c.gov.block_price else "") + ").")
    for cmp in comps:
        add(cmp["comparison_id"], f"Completed comparison of {', '.join(a['arm_id'] for a in cmp['arms'])} "
                                  f"reported {cmp['reported_on']}.")
    return refs


def data_eligible(c) -> bool:
    return getattr(c, "eligible", True)


def why_not(c, req) -> str:
    """Code-computed reason an option is not funded (shared by template and LLM facts)."""
    if c.excluded_by:
        return c.excluded_by
    if c.p_status != "confirmed":
        return f"primary result {c.p_status}"
    if c.s_status != "confirmed":
        return f"secondary result {c.s_status}"
    if c.meets is False:
        return f"misses the {req['secondary_operator']} {req['secondary_limit_pct']}% limit"
    return "ranked lower than the funded options for the objective, or no budget or cap room left"


def rationale(req: dict, cands, allocs, unalloc, ctx) -> str:
    by = {(c.m.ad_id, c.m.scope_id): c for c in cands}
    parts = []
    if allocs:
        f = []
        for a in allocs:
            c = by[(a["ad_variant_id"], a["scope"]["scope_id"])]
            f.append(f"{a['ad_variant_id']} in {a['scope']['scope_id']} ({_usd(a['allocation_usd'])}; "
                     f"{metric_label(req['objective'], c)}, {req['secondary_metric']} {_pct(c.secondary)})")
        parts.append("Fund " + "; ".join(f) + ".")
    else:
        parts.append("Fund nothing today.")
    held = [c for c in cands if (c.m.ad_id, c.m.scope_id) not in {(a["ad_variant_id"], a["scope"]["scope_id"]) for a in allocs}]
    reasons = []
    for c in held[:4]:
        why = why_not(c, req) if data_eligible(c) else "scope not eligible for this case"
        reasons.append(f"{c.m.ad_id} in {c.m.scope_id}: {why}")
    if reasons:
        parts.append("Not funded: " + "; ".join(reasons) + ".")
    parts.append(f"{_usd(unalloc)} of the {_usd(float(req['budget_usd']))} budget stays unallocated; "
                 f"all funded results meet the {req['secondary_metric']} limit by {req['as_of']}.")
    if ctx.flags:
        parts.append("Flags: " + "; ".join(ctx.flags))
    return " ".join(parts)
