#!/usr/bin/env bash
# Full submission run. Every model call is tagged with LLM_RUN_ID in code/cache/usage.jsonl.
# OUT sets the output file (default output.csv; v2 runs use OUT=output_v2.csv).
set -euo pipefail
cd "$(dirname "$0")/.."
export LLM_RUN_ID="${LLM_RUN_ID:-final-$(date -u +%Y%m%dT%H%M)}" LLM_DAILY_LIMIT="${LLM_DAILY_LIMIT:-480}" PYTHONIOENCODING=utf-8
OUT="${OUT:-output.csv}"
echo "run $LLM_RUN_ID -> $OUT"
LLM_CACHE_ONLY=1 python code/agent/evidence/definitions.py >/dev/null          # cache hits: definition labels
LLM_CACHE_ONLY=1 python code/agent/evidence/limit_labels.py >/dev/null         # cache hits: ad-limit labels
python code/agent/parse/own_quote.py                          # v2b: parser check (no model calls)
mkdir -p submission-stage
python code/main.py --out submission-stage/plan_for_media.csv  # deterministic plan (selects media)
LLM_CACHE_ONLY="${WRITER_CACHE_ONLY:-0}" python code/agent/writer/describe_all.py submission-stage/plan_for_media.csv
LLM_CACHE_ONLY="${WRITER_CACHE_ONLY:-0}" python code/main.py --writer llm --out "$OUT"
python code/tests/validate_output.py "$OUT"
python code/evaluation/main.py "$OUT"                         # flags + deterministic verdicts
python code/evaluation/judge.py "$OUT"                        # LLM judge on flagged cases
python code/evaluation/main.py "$OUT"                         # merge judge verdicts
python code/tracing/case_traces.py "$OUT"                     # per-case traces (no model calls)
python code/tests/score_samples.py | sed -n 2,3p
python code/tests/check_agent_isolation.py
python code/tests/test_planner_rules.py | tail -1
python code/tests/test_evaluator_missing_condition.py | tail -2   # v2f
python code/evaluation/usage_report.py --run-id "$LLM_RUN_ID"
