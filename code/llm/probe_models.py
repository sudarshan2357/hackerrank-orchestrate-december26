"""Check which Flash Lite models ORCHESTRATE_GEMINI_KEY can actually call.

Lists models, then sends one tiny JSON request to each flash-lite candidate.
Every call goes through llm.client and is logged in usage.jsonl. Writes the
result to code/llm/model_probe.json. Never prints the key.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from llm import client  # noqa: E402

OUT = Path(__file__).with_name("model_probe.json")


def main() -> None:
    key = client.get_api_key()
    names = client.list_models(api_key=key, purpose="probe_models_list")
    candidates = sorted(n.split("/", 1)[1] for n in names if "flash-lite" in n)
    results = {}
    for m in candidates:
        try:
            # Unique prompt per probe run so a cached answer never stands in for a live check.
            out = client.generate_json(
                f'Return {{"ok": true}}. probe {int(time.time())}',
                api_key=key, model=m, purpose="probe_model_callable",
            )
            results[m] = {"callable": True, "reply": out}
        except client.LLMError as e:
            results[m] = {"callable": False, "error": str(e)[:200]}
    OUT.write_text(json.dumps({"checked_ts": time.time(), "listed_flash_lite": candidates,
                               "results": results}, indent=1), encoding="utf-8", newline="\n")
    for m, r in results.items():
        print(m, "callable" if r["callable"] else "NOT callable: " + r["error"][:120])


if __name__ == "__main__":
    main()
