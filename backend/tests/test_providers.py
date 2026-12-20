import pytest

from app.ai import provider


class _Resp:
    def __init__(self, code, body=None, headers=None):
        self.status_code = code
        self._body = body
        self.headers = headers or {}

    def json(self):
        return self._body


def _gemini_ok(text):
    return _Resp(200, {"candidates": [{"content": {"parts": [{"text": text}]}}]})


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setattr(provider.get_settings(), "gemini_api_key", "gk")
    monkeypatch.setattr(provider.get_settings(), "groq_api_key", "qk")
    monkeypatch.setattr(provider.get_settings(), "ai_provider", "gemini")


def test_timeout_is_retried_then_succeeds(monkeypatch, keys):
    import httpx

    attempts = []

    def flaky(url, **kwargs):
        attempts.append(kwargs["timeout"])
        if len(attempts) == 1:
            raise httpx.ReadTimeout("slow")
        return _gemini_ok("hello")

    monkeypatch.setattr(provider.httpx, "post", flaky)
    assert provider.generate("sys", "user") == "hello"
    assert len(attempts) == 2
    assert all(t == provider.get_settings().ai_timeout_seconds for t in attempts)


def test_non_retryable_error_fails_over_without_retrying(monkeypatch, keys):
    calls = []

    def fake(url, **kwargs):
        calls.append(url)
        if "generativelanguage" in url:
            return _Resp(400)  # bad request: not retryable
        return _Resp(200, {"choices": [{"message": {"content": "from groq"}}]})

    monkeypatch.setattr(provider.httpx, "post", fake)
    assert provider.generate("sys", "user") == "from groq"
    assert sum("generativelanguage" in u for u in calls) == 1


def test_retry_after_header_is_honoured(monkeypatch, keys):
    sleeps = []
    monkeypatch.setattr(provider, "_sleep", sleeps.append)
    responses = [_Resp(429, headers={"Retry-After": "3"}), _gemini_ok("ok")]
    monkeypatch.setattr(provider.httpx, "post", lambda url, **k: responses.pop(0))
    assert provider.generate("sys", "user") == "ok"
    assert sleeps == [3.0]


def test_malformed_provider_payload_fails_over(monkeypatch, keys):
    def fake(url, **kwargs):
        if "generativelanguage" in url:
            return _Resp(200, {"unexpected": True})
        return _Resp(200, {"choices": [{"message": {"content": "groq fine"}}]})

    monkeypatch.setattr(provider.httpx, "post", fake)
    assert provider.generate("sys", "user") == "groq fine"


def test_embedding_failure_returns_none(monkeypatch, keys):
    monkeypatch.setattr(provider.httpx, "post", lambda url, **k: _Resp(500))
    assert provider.embed("plants") is None


def test_generate_json_rejects_non_json(monkeypatch, keys):
    monkeypatch.setattr(provider.httpx, "post", lambda url, **k: _gemini_ok("definitely not json"))
    with pytest.raises(ValueError):
        provider.generate_json("sys", "user")
