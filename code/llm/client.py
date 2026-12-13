"""Minimal Gemini client: JSON-mode calls with a disk cache, rate limiting,
retry on 429/5xx, and a usage log for evaluation/usage_report.md.

Standard library only. The client never reads the environment for a key: the
caller passes it explicitly (see get_api_key, which reads only
ORCHESTRATE_GEMINI_KEY). The key is never written to the cache, logs or errors.

Every HTTP attempt to the model API is recorded in the usage log (model,
purpose, status, tokens), including failed attempts and retries. Cache hits are
recorded with cached=true and zero tokens.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parents[1]
CACHE_DIR = Path(os.environ.get("LLM_CACHE_DIR", CODE_DIR / "cache" / "llm"))
USAGE_LOG = Path(os.environ.get("LLM_USAGE_LOG", CODE_DIR / "cache" / "usage.jsonl"))

DEFAULT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
# Free tier: keep well under the per-minute request quota. Override via env.
MIN_INTERVAL_S = float(os.environ.get("GEMINI_MIN_INTERVAL_S", "4.5"))
MAX_RETRIES = int(os.environ.get("GEMINI_MAX_RETRIES", "6"))
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

_last_call = 0.0


KEY_ENV = "ORCHESTRATE_GEMINI_KEY"


class LLMError(RuntimeError):
    pass


def get_api_key() -> str:
    """Read the key for this project. Only ORCHESTRATE_GEMINI_KEY is consulted."""
    key = os.environ.get(KEY_ENV, "").strip()
    if not key:
        raise LLMError(f"{KEY_ENV} is not set")
    return key


def _cache_key(model: str, system: str, prompt: str, schema: dict | None, parts_digest: str) -> str:
    blob = json.dumps(
        {"m": model, "s": system, "p": prompt, "schema": schema, "parts": parts_digest},
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _log_usage(entry: dict) -> None:
    run_id = os.environ.get("LLM_RUN_ID")
    if run_id:
        entry = {**entry, "run_id": run_id}
    USAGE_LOG.parent.mkdir(parents=True, exist_ok=True)
    with USAGE_LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _live_calls_today(model: str) -> int:
    """Live attempts logged today (IST) for this model, from the usage log."""
    import datetime as _dt
    ist = _dt.timezone(_dt.timedelta(hours=5, minutes=30))
    today = _dt.datetime.now(ist).date()
    n = 0
    if USAGE_LOG.exists():
        for line in USAGE_LOG.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            if (e.get("model") == model and not e.get("cached") and isinstance(e.get("ts"), (int, float))
                    and not str(e.get("status", "")).endswith("_blocked")
                    and _dt.datetime.fromtimestamp(e["ts"], ist).date() == today):
                n += 1
    return n


def list_models(*, api_key: str, purpose: str = "list_models") -> list[str]:
    """List available model names. Logged like any other model API call (no tokens)."""
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
        headers={"x-goog-api-key": api_key},
    )
    status = "ok"
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            names = [m["name"] for m in json.loads(resp.read().decode("utf-8")).get("models", [])]
    except urllib.error.HTTPError as e:
        status = f"http_{e.code}"
        raise LLMError(f"Gemini HTTP {e.code} listing models") from None
    finally:
        _log_usage({"ts": time.time(), "model": "models.list", "purpose": purpose, "cached": False,
                    "status": status, "input_tokens": 0, "output_tokens": 0})
    return names


def generate_json(
    prompt: str,
    *,
    api_key: str,
    system: str = "",
    schema: dict | None = None,
    model: str | None = None,
    extra_parts: list[dict] | None = None,
    purpose: str = "",
    temperature: float = 0.0,
    max_output_tokens: int | None = None,
    validate=None,
) -> dict | list:
    """Return parsed JSON from Gemini. Cached by (model, system, prompt, schema, parts)."""
    global _last_call
    model = model or DEFAULT_MODEL
    extra_parts = extra_parts or []
    parts_digest = hashlib.sha256(
        json.dumps(extra_parts, sort_keys=True).encode("utf-8")
    ).hexdigest()
    key = _cache_key(model, system, prompt, schema, parts_digest)
    cache_file = CACHE_DIR / f"{key}.json"
    if cache_file.exists():
        cached = json.loads(cache_file.read_text(encoding="utf-8"))
        orig = cached.get("usage", {})
        # A cache hit costs nothing now, but the usage report must count the tokens
        # originally spent to produce the response, and by which model.
        _log_usage({"ts": time.time(), "model": model, "purpose": purpose, "cached": True,
                    "status": "cache_hit", "cache_key": key,
                    "source_model": cached.get("model", model),
                    "input_tokens": 0, "output_tokens": 0,
                    "original_input_tokens": orig.get("promptTokenCount", 0),
                    "original_output_tokens": orig.get("candidatesTokenCount", 0)
                    + orig.get("thoughtsTokenCount", 0)})
        return cached["parsed"]

    limit = int(os.environ.get("LLM_DAILY_LIMIT", "0") or 0)
    if limit and _live_calls_today(model) >= limit:
        _log_usage({"ts": time.time(), "model": model, "purpose": purpose, "cached": False,
                    "status": "daily_limit_blocked", "input_tokens": 0, "output_tokens": 0})
        raise LLMError(f"daily call guard reached for {model} ({limit})")
    if os.environ.get("LLM_CACHE_ONLY") == "1":
        _log_usage({"ts": time.time(), "model": model, "purpose": purpose, "cached": False,
                    "status": "cache_miss_blocked", "input_tokens": 0, "output_tokens": 0})
        raise LLMError("cache miss in cache-only mode")
    if not api_key:
        raise LLMError("api_key must be passed explicitly (use get_api_key())")

    gen_cfg: dict = {"temperature": temperature, "responseMimeType": "application/json"}
    if max_output_tokens:
        gen_cfg["maxOutputTokens"] = max_output_tokens
    if schema is not None:
        gen_cfg["responseSchema"] = schema
    body: dict = {
        "contents": [{"role": "user", "parts": [{"text": prompt}, *extra_parts]}],
        "generationConfig": gen_cfg,
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    data = json.dumps(body).encode("utf-8")

    for attempt in range(MAX_RETRIES + 1):
        wait = MIN_INTERVAL_S - (time.time() - _last_call)
        if wait > 0:
            time.sleep(wait)
        _last_call = time.time()
        req = urllib.request.Request(
            API_URL.format(model=model),
            data=data,
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:500].replace(api_key, "[REDACTED]")
            _log_usage({"ts": time.time(), "model": model, "purpose": purpose, "cached": False,
                        "status": f"http_{e.code}", "attempt": attempt,
                        "input_tokens": 0, "output_tokens": 0})
            if e.code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES:
                time.sleep(min(60.0, 5.0 * 2 ** attempt))
                continue
            raise LLMError(f"Gemini HTTP {e.code}: {detail}") from None
        except (urllib.error.URLError, TimeoutError) as e:
            _log_usage({"ts": time.time(), "model": model, "purpose": purpose, "cached": False,
                        "status": "network_error", "attempt": attempt,
                        "input_tokens": 0, "output_tokens": 0})
            if attempt < MAX_RETRIES:
                time.sleep(min(60.0, 5.0 * 2 ** attempt))
                continue
            raise LLMError(f"Gemini network error: {e}") from None

    # Tokens are spent whether or not the response is usable: log them in every case.
    usage = payload.get("usageMetadata", {})
    entry = {
        "ts": time.time(),
        "model": model,
        "purpose": purpose,
        "cached": False,
        "status": "ok",
        "attempt": attempt,
        "cache_key": key,
        "response_model": payload.get("modelVersion", model),
        "finish_reason": (payload.get("candidates") or [{}])[0].get("finishReason"),
        "input_tokens": usage.get("promptTokenCount", 0),
        "output_tokens": usage.get("candidatesTokenCount", 0) + usage.get("thoughtsTokenCount", 0),
    }
    try:
        text = "".join(p.get("text", "") for p in payload["candidates"][0]["content"]["parts"])
        parsed = json.loads(text)
    except (KeyError, IndexError, json.JSONDecodeError) as e:
        _log_usage({**entry, "status": "unparseable"})
        raise LLMError(f"Unparseable Gemini response (finish={entry['finish_reason']})") from e
    if validate is not None and not validate(parsed):
        _log_usage({**entry, "status": "invalid_response"})
        raise LLMError(f"Gemini response failed validation (finish={entry['finish_reason']})")
    _log_usage(entry)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(
        json.dumps({"model": model, "response_model": payload.get("modelVersion", model),
                    "purpose": purpose, "created_ts": time.time(),
                    "parsed": parsed, "usage": usage},
                   ensure_ascii=False),
        encoding="utf-8",
        newline="\n",
    )
    return parsed
