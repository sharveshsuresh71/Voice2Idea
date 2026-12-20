"""Free, open-source translation through a LibreTranslate server (Argos Translate engine).

Set LIBRETRANSLATE_URL to your own instance (see README). No billing or third-party account is needed.
Source language can be 'auto' (the server detects it). Without a URL, callers fall back to the AI model.
"""

import re
from dataclasses import dataclass

import httpx

from app.ai.provider import AIProviderError, _post_with_retry
from app.config import get_settings

LANG_CODE = re.compile(r"^[a-zA-Z]{2,3}(-[a-zA-Z0-9]{2,8})?$")
FALLBACK_LANGUAGES = {"en": "English", "ta": "Tamil", "hi": "Hindi", "te": "Telugu", "fr": "French", "es": "Spanish"}


@dataclass
class Translation:
    english_text: str
    detected_language: str | None  # code the server detected, e.g. "ta"


def is_configured() -> bool:
    return bool(get_settings().libretranslate_url.strip())


def _base() -> str:
    return get_settings().libretranslate_url.strip().rstrip("/")


def _key_param() -> dict:
    key = get_settings().libretranslate_api_key
    return {"api_key": key} if key else {}


def translate_to_english(text: str, source: str = "auto") -> Translation:
    body = {
        "q": text,
        "source": "auto" if source == "auto" else source.split("-")[0].lower(),
        "target": "en",
        "format": "text",
        **_key_param(),
    }
    data = _post_with_retry("libretranslate", f"{_base()}/translate", json_body=body)
    try:
        detected = data.get("detectedLanguage") or {}
        return Translation(
            english_text=data["translatedText"],
            detected_language=detected.get("language") if isinstance(detected, dict) else None,
        )
    except (KeyError, TypeError) as exc:
        raise AIProviderError("libretranslate returned an unexpected response shape") from exc


def list_languages() -> dict[str, str]:
    """Languages the server supports, as {code: name}. Falls back to a small list if the server is unreachable."""
    if not is_configured():
        return FALLBACK_LANGUAGES
    try:
        r = httpx.get(f"{_base()}/languages", params=_key_param(), timeout=get_settings().ai_timeout_seconds)
        r.raise_for_status()
        rows = r.json()
        return {row["code"]: row.get("name", row["code"]) for row in rows}
    except (httpx.HTTPError, KeyError, TypeError, ValueError):
        return FALLBACK_LANGUAGES


def valid_code(code: str) -> bool:
    return code == "auto" or bool(LANG_CODE.match(code))
