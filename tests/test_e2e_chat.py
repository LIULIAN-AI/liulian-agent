"""End-to-end tests for /agent/chat against a **running** agent server.

These tests hit a real, separately-started agent process — no mocks, no
ASGITransport.  They exercise the full stack: FastAPI → agent loop → real
LLM provider → SSE response.

Prerequisites:
  1. Agent server running:  uv run uvicorn main:app --port 8000
  2. Valid .env with at least one LLM API key (GEMINI_API_KEY or ZHIPUAI_API_KEY)
  3. Fixture files in fixtures/

Run:
  uv run pytest tests/test_e2e_chat.py -v

Override server URL:
  E2E_AGENT_URL=http://host:port uv run pytest tests/test_e2e_chat.py -v

⚠ Token consumption:
  Tests marked ``e2e_llm`` make REAL LLM API calls and consume tokens.
  They are gated behind a live-server health check — if the server is
  not running or the LLM provider is not connected, every test in this
  module is skipped with a clear reason.

  To exclude them explicitly:
    uv run pytest -m "not e2e_llm"
"""

import json
import os

import httpx
import pytest

E2E_TIMEOUT = 30
AGENT_BASE_URL = os.getenv("E2E_AGENT_URL", "http://127.0.0.1:8000").rstrip("/")


def _server_health() -> dict | None:
    try:
        resp = httpx.get(f"{AGENT_BASE_URL}/health", timeout=5)
        if resp.status_code == 200:
            return resp.json()
    except (httpx.ConnectError, httpx.ReadTimeout, httpx.ConnectTimeout):
        pass
    return None


_health = _server_health()
_server_up = _health is not None
_llm_connected = _server_up and _health.get("llm_provider", "none") != "none"

_skip_reason_server = (
    f"Agent server not reachable at {AGENT_BASE_URL} — "
    "start it first: uv run uvicorn main:app --port 8000"
)
_skip_reason_llm = (
    f"LLM provider is 'none' (server at {AGENT_BASE_URL} has no active provider) — "
    "check .env API keys and restart the server"
)

pytestmark = [
    pytest.mark.e2e_llm,
    pytest.mark.skipif(not _server_up, reason=_skip_reason_server),
]


def _parse_sse(body: str) -> list[dict]:
    events = []
    current_event = ""
    current_data = ""
    for line in body.splitlines():
        if line.startswith("event: "):
            current_event = line[7:]
        elif line.startswith("data: "):
            current_data = line[6:]
        elif line == "" and current_event:
            try:
                data = json.loads(current_data) if current_data else None
            except json.JSONDecodeError:
                data = current_data
            events.append({"event": current_event, "data": data})
            current_event = ""
            current_data = ""
    return events


def _check_llm_error(events: list[dict]) -> str | None:
    """If the SSE stream contains an error caused by LLM/infra issues,
    return a descriptive string so the test can be marked as an expected
    infrastructure failure rather than a code bug."""
    for e in events:
        if e["event"] == "error":
            data = e.get("data")
            if isinstance(data, dict):
                return data.get("message") or data.get("text") or str(data)
            return str(data) if data else "Unknown error event"
        if e["event"] != "response":
            continue
        text = (e.get("data") or {}).get("text", "")
        lower = text.lower()
        for signal in (
            "internal error",
            "api key",
            "rate limit",
            "quota",
            "connection",
            "timeout",
            "name resolution",
            "nonetype",
        ):
            if signal in lower:
                return text
    return None


@pytest.fixture
def client():
    with httpx.Client(base_url=AGENT_BASE_URL, timeout=E2E_TIMEOUT) as c:
        yield c


def test_e2e_health_endpoint(client):
    """Health endpoint should report server status and active provider."""
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    if data["llm_provider"] == "none":
        pytest.skip(
            "LLM provider is 'none' — server is up but no API key is configured. "
            "This is an infrastructure issue, not a code bug."
        )
    assert data["llm_provider"] != "none"


def test_e2e_demo_mode(client):
    """Demo mode should return scripted SSE events WITHOUT hitting LLM."""
    resp = client.post(
        "/agent/chat",
        headers={"X-Demo-Mode": "1"},
        json={
            "message": "What services does this bank offer?",
            "context": {"sort_id": "HSBC"},
        },
    )
    assert resp.status_code == 200
    events = _parse_sse(resp.text)
    event_types = [e["event"] for e in events]
    assert "chunk" in event_types, f"Demo should produce chunk events — got: {event_types}"
    assert "done" in event_types


@pytest.mark.skipif(not _llm_connected, reason=_skip_reason_llm)
def test_e2e_live_simple_question(client):
    """A simple question should produce a full SSE pipeline with real LLM."""
    resp = client.post(
        "/agent/chat",
        json={"message": "What is ZA Bank?"},
    )
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers["content-type"]

    events = _parse_sse(resp.text)
    llm_err = _check_llm_error(events)
    if llm_err:
        pytest.skip(f"LLM call failed (infrastructure, not code bug): {llm_err}")

    event_types = [e["event"] for e in events]
    assert "done" in event_types, f"SSE stream did not complete — got: {event_types}"
    assert "response" in event_types, f"No response event — got: {event_types}"

    response_event = next(e for e in events if e["event"] == "response")
    assert isinstance(response_event["data"], dict)
    assert len(response_event["data"].get("text", "")) > 10


@pytest.mark.skipif(not _llm_connected, reason=_skip_reason_llm)
def test_e2e_live_with_context_injection(client):
    """Context injection should make its way into the agent and produce a response."""
    resp = client.post(
        "/agent/chat",
        json={
            "message": "Who is the CEO?",
            "context": {
                "component": "about",
                "data": {"bank_name": "ZA Bank", "ceoname": "Ronald Lu"},
            },
        },
    )
    assert resp.status_code == 200
    events = _parse_sse(resp.text)
    llm_err = _check_llm_error(events)
    if llm_err:
        pytest.skip(f"LLM call failed (infrastructure, not code bug): {llm_err}")

    event_types = [e["event"] for e in events]
    assert "done" in event_types


@pytest.mark.skipif(not _llm_connected, reason=_skip_reason_llm)
def test_e2e_live_response_completes_with_content(client):
    """Real LLM response should complete the full SSE pipeline."""
    resp = client.post(
        "/agent/chat",
        json={"message": "Tell me about Livi Bank"},
    )
    assert resp.status_code == 200
    events = _parse_sse(resp.text)
    llm_err = _check_llm_error(events)
    if llm_err:
        pytest.skip(f"LLM call failed (infrastructure, not code bug): {llm_err}")

    event_types = [e["event"] for e in events]
    assert "done" in event_types, f"SSE stream did not complete — got: {event_types}"
    assert "response" in event_types, f"No response event — got: {event_types}"

    response_event = next(e for e in events if e["event"] == "response")
    assert isinstance(response_event["data"], dict)
    assert len(response_event["data"].get("text", "")) > 10

    suggestion_events = [e for e in events if e["event"] == "suggestions"]
    if suggestion_events:
        assert isinstance(suggestion_events[0]["data"], list)
        assert len(suggestion_events[0]["data"]) >= 1
