"""Describe every media file the writer needs (cached per file). Writes media_descriptions.json."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from agent.evidence.data import DATASET, REPO, load, read_requests  # noqa: E402
from agent.writer.media import OUT, describe, media_for  # noqa: E402
from llm.client import LLMError, get_api_key  # noqa: E402


def main(plan_csv: str) -> None:
    D = load()
    R = read_requests(DATASET / "marketing_requests.csv")
    plans = {r["case_id"]: json.loads(r["allocations_json"]) for r in csv.DictReader(open(plan_csv, encoding="utf-8"))}
    files = sorted(media_for(D, R, plans))
    key = get_api_key()
    out = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    for i, f in enumerate(files, 1):
        if f in out and "error" not in out[f]:
            continue
        try:
            out[f] = describe(f, key)
        except LLMError as e:
            out[f] = {"error": str(e)[:200]}
        print(f"{i}/{len(files)} {f} {'ERROR' if 'error' in out[f] else 'ok'}", flush=True)
        OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"done: {sum('error' not in v for v in out.values())} described, {sum('error' in v for v in out.values())} errors")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(REPO / "output.csv"))
