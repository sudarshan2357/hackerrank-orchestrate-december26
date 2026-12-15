"""Unit tests for the planner rules R1-R4 on made-up data (no dataset, no LLM).

Run: python code/tests/test_planner_rules.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent.evidence.data import Data  # noqa: E402
from agent.evidence.metrics import ad_scope_metrics  # noqa: E402
from agent.planner.allocate import Context, allocate, evaluate, governing_limits  # noqa: E402

AS_OF = "2026-05-10"


def make(scopes, delivs, limits=()):
    """scopes: (sid, eligible, cap). delivs: (did, sid, ad, spend, outcomes, sec_num, sec_den)."""
    d = Data()
    for sid, el, cap, *region in scopes:
        s = {"scope_id": sid, "case_id": "case_x", "eligible": el, "max_spend_usd": cap,
             "region": region[0] if region else None}
        d.scopes[sid] = s
        d.scopes_by_case["case_x"].append(s)
    for did, sid, ad, spend, oc, num, den in delivs:
        d.ads[ad] = {"ad_id": ad, "ad_source": "campaign"}
        dl = {"delivery_id": did, "scope_id": sid, "ad_id": ad, "delivery_date": "2026-05-01", "spend_usd": spend}
        d.deliveries[did] = dl
        d.deliveries_by_scope[sid].append(dl)
        d.outcomes_by_delivery[did].append({"report_id": f"o_{did}", "delivery_id": did, "event": "ev",
                                            "stage": "outcome", "count": oc, "reported_on": "2026-05-05",
                                            "settles_on": None, "measurement_definition": None})
        d.secondary_by_delivery[did].append({"report_id": f"s_{did}", "delivery_id": did, "metric": "sec",
                                             "numerator": num, "denominator": den, "window_days": 7,
                                             "reported_on": "2026-05-05", "settles_on": None})
    for i, (sid, ad, cap, eff, rep, reason, *capacity) in enumerate(limits):
        d.limits_by_scope_ad[(sid, ad)].append({"limit_id": f"l{i}", "scope_id": sid, "ad_id": ad,
                                                "max_spend_usd": cap,
                                                "remaining_capacity": capacity[0] if capacity else None,
                                                "effective_on": eff, "reported_on": rep, "reason": reason})
    return d


def req(objective="cost_per_outcome", budget=100, value="", inc=""):
    return {"case_id": "case_x", "as_of": AS_OF, "budget_usd": str(budget), "objective": objective,
            "success_event": "ev", "secondary_metric": "sec", "secondary_operator": "<=",
            "secondary_limit_pct": "10", "outcome_value_usd": value, "incentive_cost_usd": inc}


LL = {"prov": {"status": "provisional", "indivisible": False},
      "cur": {"status": "current", "indivisible": False},
      "fut": {"status": "future", "indivisible": False},
      "excl": {"status": "exclusion", "indivisible": False},
      "block50": {"status": "current", "indivisible": True, "block_price_usd": 50},
      "block80": {"status": "current", "indivisible": True, "block_price_usd": 80},
      "terms9": {"status": "current", "indivisible": True, "block_price_usd": 60,
                 "value_per_outcome_usd": 9, "incentive_included": False}}


def run(d, r, ctx):
    m = ad_scope_metrics(d, r, {})
    c = evaluate(d, r, m, ctx)
    return allocate(d, r, c, ctx)


def test_r1_latest_current_beats_provisional_even_if_higher():
    d = make([("s1", 1, None)], [("d1", "s1", "a1", 50, 10, 0, 10)],
             [("s1", "a1", 30, "2026-05-01", "2026-05-01", "prov"),
              ("s1", "a1", 70, "2026-05-03", "2026-05-03", "cur"),
              ("s1", "a1", 20, "2026-05-08", "2026-05-08", "fut")])
    g = governing_limits(d, "s1", "a1", AS_OF, LL)
    assert g.cap == 70, g


def test_r1_not_yet_effective_and_exclusion():
    d = make([("s1", 1, None)], [("d1", "s1", "a1", 50, 10, 0, 10)],
             [("s1", "a1", 40, "2026-05-01", "2026-05-01", "cur"),
              ("s1", "a1", 10, "2026-05-20", "2026-05-09", "cur")])
    assert governing_limits(d, "s1", "a1", AS_OF, LL).cap == 40
    d2 = make([("s1", 1, None)], [("d1", "s1", "a1", 50, 10, 0, 10)],
              [("s1", "a1", 90, "2026-05-01", "2026-05-01", "excl")])
    assert governing_limits(d2, "s1", "a1", AS_OF, LL).cap == 0


def test_r2_single_block_best_projection_exact_price():
    # a1: 100 spend -> 20 outcomes; block 50 -> 10.  a2: 100 -> 15; block 80 -> 12 (more outcomes)
    d = make([("s1", 1, 100), ("s2", 1, 100)],
             [("d1", "s1", "a1", 100, 20, 0, 10), ("d2", "s2", "a2", 100, 15, 0, 10)],
             [("s1", "a1", 50, "2026-05-01", "2026-05-01", "block50"),
              ("s2", "a2", 80, "2026-05-01", "2026-05-01", "block80")])
    ctx = Context(LL, {"constraints": [{"type": "single_option", "count": 1, "quote": "q"}]})
    allocs, un = run(d, req("max_confirmed_outcomes", 100), ctx)
    assert allocs == [{"ad_variant_id": "a2", "scope": {"scope_id": "s2"}, "allocation_usd": 80}], allocs
    assert un == 20


def test_v2a_booking_options_limit_read_from_its_own_quote():
    # two blocks that both fit the budget; only booking_options states the limit
    d = make([("s1", 1, 100), ("s2", 1, 100)],
             [("d1", "s1", "a1", 100, 20, 0, 10), ("d2", "s2", "a2", 100, 15, 0, 10)],
             [("s1", "a1", 50, "2026-05-01", "2026-05-01", "block50"),
              ("s2", "a2", 80, "2026-05-01", "2026-05-01", "block80")])
    ctx = Context(LL, {"constraints": [{"type": "booking_options", "count": 1,
                                        "quote": "Book at most one complete block at its signed amount."}]})
    allocs, un = run(d, req("max_confirmed_outcomes", 200), ctx)
    assert [a["ad_variant_id"] for a in allocs] == ["a2"] and un == 120, allocs
    assert any("booking limit of 1 reached" in x.get("reason", "") for x in ctx.decisions), ctx.decisions


def test_v2a_option_description_count_is_not_a_limit():
    # "3" counts uninstalls inside an option description, not bookings: both blocks are booked
    d = make([("s1", 1, 100), ("s2", 1, 100)],
             [("d1", "s1", "a1", 100, 20, 0, 10), ("d2", "s2", "a2", 100, 15, 0, 10)],
             [("s1", "a1", 50, "2026-05-01", "2026-05-01", "block50"),
              ("s2", "a2", 80, "2026-05-01", "2026-05-01", "block80")])
    ctx = Context(LL, {"constraints": [{"type": "booking_options", "count": 3,
                                        "quote": "Seattle: spend $60 for 12 orders with 3 expected uninstalls."}]})
    allocs, un = run(d, req("max_confirmed_outcomes", 200), ctx)
    assert sorted(a["ad_variant_id"] for a in allocs) == ["a1", "a2"] and un == 70, allocs


def test_v2b_number_checked_against_its_own_quote():
    from agent.parse.own_quote import failing_values
    case = {"constraints": [
        {"type": "min_confirmed_outcomes", "count": 8, "quote": "Require at least 8 confirmed outcomes."},
        {"type": "spend_limit", "amount_usd": 40, "quote": "Keep a1 and a2 together under the shared cap."},
        {"type": "single_option", "count": 1, "quote": "Book only one option."},
        {"type": "secondary_limit", "percent": 12.000000000000002, "quote": "Stay at or below 12%."}]}
    # $40 appears elsewhere in the question but not in the spend_limit's own quote -> marked
    assert list(failing_values(case)) == [1], failing_values(case)


def test_v2b_planner_skips_a_marked_condition():
    # the min-outcomes condition says 8 but its quote has no 8: skipped, so cheaper a1 (4 outcomes) is funded
    d = make([("s1", 1, 40), ("s2", 1, 40)],
             [("d1", "s1", "a1", 20, 4, 0, 10), ("d2", "s2", "a2", 60, 9, 0, 10)])
    from agent.parse.own_quote import failing_values
    cons = {"constraints": [{"type": "min_confirmed_outcomes", "count": 8,
                             "quote": "Require enough confirmed outcomes."}]}
    ctx = Context(LL, cons)
    ctx.skipped_conditions = failing_values(cons)
    allocs, un = run(d, req(budget=100), ctx)
    assert [a["ad_variant_id"] for a in allocs] == ["a1", "a2"] and "R3" not in ctx.rules, allocs


def test_v2b_evaluator_marks_needs_review():
    import importlib.util   # load by path: code/main.py and code/evaluation/main.py share a module name
    spec = importlib.util.spec_from_file_location("evaluator_main", Path(__file__).resolve().parents[1] / "evaluation" / "main.py")
    em = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(em)
    assert em.needs_review({"values_not_in_own_quote": [[3, "outcome_value: amount_usd 42.0 not in its own quote"]]})
    assert em.needs_review({"uncovered_sentences": ["x"], "values_not_in_own_quote": []}) == []


def test_v2c_remaining_capacity_caps_spend_at_capacity_times_cpo():
    # a1: $50 bought 10 outcomes (CPO $5). Capacity 4 outcomes -> at most $20, below the $90 ad limit
    d = make([("s1", 1, 100)], [("d1", "s1", "a1", 50, 10, 0, 10)],
             [("s1", "a1", 90, "2026-05-01", "2026-05-01", "cur", 4)])
    ctx = Context(LL, None)
    allocs, un = run(d, req(budget=100), ctx)
    assert allocs == [{"ad_variant_id": "a1", "scope": {"scope_id": "s1"}, "allocation_usd": 20}] and un == 80, allocs
    assert "R6" in ctx.rules


def test_v2c_capacity_that_does_not_bind_changes_nothing():
    d = make([("s1", 1, 100)], [("d1", "s1", "a1", 50, 10, 0, 10)],
             [("s1", "a1", 90, "2026-05-01", "2026-05-01", "cur", 40)])   # 40 x $5 = $200 > $90
    ctx = Context(LL, None)
    allocs, un = run(d, req(budget=100), ctx)
    assert allocs[0]["allocation_usd"] == 90 and un == 10 and "R6" not in ctx.rules, allocs


def test_v2c_block_above_capacity_cap_not_booked():
    # block $50; CPO $5 and capacity 4 -> $20 cap: the block cannot be bought in part, so it is skipped
    d = make([("s1", 1, 100)], [("d1", "s1", "a1", 100, 20, 0, 10)],
             [("s1", "a1", 50, "2026-05-01", "2026-05-01", "block50", 4)])
    ctx = Context(LL, None)
    allocs, un = run(d, req("max_confirmed_outcomes", 100), ctx)
    assert allocs == [] and un == 100, allocs
    assert any("remaining capacity" in x.get("reason", "") for x in ctx.decisions), ctx.decisions


def test_v2c_zero_capacity_funds_nothing():
    d = make([("s1", 1, 100)], [("d1", "s1", "a1", 50, 10, 0, 10)],
             [("s1", "a1", 90, "2026-05-01", "2026-05-01", "cur", 0)])
    allocs, un = run(d, req(budget=100), Context(LL, None))
    assert allocs == [] and un == 100, allocs


def _two_markets():
    return make([("s1", 1, 50, "Greater London"), ("s2", 1, 50, "West Midlands")],
                [("d1", "s1", "a1", 20, 10, 0, 10), ("d2", "s2", "a2", 20, 10, 0, 10)])


def _restrict(quote, applies_to=None):
    return Context(LL, {"constraints": [{"type": "scope_restriction", "quote": quote, "applies_to": applies_to}]})


def test_v2d_named_market_narrows_funding():
    ctx = _restrict("Fund the rollout in Greater London only.", "Greater London")
    allocs, un = run(_two_markets(), req(budget=100), ctx)
    assert [a["scope"]["scope_id"] for a in allocs] == ["s1"] and un == 50 and "R7" in ctx.rules, allocs


def test_v2d_unmapped_partial_or_exclusion_flags_and_does_not_filter():
    for quote in ("Split the budget across the two approved markets.",   # names no scope
                  "Fund the London rollout first.",                      # "London" is only part of "Greater London"
                  "West Midlands is closed for this flight.",            # exclusion: not guessed
                  "We have run out of West Midlands pickup slots."):     # supply used up = exclusion
        ctx = _restrict(quote)
        allocs, un = run(_two_markets(), req(budget=100), ctx)
        assert sorted(a["scope"]["scope_id"] for a in allocs) == ["s1", "s2"] and un == 0, (quote, allocs)
        assert "R7" not in ctx.rules and any("scope restriction not mapped" in f for f in ctx.flags), (quote, ctx.flags)


def test_v2d_union_of_named_markets_keeps_both():
    # rollout names both markets; a separate test-slot sentence names one: both stay fundable
    ctx = Context(LL, {"constraints": [
        {"type": "scope_restriction", "quote": "Fund the rollout in Greater London and West Midlands."},
        {"type": "scope_restriction", "quote": "Assess a test slot in Greater London."}]})
    allocs, un = run(_two_markets(), req(budget=100), ctx)
    assert sorted(a["scope"]["scope_id"] for a in allocs) == ["s1", "s2"] and "R7" not in ctx.rules, allocs


def test_v2e_low_evidence_flagged_not_blocked():
    from main import low_evidence, low_evidence_note
    # a1 has 4 confirmed outcomes (cheapest), a2 has 12: both funded, only a1 flagged
    d = make([("s1", 1, 40), ("s2", 1, 60)],
             [("d1", "s1", "a1", 20, 4, 0, 10), ("d2", "s2", "a2", 60, 12, 0, 10)])
    r = req(budget=100)
    ctx = Context(LL, None)
    cands = evaluate(d, r, ad_scope_metrics(d, r, {}), ctx)
    allocs, un = allocate(d, r, cands, ctx)
    assert [a["allocation_usd"] for a in allocs] == [40, 60] and un == 0, allocs   # unchanged by the flag
    low = low_evidence(cands, allocs)
    assert low == [("a1", "s1", 4)], low
    note = low_evidence_note(low)
    assert "a1 in s1 has 4 confirmed outcomes" in note and "allocation unchanged" in note, note
    assert low_evidence_note([]) == ""


def test_r2_block_larger_than_budget_not_prorated():
    d = make([("s1", 1, 100)], [("d1", "s1", "a1", 100, 20, 0, 10)],
             [("s1", "a1", 80, "2026-05-01", "2026-05-01", "block80")])
    allocs, un = run(d, req("max_confirmed_outcomes", 70), Context(LL, None))
    assert allocs == [] and un == 70, allocs


def test_r3_min_confirmed_outcomes():
    d = make([("s1", 1, 40), ("s2", 1, 40)],
             [("d1", "s1", "a1", 20, 4, 0, 10), ("d2", "s2", "a2", 60, 9, 0, 10)])
    ctx = Context(LL, {"constraints": [{"type": "min_confirmed_outcomes", "count": 8, "quote": "q"}]})
    allocs, un = run(d, req(budget=100), ctx)   # a1 is cheaper (5 vs 6.67) but has only 4 outcomes
    assert [a["ad_variant_id"] for a in allocs] == ["a2"] and un == 60, allocs


def test_r4_value_from_terms_and_column_wins_with_flag():
    d = make([("s1", 1, 100)], [("d1", "s1", "a1", 120, 20, 0, 10)],
             [("s1", "a1", 60, "2026-05-01", "2026-05-01", "terms9")])
    ctx = Context(LL, None)
    allocs, _ = run(d, req("net_value", 100, value="", inc="1"), ctx)
    # projected = floor(60/120*20) = 10; net = 10*(9-1) - 60 = 20 > 0 -> book the block
    assert allocs == [{"ad_variant_id": "a1", "scope": {"scope_id": "s1"}, "allocation_usd": 60}], allocs
    ctx2 = Context(LL, None)
    allocs2, _ = run(d, req("net_value", 100, value="5", inc="1"), ctx2)
    # column 5 wins: net = 10*(5-1) - 60 = -20 -> not booked, and the disagreement is flagged
    assert allocs2 == [] and any("disagrees with column" in f for f in ctx2.flags), (allocs2, ctx2.flags)


def test_r4_text_value_after_as_of_not_used():
    d = make([("s1", 1, 100)], [("d1", "s1", "a1", 50, 10, 0, 10)])
    cons = {"constraints": [{"type": "outcome_value", "quote": "$22 per unit for a1", "ad_id": "a1",
                             "amount_usd": 22, "date": "2026-05-20"}]}
    ctx = Context(LL, cons)
    allocs, _ = run(d, req("net_value", 100), ctx)
    assert allocs == [] and any("after as_of" in f for f in ctx.flags), (allocs, ctx.flags)
    cons["constraints"][0]["date"] = "2026-05-01"
    allocs, _ = run(d, req("net_value", 100), Context(LL, cons))
    assert allocs and allocs[0]["ad_variant_id"] == "a1", allocs


def test_r5_shared_cap_latest_effective_amount():
    d = make([("s1", 1, 100), ("s2", 1, 100)],
             [("d1", "s1", "a1", 50, 10, 0, 10), ("d2", "s2", "a2", 60, 10, 0, 10)])
    cons = {"constraints": [
        {"type": "spend_limit", "quote": "The shared cap covers a1 and a2 together.".replace("a1", "ad_1").replace("a2", "ad_2")},
        {"type": "spend_limit", "quote": "was $150", "amount_usd": 150, "date": "2026-05-01"},
        {"type": "spend_limit", "quote": "is $90", "amount_usd": 90, "date": "2026-05-09"},
        {"type": "spend_limit", "quote": "will be $40", "amount_usd": 40, "date": "2026-05-20"}]}
    d.ads["ad_1"] = d.ads.pop("a1"); d.ads["ad_2"] = d.ads.pop("a2")
    for dl in d.deliveries.values():
        dl["ad_id"] = {"a1": "ad_1", "a2": "ad_2"}[dl["ad_id"]]
    ctx = Context(LL, cons)
    allocs, un = run(d, req(budget=200), ctx)
    assert sum(a["allocation_usd"] for a in allocs) == 90 and un == 110, allocs
    assert any("after as_of" in f for f in ctx.flags)


def test_fill_available_room_fills_each_scope_to_cap():
    # two approved markets, best ad per market; budget covers both caps -> both filled to cap
    d = make([("s1", 1, 40), ("s2", 1, 50)],
             [("d1", "s1", "a1", 20, 10, 0, 10), ("d2", "s2", "a2", 30, 10, 0, 10)])
    allocs, un = run(d, req(budget=120), Context(LL, None))
    assert {(a["scope"]["scope_id"], a["allocation_usd"]) for a in allocs} == {("s1", 40), ("s2", 50)}
    assert un == 30


def test_t1_test_cost_feasibility():
    from agent.planner.test_cost import test_feasibility
    cons = {"constraints": [{"type": "test_min_media_per_arm", "amount_usd": 27, "quote": "q"},
                            {"type": "test_fee", "amount_usd": 6, "quote": "q"}]}
    f = test_feasibility(cons, 50)
    assert f["estimated_cost_usd"] == 60 and f["fits_budget"] is False and f["shortfall_usd"] == 10, f
    assert test_feasibility({"constraints": []}, 50) is None


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    failed = 0
    for t in tests:
        try:
            t()
            print("ok  ", t.__name__)
        except AssertionError as e:
            failed += 1
            print("FAIL", t.__name__, e)
    print(f"{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
