# Token usage and cost

Final run: `final-20261213b`, 500 scored requests. Provider: Google Gemini API (free tier). Every model call goes through `code/llm/client.py` and is logged in `code/cache/usage.jsonl` (model, purpose, status, attempt, tokens; cache hits with the original tokens of the cached response).

## A. Final run (calls tagged with the run ID)

| model | live calls (attempts) | ok | input tokens | output tokens | cache hits | original input | original output |
|---|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | 40 | 40 | 140,996 | 12,116 | 0 | 0 | 0 |
| gemini-3.5-flash-lite | 0 | 0 | 0 | 0 | 176 | 654,297 | 161,034 |
| **total** | 40 | 40 | 140,996 | 12,116 | 176 | 654,297 | 161,034 |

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
| gemini-3.5-flash-lite | 252 | 184 | 695,053 | 156,507 |
| gemini-3.8-flash-lite-tts | 1 | 0 | 0 | 0 |
| gemini-flash-lite-latest | 1 | 1 | 19 | 5 |
| models.list | 2 | 2 | 0 | 0 |
| **total** | 261 | 189 | 695,110 | 156,566 |

## Totals attributed to the submission (A live + A cached originals + B)

- Model calls: 268 live calls (40 in the final run, 228 for artifacts), plus 176 cache hits reused.
- Input tokens: 1,144,933; output tokens: 560,505; total: 1,705,438.
- Average per request (500): 3,411 tokens (2,290 input, 1,121 output).
- Estimated cost: $0.00 billed (Gemini free tier); $0.00 per request.
- Requests refused locally by the daily-call guard or cache-only mode (never sent): 48.
- Development calls outside the submission (section C): 261 attempts, 695,110 input and 156,566 output tokens.

## Estimated cost at paid list price (prices checked 2026-12-13)

Prices from https://ai.google.dev/gemini-api/docs/pricing (now served at https://aistudio.google.com/docs/pricing), paid tier, Standard (not Batch), USD per 1M tokens. Output price includes thinking tokens. The estimate prices every token the submission relied on (A live + A cached originals + B) once, as if a fresh run had paid for it. Media inputs were sent only to gemini-3.5-flash-lite, which has one input rate for text, image, video and audio. Failed attempts logged with 0 tokens add nothing.

| model | input $/1M | output $/1M | input tokens | output tokens | input cost | output cost | total cost | per request |
|---|---|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | $0.25 | $1.50 | 140,996 | 12,116 | $0.0352 | $0.0182 | $0.0534 | $0.000107 |
| gemini-3.5-flash-lite | $0.30 | $2.50 | 1,003,937 | 548,389 | $0.3012 | $1.3710 | $1.6722 | $0.003344 |
| **total** | | | 1,144,933 | 560,505 | $0.3364 | $1.3891 | $1.7256 | $0.003451 |

- Estimated total at list price: $1.73 for 500 requests, $0.00345 per request ($3.45 per 1,000 requests). Actual billed cost: $0.00 (free tier).
- Development calls in section C are not included; at the same prices they would add $0.5998.
