import json

from app.ai import provider
from app.config import get_settings
from app.services import translate as gtranslate
from tests.conftest import register


class _Resp:
    def __init__(self, code, body):
        self.status_code = code
        self._body = body
        self.headers = {}

    def json(self):
        return self._body


def _with_google_key(monkeypatch):
    monkeypatch.setattr(get_settings(), "google_translate_api_key", "gkey")


def test_translates_tamil_with_auto_detection(client, monkeypatch):
    _with_google_key(monkeypatch)
    seen = {}

    def fake_post(url, **kwargs):
        seen["url"] = url
        seen["body"] = kwargs["json"]
        return _Resp(200, {"data": {"translations": [{"translatedText": "A plant water alarm", "detectedSourceLanguage": "ta"}]}})

    monkeypatch.setattr(provider.httpx, "post", fake_post)
    headers = register(client, "gt@example.com")
    r = client.post("/api/voice/translate", json={"text": "செடி தண்ணீர் அலாரம்", "source": "auto"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["english_idea"] == "A plant water alarm"
    assert r.json()["detected_language"] == "ta"
    assert r.json()["engine"] == "google-translate"
    assert "source" not in seen["body"]  # auto detection: Google chooses the source
    assert seen["body"]["target"] == "en"


def test_explicit_source_language_is_sent(client, monkeypatch):
    _with_google_key(monkeypatch)
    seen = {}

    def fake_post(url, **kwargs):
        seen["body"] = kwargs["json"]
        return _Resp(200, {"data": {"translations": [{"translatedText": "hello"}]}})

    monkeypatch.setattr(provider.httpx, "post", fake_post)
    headers = register(client, "src@example.com")
    client.post("/api/voice/translate", json={"text": "bonjour", "source": "fr-FR"}, headers=headers)
    assert seen["body"]["source"] == "fr"


def test_any_google_language_is_accepted_when_key_present(client, monkeypatch):
    _with_google_key(monkeypatch)
    monkeypatch.setattr(provider.httpx, "post", lambda url, **k: _Resp(200, {"data": {"translations": [{"translatedText": "x"}]}}))
    headers = register(client, "any@example.com")
    for code in ("sw", "yo", "am", "zu"):  # Swahili, Yoruba, Amharic, Zulu
        assert client.post("/api/voice/translate", json={"text": "hello there", "source": code}, headers=headers).status_code == 200


def test_invalid_language_code_rejected(client, monkeypatch):
    _with_google_key(monkeypatch)
    headers = register(client, "bad-code@example.com")
    r = client.post("/api/voice/translate", json={"text": "hello", "source": "not a code!"}, headers=headers)
    assert r.status_code == 422


def test_without_key_uses_ai_fallback_with_explicit_language(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "google_translate_api_key", "")
    monkeypatch.setattr(
        provider, "_gemini",
        lambda *a, **k: json.dumps({"english_idea": "A plant alarm", "original_meaning": "தண்ணீர் அலாரம்"}),
    )
    headers = register(client, "fallback@example.com")
    r = client.post("/api/voice/translate", json={"text": "தண்ணீர் அலாரம்", "source": "ta-IN"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["engine"] == "ai-fallback"
    assert r.json()["english_idea"] == "A plant alarm"


def test_without_key_auto_detection_is_refused(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "google_translate_api_key", "")
    headers = register(client, "noauto@example.com")
    r = client.post("/api/voice/translate", json={"text": "hello there", "source": "auto"}, headers=headers)
    assert r.status_code == 422


def test_google_outage_returns_503(client, monkeypatch):
    _with_google_key(monkeypatch)
    monkeypatch.setattr(provider.httpx, "post", lambda url, **k: _Resp(403, {}))
    headers = register(client, "outage@example.com")
    r = client.post("/api/voice/translate", json={"text": "hello there", "source": "auto"}, headers=headers)
    assert r.status_code == 503


def test_language_list_comes_from_google_when_configured(monkeypatch):
    _with_google_key(monkeypatch)

    class R(_Resp):
        def raise_for_status(self):
            pass

    monkeypatch.setattr(gtranslate.httpx, "get", lambda url, **k: R(200, {"data": {"languages": [{"language": "sw", "name": "Swahili"}, {"language": "yo", "name": "Yoruba"}]}}))
    assert gtranslate.list_languages() == {"sw": "Swahili", "yo": "Yoruba"}


def test_language_list_falls_back_without_key(monkeypatch):
    monkeypatch.setattr(get_settings(), "google_translate_api_key", "")
    assert "ta" in gtranslate.list_languages()
