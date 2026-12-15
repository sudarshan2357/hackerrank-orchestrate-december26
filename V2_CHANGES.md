# V2 changes

Changes made on branch `v2` after the submitted state (tag `v1.0`). The planner is still
deterministic: no model call sets a dollar amount. "Plans moved" counts the 500 scored
cases whose `allocations_json` or `unallocated_budget_usd` differ from v1 `output.csv`.
The v2 plans are written to `output_v2.csv`, which is git-ignored like `output.csv`.

Checks after every change: the sample scorer (`code/tests/score_samples.py`), the rule tests
(`code/tests/test_planner_rules.py`, `code/tests/check_report_rule.py`), the contract
validator (`code/tests/validate_output.py`) and the evaluator (`code/evaluation/main.py`).

| change | plans moved | samples | rule tests | validator problems | evaluator PASS / REVIEW / FAIL |
|---|---|---|---|---|---|
| v1 (tag `v1.0`) | – | 37/37 | 10/10 | 0 | 344 / 156 / 0 |
| a) booking limit from `booking_options` | 0 | 37/37 | 12/12 | 0 | 344 / 156 / 0 |
| b) parser check against each condition's own quote | 0 | 37/37 | 15/15 | 0 | 341 / 159 / 0 |
| c) remaining capacity as a cap in outcome units | 0 | 37/37 | 19/19 | 0 | 341 / 159 / 0 |
| d) market restrictions from the question text | 0 | 37/37 | 22/22 | 0 | 341 / 159 / 0 |
| e) low-evidence flag (no allocation change) | 0 | 37/37 | 23/23 | 0 | 341 / 159 / 0 |
| f) evaluator E9 coverage + missing-condition test | 0 | 37/37 | 23/23 + sweep (70/70) | 0 | 340 / 160 / 0 |

## a) Booking limit read from `booking_options`

- **Old behaviour.** `max_bookings()` read a count only from conditions typed `single_option` or
  `block_booking`. The v3 re-parse put some booking limits under `booking_options` instead,
  and those were never read.
- **New behaviour.** A `booking_options` count is also a booking limit, but only when its own
  quote states that limit with the same number: "at most N", "only N", "no more than N" or
  "up to N" (N as a digit or the words one to six).
- **Rule in plain words.** A number counts as a booking limit only when the sentence it came
  from says it is a limit. A number inside an option's description, such as "12 qualifying
  orders with 3 expected uninstalls", is not one.
- **Why the guard.** Nine scored cases carry a count under `booking_options` only. Six of
  them (case_307, case_308, case_440, case_477, case_520, case_586) take it from "Book at most
  one complete block at its signed amount", so it is a real limit of 1. In case_209 the count
  comes from "Reserve the ad that ...", which states no number. In case_293 and case_442 the
  counts (3, 1) are uninstall counts inside the option descriptions. Reading them as limits
  would be wrong.
- **Plans moved: 0 of 500.** In the six cases with a new limit of 1, the second block was
  already refused because the budget left was smaller than its price. Only the trace reason
  changes, to "booking limit of 1 reached". Reading every `booking_options` count without the
  guard also moves 0 plans.
