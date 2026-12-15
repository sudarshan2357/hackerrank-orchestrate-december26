# Campaign plan agent: "Are the campaigns working?"

For each request in `dataset/marketing_requests.csv`, the agent writes one campaign plan:
which ads to fund, in which scope, and for how many USD. It also writes the decision
metrics, creative recommendations, comparisons, evidence references and a rationale, as
the 8 columns of `output.csv`. It uses only evidence reported on or before the request's
`as_of`.

## v2 (branch `v2`)

The submitted state is tag `v1.0`. Branch `v2` adds six changes, each with tests. Every
change is described in [`V2_CHANGES.md`](../V2_CHANGES.md): the old behaviour, the new
behaviour, the rule in plain words, and how many of the 500 plans moved.

- a) Booking limits stated under `booking_options` ("at most one complete block") are read.
- b) Each extracted number must appear in its own quote. A failing condition is skipped by
  the planner and listed as needs-review by the evaluator.
- c) `ad_limits.remaining_capacity` caps spend at capacity × cost per outcome (rule R6).
- d) Market restrictions in the question text narrow funding when they map to scope fields,
  and are flagged for review when they do not (rule R7).
- e) Funded pairs with fewer than 10 confirmed outcomes are flagged in `decision_metrics_json`
  and the rationale. Allocations do not change.
- f) Evaluator check E9 notices a text-only condition missing from the parse. Covered by
  `tests/test_evaluator_missing_condition.py`.

Result: 0 of 500 plans move. Samples 37/37, evaluator PASS 340 / REVIEW 160 / FAIL 0
(v1: 344 / 156 / 0). A v2 run writes `output_v2.csv`, which is git-ignored, and leaves the v1
`output.csv` in place:
`OUT=output_v2.csv ORCHESTRATE_GEMINI_KEY=unused-cache-only LLM_CACHE_ONLY=1 WRITER_CACHE_ONLY=1 LLM_RUN_ID=v2 bash code/run_final.sh`.

A static results viewer for the 500 cases is in [`demo/`](../demo/README.md) (no backend, no
keys, no model calls). It covers funded ads, why other options were not funded, rejected
evidence, a guided walk-through of case_01, and v1 against v2.

## Layout

The contents of `code.zip` belong in a folder named `code/` at the root of the challenge
checkout, next to `dataset/`:

```text
<checkout>/
├── dataset/            kickoff inputs (not shipped in code.zip)
├── output.csv          written by the run
└── code/               ← contents of code.zip
    ├── README.md
    ├── requirements.txt
    ├── run_final.sh    the full submission run
    ├── main.py         planner + writer entry point → ../output.csv
    ├── agent/          parse/ evidence/ planner/ writer/
    ├── llm/client.py   the only place a model is called (cache, usage log, guards)
    ├── cache/          cached model responses (llm/*.json) and usage.jsonl
    ├── evaluation/     evaluator, LLM judge, evaluation.md, usage_report.md
    ├── tests/          contract validator, sample scorer, rule tests, isolation check
    ├── tracing/        per-case trace builder (no model calls)
    └── traces/         per-case traces of the scored run (traces/cases/)
```

Every path is resolved from `code/`: the dataset at `../dataset`, the output at `../output.csv`.

## Setup

- Python 3.10 or newer. The code uses only the standard library (`requirements.txt` lists
  no packages), so there is nothing to install.
- Bash, for `run_final.sh` (Git Bash on Windows works).
- A Gemini API key is needed only for live model calls, which this reproduction does not
  make. The client reads it only from `ORCHESTRATE_GEMINI_KEY`.

```bash
mkdir my-checkout && cd my-checkout
cp -r /path/to/kickoff/dataset .            # the supplied kickoff inputs
mkdir code && cd code && unzip /path/to/code.zip && cd ..
```

## Reproduce `output.csv` (one command, no API calls)

From the checkout root:

