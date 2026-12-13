"""Re-parse, with the v3 schema, only the questions whose v2 typing was inconsistent.

Selection is by phrasing families found when cross-checking v2 (it only chooses
which questions to re-send; the LLM still does the typing). Results replace the
v2 entries for those cases in question_constraints.json, tagged "schema": "v3".
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CODE))
from agent.parse import questions as Q  # noqa: E402
from llm.client import LLMError, get_api_key  # noqa: E402

FAMILIES = [
    r"per arm|each arm|per-arm",
    r"complete block|block quote|reservation|fixed booking option|signed booking|one more \$\d+ block",
    r"Account note",
    r"audited rate|audit",
    r"contribution (terms|per qualifying)",
    r"at least \d+ confirmed outcomes",
    r"\bfee\b",
]


def targets() -> list[dict]:
    return [r for r in Q.all_requests() if any(re.search(p, r["question"], re.I) for p in FAMILIES)]


def main() -> None:
    key = get_api_key()
    parsed = json.loads(Q.OUT.read_text(encoding="utf-8"))
    tg = targets()
    print(f"re-parsing {len(tg)} questions with {Q.PROMPT_VERSION}", flush=True)
    for i in range(0, len(tg), Q.BATCH):
        chunk = tg[i:i + Q.BATCH]
        try:
            res = Q._call(chunk, key)
        except LLMError as e:
            print(f"batch {i // Q.BATCH + 1}: {e}", flush=True)
            res = None
        if res is None:
            res = []
            for r in chunk:
                try:
                    res += Q._call([r], key) or []
                except LLMError as e:
                    print(f"  {r['case_id']}: {e} (kept v2)", flush=True)
        for x in res:
            x["schema"] = Q.PROMPT_VERSION
            parsed[x["case_id"]] = x
        print(f"batch {i // Q.BATCH + 1}/{(len(tg) + Q.BATCH - 1) // Q.BATCH}", flush=True)
    Q.OUT.write_text(json.dumps(parsed, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    reqs = {r["case_id"]: r for r in Q.all_requests()}
    bad = {cid: c for cid, p in parsed.items() if any((c := Q.check(reqs[cid], p)).values())}
    Q.OUT.with_name("question_constraints_check.json").write_text(
        json.dumps(bad, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"done; {len(bad)} questions with check issues")


if __name__ == "__main__":
    main()
