@AGENTS.md

# Project guide: "Are the Campaigns Working?"

## Current state (2026-12-13, 15:00 IST; last commit 7848c96)
- **Final run:** `final-20261213b`. It produced root `output.csv` (git-ignored; copy in
  `submission-artifacts/output_final.csv`). Templated fallback: `submission-artifacts/output_fallback.csv`
  from run `fallback-20261213T0852`. Allocations are identical in both.
- **Results:** contract validator 0 problems; evaluator 344 PASS / 156 REVIEW (flagged) / 0 FAIL;
  judge 140 consistent / 16 concern (advisory: case_402 and case_404 checked by hand, judge wrong);
  samples 37/37; rule tests 10/10; isolation check OK; writer accepted 499/500 (case_195 templated).
- **Reproduce:** `LLM_RUN_ID=<new id> WRITER_CACHE_ONLY=1 bash code/run_final.sh`. It uses cached
  responses only for labels, media and writer, and live calls only for judge cache misses. The
  guard `LLM_DAILY_LIMIT` defaults to 480 per model per IST day. Then
  `python code/evaluation/usage_report.py --run-id <id>`. Fallback without LLM:
  `python code/main.py` (template writer).
- **Pipeline:** `agent/parse` (question constraints v2 + v3 reparse) → `agent/evidence`
  (report rule, LLM labels for definitions and ad-limit reasons) → `agent/planner/allocate.py`
  (base rule + R1 limit selection, R2 blocks/single option, R3 minimum outcomes, R4 value per outcome,
  R5 shared caps; `test_cost.py`) → `agent/writer` (facts, template, validated LLM writer, media) →
  `evaluation` (deterministic E1-E8 independent of the agent, LLM judge on flagged cases, usage
  report) → `tracing/case_traces.py` (one trace per case in `code/traces/cases/`, no model calls,
  asserts the traced allocation equals output.csv). The planner is frozen; it only appends
  trace records (`Context.decisions`, `ad_scope_metrics(skipped=...)`).
- **Quota:** `gemini-3.5-flash-lite` reached the 480 guard on 2026-12-13, so make no more calls
  with it today. The judge fell back to `gemini-3.1-flash-lite`.
- **Known limitations:** scope restrictions from question text not applied (column eligibility
  only); booking options defined in question text (case_293, case_442) unsupported; audited
  secondary denominator adjustment unverified; result deadlines / `fits_deadline` not computed;
  conditional test recommendation ("only if settled count is zero") not enforced; projections only for
  blocks; proposed-test costs only when per-arm prices were parsed (test slots asked in case_113,
  182, 446, 490, 592 may be missing); case_36/case_44 rationales do not explain ranking on projected
  contribution. The usage report counts artifact calls as an upper bound, because they were made
  before run IDs existed.
- **Packaged (2026-12-13, 15:17 IST):** `code.zip` (1.6 MB, 1003 entries incl. 500 case traces) at the repo root, built with `python -m zipfile` from
  `submission-stage/` (the contents of `code/` at the zip root, without pycache, trial traces or
  last_sample_score.json). Clean-room check: extracted plus dataset, then the README command
  (`ORCHESTRATE_GEMINI_KEY=unused-cache-only LLM_CACHE_ONLY=1 WRITER_CACHE_ONLY=1 LLM_RUN_ID=repro bash code/run_final.sh`)
  made 0 API calls and wrote a byte-identical output.csv. Secret scan: 0 hits. The usage report
  has a list-price estimate, with prices checked 2026-12-13.
- **Left:** export agent traces per `agent_trace_instructions.md`; chat_transcript.zip; final
  log.txt check; submission per `SUBMISSION.md`.

## Goal
For each of the 500 requests in `dataset/marketing_requests.csv`, produce one campaign plan
(which ads to fund, in which scope, for how many USD) that optimizes the client's primary
objective while meeting the secondary-metric limit, using only evidence available at `as_of`.
Write `output.csv` at the repo root with the exact 8-column header from `problem_statement.md`.
Also ship an evaluator (`evaluation/evaluation.md`, one verdict per scored case) and a usage
report (`evaluation/usage_report.md`) in `code.zip`.

## Hard rules
- `output.csv` is produced only by running the solution. Never edit, patch or post-process it
  by hand. If a row is wrong, fix the code and rerun.
- No case-specific logic (no `if case_id == ...`, no per-case constants). Rules must be generic
  and verified on the 37 samples.
- Never use data with `reported_on > as_of`.
- `sum(allocations) + unallocated_budget_usd == budget_usd`; `unallocated` is computed from
  rollout allocations only (test costs never reduce it).
- Fund only `eligible = 1` client scopes, within `case_scopes.max_spend_usd` and any
  applicable `ad_limits.max_spend_usd`.
- Pending means JSON `null`, a measured zero means `0`. Never turn pending into zero.
- JSON cells: compact, single-line arrays of objects; `[]` when empty. CSV: UTF-8, LF.
- LLM: Gemini Flash Lite on the free tier only (model pinned in `code/llm/client.py`).
  Zero cost: respect rate limits, cache every response on disk, batch about 5 requests per call.
- API key: read **only** from `ORCHESTRATE_GEMINI_KEY`, through `llm.client.get_api_key()`, and
  pass it explicitly (`generate_json(..., api_key=key)`). The client never reads the
  environment itself. **Never use `GEMINI_API_KEY`**: it belongs to another project. Never
  print, log or echo either key, or its length or prefix, and never write it to any file, trace
  or error message.
