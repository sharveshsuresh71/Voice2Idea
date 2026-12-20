"""AI provider abstraction.

Gemini is primary and Groq is the automatic fallback (swap with AI_PROVIDER=groq).
Each provider call has a timeout and retries 429 / 5xx responses with backoff.
Non-retryable errors (bad key, bad request) fail over to the other provider immediately.
"""

import json
import logging
import time
from collections.abc import Callable

import httpx

from app.config import get_settings

log = logging.getLogger(__name__)

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class AIProviderError(RuntimeError):
    """A single provider failed. `retryable` marks transient failures worth retrying."""

    def __init__(self, message: str, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


class AIUnavailableError(RuntimeError):
    """Every provider failed. The API maps this to HTTP 503."""


# Overridable in tests so retry behaviour runs without real waiting.
_sleep: Callable[[float], None] = time.sleep


def _post_with_retry(provider: str, url: str, *, json_body: dict, headers: dict | None = None, params: dict | None = None) -> dict:
    s = get_settings()
    attempts = s.ai_max_retries + 1
    for attempt in range(attempts):
        try:
            r = httpx.post(url, json=json_body, headers=headers, params=params, timeout=s.ai_timeout_seconds)
        except httpx.TimeoutException as exc:
            err = AIProviderError(f"{provider} timed out", retryable=True)
            if attempt == attempts - 1:
                raise err from exc
        except httpx.HTTPError as exc:
            err = AIProviderError(f"{provider} network error: {type(exc).__name__}", retryable=True)
            if attempt == attempts - 1:
                raise err from exc
        else:
            if r.status_code == 200:
                return r.json()
            err = AIProviderError(f"{provider} HTTP {r.status_code}", retryable=r.status_code in RETRYABLE_STATUS)
            if not err.retryable:
                raise err
            if attempt == attempts - 1:
                raise err
            retry_after = r.headers.get("Retry-After")
            delay = float(retry_after) if retry_after and retry_after.replace(".", "").isdigit() else 2**attempt
            log.warning("%s returned %s; retrying in %.1fs", provider, r.status_code, delay)
            _sleep(min(delay, 10))
            continue
        # timeout / network path reaches here only when retries remain
        log.warning("%s transient failure; retrying", provider)
        _sleep(min(2**attempt, 10))
    raise AIProviderError(f"{provider} failed")  # pragma: no cover


def _gemini(system: str, user: str, json_mode: bool) -> str:
    s = get_settings()
    if not s.gemini_api_key:
        raise AIProviderError("GEMINI_API_KEY not configured")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{s.gemini_model}:generateContent"
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"temperature": 0.4, **({"responseMimeType": "application/json"} if json_mode else {})},
    }
    data = _post_with_retry("gemini", url, json_body=body, params={"key": s.gemini_api_key})
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError) as exc:
        raise AIProviderError("gemini returned an unexpected response shape") from exc


def _groq(system: str, user: str, json_mode: bool) -> str:
    s = get_settings()
    if not s.groq_api_key:
        raise AIProviderError("GROQ_API_KEY not configured")
    body: dict = {
        "model": s.groq_model,
        "temperature": 0.4,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    data = _post_with_retry(
        "groq",
        "https://api.groq.com/openai/v1/chat/completions",
        json_body=body,
        headers={"Authorization": f"Bearer {s.groq_api_key}"},
    )
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise AIProviderError("groq returned an unexpected response shape") from exc


def generate(system: str, user: str, json_mode: bool = False) -> str:
    """Primary provider first, then the fallback. Raises AIUnavailableError if all fail."""
    primary = get_settings().ai_provider.lower()
    order = [_groq, _gemini] if primary == "groq" else [_gemini, _groq]
    errors: list[str] = []
    for fn in order:
        try:
            return fn(system, user, json_mode)
        except AIProviderError as exc:
            log.warning("AI provider %s failed: %s", fn.__name__, exc)
            errors.append(str(exc))
    raise AIUnavailableError("All AI providers failed: " + "; ".join(errors))


def generate_json(system: str, user: str) -> dict:
    raw = generate(system, user, json_mode=True).strip()
    if raw.startswith("```"):
        raw = raw.strip("`").removeprefix("json").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("AI returned invalid JSON") from exc


def embed(text: str) -> list[float] | None:
    """Gemini embedding for semantic memory. Returns None when unavailable (memory then falls back to recency)."""
    s = get_settings()
    if not s.gemini_api_key:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{s.gemini_embedding_model}:embedContent"
    body = {"model": f"models/{s.gemini_embedding_model}", "content": {"parts": [{"text": text[:2000]}]}}
    try:
        data = _post_with_retry("gemini-embedding", url, json_body=body, params={"key": s.gemini_api_key})
        return [float(x) for x in data["embedding"]["values"]]
    except (AIProviderError, KeyError, TypeError, ValueError) as exc:
        log.warning("embedding unavailable: %s", exc)
        return None