```bash
ORCHESTRATE_GEMINI_KEY=unused-cache-only LLM_CACHE_ONLY=1 WRITER_CACHE_ONLY=1 LLM_RUN_ID=repro bash code/run_final.sh
```

- `LLM_CACHE_ONLY=1` and `WRITER_CACHE_ONLY=1` let every model request in the run (labels,
  media descriptions, writer and judge) answer only from `code/cache/llm/`. A cache miss
  is refused locally and logged as `cache_miss_blocked`, and nothing is sent.
- `ORCHESTRATE_GEMINI_KEY` has to be set to some value, because the scripts look up the key
  before they know every answer will come from the cache. A placeholder works, and because
  it is not a real key, no live request could succeed anyway.
- The run writes `output.csv` at the checkout root. It also writes `submission-stage/plan_for_media.csv`
  (an intermediate plan), the traces in `code/traces/`, `code/evaluation/evaluation.md`
  and a usage report for the run ID `repro`. In that report, section A shows 0 live calls.
- Check: `sha256sum output.csv` matches the submitted file.

Without any LLM, `python code/main.py` writes a fallback `output.csv` with templated text.
Its allocations are identical, and only the text columns differ.

The submitted file came from run `final-20261213b`, the same script with live calls allowed
for judge cache misses: `LLM_RUN_ID=final-20261213b WRITER_CACHE_ONLY=1 bash code/run_final.sh`.

## Pipeline

1. **Parse** (`agent/parse`). The LLM reads each question once and returns its constraints
   in structured form: per-unit values, booking blocks or single-option bookings, minimum
   outcome counts and test prices. The result is stored in `question_constraints.json`,
   with a coverage check and a targeted re-parse (v3).
2. **Evidence** (`agent/evidence`). Joins case → scopes → deliveries → outcome / secondary
   reports / A/B arms. It keeps only rows with `reported_on <= as_of` and drops planning
   definitions. For each delivery and event it takes the latest authoritative row, or the
   latest provisional row if no authoritative row is visible. A null count stays pending
   and is never treated as 0. Measurement definitions and ad-limit reasons were labelled once
   by the LLM and are stored in `definition_labels.json` and `limit_labels.json`.
3. **Planner** (`agent/planner/allocate.py`, deterministic). It ranks eligible (ad, scope)
   pairs on the client's primary objective. It drops pairs that fail the secondary limit or
   whose secondary result is pending, and caps spend by the tighter of the scope cap and any
   visible ad limit. Rules R1–R5 cover limit selection, blocks and single-option bookings,
   minimum outcomes, value per outcome and shared caps. Leftover budget stays unallocated.
   `test_cost.py` prices any proposed test against the leftover budget.
4. **Writer** (`agent/writer`). Code builds a facts bundle for each case: the plan, metrics,
   completed A/B arms, test feasibility and media descriptions. The LLM turns it into the
   rationale, creative recommendations and comparison findings, 5 cases per call. Every ID,
   number and timestamp in the text is validated against the facts. A case that fails gets
   one retry, then templated text (in the final run 499/500 were accepted; case_195 is
   templated). The writer cannot change allocations, and the code asserts this.
5. **Evaluation** (`evaluation/`). See below.

The LLM never chooses allocation amounts or computes metrics.

## How comparison results are used

`agent/writer/facts.py: completed_comparisons` finds A/B tests whose arm deliveries are in
the case's scopes. A test is used only if all its rows were reported by `as_of`. For each
arm the code pools spend, outcomes and secondary numerator/denominator over the arm's
deliveries, computes cost per outcome and the secondary rate, checks the rate against the
client's limit and marks arms with pending results. These results go into
`comparisons_json` as `status: "analyzed"` entries with the recorded comparison ID, the arms,
what was varied and what was held fixed. The writer phrases the finding from those
numbers, and the validator rejects any number it did not receive.

