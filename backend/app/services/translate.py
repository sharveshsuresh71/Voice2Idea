"""Google Cloud Translation (v2) for any language Google supports, with automatic source detection.

Requires GOOGLE_TRANSLATE_API_KEY. Without a key, callers fall back to the AI normaliser.
"""

import re
from dataclasses import dataclass

import httpx

from app.ai.provider import AIProviderError, _post_with_retry
from app.config import get_settings

BASE = "https://translation.googleapis.com/language/translate/v2"
LANG_CODE = re.compile(r"^[a-zA-Z]{2,3}(-[a-zA-Z0-9]{2,8})?$")
FALLBACK_LANGUAGES = {"en": "English", "ta": "Tamil", "hi": "Hindi", "te": "Telugu", "fr": "French", "es": "Spanish"}


@dataclass
class Translation:
    english_text: str
    detected_language: str | None  # ISO code Google detected, e.g. "ta"


def is_configured() -> bool:
    return bool(get_settings().google_translate_api_key)


def translate_to_english(text: str, source: str = "auto") -> Translation:
    key = get_settings().google_translate_api_key
    body = {"q": text, "target": "en", "format": "text"}
    if source != "auto":
        body["source"] = source.split("-")[0].lower()
    data = _post_with_retry("google-translate", BASE, json_body=body, params={"key": key})
    try:
        item = data["data"]["translations"][0]
        return Translation(english_text=item["translatedText"], detected_language=item.get("detectedSourceLanguage"))
    except (KeyError, IndexError, TypeError) as exc:
        raise AIProviderError("google-translate returned an unexpected response shape") from exc


def list_languages() -> dict[str, str]:
    """Every language Google Translate supports, as {code: English name}. Falls back to a small list offline."""
    if not is_configured():
        return FALLBACK_LANGUAGES
    try:
        r = httpx.get(
            f"{BASE}/languages",
            params={"key": get_settings().google_translate_api_key, "target": "en"},
            timeout=get_settings().ai_timeout_seconds,
        )
        r.raise_for_status()
        rows = r.json()["data"]["languages"]
        return {row["language"]: row.get("name", row["language"]) for row in rows}
    except (httpx.HTTPError, KeyError, ValueError):
        return FALLBACK_LANGUAGES


def valid_code(code: str) -> bool:
    return code == "auto" or bool(LANG_CODE.match(code))
