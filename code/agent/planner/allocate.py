"""Baseline allocation: deterministic, generic, no LLM.

Rules (from the case_01 trace, CLAUDE.md data rule 5):
  - Only eligible client scopes of the case are fundable.
  - A candidate (ad, scope) needs a confirmed primary result and a confirmed
    secondary result that meets the limit. Pending or failing is not funded.
  - Candidates are ranked by the objective; budget goes greedily to the best,
    capped by the scope's max_spend_usd (shared by all ads in that scope), any
    visible ad_limits.max_spend_usd for that ad and scope, and the budget left.
  - Amounts are whole dollars (ASSUMPTION A6); leftover stays unallocated.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from agent.evidence.data import Data
from agent.evidence.metrics import AdScope, primary_value, secondary_value


def _num(x: str) -> float | None:
    x = (x or "").strip()
    return float(x) if x else None


@dataclass
class Candidate:
    m: AdScope
    primary: float | None
    p_status: str
    secondary: float | None
    s_status: str
    meets: bool | None


def visible_limits(data: Data, scope_id: str, ad_id: str, as_of: str) -> list[dict]:
    """ASSUMPTION A3: a limit applies once both effective_on and reported_on are <= as_of."""
    return [r for r in data.limits_by_scope_ad.get((scope_id, ad_id), [])
            if r["effective_on"] <= as_of and r["reported_on"] <= as_of]


def evaluate(data: Data, req: dict, metrics: list[AdScope]) -> list[Candidate]:
    vpo = _num(req.get("outcome_value_usd", ""))
    inc = _num(req.get("incentive_cost_usd", ""))
    limit = float(req["secondary_limit_pct"])
    out = []
    for m in metrics:
        p, ps = primary_value(m, req["objective"], vpo, inc)
        s, ss, ok = secondary_value(m, req["secondary_operator"], limit)
        out.append(Candidate(m, p, ps, s, ss, ok))
    return out


def _rank_key(c: Candidate, objective: str):
    m = c.m
    if objective == "cost_per_outcome":
        return (c.primary,)
    if objective == "max_confirmed_outcomes":
        return (-(m.outcomes / m.spend_usd) if m.spend_usd else 0.0,)
    # net_value: value returned per dollar of spend
    return (-(c.primary / m.spend_usd) if m.spend_usd else -c.primary,)


def allocate(data: Data, req: dict, cands: list[Candidate]) -> tuple[list[dict], float]:
    budget = float(req["budget_usd"])
    as_of = req["as_of"]
    scopes = data.scopes
    fundable = [c for c in cands
                if scopes[c.m.scope_id]["eligible"] == 1
                and c.p_status == "confirmed" and c.primary is not None
                and c.s_status == "confirmed" and c.meets is True]
    if req["objective"] == "net_value":
        fundable = [c for c in fundable if c.primary > 0]
    fundable.sort(key=lambda c: (_rank_key(c, req["objective"]), c.m.scope_id, c.m.ad_id))

    scope_left = {}
    left = budget
    allocs = []
    for c in fundable:
        sid = c.m.scope_id
        cap = scopes[sid]["max_spend_usd"]
        if sid not in scope_left:
            scope_left[sid] = math.inf if cap is None else cap
        ad_caps = [r["max_spend_usd"] for r in visible_limits(data, sid, c.m.ad_id, as_of)
                   if r["max_spend_usd"] is not None]
        amt = min([left, scope_left[sid], *ad_caps])
        amt = math.floor(amt + 1e-9)
        if amt <= 0:
            continue
        allocs.append({"ad_variant_id": c.m.ad_id, "scope": {"scope_id": sid}, "allocation_usd": amt})
        scope_left[sid] -= amt
        left -= amt
    total = sum(a["allocation_usd"] for a in allocs)
    return allocs, round(budget - total, 2)