Comparison results **do not move the allocation**. The planner funds (ad, scope) pairs on
their own delivery evidence, and a completed test is reported as evidence for the creative
recommendation. When the question asks for a test, a `status: "proposed"` entry gives the
two arms, the element varied, what is held fixed and a decision rule. If the question gave
per-arm prices, the entry also has the estimated cost, the budget left for it and whether
it fits.

## How the evaluator reviews decisions

`evaluation/main.py` is deterministic and does not depend on the agent. It reads the raw
SQLite files and imports nothing from `code/agent`
(`tests/check_agent_isolation.py` checks this). For each case it recomputes:

| check | what it verifies |
|---|---|
| E1 budget | allocations + unallocated = budget, unallocated ≥ 0 |
| E2 eligibility | every funded scope belongs to the case and has `eligible = 1` |
| E3 scope cap | spend per scope ≤ `case_scopes.max_spend_usd` |
| E4 ad limit | each allocation ≤ the visible `ad_limits.max_spend_usd` (warns if it exceeds the latest one) |
| E5 secondary | each funded pair's pooled secondary rate meets the operator and limit; pending fails |
| E6 primary | each funded pair has a visible, non-null count of the success event |
| E7 cutoff | every cited report, limit or comparison ID exists and was reported by `as_of` |
| E8 metrics | pending secondary values are `null`, never `0` |

Cases whose question restricts markets or defines its own booking options are flagged.
`evaluation/judge.py` (LLM, 5 cases per call, cached) then reviews each flagged case against
the question text, the case's scopes and the visible ad limits. It checks markets and
booking options first, then whether the explanation answers the question.

Verdict: FAIL if any E-check fails, REVIEW if the case is flagged or warned, otherwise PASS.
`evaluation/evaluation.md` has one row per scored case. Final run: 344 PASS, 156 REVIEW,
0 FAIL. The judge found 140 consistent and 16 with a concern. Its verdicts are advisory:
the concerns on case_402 and case_404 were checked by hand, and the judge was wrong.

Other checks: `tests/validate_output.py` (output contract), `tests/score_samples.py` (37/37
worked samples), `tests/test_planner_rules.py` (10/10), `tests/check_report_rule.py` (report
selection against the samples).

## Traces

`code/traces/cases/<case_id>.json` holds one trace per scored case (500 files). They are
written by `tracing/case_traces.py`, the run's last planner-side step, and make no model calls.
The script calls the same functions as `main.plan()` and records what they do as they run.
It stops if a traced allocation differs from the row in `output.csv`. Each trace contains:

- `request` and `cutoff`: the request's fields and its `as_of`.
- `scopes`: the case's scope rows, including `eligible` and `max_spend_usd`.
- `deliveries_left_out`: deliveries the metrics step dropped, with the reason.
- `ad_scopes`: one entry per (ad, scope) candidate:
  - `records_used`: the report IDs that count.
  - `records_rejected`: each report the selector dropped, with its reason and kind
    (`after_cutoff`; `non_authoritative` for planning definitions and for provisional reports
    set aside while an authoritative one is visible; `superseded` for an older report of the
    same kind).
  - `pending_settles_on`: when pending results settle.
  - `metrics`: spend, outcomes, the secondary numerator and denominator, the primary value,
    the secondary rate, each with its status, and the limit check.
  - `ad_limits`: the limits used, the limits rejected (reason and kind; a provisional limit set
    aside for a current one is `non_authoritative`) and the resulting cap or block price.
- `allocation_decisions`: what `allocate()` did with each candidate. A skipped candidate has
  its reason: ineligible scope, primary or secondary pending or failing the limit, a
  question rule, or nothing left under the caps. A funded candidate has its rank, its amount
  and every cap in play (budget left, scope cap left, ad limit, shared caps).
