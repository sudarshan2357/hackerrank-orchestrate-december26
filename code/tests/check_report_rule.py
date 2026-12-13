"""Check the report-selection rule with no case-specific logic.

1. Regression: on all 37 samples, every (delivery, event/metric) group with more
   than one row that the worked answer cites must resolve to the cited report.
2. Run the same rule over all 500 scored cases and list every group where the
   chosen report differs from the naive "latest reported_on <= as_of" rule.
"""
from __future__ import annotations

import csv
import json
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
from agent.evidence.definitions import load_labels  # noqa: E402
from agent.evidence.reports import select  # noqa: E402

DATA = CODE.parent / "dataset"
labels = load_labels()


def q(db, sql, args=()):
    con = sqlite3.connect(DATA / db)
    con.row_factory = sqlite3.Row
    return [dict(r) for r in con.execute(sql, args)]


def groups_for_case(case_id):
    out = []
    for sc in q("case_scopes.sqlite", "select scope_id from case_scopes where case_id=?", (case_id,)):
        for d in q("delivery_report.sqlite", "select delivery_id from delivery_report where scope_id=?", (sc["scope_id"],)):
            g = defaultdict(list)
            for r in q("outcome_reports.sqlite", "select * from outcome_reports where delivery_id=?", (d["delivery_id"],)):
                g[("outcome", r["event"])].append(r)
            for r in q("secondary_reports.sqlite", "select * from secondary_reports where delivery_id=?", (d["delivery_id"],)):
                g[("secondary", r["metric"])].append(r)
            out += [(d["delivery_id"], k, rows) for k, rows in g.items()]
    return out


def choose(kind, rows, as_of):
    keys = ("count",) if kind == "outcome" else ("numerator", "denominator")
    return select(rows, as_of, labels, value_keys=keys)


def naive(rows, as_of):
    vis = sorted((r for r in rows if r["reported_on"] <= as_of), key=lambda r: r["reported_on"])
    return vis[-1]["report_id"] if vis else None


def main():
    reqs = list(csv.DictReader(open(DATA / "sample_marketing_requests.csv", encoding="utf-8")))
    outs = {r["case_id"]: r for r in csv.DictReader(open(DATA / "sample_output.csv", encoding="utf-8"))}
    ok = bad = 0
    for rq in reqs:
        cited = {e["source_id"] for e in json.loads(outs[rq["case_id"]]["evidence_refs_json"])}
        for d, (kind, name), rows in groups_for_case(rq["case_id"]):
            if len(rows) < 2 or not any(r["report_id"] in cited for r in rows):
                continue
            s = choose(kind, rows, rq["as_of"])
            if s.report_id in cited:
                ok += 1
            else:
                bad += 1
                print("SAMPLE MISMATCH", rq["case_id"], d, name, "chose", s.report_id,
                      "cited", [r["report_id"] for r in rows if r["report_id"] in cited])
    print(f"samples: {ok} cited duplicate groups match, {bad} mismatch")

    diffs = 0
    for rq in csv.DictReader(open(DATA / "marketing_requests.csv", encoding="utf-8")):
        for d, (kind, name), rows in groups_for_case(rq["case_id"]):
            if kind == "outcome" and name != rq["success_event"]:
                continue
            if kind == "secondary" and name != rq["secondary_metric"]:
                continue
            s = choose(kind, rows, rq["as_of"])
            n = naive(rows, rq["as_of"])
            if s.report_id != n:
                diffs += 1
                print(f"{rq['case_id']} {d} {name}: naive={n} rule={s.report_id} "
                      f"status={s.status} value={s.value} label={s.label}")
    print("scored groups where the rule differs from naive latest:", diffs)


if __name__ == "__main__":
    main()
