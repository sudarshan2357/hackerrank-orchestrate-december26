"""Allocation: deterministic, generic, no LLM calls (labels and parsed conditions are inputs).

Base rules (case_01 trace, CLAUDE.md data rule 5):
  - Only eligible client scopes of the case are fundable.
  - A candidate (ad, scope) needs a confirmed primary result and a confirmed secondary
    result that meets the limit. Pending or failing is not funded.
  - Candidates are ranked by the objective; budget goes greedily to the best, capped by
    the scope's max_spend_usd (shared by all ads in the scope), the governing ad limit
    and the budget left. Whole dollars (A6); leftover stays unallocated.

Parsed conditions whose numbers are not in their own quote are skipped (v2b, agent/parse/own_quote.py).

Rules added for conditions the samples do not cover (each tested in tests/test_planner_rules.py):
  R1 limits   Ad limits are chosen like reports: visible = effective_on and reported_on <= as_of;
              status future / not_approved are ignored; the latest "current" row governs, a
              "provisional" row only when no current row is visible; "exclusion" means cap 0;
              rows with status "other" still cap (conservative, as before).
  R2 blocks   A governing row marked indivisible is a block: fund exactly its price or nothing.
              If the question limits how many blocks/options may be booked (single_option /
              block_booking count, or a booking_options count whose own quote states the
              limit, e.g. "at most one" - v2a), book at most that many. Blocks are ranked on projected
              outcomes = floor(price / historical spend x historical outcomes).
  R3 minimum  "Require at least N confirmed outcomes": a candidate needs >= N confirmed outcomes.
  R4 values   Value per outcome: the CSV column wins; otherwise a current value_terms limit row
              for that ad and scope; otherwise a per-ad value stated in the question whose
              effective date is <= as_of. Disagreements with the column are flagged, not applied.
              The column incentive is subtracted unless the governing terms say it is included.
  R5 shared   A text spend limit naming two or more ads is a cap shared by those ads; its amount
              is the latest dated spend-limit amount in the question effective by as_of (amounts
              dated after as_of are ignored). There is no CSV column for it, so the text applies.
  R6 capacity A governing limit row's remaining_capacity is a cap in outcome units (v2c): spend
              may not exceed capacity x historical cost per outcome (spend / confirmed outcomes)
              for that ad and scope. It joins the other caps; a block priced above it is not booked.
              With no confirmed outcomes the cost per outcome is unknown and no capacity cap is set.
  R7 markets  Market restrictions in the question text only narrow funding (v2d). Each parsed
              scope_restriction (its quote and applies_to text) is matched to the case's scopes on
              region, country, platform or channel, as a whole phrase. Fundable = eligible scopes named by at least one mapped
              restriction. A restriction that names none of the case's scopes, names one only in
              part ("London" for "Greater London") or is phrased as an exclusion (including
              "has run out of", "sold out", "no ... left") is not mapped: it
              is not used and the case is flagged for review (no guessing).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from agent.evidence.data import Data
from agent.evidence.metrics import AdScope, secondary_value


def _num(x) -> float | None:
    if x is None:
        return None
    x = str(x).strip()
    return float(x) if x else None


@dataclass
class Context:
    limit_labels: dict = field(default_factory=dict)   # reason text -> label dict
    conditions: dict | None = None                     # parsed question constraints
    flags: list = field(default_factory=list)
    rules: set = field(default_factory=set)   # which rules changed something, for traces
    decisions: list = field(default_factory=list)  # trace only: what allocate() did per candidate
    skipped_conditions: dict = field(default_factory=dict)  # v2b: condition index -> parser-check reason

    def usable_conditions(self) -> dict | None:
        """The parsed conditions without those marked by the parser check (v2b)."""
        if not self.conditions or not self.skipped_conditions:
            return self.conditions
        return {**self.conditions, "constraints": [c for i, c in enumerate(self.conditions.get("constraints", []))
                                                    if i not in self.skipped_conditions]}


@dataclass
class Governing:
    cap: float | None = None
    block_price: float | None = None
    value_per_outcome: float | None = None
    incentive_included: bool | None = None
    capacity: float | None = None        # R6: remaining_capacity of the governing rows, outcome units
    used: list = field(default_factory=list)
    ignored: list = field(default_factory=list)


@dataclass
class Candidate:
    m: AdScope
    primary: float | None
    p_status: str
    secondary: float | None
    s_status: str
    meets: bool | None
    gov: Governing = field(default_factory=Governing)
    value_per_outcome: float | None = None
    projected: int | None = None
    excluded_by: str | None = None
    capacity_cap: float | None = None   # R6: capacity x cost per outcome, USD


# ---------- R1 limits ----------

def governing_limits(data: Data, scope_id: str, ad_id: str, as_of: str, labels: dict) -> Governing:
    g = Governing()
    rows = sorted(data.limits_by_scope_ad.get((scope_id, ad_id), []),
                  key=lambda r: (r["reported_on"], r["effective_on"], r["limit_id"]))
    pools = {"current": [], "provisional": [], "other": []}
    for r in rows:
        if r["effective_on"] > as_of or r["reported_on"] > as_of:
            g.ignored.append((r["limit_id"], "not visible or not effective at as_of"))
            continue
        lab = labels.get(r["reason"], {"status": "other"})
        st = lab.get("status", "other")
        if st in ("future", "not_approved"):
            g.ignored.append((r["limit_id"], f"status {st}"))
            continue
        if st == "exclusion":
            g.cap = 0.0
            g.used.append(r["limit_id"])
            return g
        pools.setdefault(st, []).append((r, lab))
    chosen = pools["current"][-1:] or pools["provisional"][-1:]
    chosen_pool = "current" if pools["current"] else "provisional"
    for pool in ("current", "provisional"):
        for r, lab in pools[pool]:
            if chosen and r is not chosen[0][0]:
                g.ignored.append((r["limit_id"],
                                  f"superseded by later {pool} {chosen[0][0]['limit_id']}" if pool == chosen_pool
                                  else f"provisional; current {chosen[0][0]['limit_id']} visible"))
    caps, capacities = [], []
    for r, lab in chosen + pools["other"]:
        g.used.append(r["limit_id"])
        if r["max_spend_usd"] is not None:
            caps.append(r["max_spend_usd"])
        if r.get("remaining_capacity") is not None:
            capacities.append(float(r["remaining_capacity"]))
    g.capacity = min(capacities) if capacities else None
    if chosen:
        r, lab = chosen[0]
        if lab.get("indivisible"):
            g.block_price = _num(lab.get("block_price_usd")) or r["max_spend_usd"]
        g.value_per_outcome = _num(lab.get("value_per_outcome_usd"))
        g.incentive_included = lab.get("incentive_included")
    g.cap = min(caps) if caps else None
    g.naive_cap = min([r["max_spend_usd"] for r in rows if r["effective_on"] <= as_of and r["reported_on"] <= as_of
                       and r["max_spend_usd"] is not None], default=None)
    return g


# ---------- conditions from the question ----------

def _cons(ctx: Context, *types: str) -> list[dict]:
    """Parsed conditions of these types; a condition marked by the parser check is skipped (v2b)."""
    cons = ctx.usable_conditions()
    if not cons:
        return []
    return [c for c in cons.get("constraints", []) if c.get("type") in types]


def min_confirmed(ctx: Context) -> int | None:
    vals = [int(c["count"]) for c in _cons(ctx, "min_confirmed_outcomes") if c.get("count")]
    return max(vals) if vals else None


_NUM_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
_LIMIT_RE = re.compile(r"\b(?:at most|only|no more than|up to)\s+(\d+|one|two|three|four|five|six)\b", re.I)


def _stated_limit(c: dict) -> int | None:
    """V2a: a booking_options count is a booking limit only when its own quote states the limit
    ("at most one", "only two", ...) with that same number. Option descriptions such as
    "... for 12 orders with 3 expected uninstalls" carry counts that are not limits."""
    if not c.get("count"):
        return None
    for m in _LIMIT_RE.finditer(c.get("quote") or ""):
        n = m.group(1).lower()
        if (int(n) if n.isdigit() else _NUM_WORDS[n]) == int(c["count"]):
            return int(c["count"])
    return None


def max_bookings(ctx: Context) -> int | None:
    vals = [int(c["count"]) for c in _cons(ctx, "single_option", "block_booking") if c.get("count")]
    vals += [n for n in map(_stated_limit, _cons(ctx, "booking_options")) if n is not None]
    return min(vals) if vals else None


def shared_caps(ctx: Context, as_of: str) -> list[tuple[set, float]]:
    """R5: [(ads, amount)] for shared caps stated in the question."""
    lims = _cons(ctx, "spend_limit")
    groups = [set(re.findall(r"\bad_\d+\b", c.get("quote", ""))) for c in lims]
    groups = [g for g in groups if len(g) >= 2]
    dated = [(c["date"], float(c["amount_usd"])) for c in lims
             if c.get("amount_usd") is not None and c.get("date")
             and re.fullmatch(r"\d{4}-\d{2}-\d{2}", c["date"])]
    for d, a in dated:
        if d > as_of:
            ctx.flags.append(f"shared cap ${a} effective {d} after as_of: not used")
    vis = sorted((d, a) for d, a in dated if d <= as_of)
    if not groups or not vis:
        return []
    ctx.rules.add("R5")
    return [(g, vis[-1][1]) for g in groups]


def text_values(ctx: Context, as_of: str) -> dict[str, float]:
    """Per-ad value per outcome stated in the question, effective by as_of (R4)."""
    out = {}
    for c in _cons(ctx, "outcome_value"):
        amt = _num(c.get("amount_usd"))
        if amt is None:
            continue
        ad = c.get("ad_id") or (re.findall(r"\bad_\d+\b", c.get("quote", "")) or [None])[0]
        if not ad:
            continue
        d = c.get("date")
        if d and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and d > as_of:
            ctx.flags.append(f"text value {amt} for {ad} effective {d} after as_of {as_of}: not used")
            continue
        out[ad] = amt
    return out


_SCOPE_FIELDS = ("region", "country", "platform", "channel")
# exclusions, including "supply used up" phrasing (sample case_23: "has run out of Los Angeles pickup slots")
_NEGATIVE = re.compile(r"\b(closed|exclude[sd]?|excluding|not eligible|cannot|can't|no longer|paused|except|"
                       r"outside|not (?:run|book|fund|approved)|run out|ran out|sold out|fully booked|"
                       r"unavailable|no \w+(?: \w+)? (?:left|available|remaining))\b", re.I)


def _norm_text(s) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[–—-]", " ", str(s or ""))).strip().lower()


def _phrase_in(phrase: str, text: str) -> bool:
    return bool(phrase) and re.search(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])", text) is not None


def map_restriction(c: dict, scopes: list[dict]) -> tuple[set | None, str | None]:
    """R7: (scope ids the restriction names, None) or (None, reason it cannot be mapped)."""
    text = _norm_text(f"{c.get('quote') or ''} {c.get('applies_to') or ''}")
    if _NEGATIVE.search(c.get("quote") or ""):
        return None, "phrased as an exclusion"
    named, partial = set(), set()
    for s in scopes:
        for f in _SCOPE_FIELDS:
            v = _norm_text(s.get(f))
            if len(v) < 3:
                continue
            if _phrase_in(v, text):
                named.add(s["scope_id"])
            elif any(len(w) >= 4 and _phrase_in(w, text) for w in v.split()):
                partial.add(s["scope_id"])
    if partial - named:
        return None, f"names {', '.join(sorted(partial - named))} only in part"
    if not named:
        return None, "names none of the case's scopes"
    return named, None


def market_filter(ctx: Context, scopes: list[dict]) -> set | None:
    """R7: allowed scope ids from mapped restrictions, or None when no restriction maps."""
    allowed = None
    for i, c in enumerate(_cons(ctx, "scope_restriction")):
        named, why = map_restriction(c, scopes)
        if named is None:
            ctx.flags.append(f"needs review: scope restriction not mapped ({why}): {c.get('quote', '')[:120]}")
            continue
        allowed = (allowed or set()) | named
    return allowed


# ---------- evaluation ----------

def evaluate(data: Data, req: dict, metrics: list[AdScope], ctx: Context | None = None) -> list[Candidate]:
    ctx = ctx or Context()
    col_v = _num(req.get("outcome_value_usd"))
    inc = _num(req.get("incentive_cost_usd")) or 0.0
    limit = float(req["secondary_limit_pct"])
    tv = text_values(ctx, req["as_of"]) if req["objective"] == "net_value" else {}
    out = []
    for m in metrics:
        gov = governing_limits(data, m.scope_id, m.ad_id, req["as_of"], ctx.limit_labels)
        if getattr(gov, "naive_cap", None) != gov.cap:
            ctx.rules.add("R1")
        if gov.block_price is not None:
            ctx.rules.add("R2")
        vpo, inc_here = col_v, inc
        if req["objective"] == "net_value":
            other = gov.value_per_outcome if gov.value_per_outcome is not None else tv.get(m.ad_id)
            if col_v is not None:
                if other is not None and abs(other - col_v) > 1e-9:
                    ctx.flags.append(f"{m.ad_id}@{m.scope_id}: value {other} disagrees with column "
                                     f"{col_v}; column used")
            else:
                vpo = other
                if other is not None:
                    ctx.rules.add("R4")
            if gov.value_per_outcome is not None and gov.incentive_included:
                inc_here = 0.0
        p, ps = _primary(m, req["objective"], vpo, inc_here)
        s, ss, ok = secondary_value(m, req["secondary_operator"], limit)
        c = Candidate(m, p, ps, s, ss, ok, gov, vpo)
        if gov.block_price is not None and m.outcomes is not None and m.spend_usd:
            c.projected = math.floor(gov.block_price / m.spend_usd * m.outcomes + 1e-9)
        c.capacity_cap = capacity_cap(gov.capacity, m)
        out.append(c)
    return out


def capacity_cap(capacity: float | None, m: AdScope) -> float | None:
    """R6: capacity (outcome units) x historical cost per outcome; None when either is unknown."""
    if capacity is None:
        return None
    if capacity <= 0:
        return 0.0
    if not m.outcomes or m.spend_usd is None:
        return None
    return capacity * m.spend_usd / m.outcomes


def _primary(m: AdScope, objective: str, vpo: float | None, inc: float) -> tuple[float | None, str]:
    from agent.evidence.metrics import primary_value
    return primary_value(m, objective, vpo, inc)


def _rank_key(c: Candidate, objective: str):
    m = c.m
    if c.gov.block_price is not None and c.projected is not None:
        price = c.gov.block_price
        if objective == "max_confirmed_outcomes":
            return (-c.projected,)
        if objective == "net_value":
            return (-(c.projected * ((c.value_per_outcome or 0.0)) - price),)
        return ((price / c.projected) if c.projected else math.inf,)
    if objective == "cost_per_outcome":
        return (c.primary,)
    if objective == "max_confirmed_outcomes":
        return (-(m.outcomes / m.spend_usd) if m.spend_usd else 0.0,)
    return (-(c.primary / m.spend_usd) if m.spend_usd else -c.primary,)


def _block_net(c: Candidate, inc: float) -> float:
    v = c.value_per_outcome or 0.0
    inc_here = 0.0 if c.gov.incentive_included else inc
    return c.projected * (v - inc_here) - c.gov.block_price


def allocate(data: Data, req: dict, cands: list[Candidate], ctx: Context | None = None) -> tuple[list[dict], float]:
    ctx = ctx or Context()
    budget = float(req["budget_usd"])
    scopes = data.scopes
    inc = _num(req.get("incentive_cost_usd")) or 0.0
    n_min = min_confirmed(ctx)
    n_book = max_bookings(ctx)
    allowed = market_filter(ctx, data.scopes_by_case.get(req["case_id"], []))
    fundable = []
    def skip(c, reason):  # trace only
        ctx.decisions.append({"ad_id": c.m.ad_id, "scope_id": c.m.scope_id, "funded": False, "reason": reason})

    for c in cands:
        if scopes[c.m.scope_id]["eligible"] != 1:
            skip(c, "ineligible scope (case_scopes.eligible != 1)")
            continue
        if allowed is not None and c.m.scope_id not in allowed:
            ctx.rules.add("R7")
            skip(c, "market not named by the question's scope restriction")
            continue
        if not (c.p_status == "confirmed" and c.primary is not None
                and c.s_status == "confirmed" and c.meets is True):
            skip(c, f"not fundable: primary {c.p_status} (value {c.primary}), secondary {c.s_status}, "
                    f"meets limit {c.meets}")
            continue
        if n_min is not None and (c.m.outcomes or 0) < n_min:
            c.excluded_by = f"fewer than {n_min} confirmed outcomes"
            ctx.rules.add("R3")
            skip(c, c.excluded_by)
            continue
        if c.gov.block_price is not None:
            if c.projected is None:
                skip(c, "block without a projection")
                continue
            if req["objective"] == "net_value":
                c.value_per_outcome = c.value_per_outcome
                if c.value_per_outcome is None or _block_net(c, inc) <= 0:
                    c.excluded_by = "block has no positive projected net value"
                    skip(c, c.excluded_by)
                    continue
        elif req["objective"] == "net_value" and c.primary <= 0:
            skip(c, f"net value {c.primary} <= 0")
            continue
        fundable.append(c)
    if req["objective"] == "net_value":
        # rank blocks on projected net value after the incentive
        key = lambda c: ((-_block_net(c, inc),) if c.gov.block_price is not None and c.projected is not None  # noqa: E731
                         else _rank_key(c, req["objective"]), c.m.scope_id, c.m.ad_id)
    else:
        key = lambda c: (_rank_key(c, req["objective"]), c.m.scope_id, c.m.ad_id)  # noqa: E731
    fundable.sort(key=key)

    shared = [[g, a] for g, a in shared_caps(ctx, req["as_of"])]
    scope_left: dict[str, float] = {}
    left = budget
    allocs = []
    blocks_booked = 0
    for rank, c in enumerate(fundable, 1):
        sid = c.m.scope_id
        if sid not in scope_left:
            cap = scopes[sid]["max_spend_usd"]
            scope_left[sid] = math.inf if cap is None else cap
        if c.gov.block_price is not None:
            if n_book is not None and blocks_booked >= n_book:
                skip(c, f"rank {rank}: booking limit of {n_book} reached")
                continue
            price = c.gov.block_price
            if c.capacity_cap is not None and price > c.capacity_cap + 1e-9:
                ctx.rules.add("R6")
                skip(c, f"rank {rank}: block price {price} exceeds remaining capacity cap {round(c.capacity_cap, 2)}")
                continue
            if price > left + 1e-9 or price > scope_left[sid] + 1e-9:
                skip(c, f"rank {rank}: block price {price} exceeds budget left {left} or scope cap left {scope_left[sid]}")
                continue
            amt = price
            blocks_booked += 1
            cap_trace = {"block_price": price, "budget_left": left, "scope_cap_left": scope_left[sid]}
        else:
            caps = [left, scope_left[sid]] + ([c.gov.cap] if c.gov.cap is not None else [])
            caps += [sh[1] for sh in shared if c.m.ad_id in sh[0]]
            if c.capacity_cap is not None:
                if c.capacity_cap < min(caps) - 1e-9:
                    ctx.rules.add("R6")
                caps.append(c.capacity_cap)
            amt = math.floor(min(caps) + 1e-9)
            cap_trace = {"budget_left": left, "scope_cap_left": scope_left[sid], "ad_limit": c.gov.cap,
                         "shared_caps_left": [sh[1] for sh in shared if c.m.ad_id in sh[0]],
                         "capacity_cap": None if c.capacity_cap is None else round(c.capacity_cap, 2)}
        cap_trace = {k: (None if v == math.inf else v) for k, v in cap_trace.items()}
        if amt <= 0:
            skip(c, f"rank {rank}: nothing left under caps {cap_trace}")
            continue
        ctx.decisions.append({"ad_id": c.m.ad_id, "scope_id": sid, "funded": True, "rank": rank,
                              "amount_usd": amt, "caps": cap_trace})
        allocs.append({"ad_variant_id": c.m.ad_id, "scope": {"scope_id": sid},
                       "allocation_usd": int(amt) if float(amt).is_integer() else amt})
        scope_left[sid] -= amt
        left -= amt
        for sh in shared:
            if c.m.ad_id in sh[0]:
                sh[1] -= amt
    total = sum(a["allocation_usd"] for a in allocs)
    return allocs, round(budget - total, 2)
