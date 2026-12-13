"""Label every distinct outcome measurement_definition once, with the LLM.

Labels:
  authoritative - a final, signed or reconciled count, or a plain description of
                  what the count measures: usable as the reported result.
  provisional   - preliminary or non-final: dashboard/export snapshots, rolling
                  or incomplete windows, reviews still open, placeholders.
  planning      - forecasts, targets, quotas or estimates: not an observed result.

The labels are written to code/evidence/definition_labels.json and reused by
code; nothing here is case-specific. Rows with no definition are not sent to
the LLM; see ASSUMPTION A1 in CLAUDE.md (they are treated as authoritative).
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from llm.client import generate_json, get_api_key  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
DATASET = REPO / "dataset"
LABELS_FILE = Path(__file__).resolve().parent / "definition_labels.json"
BATCH = 25
LABELS = ("authoritative", "provisional", "planning")

SYSTEM = (
    "You label measurement definitions attached to marketing outcome reports. "
    "Each report gives a count for an event on one ad delivery. Decide whether a "
    "count described by this definition should be trusted as the final reported "
    "result for that event."
)
INSTRUCTIONS = """Label each definition with exactly one of:
- "authoritative": the count is final, signed, reconciled or settled, OR the text simply
  describes what is being counted with no sign that the number is preliminary.
- "provisional": the count is not final: a dashboard or export snapshot, a rolling or
  incomplete window, a review still open, a placeholder, or text saying another report controls.
- "planning": the number is a forecast, target, quota, budget or estimate, not an observation.

Judge only the definition text and the event names it is used with. Give a short reason.
Return a JSON array with one object per input id.

Definitions:
"""
SCHEMA = {
    "type": "ARRAY",
    "items": {
        "type": "OBJECT",
        "properties": {
            "id": {"type": "STRING"},
            "label": {"type": "STRING", "enum": list(LABELS)},
            "reason": {"type": "STRING"},
        },
        "required": ["id", "label", "reason"],
    },
}


def def_id(text: str) -> str:
    return "def_" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def distinct_definitions() -> list[dict]:
    con = sqlite3.connect(DATASET / "outcome_reports.sqlite")
    rows = con.execute(
        "select measurement_definition, group_concat(distinct event) from outcome_reports "
        "where measurement_definition is not null group by 1 order by 1"
    ).fetchall()
    return [{"id": def_id(d), "definition": d, "events": ev.split(",")} for d, ev in rows]


def classify_all(api_key: str) -> dict[str, dict]:
    defs = distinct_definitions()
    out: dict[str, dict] = {}
    for i in range(0, len(defs), BATCH):
        chunk = defs[i : i + BATCH]
        listing = "\n".join(
            json.dumps({"id": d["id"], "definition": d["definition"], "events": d["events"]},
                       ensure_ascii=False)
            for d in chunk
        )
        result = generate_json(INSTRUCTIONS + listing, api_key=api_key, system=SYSTEM, schema=SCHEMA,
                               purpose="classify_measurement_definitions")
        by_id = {r["id"]: r for r in result if r.get("label") in LABELS}
        for d in chunk:
            r = by_id.get(d["id"])
            if r is None:
                raise RuntimeError(f"LLM returned no valid label for {d['id']}")
            out[d["definition"]] = {"id": d["id"], "label": r["label"], "reason": r["reason"]}
    LABELS_FILE.write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True),
                           encoding="utf-8", newline="\n")
    return out


def load_labels() -> dict[str, str]:
    data = json.loads(LABELS_FILE.read_text(encoding="utf-8"))
    return {k: v["label"] for k, v in data.items()}


if __name__ == "__main__":
    labels = classify_all(get_api_key())
    from collections import Counter
    print(len(labels), "definitions labelled:", dict(Counter(v["label"] for v in labels.values())))
