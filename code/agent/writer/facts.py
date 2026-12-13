"""Deterministic facts for one case: every number and ID the writer may use.

Both the templated writer and the LLM writer read only from these facts, so
the LLM never sees anything the code did not compute, and cannot change dollars.
"""
from __future__ import annotations

from agent.evidence.data import Data
from agent.evidence.reports import select


def _r(x, n=2):
    return None if x is None else round(x, n)


def delivery_metrics(data: Data, req: dict, did: str, labels: dict) -> dict:
    dl = data.deliveries[did]
    o_rows = [r for r in data.outcomes_by_delivery.get(did, [])
              if r["event"] == req["success_event"] and r["stage"] == "outcome"]
    o = select(o_rows, req["as_of"], labels, value_keys=("count",))
    s_rows = [r for r in data.secondary_by_delivery.get(did, []) if r["metric"] == req["secondary_metric"]]
    s = select(s_rows, req["as_of"], labels, value_keys=("numerator", "denominator"))
    cnt = o.value["count"] if o.value else None
    num = s.value["numerator"] if s.value else None
    den = s.value["denominator"] if s.value else None
    lim = float(req["secondary_limit_pct"])
    rate = (100.0 * num / den) if (num is not None and den) else None
    meets = None if rate is None else (rate <= lim + 1e-9 if req["secondary_operator"] == "<=" else rate >= lim - 1e-9)
    return {"delivery_id": did, "ad_id": dl["ad_id"], "scope_id": dl["scope_id"], "spend_usd": dl["spend_usd"],
            "outcomes": cnt, "outcome_status": o.status, "outcome_report": o.report_id,
            "outcome_settles_on": o.settles_on,
            "cost_per_outcome": _r(dl["spend_usd"] / cnt) if cnt else None,
            "sec_numerator": num, "sec_denominator": den, "sec_rate_pct": _r(rate),
            "sec_status": s.status, "sec_report": s.report_id, "sec_settles_on": s.settles_on,
            "meets_limit": meets}


def completed_comparisons(data: Data, req: dict, labels: dict) -> list[dict]:
    """A/B tests whose arm deliveries are in this case's scopes and reported by as_of."""
    scope_ids = {s["scope_id"] for s in data.scopes_by_case.get(req["case_id"], [])}
    out = []
    for cid, rows in sorted(data.ab_by_comparison.items()):
        rows = [r for r in rows if data.deliveries.get(r["delivery_id"], {}).get("scope_id") in scope_ids]
        if not rows or any(r["reported_on"] > req["as_of"] for r in rows):
            continue
        arms = {}
        for r in sorted(rows, key=lambda r: (r["arm_id"], r["delivery_id"])):
            a = arms.setdefault(r["arm_id"], {"arm_id": r["arm_id"], "deliveries": [],
                                              "changed_element": r["changed_element"],
                                              "held_fixed": r["held_fixed"]})
            a["deliveries"].append(delivery_metrics(data, req, r["delivery_id"], labels))
        for a in arms.values():
            ds = a["deliveries"]
            spend = sum(d["spend_usd"] for d in ds)
            oc = None if any(d["outcomes"] is None for d in ds) else sum(d["outcomes"] for d in ds)
            nums = [d["sec_numerator"] for d in ds]
            dens = [d["sec_denominator"] for d in ds]
            num = None if None in nums else sum(nums)
            den = None if None in dens else sum(dens)
            rate = (100.0 * num / den) if (num is not None and den) else None
            lim = float(req["secondary_limit_pct"])
            a.update({"spend_usd": _r(spend), "outcomes": oc,
                      "cost_per_outcome": _r(spend / oc) if oc else None,
                      "sec_numerator": num, "sec_denominator": den, "sec_rate_pct": _r(rate),
                      "meets_limit": None if rate is None else
                      (rate <= lim + 1e-9 if req["secondary_operator"] == "<=" else rate >= lim - 1e-9),
                      "pending": any(d["outcome_status"] == "pending" or d["sec_status"] == "pending" for d in ds)})
        out.append({"comparison_id": cid, "reported_on": max(r["reported_on"] for r in rows),
                    "arms": list(arms.values())})
    return out