- Every model API call goes through `code/llm/client.py` (no ad-hoc curl or PowerShell calls),
  so it is recorded in `code/cache/usage.jsonl` with model, purpose, status, attempt and
  input/output tokens, including failed attempts and retries; cache hits are recorded as
  `cached: true` with 0 tokens. `evaluation/usage_report.md` is built from this log.
- Log every user turn in `log.txt` (format in AGENTS.md). log.txt, traces, zips and the
  root `output.csv` stay out of git.

## Verified data rules
Each was checked against the 37 worked samples (`code/tests/check_report_rule.py`) unless noted.
1. Join path: `case_id` → `case_scopes.scope_id` → `delivery_report` (by `scope_id`) →
   `delivery_id` → `outcome_reports` / `secondary_reports` / `ab_tests` /
   `video_segment_metrics`; `ad_id` → `ads`; `campaign_id` → brief.
2. Outcome rows must match the request's `success_event` exactly; secondary rows must match
   `secondary_metric` exactly. Funnel rows (`stage = funnel`) are not outcomes; installs
   serve as secondary denominators.
3. Report selection per (delivery, event/metric): visible = `reported_on <= as_of`; drop
   definitions labelled `planning`; take the latest visible `authoritative` row; use the
   latest `provisional` row only if no authoritative row is visible. Matches all 61 cited
   duplicate groups in the samples; in the scored set it changes 2 groups (case_164,
   case_323: a later "Operational dashboard export" must not override signed counts).
4. A null count/numerator always comes with `settles_on`: status `pending` until it settles.
   No non-null count has `settles_on`.
5. case_01 trace: CPO = `spend_usd / outcome count`; secondary rate =
   `numerator / denominator × 100`; a scope's allocation is capped by the tighter of
   `case_scopes.max_spend_usd` and a visible `ad_limits.max_spend_usd` for that ad and scope;
   an ad that fails the secondary limit or whose secondary result is pending is not funded;
   leftover budget stays unallocated.
6. Measurement definitions are labelled once by the LLM (`code/evidence/definitions.py` →
   `code/evidence/definition_labels.json`): 166 distinct, 106 authoritative,
   26 provisional, 34 planning (all 34 are `planning_deck_credited_outcomes`).
7. Media: 88 files, 28 MP4s, all under 4 MB, so they can be sent inline to Gemini
   (no ffmpeg on this machine).

## Models the key can call (checked 2026-12-13, `code/llm/probe_models.py` → `model_probe.json`)
Callable: `gemini-3.5-flash-lite` (pinned), `gemini-3.1-flash-lite` (fallback),
`gemini-3.1-flash-lite-preview`, `gemini-flash-lite-latest`. Not callable: `gemini-2.5-flash-lite`
(404, retired), `-image` (429, no free quota), `-tts` (no JSON mode). Each cache file and
each usage.jsonl entry records the model that produced the response; cache hits log the
original token counts (`original_input_tokens` / `original_output_tokens`) so the usage
report can count what the final run actually relied on.

## Review rules from the user (2026-12-13)
- The evaluator recomputes budget, caps, secondary limit and date cutoff from raw data and
  must not import planner code.
- Describe media only where it can affect a case, starting with what the samples need.
- For every sample mismatch, name the general rule being changed and why.

## Call history note
On 2026-12-13 about 12:50–12:53 IST, 1 `models.list` call and 7 classification calls
(`gemini-3.5-flash-lite`, 12,511 input and 8,714 output tokens) were made with the other
project's `GEMINI_API_KEY`, before this rule existed. Their outputs are cached and reused.
They are recorded in `usage.jsonl`, with the `models.list` entry marked as backfilled.

## Assumptions (not yet verified; test before relying on them)
- **A1** Rows with no `measurement_definition` are authoritative (true for every sample row used).
- **A2** `ad_limits.remaining_capacity` is a fulfilment cap in outcome units (for example
  orders) that limits spend to roughly `capacity × CPO`. Unverified: case_01's cap of 12
  does not bind.
- **A3** `ad_limits` rows apply only when `effective_on <= as_of` and `reported_on <= as_of`.
- **A4** Secondary `window_days` shorter than the metric's nominal window means
  `partial_window` status.
- **A5** A result that settles after `decision_deadline` cannot change today's booking
  (case_01 wording), but how it affects allocation in other objectives is untested.
- **A6** Allocation amounts follow the samples' precision (whole dollars in case_01).
  Check every sample before fixing a rounding rule.

## Code vs LLM
**Deterministic code (must be reproducible and testable):** data loading and joins, cutoff
filtering, report selection, metric calculations (CPO, rates, net value), eligibility and caps,
budget allocation and reconciliation, A/B arm aggregation and numbers, test cost/timing
arithmetic, JSON/CSV writing and contract validation, scoring against the samples, and the
deterministic part of the evaluator.

**LLM (Gemini Flash Lite, cached):** one-time labels for measurement definitions; parsing
free-text request details the CSV columns don't carry (per-unit values, test prices, dates,
what the question asks for); describing media (scene, timestamps, image details, copy);
writing creative recommendations, proposed-test designs, comparison findings and rationale
from numbers the code has already computed; and the qualitative LLM-judge part of the
evaluator. The LLM never chooses allocation amounts or computes metrics.
