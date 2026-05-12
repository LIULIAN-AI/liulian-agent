from __future__ import annotations

from fastapi.testclient import TestClient

from main import app


def _assert_preflight_cors_headers(
    response,
    expected_origin: str,
    expected_method: str,
    expected_headers: set[str],
) -> None:
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == expected_origin

    allowed_methods = {
        method.strip() for method in response.headers["access-control-allow-methods"].split(",")
    }
    assert expected_method in allowed_methods

    allowed_headers = {
        header.strip().lower()
        for header in response.headers["access-control-allow-headers"].split(",")
    }
    assert expected_headers.issubset(allowed_headers)


def test_preflight_options_settings_returns_cors_allow_headers():
    with TestClient(app) as client:
        response = client.options(
            "/agent/settings",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "content-type",
            },
        )

    _assert_preflight_cors_headers(
        response=response,
        expected_origin="http://localhost:3000",
        expected_method="GET",
        expected_headers={"content-type"},
    )


def test_preflight_options_chat_returns_cors_allow_headers():
    with TestClient(app) as client:
        response = client.options(
            "/agent/chat",
            headers={
                "Origin": "http://localhost:8080",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,authorization",
            },
        )

    _assert_preflight_cors_headers(
        response=response,
        expected_origin="http://localhost:8080",
        expected_method="POST",
        expected_headers={"content-type", "authorization"},
    )
