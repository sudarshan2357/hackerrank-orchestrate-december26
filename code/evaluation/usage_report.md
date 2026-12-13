# Token usage and cost

Final run: `fallback-20261213T0852`, 500 scored requests. Provider: Google Gemini API (free tier). Every model call goes through `code/llm/client.py` and is logged in `code/cache/usage.jsonl` (model, purpose, status, attempt, tokens; cache hits with the original tokens of the cached response).

## A. Final run (calls tagged with the run ID)

| model | live calls (attempts) | ok | input tokens | output tokens | cache hits | original input | original output |
|---|---|---|---|---|---|---|---|
| **total** | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## B. Precomputed artifacts read by the run (upper bound)

| artifact | purpose | live calls | ok | input tokens | output tokens |
|---|---|---|---|---|---|
| measurement-definition labels | classify_measurement_definitions | 7 | 0 | 12,511 | 8,714 |
| question constraints (v2 + v3 reparse) | parse_question_constraints | 178 | 165 | 295,071 | 331,427 |
| ad-limit reason labels | label_ad_limit_reasons | 43 | 40 | 42,058 | 47,214 |
| **total** | | 228 | 205 | 349,640 | 387,355 |

All artifact calls used `gemini-3.5-flash-lite`. The 7 measurement-definition calls were made with another project's key before the key rule existed (see CLAUDE.md).

## C. Other development calls (probes, trials, not attributed to the run)

| model | live calls (attempts) | ok | input tokens | output tokens |
|---|---|---|---|---|
| gemini-2.5-flash-lite | 1 | 0 | 0 | 0 |
| gemini-3.1-flash-lite | 1 | 1 | 19 | 27 |
| gemini-3.1-flash-lite-image | 2 | 0 | 0 | 0 |
| gemini-3.1-flash-lite-preview | 1 | 1 | 19 | 27 |
| gemini-3.5-flash-lite | 2 | 2 | 1,874 | 2,143 |
| gemini-3.8-flash-lite-tts | 1 | 0 | 0 | 0 |
| gemini-flash-lite-latest | 1 | 1 | 19 | 5 |
| models.list | 2 | 2 | 0 | 0 |
| **total** | 11 | 7 | 1,931 | 2,202 |

## Totals attributed to the submission (A live + A cached originals + B)

- Model calls: 228 live calls (0 in the final run, 228 for artifacts), plus 0 cache hits reused.
- Input tokens: 349,640; output tokens: 387,355; total: 736,995.
- Average per request (500): 1,474 tokens (699 input, 775 output).
- Estimated cost: $0.00 billed (Gemini free tier); $0.00 per request.
- List-price estimate: not given, because no verified list price for the model was available when this report was built.
- Development calls outside the submission (section C): 11 attempts, 1,931 input and 2,202 output tokens.
