import json

from app.ai import provider
from tests.conftest import FAKE_BLUEPRINT, register

BP = {**FAKE_BLUEPRINT, "diagram": "[Soil sensor] -> [ESP32] -> [LED]", "construction_steps": ["Wire the sensor"]}


def _gemini_returns(monkeypatch, payload):
    monkeypatch.setattr(provider, "_gemini", lambda *a, **k: json.dumps(payload))


def test_languages_lists_tamil_and_hindi(client):
    langs = client.get("/api/languages").json()["languages"]
    assert langs["ta-IN"] == "Tamil" and langs["hi-IN"] == "Hindi"


def test_normalize_requires_auth_and_supported_language(client, monkeypatch):
    assert client.post("/api/voice/normalize", json={"text": "plants water"}).status_code == 401
    headers = register(client, "lang@example.com")
    r = client.post("/api/voice/normalize", json={"text": "x y", "language": "xx-XX"}, headers=headers)
    assert r.status_code == 422


def test_normalize_tamil_returns_english_and_original(client, monkeypatch):
    _gemini_returns(monkeypatch, {"english_idea": "A plant watering alarm", "original_meaning": "செடிக்கு தண்ணீர் தேவைப்படும்போது அறியும் கருவி"})
    headers = register(client, "ta@example.com")
    r = client.post("/api/voice/normalize", json={"text": "செடி தண்ணீர்", "language": "ta-IN"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["english_idea"] == "A plant watering alarm"
    assert r.json()["language"] == "ta-IN"


def test_refine_applies_spoken_correction_and_keeps_structure(client, monkeypatch):
    updated = {**BP, "materials": ["Soil sensor", "Buzzer"]}
    _gemini_returns(monkeypatch, {"blueprint": updated, "changes_summary": "Added a buzzer."})
    headers = register(client, "ref@example.com")
    r = client.post("/api/ideas/refine", json={"blueprint": BP, "correction": "add a buzzer", "language": "en-US"}, headers=headers)
    assert r.status_code == 200
    assert "Buzzer" in r.json()["blueprint"]["materials"]
    assert r.json()["changes_summary"] == "Added a buzzer."


def test_refine_rejects_schema_breaking_output(client, monkeypatch):
    _gemini_returns(monkeypatch, {"blueprint": {"title": "x"}, "changes_summary": ""})
    monkeypatch.setattr(provider, "_groq", lambda *a, **k: json.dumps({"blueprint": {"title": "x"}, "changes_summary": ""}))
    headers = register(client, "bad@example.com")
    r = client.post("/api/ideas/refine", json={"blueprint": BP, "correction": "change it"}, headers=headers)
    assert r.status_code == 502


def test_simulate_returns_series_with_disclaimer(client, monkeypatch):
    series = [{"name": "temperature", "points": [{"x": i, "y": 20 + i} for i in range(6)]}]
    _gemini_returns(monkeypatch, {"series": series, "summary": "Rises linearly.", "assumptions": ["No heat loss"]})
    headers = register(client, "sim@example.com")
    r = client.post(
        "/api/lab/simulate",
        json={"experiment": "heating water", "variables": {"power_watts": 500}, "x_label": "time (s)", "y_label": "temp (C)"},
        headers=headers,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["series"][0]["points"][1] == {"x": 1, "y": 21}
    assert "not a physical measurement" in body["disclaimer"]


def test_simulate_rejects_too_many_variables(client):
    headers = register(client, "many@example.com")
    variables = {f"v{i}": 1.0 for i in range(7)}
    r = client.post("/api/lab/simulate", json={"experiment": "test", "variables": variables}, headers=headers)
    assert r.status_code == 422


def test_compare_returns_score_causes_and_next_step(client, monkeypatch):
    _gemini_returns(
        monkeypatch,
        {
            "match_score": 72,
            "differences": ["Actual readings flatten after 4 s"],
            "likely_causes": ["Sensor saturation"],
            "explanation": "The sensor reached its upper limit.",
            "next_experiment": "Repeat with a lower power setting.",
        },
    )
    headers = register(client, "cmp@example.com")
    pts = [{"x": 0, "y": 0}, {"x": 1, "y": 1}]
    r = client.post("/api/lab/compare", json={"experiment": "heating", "expected": pts, "actual": pts}, headers=headers)
    assert r.status_code == 200
    assert r.json()["match_score"] == 72
    assert r.json()["likely_causes"] == ["Sensor saturation"]


def test_compare_ai_outage_returns_503(client, monkeypatch):
    def down(*a, **k):
        raise provider.AIProviderError("down")

    monkeypatch.setattr(provider, "_gemini", down)
    monkeypatch.setattr(provider, "_groq", down)
    headers = register(client, "out@example.com")
    pts = [{"x": 0, "y": 0}, {"x": 1, "y": 1}]
    r = client.post("/api/lab/compare", json={"experiment": "heating", "expected": pts, "actual": pts}, headers=headers)
    assert r.status_code == 503
