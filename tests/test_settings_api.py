from __future__ import annotations

import os
from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app


def test_settings_requires_valid_key():
    with patch.dict(os.environ, {"NEOBANKER_PRESENTATION_KEY": "test-key"}):
        with TestClient(app) as client:
            missing = client.get("/agent/settings")
            wrong = client.get("/agent/settings", params={"key": "wrong"})

    assert missing.status_code == 401
    assert wrong.status_code == 401


def test_settings_returns_503_when_key_unconfigured():
    with patch.dict(os.environ, {"NEOBANKER_PRESENTATION_KEY": ""}):
        with TestClient(app) as client:
            resp = client.get("/agent/settings", params={"key": "any"})

    assert resp.status_code == 503


def test_provider_switch_rejects_unknown_provider():
    with patch.dict(os.environ, {"NEOBANKER_PRESENTATION_KEY": "test-key"}):
        with TestClient(app) as client:
            resp = client.post(
                "/agent/settings/provider",
                params={"key": "test-key"},
                json={"provider": "nope"},
            )

    assert resp.status_code == 400
    assert "Unknown provider" in resp.json()["detail"]


def test_provider_switch_rejects_blank_provider():
    with patch.dict(os.environ, {"NEOBANKER_PRESENTATION_KEY": "test-key"}):
        with TestClient(app) as client:
            resp = client.post(
                "/agent/settings/provider",
                params={"key": "test-key"},
                json={"provider": "   "},
            )

    assert resp.status_code == 400
    assert resp.json()["detail"] == "Provider name cannot be empty"


def test_provider_switch_updates_runtime_provider():
    expected_settings_fields = {"provider", "available_providers", "demo_mode_hint"}

    with patch.dict(os.environ, {"NEOBANKER_PRESENTATION_KEY": "test-key"}):
        with TestClient(app) as client:
            before = client.get("/agent/settings", params={"key": "test-key"})
            switched = client.post(
                "/agent/settings/provider",
                params={"key": "test-key"},
                json={"provider": "mock"},
            )
            after = client.get("/agent/settings", params={"key": "test-key"})
            from main import get_provider

            active_provider = get_provider()

    assert before.status_code == 200
    before_payload = before.json()
    assert set(before_payload) == expected_settings_fields
    assert before_payload["provider"] in before_payload["available_providers"]

    assert switched.status_code == 200
    switched_payload = switched.json()
    assert switched_payload == {"status": "ok", "active_provider": "mock"}

    assert after.status_code == 200
    after_payload = after.json()
    assert set(after_payload) == expected_settings_fields
    assert after_payload["provider"] == "mock"
    assert "mock" in after_payload["available_providers"]
    assert "ollama" in after_payload["available_providers"]
    assert "gemini" in after_payload["available_providers"]
    assert "glm" in after_payload["available_providers"]
    assert type(active_provider).__name__ == "MockProvider"


def test_settings_returns_503_when_registry_unconfigured():
    with patch.dict(os.environ, {"NEOBANKER_PRESENTATION_KEY": "test-key"}):
        with TestClient(app) as client:
            with patch("main._provider_registry", None):
                resp = client.get("/agent/settings", params={"key": "test-key"})

    assert resp.status_code == 503


def test_invalid_key_does_not_expose_registry_state():
    with patch.dict(os.environ, {"NEOBANKER_PRESENTATION_KEY": "test-key"}):
        with TestClient(app) as client:
            with patch("main._provider_registry", None):
                resp = client.get("/agent/settings", params={"key": "wrong"})

    assert resp.status_code == 401
