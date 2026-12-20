import json
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.ai import provider
from tests.conftest import FAKE_BLUEPRINT, register


def test_health_reports_database(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["database"] is True


def test_register_login_duplicate_and_bad_password(client):
    headers = register(client, "a@example.com")
    assert client.get("/api/auth/me", headers=headers).json()["email"] == "a@example.com"
    assert client.post("/api/auth/register", json={"email": "a@example.com", "password": "password123"}).status_code == 409
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "wrong-pass"}).status_code == 401


def test_full_student_journey(client, monkeypatch):
    monkeypatch.setattr(provider, "_gemini", lambda *a, **k: json.dumps(FAKE_BLUEPRINT))
    headers = register(client, "s@example.com")
    gen = client.post("/api/ideas/generate", json={"idea": "detect when plants need water"}, headers=headers)
    assert gen.status_code == 200
    pid = client.post(
        "/api/projects",
        json={"original_idea": "detect when plants need water", "blueprint": gen.json()["blueprint"]},
        headers=headers,
    ).json()["id"]

    # Log out (drop token) and log back in with the same password.
    login = client.post("/api/auth/login", json={"email": "s@example.com", "password": "password123"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    project = client.get(f"/api/projects/{pid}", headers=headers).json()
    assert project["blueprint"]["title"] == "Smart Plant Monitoring System"
    assert any("Saved project" in m["content"] for m in client.get("/api/memory", headers=headers).json())


def test_expired_forged_and_missing_tokens_rejected(client):
    headers = register(client, "t@example.com")
    user_id = client.get("/api/auth/me", headers=headers).json()["id"]
    expired = jwt.encode(
        {"sub": user_id, "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        "test-secret-with-enough-length-for-hs256",
        algorithm="HS256",
    )
    forged = jwt.encode(
        {"sub": user_id, "exp": datetime.now(timezone.utc) + timedelta(hours=1)}, "wrong-secret", algorithm="HS256"
    )
    for token in (expired, forged):
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
    assert client.get("/api/auth/me").status_code == 401


def test_project_isolation(client, monkeypatch):
    alice = register(client, "alice@example.com")
    bob = register(client, "bob@example.com")
    pid = client.post(
        "/api/projects", json={"original_idea": "plant watering", "blueprint": FAKE_BLUEPRINT}, headers=alice
    ).json()["id"]

    assert client.get(f"/api/projects/{pid}", headers=bob).status_code == 404
    assert client.patch(f"/api/projects/{pid}", json={"status": "done"}, headers=bob).status_code == 404
    assert client.delete(f"/api/projects/{pid}", headers=bob).status_code == 404
    assert client.get("/api/projects", headers=bob).json() == []
    assert client.get(f"/api/projects/{pid}", headers=alice).status_code == 200


def test_project_status_and_milestones_update(client):
    headers = register(client, "m@example.com")
    pid = client.post(
        "/api/projects", json={"original_idea": "plants", "blueprint": FAKE_BLUEPRINT}, headers=headers
    ).json()["id"]
    milestones = [{"title": "Week 1: build sensor", "done": True}]
    r = client.patch(f"/api/projects/{pid}", json={"status": "building", "milestones": milestones}, headers=headers)
    assert r.status_code == 200
    assert r.json()["status"] == "building"
    assert r.json()["milestones"][0]["done"] is True


def test_mentor_is_scoped_to_owner_project(client, monkeypatch):
    captured = {}

    def fake_mentor(system, user, json_mode=False):
        captured["prompt"] = user
        return "Think about sensor calibration."

    monkeypatch.setattr(provider, "_gemini", fake_mentor)
    alice = register(client, "ma@example.com")
    bob = register(client, "mb@example.com")
    pid = client.post(
        "/api/projects", json={"original_idea": "plants", "blueprint": FAKE_BLUEPRINT}, headers=alice
    ).json()["id"]

    assert client.post("/api/mentor/chat", json={"message": "help", "project_id": pid}, headers=bob).status_code == 404
    r = client.post("/api/mentor/chat", json={"message": "help me calibrate"}, headers=alice)
    assert r.status_code == 200 and "calibration" in r.json()["reply"]


@pytest.mark.parametrize("status_code", [429, 503])
def test_retryable_status_retries_then_falls_back(client, monkeypatch, status_code):
    calls = {"gemini": 0}

    class Resp:
        def __init__(self, code, body=None):
            self.status_code = code
            self.headers = {}
            self._body = body

        def json(self):
            return self._body

    def fake_post(url, **kwargs):
        if "generativelanguage" in url:
            calls["gemini"] += 1
            return Resp(status_code)
        return Resp(200, {"choices": [{"message": {"content": json.dumps(FAKE_BLUEPRINT)}}]})

    monkeypatch.setattr(provider.httpx, "post", fake_post)
    monkeypatch.setattr(provider.get_settings(), "groq_api_key", "gk")
    monkeypatch.setattr(provider.get_settings(), "gemini_api_key", "gk")
    headers = register(client, "r@example.com")
    r = client.post("/api/ideas/generate", json={"idea": "plants"}, headers=headers)
    assert r.status_code == 200, r.text
    assert calls["gemini"] == provider.get_settings().ai_max_retries + 1


def test_all_providers_down_returns_503(client, monkeypatch):
    def down(*a, **k):
        raise provider.AIProviderError("down", retryable=False)

    monkeypatch.setattr(provider, "_gemini", down)
    monkeypatch.setattr(provider, "_groq", down)
    headers = register(client, "d@example.com")
    assert client.post("/api/ideas/generate", json={"idea": "plants"}, headers=headers).status_code == 503


def test_invalid_ai_output_returns_502(client, monkeypatch):
    monkeypatch.setattr(provider, "_gemini", lambda *a, **k: "not json")
    monkeypatch.setattr(provider, "_groq", lambda *a, **k: "still not json")
    headers = register(client, "v@example.com")
    assert client.post("/api/ideas/generate", json={"idea": "plants"}, headers=headers).status_code == 502
