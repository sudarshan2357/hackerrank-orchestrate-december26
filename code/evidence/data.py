"""Load the kickoff dataset into memory with the indexes the planner needs.

All tables are small (a few thousand rows), so everything is read once.
Nothing here filters by date: cutoff filtering happens where evidence is used.
"""
from __future__ import annotations

import csv
import sqlite3
from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATASET = REPO / "dataset"


def _rows(db: str, table: str) -> list[dict]:
    con = sqlite3.connect(DATASET / db)
    con.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in con.execute(f"select * from {table}")]
    finally:
        con.close()


def read_requests(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@dataclass
class Data:
    scopes: dict[str, dict] = field(default_factory=dict)
    scopes_by_case: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))
    ads: dict[str, dict] = field(default_factory=dict)
    deliveries: dict[str, dict] = field(default_factory=dict)
    deliveries_by_scope: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))
    outcomes_by_delivery: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))
    secondary_by_delivery: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))
    limits_by_scope_ad: dict[tuple[str, str], list[dict]] = field(default_factory=lambda: defaultdict(list))
    ab_by_delivery: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))
    ab_by_comparison: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))
    segments_by_delivery: dict[str, list[dict]] = field(default_factory=lambda: defaultdict(list))


@lru_cache(maxsize=1)
def load() -> Data:
    d = Data()
    for s in _rows("case_scopes.sqlite", "case_scopes"):
        d.scopes[s["scope_id"]] = s
        if s["case_id"]:
            d.scopes_by_case[s["case_id"]].append(s)
    for a in _rows("ads.sqlite", "ads"):
        d.ads[a["ad_id"]] = a
    for r in _rows("delivery_report.sqlite", "delivery_report"):
        d.deliveries[r["delivery_id"]] = r
        d.deliveries_by_scope[r["scope_id"]].append(r)
    for r in _rows("outcome_reports.sqlite", "outcome_reports"):
        d.outcomes_by_delivery[r["delivery_id"]].append(r)
    for r in _rows("secondary_reports.sqlite", "secondary_reports"):
        d.secondary_by_delivery[r["delivery_id"]].append(r)
    for r in _rows("ad_limits.sqlite", "ad_limits"):
        d.limits_by_scope_ad[(r["scope_id"], r["ad_id"])].append(r)
    for r in _rows("ab_tests.sqlite", "ab_tests"):
        d.ab_by_delivery[r["delivery_id"]].append(r)
        d.ab_by_comparison[r["comparison_id"]].append(r)
    for r in _rows("video_segment_metrics.sqlite", "video_segment_metrics"):
        d.segments_by_delivery[r["delivery_id"]].append(r)
    return d
