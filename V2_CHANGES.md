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
