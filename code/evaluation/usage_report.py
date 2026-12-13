"""Build code/evaluation/usage_report.md from code/cache/usage.jsonl.

Usage: python code/evaluation/usage_report.py --run-id <id> [--requests 500]

Sections:
  A. The final run (entries tagged with --run-id): live calls and cache hits, with the
     original tokens behind every cache hit (what the run actually relied on).
  B. Precomputed artifacts the run reads (definition labels, question constraints,
     ad-limit labels). Their calls predate run IDs, so they are counted as an UPPER
     BOUND: every logged call for those purposes, including superseded versions.
  C. Other development calls (probes, trials, other runs): reported, not attributed. Live
     calls made while building media descriptions appear here; their reuse in the final run is
     counted in A through cache hits with original tokens.
Cost: the free tier bills $0. A list-price estimate is printed only if PRICES is filled
with verified per-million-token prices.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG = HERE.parent / "cache" / "usage.jsonl"
ARTIFACT_PURPOSES = {"classify_measurement_definitions": "measurement-definition labels",
                     "parse_question_constraints": "question constraints (v2 + v3 reparse)",
                     "label_ad_limit_reasons": "ad-limit reason labels"}
PRICES: dict[str, tuple[float, float]] = {}   # model -> (USD per 1M input, per 1M output); unverified: empty


def _agg(entries):
    t = defaultdict(lambda: {"calls": 0, "ok": 0, "hits": 0, "in": 0, "out": 0, "orig_in": 0, "orig_out": 0})
    for e in entries:
        m = e.get("source_model") or e.get("model")
        a = t[m]
        if e.get("cached"):
            a["hits"] += 1
            a["orig_in"] += e.get("original_input_tokens", 0) or 0
            a["orig_out"] += e.get("original_output_tokens", 0) or 0
        else:
            a["calls"] += 1
            a["ok"] += e.get("status") == "ok"
            a["in"] += e.get("input_tokens", 0) or 0
            a["out"] += e.get("output_tokens", 0) or 0
    return t


def _cost(model, tin, tout):
    if model not in PRICES:
        return None
    pi, po = PRICES[model]
    return tin / 1e6 * pi + tout / 1e6 * po


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--requests", type=int, default=500)
    a = ap.parse_args()
    E = [json.loads(l) for l in LOG.read_text(encoding="utf-8").splitlines() if l.strip()]
    blocked = [e for e in E if str(e.get("status", "")).endswith("_blocked")]
    E = [e for e in E if not str(e.get("status", "")).endswith("_blocked")]   # never reached the API
    run = [e for e in E if e.get("run_id") == a.run_id]
    art = [e for e in E if e.get("purpose") in ARTIFACT_PURPOSES and not e.get("cached") and not e.get("run_id")]
    other = [e for e in E if not e.get("cached") and e.get("run_id") != a.run_id
             and not (e.get("purpose") in ARTIFACT_PURPOSES and not e.get("run_id"))]
    n = a.requests
    L = ["# Token usage and cost", "",
         f"Final run: `{a.run_id}`, {n} scored requests. Provider: Google Gemini API (free tier). "
         "Every model call goes through `code/llm/client.py` and is logged in `code/cache/usage.jsonl` "
         "(model, purpose, status, attempt, tokens; cache hits with the original tokens of the cached response).", ""]

    def table(title, agg, include_hits):
        L.extend([f"## {title}", "",
                  "| model | live calls (attempts) | ok | input tokens | output tokens |"
                  + (" cache hits | original input | original output |" if include_hits else ""),
                  "|---|---|---|---|---|" + ("---|---|---|" if include_hits else "")])
        T = {"calls": 0, "ok": 0, "in": 0, "out": 0, "hits": 0, "orig_in": 0, "orig_out": 0}
        for m, x in sorted(agg.items(), key=lambda kv: str(kv[0])):
            for k in T:
                T[k] += x[k]
            L.append(f"| {m} | {x['calls']} | {x['ok']} | {x['in']:,} | {x['out']:,} |"
                     + (f" {x['hits']} | {x['orig_in']:,} | {x['orig_out']:,} |" if include_hits else ""))
        L.append(f"| **total** | {T['calls']} | {T['ok']} | {T['in']:,} | {T['out']:,} |"
                 + (f" {T['hits']} | {T['orig_in']:,} | {T['orig_out']:,} |" if include_hits else ""))
        L.append("")
        return T

    TA = table("A. Final run (calls tagged with the run ID)", _agg(run), True)
    by_p = defaultdict(list)
    for e in art:
        by_p[e["purpose"]].append(e)
    L.extend(["## B. Precomputed artifacts read by the run (upper bound)", "",
              "| artifact | purpose | live calls | ok | input tokens | output tokens |", "|---|---|---|---|---|---|"])
    TB = {"calls": 0, "ok": 0, "in": 0, "out": 0}
    for p, es in by_p.items():
        x = {"calls": len(es), "ok": sum(e.get("status") == "ok" for e in es),
             "in": sum(e.get("input_tokens", 0) or 0 for e in es), "out": sum(e.get("output_tokens", 0) or 0 for e in es)}
        for k in TB:
            TB[k] += x[k]
        L.append(f"| {ARTIFACT_PURPOSES[p]} | {p} | {x['calls']} | {x['ok']} | {x['in']:,} | {x['out']:,} |")
    L.append(f"| **total** | | {TB['calls']} | {TB['ok']} | {TB['in']:,} | {TB['out']:,} |")
    L.extend(["", "All artifact calls used `gemini-3.5-flash-lite`. The 7 measurement-definition calls were made "
              "with another project's key before the key rule existed (see CLAUDE.md).", ""])
    TC = table("C. Other development calls (probes, trials, not attributed to the run)", _agg(other), False)

    tot_in = TA["in"] + TA["orig_in"] + TB["in"]
    tot_out = TA["out"] + TA["orig_out"] + TB["out"]
    calls = TA["calls"] + TB["calls"]
    L.extend(["## Totals attributed to the submission (A live + A cached originals + B)", "",
              f"- Model calls: {calls} live calls ({TA['calls']} in the final run, {TB['calls']} for artifacts), "
              f"plus {TA['hits']} cache hits reused.",
              f"- Input tokens: {tot_in:,}; output tokens: {tot_out:,}; total: {tot_in + tot_out:,}.",
              f"- Average per request ({n}): {(tot_in + tot_out) / n:,.0f} tokens "
              f"({tot_in / n:,.0f} input, {tot_out / n:,.0f} output).",
              "- Estimated cost: $0.00 billed (Gemini free tier); $0.00 per request.",
              "- List-price estimate: " + ("; ".join(f"{m}: ${_cost(m, tot_in, tot_out):.4f}" for m in PRICES)
                                           if PRICES else "not given, because no verified list price for the "
                                           "model was available when this report was built."),
              f"- Requests refused locally by the daily-call guard or cache-only mode (never sent): {len(blocked)}.",
              f"- Development calls outside the submission (section C): {TC['calls']} attempts, "
              f"{TC['in']:,} input and {TC['out']:,} output tokens.", ""])
    (HERE / "usage_report.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
    print("\n".join(L[-9:]))


if __name__ == "__main__":
    main()