- **case_293 and case_442 are not fixed by this change.** Both questions define three fixed
  options: Seattle $60 (12 orders, 3/20 uninstalls), Boston $60 (8 orders, 1/20) and a bundle
  of $42 Seattle plus $58 Boston (17 orders, 2/30). Each option may be bought at most once, and
  the bundle overlaps both standalone buys. The v1 plan for both, ad_13 $62 plus ad_12 $58, is
  none of these options: it comes from historical cost per order. Checked by hand, case_442
  (which adds a 12% per-market uninstall cap that rules out Seattle's 15%) should book the
  bundle, $42 + $58 with $20 left. case_293 is ambiguous between Seattle + Boston ($120, 20
  orders, exactly 10%) and the bundle. Booking options defined only in the question text are
  still a known limitation; both cases stay flagged for review.
- **Tests.** `test_v2a_booking_options_limit_read_from_its_own_quote` and
  `test_v2a_option_description_count_is_not_a_limit` in `code/tests/test_planner_rules.py`.

## b) Parser warnings now matter

- **Old behaviour.** `question_constraints_check.json` was a report only. Its number check
  compared each extracted value with every number anywhere in the question, so a value
  copied from another sentence passed, while float noise such as 12.000000000000002 failed.
  Nothing read the file.
- **New behaviour.** `code/agent/parse/own_quote.py` checks each numeric field (`count`,
  `amount_usd`, `percent`, `days`) against the condition's own `quote`: digits, or a number
  word, within a 1e-6 relative tolerance. A failing condition is marked when the planner loads
  the case (`main.make_context`). The planner skips marked conditions for every rule (`_cons`,
  and the test-cost calculator through `Context.usable_conditions()`). The flag is recorded,
  and the trace lists the skipped condition under `question_constraints_skipped`. The
  evaluator reads the check file as data and gives each such case REVIEW, with
  "needs review: parsed condition N skipped (...)". These cases are not added to
  `flagged_cases.json`, so the LLM judge is not asked about them and no model call is needed.
  `run_final.sh` rebuilds the check file before planning (no model calls) and now takes
  `OUT=` for the output file.
- **Rule in plain words.** A number pulled from the question is used only if it appears in
  the sentence it was quoted from. If it does not, the planner ignores that condition and a
  person should look at the case.
- **Marked: 9 scored cases.** case_61, case_343, case_358, case_440 and case_466
  (`secondary_limit` percent, which the planner never reads because the CSV column governs);
  case_209 (`booking_options` count 1, but its quote "Reserve the ad that ..." has no number) and
  case_442 (`booking_options` count 1 taken from three option descriptions); case_237
  (`outcome_definition` count, not read); case_399 (`outcome_value` $42 from a quote about the
  A/B report; the CSV column is also $42 and wins). No longer marked compared with v1:
  case_481, case_551 and case_553, whose only issue was float noise.
- **Plans moved: 0 of 500.** No skipped condition was one the planner relied on for a dollar
  amount. `output_v2.csv` is byte-identical to v1. Evaluator: 3 cases move from PASS to
  REVIEW (case_61, case_358, case_466); the other 6 were already REVIEW.
- **Tests.** `test_v2b_number_checked_against_its_own_quote`,
  `test_v2b_planner_skips_a_marked_condition`, `test_v2b_evaluator_marks_needs_review`.

## c) Remaining capacity

- **Old behaviour.** `ad_limits.remaining_capacity` was read but never used (assumption A2).
- **New behaviour (rule R6).** For the governing limit rows of an ad and scope (chosen as in
  R1), the smallest `remaining_capacity` is a cap in outcome units. It becomes a spend cap of
  capacity × historical cost per outcome (spend ÷ confirmed outcomes for that ad and scope),
  next to the budget left, the scope cap, the ad limit and any shared cap. A block priced
  above that cap is not booked, because a block cannot be bought in part. Capacity 0 means a
  cap of $0. With no confirmed outcomes the cost per outcome is unknown, so no capacity cap
  is set. The trace shows `capacity_cap` with the other caps.
- **Rule in plain words.** Do not buy more outcomes than the client says it can still
  fulfil. If it can fulfil 4 more orders and an order has cost $5, spend at most $20.
- **Plans moved: 0 of 500**, which confirms the expectation. 18 limit rows carry a capacity.
  In the 17 scored cases with one (case_62, 148, 191, 290, 335, 367, 370, 385, 423, 436, 462,
  473, 492, 514, 557, 576, 629), the capacity is 0 on a row whose `max_spend_usd` is already
  $0, so nothing new binds. In the sample case_01 the capacity of 12 orders × $9 per order is
  $108, above the $55 ad limit, so it does not bind there either and the sample still matches.
- **Tests (made-up data).** `test_v2c_remaining_capacity_caps_spend_at_capacity_times_cpo`
  ($50 for 10 outcomes, capacity 4 → $20 funded), `test_v2c_capacity_that_does_not_bind_changes_nothing`,
  `test_v2c_block_above_capacity_cap_not_booked`, `test_v2c_zero_capacity_funds_nothing`.

## d) Market restrictions written in the question text

- **Old behaviour.** Funding followed `case_scopes.eligible` only. Parsed `scope_restriction`
  conditions were not used by the planner. The evaluator flagged these cases for the judge.
- **New behaviour (rule R7).** Each parsed `scope_restriction` (its quote plus `applies_to`)
  is matched to the case's own scopes on `region`, `country`, `platform` or `channel`, as a
  whole phrase (case and dashes ignored). Fundable scopes are the eligible scopes named by at
  least one mapped restriction. A restriction is **not mapped** when it names none of the
  case's scopes, names one only in part ("London" when the scope is "Greater London"), or is
  phrased as an exclusion ("closed", "except", "cannot", "has run out of", "sold out",
  "no ... left" and similar). An unmapped restriction is not used. The planner records
  "needs review: scope restriction not mapped (...)" and does not guess.
- **Rule in plain words.** A market restriction in the question can only narrow funding,
  never widen it. Fund a market only if a restriction we can read names it. If we cannot tell
  which market a restriction means, or whether it includes or excludes that market, leave
  the plan as the data allows and mark the case for a person to check.
- **Sample mismatch found and the general rule changed.** The first version read sample
  case_23, "CHAGEE has run out of Los Angeles pickup slots", as "fund Los Angeles only", which
  dropped Orange County (samples 36/37). The rule changed was the exclusion test: a statement
  that a market's supply is used up is an exclusion, not a restriction to that market. Such
  sentences are now unmapped and flagged, and the samples are back to 37/37. In sample case_08
  ("Mumbai has one Stack Leatherette buy left"), R7 removes the eligible Delhi NCR scope, as
  the worked answer does.
- **Scored set.** 90 scored cases have a `scope_restriction`: 69 restrictions map and 33 do
  not (30 name no scope of the case, for example "the two approved markets", "that slot" or
  "US" for "United States"; 3 name a scope only in part). 32 cases are flagged: case_72, 75,
  100, 103, 138, 176, 205, 224, 237, 241, 293, 313, 319, 320, 349, 392, 402, 404, 416, 426,
  442, 459, 465, 495, 515, 533, 579, 600, 618, 631, 642, 643. All 32 were already REVIEW in the
  evaluator ("question restricts markets"), so its counts do not change.
- **Plans moved: 0 of 500.** In every scored case, the mapped restrictions name all the
  eligible scopes that had fundable candidates (for example, rollout in "US Eastern and US
  Pacific" plus a test slot in "US Eastern"). R7 never removes a market in the scored set.
- **Tests (made-up data).** `test_v2d_named_market_narrows_funding`,
  `test_v2d_unmapped_partial_or_exclusion_flags_and_does_not_filter` (no scope named, partial
  name, "closed", "run out"), `test_v2d_union_of_named_markets_keeps_both`.

## e) Low-evidence flag, not a block

- **Old behaviour.** A funded pair with very few confirmed outcomes looked the same as one
  with many.
- **New behaviour.** For each funded (ad, scope) with fewer than 10 confirmed outcomes,
  `decision_metrics_json` gets `"low_evidence": {"confirmed_outcomes": N, "threshold": 10}`
  (the contract allows extra keys; v1 already adds `spend_usd` and `qualifying_outcomes`).
  Code, not the model, appends one fixed sentence to the rationale: "Low evidence (flag only,
  allocation unchanged): ad_X in scope_Y has N confirmed outcomes, fewer than 10." It is
  appended after the writer runs, so writer cache keys do not change. Allocations are
  computed before the flag and never read it.
- **Rule in plain words.** If a funded ad rests on fewer than 10 confirmed results, say so
  next to the numbers and in the explanation, but still fund it as the rules decide.
- **Plans moved: 0 of 500**, by design. No scored funded pair is below 10: the lowest is
  exactly 10 (case_118, case_225, case_311, case_522), so no scored row gets the flag and
  `output_v2.csv` stays byte-identical to v1. In the worked samples the flag appears on
  case_01 (ad_12 in scope_110, 8 confirmed orders) and case_26 (ad_117 in scope_70, 9).
  Both still match their expected allocations.
- **Test.** `test_v2e_low_evidence_flagged_not_blocked` (made-up data: a pair with 4 outcomes
  is funded and flagged, and allocations equal the unflagged run).

## f) A deleted text-only condition must not still PASS

- **Old behaviour.** The evaluator's checks E1–E8 use CSV columns and raw data. Its FLAG uses
  text patterns for markets and bookings only. A text-only condition lost from the parse,
  for example "Require at least 9 confirmed outcomes before funding an unproven option." in
  case_43, went unnoticed: the v1 evaluator returns PASS for case_43 with or without that
  condition.
- **New behaviour (check E9).** The evaluator splits the raw question into sentences. Every
  sentence that carries a constraint signal (a digit, `$` or `%`, a number word, a limit word
  such as "at least", "only", "cap", "no partial", "closed", "reserve", or one of the case's own
  region or country names from `case_scopes`) must contain, or be contained in, the quote of
  some parsed condition. Otherwise the case is "needs review: E9 no parsed condition quotes
  ...". E9 is computed in `code/evaluation/main.py` from the raw question and imports nothing
  from the agent. Matching is strict substring, not the parser's 70% word overlap.
- **Rule in plain words.** If a sentence in the question states a number, a limit or a market,
  some parsed condition must quote it. If none does, the plan may have missed a condition,
  so a person should check it.
- **Plans moved: 0 of 500** (the evaluator does not change plans). Evaluator: case_371 moves
  from PASS to REVIEW ("Suggest one idea from the peer creative ...": "one" is a signal, so this
  is a harmless extra review). 16 cases now carry a needs-review note (the 9 from b plus
  case_63, 153, 371, 382, 429, 430, 586); all except case_371 were already REVIEW.
- **Test.** `code/tests/test_evaluator_missing_condition.py` (real data, no model calls):
  1. Example: case_43, the first PASS case with a `min_confirmed_outcomes` condition. It is
     PASS with the full parse and REVIEW once that condition is deleted.
  2. Sweep: in all 340 PASS cases, each planner-read condition that carries a number and has
     a unique quote is deleted one at a time: 70 deletions, 0 still PASS.
- **Known gap.** Conditions with no number are not in the sweep. Two such `spend_limit`
  conditions (case_398, case_400) quote a plain question sentence ("Which additional spend
  can we actually use ...") with no signal, so deleting them still PASSes. They carry no
  amount, so the plan does not depend on them. When two conditions of different types quote
  the same sentence, deleting one is not detected either, because the sentence stays quoted.
  Of all 184 unique deletions of any text-only type, 26 are of that kind (mostly
  `creative_requirement` sentences also quoted as a deliverable).
