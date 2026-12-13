"""Label every distinct ad_limits.reason once with the LLM (like definitions.py).

kind:
  current      - signed / approved / current clearance or ceiling for this booking
  provisional  - earlier or provisional limit that a signed/updated one supersedes
  future       - next window / next release / next cycle: not for the current booking
  not_approved - terms or limits explicitly not approved for the current booking
  block        - an indivisible booking: fund exactly the quoted amount or nothing
  value_terms  - signed value/contribution per qualifying outcome for this booking
  exclusion    - the ad must not run here (e.g. it names another market)
  other        - none of the above (kept, never silently applied)
Numbers come back only if the text states them; code checks they occur in the text.
Output: code/agent/evidence/limit_labels.json keyed by the exact reason text.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from agent.evidence.data import _rows  # noqa: E402
from llm.client import generate_json, get_api_key  # noqa: E402

OUT = Path(__file__).with_name("limit_labels.json")
BATCH = 10
KINDS = ["current", "provisional", "future", "not_approved", "exclusion", "other"]

SYSTEM = ("You label the reason text attached to an ad spend-limit record. Decide what the "
          "record means for the booking being decided now. Copy numbers exactly; never invent.")
PROMPT = """[v2] For each reason, return id, status, indivisible, and when the text states them:
value_per_outcome_usd (contribution per qualifying outcome), incentive_included (true if the
value is already after the per-outcome incentive, false if before), block_price_usd, and a short note.
status (does this record govern the booking being decided now?):
- current: signed, approved, updated or current clearance/ceiling/capacity/terms. A signed
  booking or quote "for the next flight" or "for this booking" IS the booking being decided: current.
- provisional: earlier or provisional limit/quote that a signed or updated record supersedes
- future: applies only after the current booking closes (next cycle, next allocation window,
  next release, a revision not approved yet for the current booking)
- not_approved: explicitly not approved for the current booking
- exclusion: the ad must not run in this scope
- other: anything else (creative or trafficking notes, cross-checks)
indivisible: true only if the text says the amount is a full/indivisible block (fund exactly
that amount or nothing).

Reasons:
{items}
"""
SCHEMA = {"type": "ARRAY", "items": {"type": "OBJECT", "properties": {
    "id": {"type": "STRING"}, "status": {"type": "STRING", "enum": KINDS},
    "indivisible": {"type": "BOOLEAN"},
    "value_per_outcome_usd": {"type": "NUMBER", "nullable": True},
    "incentive_included": {"type": "BOOLEAN", "nullable": True},
    "block_price_usd": {"type": "NUMBER", "nullable": True},
    "note": {"type": "STRING", "nullable": True}},
    "required": ["id", "status", "indivisible"]}}


def _nums(t: str) -> set[float]:
    return {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", t)}


def label_all(api_key: str) -> dict[str, dict]:
    reasons = sorted({r["reason"] for r in _rows("ad_limits.sqlite", "ad_limits")})
    out = {}
    for i in range(0, len(reasons), BATCH):
        chunk = reasons[i:i + BATCH]
        ids = {f"r{i + j}": t for j, t in enumerate(chunk)}
        items = "\n".join(json.dumps({"id": k, "reason": t}, ensure_ascii=False) for k, t in ids.items())

        def ok(res, ids=ids):
            return isinstance(res, list) and {x.get("id") for x in res} >= set(ids)
        res = generate_json(PROMPT.format(items=items), api_key=api_key, system=SYSTEM, schema=SCHEMA,
                            purpose="label_ad_limit_reasons", validate=ok, max_output_tokens=8192)
        for x in res:
            t = ids.get(x["id"])
            if t is None:
                continue
            for f in ("value_per_outcome_usd", "block_price_usd"):
                if x.get(f) is not None and float(x[f]) not in _nums(t):
                    x.setdefault("flags", []).append(f"{f} {x[f]} not in text: dropped")
                    x[f] = None
            out[t] = x
        print(f"batch {i // BATCH + 1}/{(len(reasons) + BATCH - 1) // BATCH}", flush=True)
    return out


def load_limit_labels() -> dict[str, dict]:
    return json.loads(OUT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    labels = label_all(get_api_key())
    OUT.write_text(json.dumps(labels, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    from collections import Counter
    print(len(labels), dict(Counter((v["status"], v["indivisible"]) for v in labels.values())))
