"""Per (ad, scope) primary and secondary metrics at the request's cutoff.

Deterministic. Uses evidence.reports.select for every (delivery, event/metric)
group, so the report rule lives in one place. Pending stays None, never 0.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from agent.evidence.data import Data
from agent.evidence.reports import select


@dataclass
class AdScope:
    ad_id: str
    scope_id: str
    delivery_ids: list[str]
    spend_usd: float
    outcomes: int | None            # None if any delivery's outcome is pending/unavailable
    outcome_status: str             # confirmed | pending | provisional | unavailable
    sec_num: int | None
    sec_den: int | None
    sec_status: str
    sec_window_days: list[int]
    report_ids: list[str] = field(default_factory=list)
    ignored: list[tuple[str, str]] = field(default_factory=list)
    settles_on: list[str] = field(default_factory=list)


def _combine(statuses: list[str]) -> str:
    for s in ("unavailable", "pending", "provisional"):
        if s in statuses:
            return s
    return "confirmed" if statuses else "unavailable"


def ad_scope_metrics(data: Data, req: dict, labels: dict[str, str],
                     skipped: list | None = None) -> list[AdScope]:
    """skipped (trace only): receives (delivery_id, reason) for every delivery left out."""
    as_of = req["as_of"]
    out: list[AdScope] = []
    for scope in data.scopes_by_case.get(req["case_id"], []):
        by_ad: dict[str, list[dict]] = {}
        for dl in data.deliveries_by_scope.get(scope["scope_id"], []):
            ad = data.ads.get(dl["ad_id"])
            if ad is None or ad["ad_source"] != "campaign" or dl["delivery_date"] > as_of:
                if skipped is not None:
                    skipped.append((dl["delivery_id"], "unknown ad" if ad is None else
                                    f"ad_source {ad['ad_source']}" if ad["ad_source"] != "campaign" else
                                    f"delivery_date {dl['delivery_date']} after as_of {as_of}"))
                continue
            by_ad.setdefault(dl["ad_id"], []).append(dl)
        for ad_id, dls in sorted(by_ad.items()):
            spend = 0.0
            counts, o_stat = [], []
            nums, dens, s_stat, windows = [], [], [], []
            refs, ignored, settles = [], [], []
            for dl in dls:
                spend += dl["spend_usd"]
                o_rows = [r for r in data.outcomes_by_delivery.get(dl["delivery_id"], [])
                          if r["event"] == req["success_event"] and r["stage"] == "outcome"]
                o = select(o_rows, as_of, labels, value_keys=("count",))
                o_stat.append(o.status)
                counts.append(o.value["count"] if o.value else None)
                if o.report_id:
                    refs.append(o.report_id)
                if o.settles_on:
                    settles.append(o.settles_on)
                ignored += o.ignored
                s_rows = [r for r in data.secondary_by_delivery.get(dl["delivery_id"], [])
                          if r["metric"] == req["secondary_metric"]]
                s = select(s_rows, as_of, labels, value_keys=("numerator", "denominator"))
                s_stat.append(s.status)
                nums.append(s.value["numerator"] if s.value else None)
                dens.append(s.value["denominator"] if s.value else None)
                if s.report_id:
                    refs.append(s.report_id)
                    windows += [r["window_days"] for r in s_rows if r["report_id"] == s.report_id]
                if s.settles_on:
                    settles.append(s.settles_on)
                ignored += s.ignored
            oc = _combine(o_stat)
            sc = _combine(s_stat)
            out.append(AdScope(
                ad_id=ad_id, scope_id=scope["scope_id"],
                delivery_ids=[dl["delivery_id"] for dl in dls], spend_usd=round(spend, 2),
                outcomes=sum(counts) if None not in counts else None, outcome_status=oc,
                sec_num=sum(nums) if None not in nums else None,
                sec_den=sum(dens) if None not in dens else None,
                sec_status=sc, sec_window_days=windows,
                report_ids=refs, ignored=ignored, settles_on=settles,
            ))
    return out


def primary_value(m: AdScope, objective: str, value_per_outcome: float | None,
                  incentive: float | None) -> tuple[float | None, str]:
    """Return (value, status) for the request's objective."""
    if m.outcome_status in ("pending", "unavailable") or m.outcomes is None:
        return None, m.outcome_status if m.outcome_status != "confirmed" else "unavailable"
    status = "confirmed" if m.outcome_status == "confirmed" else "partial_window"
    if objective == "cost_per_outcome":
        if m.outcomes == 0:
            return None, "unavailable"
        return round(m.spend_usd / m.outcomes, 2), status
    if objective == "max_confirmed_outcomes":
        return m.outcomes, status
    if objective == "net_value":
        if value_per_outcome is None:
            return None, "unavailable"
        v = m.outcomes * (value_per_outcome - (incentive or 0.0)) - m.spend_usd
        return round(v, 2), status
    raise ValueError(f"unknown objective {objective}")


def secondary_value(m: AdScope, operator: str, limit: float) -> tuple[float | None, str, bool | None]:
    if m.sec_status in ("pending", "unavailable") or m.sec_num is None or m.sec_den is None:
        st = m.sec_status if m.sec_status != "confirmed" else "unavailable"
        return None, st, None
    if m.sec_den == 0:
        return None, "unavailable", None
    raw = 100.0 * m.sec_num / m.sec_den
    ok = raw <= limit + 1e-9 if operator == "<=" else raw >= limit - 1e-9
    return round(raw, 2),("confirmed" if m.sec_status == "confirmed" else "partial_window"), ok
