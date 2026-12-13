"""Pick the report that counts for one (delivery, event) or (delivery, metric) at a cutoff.

Rule (verified on the 37 samples, see CLAUDE.md):
  1. Rows must match the requested event / metric name exactly.
  2. Only rows with reported_on <= as_of are visible.
  3. Drop rows whose definition is labelled "planning".
  4. Prefer the latest visible "authoritative" row; fall back to the latest
     "provisional" row only when no authoritative row is visible.
  5. A null count means pending (expected on settles_on), never zero.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Selected:
    status: str                 # confirmed | pending | provisional | unavailable
    report_id: str | None
    value: dict | None          # e.g. {"count": 12} or {"numerator": 1, "denominator": 25}
    label: str | None
    settles_on: str | None
    ignored: list[tuple[str, str]]  # (report_id, reason)


def _label(definition: str | None, labels: dict[str, str]) -> str:
    if definition is None:
        return "authoritative"  # ASSUMPTION A1
    return labels.get(definition, "unlabelled")


def select(rows: list[dict], as_of: str, labels: dict[str, str], *, value_keys: tuple[str, ...]) -> Selected:
    """rows: dicts with report_id, reported_on, settles_on, measurement_definition (optional)
    and the value_keys columns. All rows must already be for one delivery and one event/metric."""
    ignored: list[tuple[str, str]] = []
    pools: dict[str, list[dict]] = {"authoritative": [], "provisional": []}
    for r in sorted(rows, key=lambda r: (r["reported_on"], r["report_id"])):
        if r["reported_on"] > as_of:
            ignored.append((r["report_id"], f"reported_on {r['reported_on']} after as_of {as_of}"))
            continue
        lab = _label(r.get("measurement_definition"), labels)
        if lab == "planning":
            ignored.append((r["report_id"], "definition labelled planning"))
            continue
        if lab not in pools:
            raise ValueError(f"definition not labelled: {r.get('measurement_definition')!r}")
        pools[lab].append(r)

    for lab in ("authoritative", "provisional"):
        if pools[lab]:
            chosen = pools[lab][-1]
            for other in ("authoritative", "provisional"):
                for r in pools[other]:
                    if r is chosen:
                        continue
                    if other == lab:   # same label, older: replaced by the latest one
                        ignored.append((r["report_id"], f"superseded by later {lab} {chosen['report_id']}"))
                    else:              # provisional row while an authoritative row is visible
                        ignored.append((r["report_id"], f"provisional; authoritative {chosen['report_id']} visible"))
            value = {k: chosen[k] for k in value_keys}
            if chosen[value_keys[0]] is None:
                status = "pending"
            else:
                status = "confirmed" if lab == "authoritative" else "provisional"
            return Selected(status, chosen["report_id"], value, lab, chosen.get("settles_on"), ignored)
    return Selected("unavailable", None, None, None, None, ignored)
