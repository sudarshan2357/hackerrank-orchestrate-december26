"""Parse every request question into structured conditions with the LLM.

One call per 5 questions, cached by llm.client. Each condition carries a verbatim
`quote` from the question, so code can check deterministically that:
  - every sentence of the question is covered by some quote (nothing silently dropped);
  - every number the LLM extracted appears in the question text (nothing invented).
Anything that fits no type goes to `other_constraints` (verbatim).

Reads only the two request CSVs (scored and sample questions), never the worked answers.
Output: code/agent/parse/question_constraints.json, keyed by case_id.

  python code/agent/parse/questions.py          # parse (cached) + coverage report
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(CODE))
from agent.evidence.data import DATASET, read_requests  # noqa: E402
from llm.client import LLMError, generate_json, get_api_key  # noqa: E402

OUT = Path(__file__).with_name("question_constraints.json")
BATCH = 5
PROMPT_VERSION = "v3"

TYPES = {
    "min_confirmed_outcomes": "an option needs at least N confirmed outcomes before it can be funded",
    "outcome_value": "value or contribution per qualifying outcome (per ad if stated), with any publication/effective date",
    "incentive_cost": "incentive, credit or cost paid per qualifying outcome",
    "block_booking": "booking in fixed blocks/reservations at a quoted amount; complete blocks only",
    "single_option": "fund at most one option / alternatives are mutually exclusive / one slot",
    "projection_rule": "how to project or forecast outcomes or metrics (formula, scaling, rounding)",
    "test_price": "price for a test arm or test delivery",
    "test_fee": "one-time fee for running a test",
    "result_deadline": "a date or duration by which a result must be usable, or time needed for delivery/reporting",
    "scope_restriction": "a market, audience, placement or channel that is excluded, closed, required or the only one allowed",
    "spend_limit": "a cap on spend stated in the text (overall, per scope, per ad)",
    "budget": "the budget amount or what part of it is available",
    "outcome_definition": "what counts as a qualifying outcome (counting rule)",
    "secondary_definition": "how the secondary metric is computed, audited or reviewed (numerator, denominator, audit, window)",
    "secondary_limit": "the secondary limit or floor as stated in the text",
    "evidence_requirement": "which evidence/source/report to use or ignore (signed, settled, audit, dashboard, completed test, cutoff)",
    "creative_requirement": "what the creative must show, keep, or avoid (approval, clearance, required elements)",
    "test_design_requirement": "requirements on a proposed or completed A/B test (what to vary, hold fixed, number of tests)",
    "booking_options": "fixed bookings, blocks or reservations at signed/quoted amounts; give count = how many may be booked; detail says whether partial booking is allowed",
    "fill_available_room": "use the available room / book up to the cap in each approved market where results support it",
    "conditional_test_recommendation": "recommend or run a test only if a stated condition holds (e.g. a settled count of zero)",
    "test_min_media_per_arm": "minimum media spend required per test arm (amount_usd per arm)",
    "audited_secondary_definition": "the secondary rate comes from an audit/review with a stated numerator and denominator",
    "objective_statement": "what to optimize or rank by, including filters such as 'among ads that pass X'",
    "deliverable": "something the answer must state, compute, cite or explain (not a funding condition)",
    "context": "framing or background that imposes no condition (who asks, why, the situation)",
}

SYSTEM = (
    "You extract every condition from a marketing budget request. Be exhaustive and literal. "
    "Never invent numbers, IDs or dates: copy them from the question text."
)

INSTRUCTIONS = """For each request, return an object with:
- "case_id": copied from the input.
- "constraints": one entry per distinct condition in the question. Each entry has
  "type" (one of the types below), "quote" (the exact words from the question that state it,
  copied verbatim), and any of these that the quote states: "ad_id", "count", "amount_usd",
  "percent", "date", "days", "operator", "applies_to" (the ad, market, arm or product it is
  for, in the question's words), "detail" (a short paraphrase of the condition, including any
  qualifier such as "already net of returns" or "published and effective on <date>").
  Write numbers as digits in numeric fields even when the question spells them ("one" -> 1).
  Prefer the most specific type: blocks, reservations and fixed booking options are
  booking_options (not spend_limit); a per-arm media minimum is test_min_media_per_arm.
  Fill numeric, ID and date fields ONLY with values written in the question itself; never
  copy them from the structured columns. Leave a field null when the question does not state it.
  A sentence may give several conditions: make one entry for each. If a sentence gives values
  for several ads, make one entry per ad, and repeat any shared date or qualifier on each.
