import json

from app.ai import provider
from app.config import get_settings
from app.services import translate as lt
from tests.conftest import register

URL = "https://translate.example.test"


class _Resp:
    def __init__(self, code, body):
        self.status_code = code
        self._body = body
        self.headers = {}

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise lt.httpx.HTTPStatusError("err", request=None, response=None)


def _configured(monkeypatch):
    monkeypatch.setattr(get_settings(), "libretranslate_url", URL)
    monkeypatch.setattr(get_settings(), "libretranslate_api_key", "")


def test_auto_detects_tamil_and_translates(client, monkeypatch):
    _configured(monkeypatch)
    seen = {}

    def fake_post(url, **kwargs):
        seen["url"] = url
        seen["body"] = kwargs["json"]
        return _Resp(200, {"translatedText": "A plant water alarm", "detectedLanguage": {"language": "ta", "confidence": 88}})

    monkeypatch.setattr(provider.httpx, "post", fake_post)
    headers = register(client, "lt@example.com")
    r = client.post("/api/voice/translate", json={"text": "செடி தண்ணீர் அலாரம்", "source": "auto"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["english_idea"] == "A plant water alarm"
    assert r.json()["detected_language"] == "ta"
    assert r.json()["engine"] == "libretranslate"
    assert seen["url"] == f"{URL}/translate"
    assert seen["body"]["source"] == "auto" and seen["body"]["target"] == "en"


def test_explicit_language_code_is_sent_without_region(client, monkeypatch):
    _configured(monkeypatch)
    seen = {}

    def fake_post(url, **kwargs):
        seen["body"] = kwargs["json"]
        return _Resp(200, {"translatedText": "hello", "detectedLanguage": {"language": "fr"}})

    monkeypatch.setattr(provider.httpx, "post", fake_post)
    headers = register(client, "src@example.com")
    client.post("/api/voice/translate", json={"text": "bonjour", "source": "fr-FR"}, headers=headers)
    assert seen["body"]["source"] == "fr"


def test_api_key_is_sent_only_when_configured(client, monkeypatch):
    _configured(monkeypatch)
    monkeypatch.setattr(get_settings(), "libretranslate_api_key", "secret-k")
    seen = {}

    def fake_post(url, **kwargs):
        seen["body"] = kwargs["json"]
        return _Resp(200, {"translatedText": "x"})

    monkeypatch.setattr(provider.httpx, "post", fake_post)
    headers = register(client, "key@example.com")
    client.post("/api/voice/translate", json={"text": "hello there", "source": "auto"}, headers=headers)
    assert seen["body"]["api_key"] == "secret-k"


def test_less_common_languages_accepted(client, monkeypatch):
    _configured(monkeypatch)
    monkeypatch.setattr(provider.httpx, "post", lambda url, **k: _Resp(200, {"translatedText": "x"}))
    headers = register(client, "any@example.com")
    for code in ("sw", "yo", "am", "zu"):
        assert client.post("/api/voice/translate", json={"text": "hello there", "source": code}, headers=headers).status_code == 200


def test_invalid_language_code_rejected(client, monkeypatch):
    _configured(monkeypatch)
    headers = register(client, "bad-code@example.com")
    assert client.post("/api/voice/translate", json={"text": "hello", "source": "not a code!"}, headers=headers).status_code == 422


def test_without_server_uses_ai_fallback_with_explicit_language(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "libretranslate_url", "")
    monkeypatch.setattr(
        provider, "_gemini",
        lambda *a, **k: json.dumps({"english_idea": "A plant alarm", "original_meaning": "தண்ணீர் அலாரம்"}),
    )
    headers = register(client, "fallback@example.com")
    r = client.post("/api/voice/translate", json={"text": "தண்ணீர் அலாரம்", "source": "ta-IN"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["engine"] == "ai-fallback"
    assert r.json()["english_idea"] == "A plant alarm"


def test_without_server_auto_detection_is_refused(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "libretranslate_url", "")
    headers = register(client, "noauto@example.com")
    assert client.post("/api/voice/translate", json={"text": "hello there", "source": "auto"}, headers=headers).status_code == 422


def test_server_error_returns_503(client, monkeypatch):
    _configured(monkeypatch)
    monkeypatch.setattr(provider.httpx, "post", lambda url, **k: _Resp(500, {}))
    headers = register(client, "outage@example.com")
    assert client.post("/api/voice/translate", json={"text": "hello there", "source": "auto"}, headers=headers).status_code == 503


def test_language_list_comes_from_server(monkeypatch):
    _configured(monkeypatch)
    monkeypatch.setattr(lt.httpx, "get", lambda url, **k: _Resp(200, [{"code": "sw", "name": "Swahili"}, {"code": "yo", "name": "Yoruba"}]))
    assert lt.list_languages() == {"sw": "Swahili", "yo": "Yoruba"}


def test_language_list_falls_back_when_unreachable(monkeypatch):
    _configured(monkeypatch)

    def down(url, **k):
        raise lt.httpx.ConnectError("refused")

    monkeypatch.setattr(lt.httpx, "get", down)
    assert "ta" in lt.list_languages()


def test_language_list_fallback_without_url(monkeypatch):
    monkeypatch.setattr(get_settings(), "libretranslate_url", "")
    assert "ta" in lt.list_languages()
