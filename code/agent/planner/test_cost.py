"""Proposed-test feasibility (rule T1). Deterministic; does not change rollout dollars.

estimated_cost_usd   = arms x max(minimum media per arm, stated price per arm) + one-time fees
available_for_test   = budget left after the recommended rollout (unallocated_budget_usd)
fits_budget          = estimated_cost_usd <= available_for_test
Only computed when the question states a per-arm minimum or price; otherwise None.
fits_deadline is NOT computed here (result deadlines: unsupported, see planner notes).
"""
from __future__ import annotations


def test_feasibility(conditions: dict | None, unallocated: float, arms: int = 2) -> dict | None:
    cons = (conditions or {}).get("constraints", [])
    per_arm = [float(c["amount_usd"]) for c in cons
               if c.get("type") in ("test_min_media_per_arm", "test_price") and c.get("amount_usd") is not None]
    fees = [float(c["amount_usd"]) for c in cons
            if c.get("type") == "test_fee" and c.get("amount_usd") is not None]
    if not per_arm:
        return None
    cost = arms * max(per_arm) + sum(fees)
    return {"arms": arms, "media_per_arm_usd": max(per_arm), "one_time_fees_usd": sum(fees),
            "estimated_cost_usd": round(cost, 2), "available_for_test_usd": round(unallocated, 2),
            "fits_budget": cost <= unallocated + 1e-9,
            "shortfall_usd": round(max(0.0, cost - unallocated), 2)}