- `allocations` and `unallocated_budget_usd`: the plan as written to `output.csv`.
- `question_constraints_used`, `planner_rules_fired`, `planner_flags`.
- `completed_comparisons`: the arm-level results.
- `writer`: whether the LLM text was accepted.
- `evaluator`: the verdict, deterministic checks, flags and judge reason from
  `evaluation/evaluation.md`.

`code/traces/output.rules.json` and `output.writer.json` are the run's compact per-case
summaries: the rules that fired and whether the writer's text was accepted.

## Model use, cost and nondeterminism

- Models: `gemini-3.5-flash-lite` (pinned in `llm/client.py`) and `gemini-3.1-flash-lite`
  (judge fallback when the pinned model hit the daily guard), both on the free tier.
  `evaluation/usage_report.md` covers the calls, tokens per model, the billed cost ($0) and an
  estimate at paid list price (≈ $1.73 for 500 requests, ≈ $0.0035 per request, prices
  checked 2026-12-13).
- Every call goes through `llm/client.py`, which writes one line per attempt (including
  retries, failures and cache hits) to `cache/usage.jsonl`. Calls run at temperature 0.
  Requests are rate-limited (`GEMINI_MIN_INTERVAL_S`, default 4.5 s), retried on 429/5xx and
  capped per model per IST day (`LLM_DAILY_LIMIT`, 480 in `run_final.sh`).
- **Reproducibility comes from the cache, not the model.** Gemini output is not guaranteed
  identical across calls, even at temperature 0. With the shipped cache the run is
  byte-identical. Without it, a live rerun would produce different text, and could also
  produce different allocations, because the planner uses the LLM-parsed question
  constraints (`agent/parse/question_constraints.json`). Those constraints are stored and not
  re-parsed by `run_final.sh`, so the shipped constraints keep allocations fixed.
- Which model judges a flagged case depends on the daily guard at run time. With the cache,
  the pinned model misses and the run falls back to the cached `gemini-3.1-flash-lite` answers.
- The cache key is a hash of the model, prompt, schema and attached media, so changing a
  prompt invalidates its entries.

| environment variable | default | meaning |
|---|---|---|
| `ORCHESTRATE_GEMINI_KEY` | none | API key, read only through `llm.client.get_api_key()` |
| `LLM_CACHE_ONLY` | unset | `1`: answer only from cache, never call the API |
| `WRITER_CACHE_ONLY` | `0` | same, for media descriptions and the writer in `run_final.sh` |
| `LLM_RUN_ID` | `final-<UTC time>` | tag for usage.jsonl and the usage report |
| `LLM_DAILY_LIMIT` | 480 in the script | live attempts per model per IST day |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | default model |
| `JUDGE_FALLBACK_MODEL` | `gemini-3.1-flash-lite` | judge model when the default is refused |

## Known limitations

- Scope restrictions stated only in the question text are applied only when they map to a
  scope's region, country, platform or channel (v2 rule R7). Otherwise funding follows
  `case_scopes.eligible` and the case is flagged for review (32 scored cases).
- Booking options defined only in the question text (case_293, case_442) are not supported.
  The v1 and v2 plans for both ($62 + $58) match none of the question's fixed options. By
  hand, case_442 should book the bundle ($42 + $58, $20 left).
- The audited secondary-denominator adjustment is not verified.
- Result deadlines (`fits_deadline`) are not computed for proposed tests.
- A conditional test recommendation (for example "only if the settled count is zero") is not
  enforced.
- Projections are given only for booking blocks.
- Proposed-test costs appear only when per-arm prices were parsed from the question, so
  test slots asked for in case_113, 182, 446, 490 and 592 may be missing.
- The rationales for case_36 and case_44 do not explain the ranking on projected
  contribution.
- Media descriptions cover only creatives that can affect a case. MP4s are sent inline
  (all under 4 MB), with no frame extraction.
- The usage report counts the precomputed artifacts' calls (labels, question parsing) as an
  upper bound, because those calls were made before run IDs existed.