- "other_constraints": verbatim quotes of any condition that fits no type. Use [] if none.
  Do not put framing or the objective here: use "context" or "objective_statement".
Every sentence of the question must be covered by at least one quote, either in constraints
or in other_constraints.

Types:
{types}

Structured columns are given for context; still extract conditions the question states,
even when they repeat a column.

Requests:
{requests}
"""

_ITEM = {
    "type": "OBJECT",
    "properties": {
        "type": {"type": "STRING", "enum": list(TYPES)},
        "quote": {"type": "STRING"},
        "ad_id": {"type": "STRING", "nullable": True},
        "count": {"type": "NUMBER", "nullable": True},
        "amount_usd": {"type": "NUMBER", "nullable": True},
        "percent": {"type": "NUMBER", "nullable": True},
        "date": {"type": "STRING", "nullable": True},
        "days": {"type": "NUMBER", "nullable": True},
        "operator": {"type": "STRING", "nullable": True},
        "applies_to": {"type": "STRING", "nullable": True},
        "detail": {"type": "STRING", "nullable": True},
    },
    "required": ["type", "quote"],
}
SCHEMA = {
    "type": "ARRAY",
    "items": {
        "type": "OBJECT",
        "properties": {
            "case_id": {"type": "STRING"},
            "constraints": {"type": "ARRAY", "items": _ITEM},
            "other_constraints": {"type": "ARRAY", "items": {"type": "STRING"}},
        },
        "required": ["case_id", "constraints", "other_constraints"],
    },
}

CONTEXT_COLS = ("as_of", "decision_deadline", "budget_usd", "objective", "success_event",
                "outcome_value_usd", "incentive_cost_usd", "secondary_metric",
                "secondary_operator", "secondary_limit_pct")


def all_requests() -> list[dict]:
    reqs = read_requests(DATASET / "marketing_requests.csv") + \
        read_requests(DATASET / "sample_marketing_requests.csv")
    ids = [r["case_id"] for r in reqs]
    if len(ids) != len(set(ids)):
        raise SystemExit("case_id collision between scored and sample requests")
    return reqs


def _render(r: dict) -> str:
    ctx = {k: r[k] for k in CONTEXT_COLS if r.get(k)}
    return json.dumps({"case_id": r["case_id"], "columns": ctx, "question": r["question"]},
                      ensure_ascii=False)


def build_prompt(chunk: list[dict]) -> str:
    types = "\n".join(f"- {k}: {v}" for k, v in TYPES.items())
    return f"[{PROMPT_VERSION}]\n" + INSTRUCTIONS.format(
        types=types, requests="\n".join(_render(r) for r in chunk))


MAX_OUTPUT_TOKENS = 8192  # a normal 5-question batch uses ~2k; caps runaway generations


def _valid_for(chunk: list[dict]):
    """A response is usable only if it has a sane entry for every case in the chunk."""
    want = {r["case_id"]: r["question"] for r in chunk}

    def ok(res) -> bool:
        if not isinstance(res, list):
            return False
        got = {x.get("case_id"): x for x in res if isinstance(x, dict)}
        for cid, q in want.items():
            x = got.get(cid)
            if x is None or not x.get("constraints"):
                return False
            # a quote longer than the question means the model ran away
            if any(len(c.get("quote", "")) > len(q) + 20 for c in x["constraints"]):
                return False
        return True
    return ok


def _call(chunk: list[dict], api_key: str):
    v = _valid_for(chunk)
    res = generate_json(build_prompt(chunk), api_key=api_key, system=SYSTEM, schema=SCHEMA,
                        purpose="parse_question_constraints", validate=v,
                        max_output_tokens=MAX_OUTPUT_TOKENS)
    return res if v(res) else None  # a cached response is re-checked too


def parse_all(api_key: str) -> dict[str, dict]:
    reqs = all_requests()
    out: dict[str, dict] = {}
    n = (len(reqs) + BATCH - 1) // BATCH
    for i in range(0, len(reqs), BATCH):
        chunk = reqs[i:i + BATCH]
        try:
            res = _call(chunk, api_key)
        except LLMError as e:
            print(f"batch {i // BATCH + 1}: {e}", flush=True)
            res = None
        if res is None:
            # Fall back to one question per call (a different prompt, so a bad cached
            # batch is never reused). A question that still fails is kept, marked.
            res = []
            for r in chunk:
                try:
                    one = _call([r], api_key)
                except LLMError as e:
                    print(f"  {r['case_id']}: {e}", flush=True)
                    one = None
                res += one or [{"case_id": r["case_id"], "constraints": [],
                                "other_constraints": [r["question"]], "parse_failed": True}]
        got = {x["case_id"]: x for x in res}
        for r in chunk:
            out[r["case_id"]] = got[r["case_id"]]
        print(f"batch {i // BATCH + 1}/{n}", flush=True)
    return out


# ---------- deterministic checks ----------

def _norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s).strip().lower()


def sentences(q: str) -> list[str]:
    parts = re.split(r"(?<=[.?!])\s+(?=[A-Z‘“'\"(])", q.strip())
    return [p for p in parts if p.strip()]


def _covered(sent: str, quotes: list[str]) -> bool:
    ns = _norm(sent).rstrip(".?!")
    toks = set(re.findall(r"[a-z0-9$%.]+", ns))
    for q in quotes:
        nq = _norm(q).rstrip(".?!")
        if not nq:
            continue
        if nq in ns or ns in nq:
            return True
        qt = set(re.findall(r"[a-z0-9$%.]+", nq))
        if toks and len(toks & qt) / len(toks) >= 0.7:
            return True
    return False


_WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
_WORDS.update({"single": 1, "once": 1, "both": 2, "twice": 2, "first": 1})


def _numbers(q: str) -> set[float]:
    nums = {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", q)}
    nums |= {float(v) for w, v in _WORDS.items() if re.search(rf"\b{w}\b", q, re.I)}
    return nums


def check(req: dict, parsed: dict) -> dict:
    q = req["question"]
    quotes = [c["quote"] for c in parsed["constraints"]] + list(parsed["other_constraints"])
    uncovered = [s for s in sentences(q) if not _covered(s, quotes)]
    nq = _norm(q)
    not_verbatim = [c["quote"] for c in parsed["constraints"] if _norm(c["quote"]).rstrip(".") not in nq]
    nums = _numbers(q)
    invented = []
    for c in parsed["constraints"]:
        for f in ("count", "amount_usd", "percent", "days"):
            v = c.get(f)
            if v is not None and float(v) not in nums:
                invented.append((c["type"], f, v))
        if c.get("ad_id") and c["ad_id"] not in q:
            invented.append((c["type"], "ad_id", c["ad_id"]))
        if c.get("date") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", c["date"]) and c["date"] not in q:
            invented.append((c["type"], "date", c["date"]))
    return {"uncovered_sentences": uncovered, "quotes_not_verbatim": not_verbatim,
            "values_not_in_question": invented}


def main() -> None:
    parsed = parse_all(get_api_key())
    OUT.write_text(json.dumps(parsed, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    reqs = {r["case_id"]: r for r in all_requests()}
    issues = {cid: check(reqs[cid], p) for cid, p in parsed.items()}
    bad = {k: v for k, v in issues.items() if any(v.values())}
    OUT.with_name("question_constraints_check.json").write_text(
        json.dumps(bad, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"parsed {len(parsed)} questions; {len(bad)} with check issues")


if __name__ == "__main__":
    main()
