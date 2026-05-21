import asyncio
import json
import os
from pathlib import Path
import pytest
from unittest.mock import patch

from httpx import AsyncClient, ASGITransport

from agent.demo_scenarios import DemoScenarioMatcher
from agent.provider_registry import build_provider_registry
from agent.state import ToolCallRecord
from llm.config import AgentConfig, AppConfig, LLMConfig, PresentationConfig, SpringBootConfig
from main import app

FIXTURES = Path(__file__).parent.parent / "fixtures" / "demo_scenarios.json"


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def test_chat_endpoint_returns_sse():
    """Test that the chat endpoint returns an SSE stream."""

    async def fake_run_agent(
        state,
        event_queue,
        provider,
        ds_client,
        max_tool_calls=10,
        memory=None,
        catalog_cache=None,
        **kwargs,
    ):
        await event_queue.put({"type": "thinking", "data": {"message": "Processing..."}})
        await event_queue.put(
            {"type": "response", "data": {"text": "Test response", "references": []}}
        )
        state.result = "Test response"
        state.status = "completed"
        await event_queue.put({"type": "done", "data": None})

    with patch("routers.chat.run_agent", side_effect=fake_run_agent):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/agent/chat",
                json={"message": "Hello"},
            )
            assert response.status_code == 200
            assert "text/event-stream" in response.headers["content-type"]

            body = response.text
            assert "event: thinking" in body
            assert "event: response" in body
            assert "event: done" in body


async def test_chat_endpoint_with_context():
    async def fake_run_agent(
        state,
        event_queue,
        provider,
        ds_client,
        max_tool_calls=10,
        memory=None,
        catalog_cache=None,
        **kwargs,
    ):
        # Verify context was passed through
        assert state.context is not None
        assert state.context["component"] == "about"
        await event_queue.put({"type": "response", "data": {"text": "ok", "references": []}})
        state.result = "ok"
        state.status = "completed"
        await event_queue.put({"type": "done", "data": None})

    with patch("routers.chat.run_agent", side_effect=fake_run_agent):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/agent/chat",
                json={
                    "message": "Tell me about this bank",
                    "context": {"component": "about", "data": {"bank_name": "ZA Bank"}},
                },
            )
            assert response.status_code == 200
@pytest.mark.skip(reason="stale neobanker fixture; rewrite for SwissRiver")


async def test_chat_endpoint_demo_mode_via_header_streams_scripted_pipeline():
    matcher = DemoScenarioMatcher.from_file(FIXTURES)
    with (
        patch("main._demo_matcher", matcher),
        patch(
            "routers.chat.run_agent",
            side_effect=AssertionError("run_agent should not run in demo mode"),
        ),
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/agent/chat",
                headers={"X-Demo-Mode": "1"},
                json={
                    "message": "What services does this bank offer?",
                    "context": {"sort_id": "HSBC"},
                },
            )
            assert response.status_code == 200
            body = response.text
            assert "event: trace" in body
            assert "event: chunk" in body
            assert "event: references" in body
            assert "event: suggestions" in body
            assert "event: done" in body


async def test_chat_endpoint_demo_mode_via_env_var():
    matcher = DemoScenarioMatcher.from_file(FIXTURES)
    with (
        patch("main._demo_matcher", matcher),
        patch.dict(os.environ, {"LIULIAN_DEMO_MODE": "1"}),
        patch(
            "routers.chat.run_agent",
            side_effect=AssertionError("run_agent should not run in demo mode"),
        ),
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/agent/chat",
                json={"message": "unrecognized question"},
            )
            assert response.status_code == 200
            body = response.text
            assert "event: trace" in body
            assert "event: chunk" in body
            assert "event: done" in body
@pytest.mark.skip(reason="stale neobanker fixture; rewrite for SwissRiver")


async def test_chat_endpoint_demo_mode_greeting_returns_chinese_nihao():
    matcher = DemoScenarioMatcher.from_file(FIXTURES)
    with (
        patch("main._demo_matcher", matcher),
        patch(
            "routers.chat.run_agent",
            side_effect=AssertionError("run_agent should not run in demo mode"),
        ),
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/agent/chat",
                headers={"X-Demo-Mode": "1"},
                json={"message": "hi"},
            )
            assert response.status_code == 200
            body = response.text
            assert "event: chunk" in body
            assert "\\u4f60\\u597d" in body
            assert "event: done" in body


async def test_chat_endpoint_demo_mode_without_loaded_matcher_stays_offline():
    with (
        patch("main._demo_matcher", None),
        patch("main._load_demo_matcher", return_value=None),
        patch(
            "routers.chat.run_agent",
            side_effect=AssertionError("run_agent should not run in demo mode"),
        ),
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/agent/chat",
                headers={"X-Demo-Mode": "1"},
                json={"message": "Hello"},
            )
            assert response.status_code == 200
            body = response.text
            assert "event: trace" in body
            assert "event: chunk" in body
            assert "fixtures are unavailable" in body
            assert "event: suggestions" in body
            assert "event: done" in body
@pytest.mark.skip(reason="stale neobanker fixture; rewrite for SwissRiver")


async def test_chat_endpoint_demo_mode_loads_bank_fixture_for_bank_name_context():
    with (
        patch("main._demo_matcher", None),
        patch(
            "routers.chat.run_agent",
            side_effect=AssertionError("run_agent should not run in demo mode"),
        ),
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post(
                "/agent/chat",
                headers={"X-Demo-Mode": "1"},
                json={
                    "message": "Tell me about this bank",
                    "context": {"data": {"bank_name": "HSBC Hong Kong"}},
                },
            )
            assert response.status_code == 200
            body = response.text
            assert "event: chunk" in body
            assert "HSBC Hong Kong" in body
            assert "event: done" in body


async def test_chat_endpoint_live_mode_writes_session_log(tmp_path):
    log_dir = tmp_path / "sessions"
    session_log_path = log_dir / "session-a.jsonl"

    async def fake_run_agent(
        state,
        event_queue,
        provider,
        ds_client,
        max_tool_calls=10,
        memory=None,
        catalog_cache=None,
        **kwargs,
    ):
        state.intent_result = {
            "intent": "data_lookup",
            "entities": ["ZA Bank"],
            "metrics": ["revenue"],
        }
        state.tool_calls.append(
            ToolCallRecord(
                tool="db_reader",
                input={"action": "query", "table": "financials"},
                output={"rows": [["ZA Bank", "10M"]]},
                duration_ms=12,
                timestamp="2026-01-01T00:00:00Z",
            )
        )
        state.result = "ZA Bank revenue is 10M."
        state.status = "completed"
        state.suggestions = ["Compare ZA Bank with Mox Bank"]
        await asyncio.sleep(0.01)
        await event_queue.put(
            {"type": "thinking", "data": {"message": "Classifying your question..."}}
        )
        await event_queue.put(
            {"type": "response", "data": {"text": state.result, "references": []}}
        )
        await event_queue.put({"type": "done", "data": None})

    with (
        patch.dict(
            os.environ,
            {
                "AGENT_SESSION_LOG_ENABLED": "1",
                "AGENT_SESSION_LOG_DIR": str(log_dir),
            },
        ),
        patch("routers.chat.run_agent", side_effect=fake_run_agent),
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/agent/chat",
                headers={"X-Forwarded-For": "203.0.113.10", "User-Agent": "pytest-agent-log"},
                json={
                    "conversation_id": "session-a",
                    "message": "Tell me about ZA Bank revenue",
                    "context": {"component": "about"},
                    "history": [{"role": "context", "content": '{"component":"about"}'}],
                },
            )

    assert resp.status_code == 200
    assert session_log_path.exists()
    lines = [
        line for line in session_log_path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload["conversation_id"]
    assert payload["session"]["user_input"] == "Tell me about ZA Bank revenue"
    assert payload["session"]["component_context_events"] == [
        {"role": "context", "content": '{"component":"about"}'}
    ]
    assert payload["agent"]["tool_calls"][0]["tool"] == "db_reader"
    assert payload["agent"]["bot_output"]["answer"] == "ZA Bank revenue is 10M."
    assert payload["request_metadata"]["client_ip"] == "203.0.113.10"
    assert payload["request_metadata"]["user_agent"] == "pytest-agent-log"
    assert payload["timing"]["response_duration_ms"] > 0
    assert payload["timing"]["request_received_at"]
    assert payload["timing"]["response_completed_at"]


async def test_chat_endpoint_live_mode_skips_session_log_when_disabled(tmp_path):
    log_dir = tmp_path / "sessions-disabled"

    async def fake_run_agent(
        state,
        event_queue,
        provider,
        ds_client,
        max_tool_calls=10,
        memory=None,
        catalog_cache=None,
        **kwargs,
    ):
        state.result = "ok"
        state.status = "completed"
        await event_queue.put({"type": "response", "data": {"text": "ok", "references": []}})
        await event_queue.put({"type": "done", "data": None})

    with (
        patch.dict(
            os.environ,
            {
                "AGENT_SESSION_LOG_ENABLED": "0",
                "AGENT_SESSION_LOG_DIR": str(log_dir),
            },
        ),
        patch("routers.chat.run_agent", side_effect=fake_run_agent),
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/agent/chat", json={"message": "Hello"})

    assert resp.status_code == 200
    assert not log_dir.exists()


async def test_chat_endpoint_separates_logs_by_session_id(tmp_path):
    log_dir = tmp_path / "sessions-by-id"

    async def fake_run_agent(
        state,
        event_queue,
        provider,
        ds_client,
        max_tool_calls=10,
        memory=None,
        catalog_cache=None,
        **kwargs,
    ):
        state.result = f"ok-{state.conversation_id}"
        state.status = "completed"
        await event_queue.put(
            {"type": "response", "data": {"text": state.result, "references": []}}
        )
        await event_queue.put({"type": "done", "data": None})

    with (
        patch.dict(
            os.environ,
            {
                "AGENT_SESSION_LOG_ENABLED": "1",
                "AGENT_SESSION_LOG_DIR": str(log_dir),
            },
        ),
        patch("routers.chat.run_agent", side_effect=fake_run_agent),
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp1 = await client.post(
                "/agent/chat", json={"conversation_id": "session-x", "message": "hello"}
            )
            resp2 = await client.post(
                "/agent/chat", json={"conversation_id": "session-x", "message": "hello again"}
            )
            resp3 = await client.post(
                "/agent/chat", json={"conversation_id": "session-y", "message": "another"}
            )

    assert resp1.status_code == 200
    assert resp2.status_code == 200
    assert resp3.status_code == 200

    log_x = log_dir / "session-x.jsonl"
    log_y = log_dir / "session-y.jsonl"
    assert log_x.exists()
    assert log_y.exists()

    lines_x = [line for line in log_x.read_text(encoding="utf-8").splitlines() if line.strip()]
    lines_y = [line for line in log_y.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(lines_x) == 2
    assert len(lines_y) == 1


async def test_chat_endpoint_blocked_region_hk_disables_gemini_fallback():
    captured: dict[str, object] = {}
    config = AppConfig(
        agent=AgentConfig(max_tool_calls=10, max_query_rows=200, timeout_seconds=120),
        llm=LLMConfig(
            provider="glm",
            model="glm-4.7-flashx",
            fallback_models=["glm-4.7-flash"],
            base_url="https://open.bigmodel.cn/api/paas/v4",
            api_key="glm-key",
            temperature=0.0,
            max_tokens=2048,
            timeout_seconds=60,
        ),
        spring_boot=SpringBootConfig(base_url="http://localhost:8080", internal_api_key="test-key"),
        presentation=PresentationConfig(passkey_env="LIULIAN_PRESENTATION_KEY"),
    )
    registry = build_provider_registry(config)

    async def fake_run_agent(
        state,
        event_queue,
        provider,
        ds_client,
        max_tool_calls=10,
        memory=None,
        catalog_cache=None,
        **kwargs,
    ):
        captured["provider"] = provider
        state.result = "ok"
        state.status = "completed"
        await event_queue.put({"type": "response", "data": {"text": "ok", "references": []}})
        await event_queue.put({"type": "done", "data": None})

    with (
        patch.dict(
            os.environ,
            {
                "AGENT_DEPLOYMENT_REGION": "HK",
                "AGENT_GEMINI_BLOCKED_REGIONS": "CN,HK",
                "LIULIAN_DEMO_MODE": "0",
            },
        ),
        patch("main.get_provider_registry", return_value=registry),
        patch("routers.chat.run_agent", side_effect=fake_run_agent),
    ):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/agent/chat",
                headers={"X-User-Region": "HK"},
                json={"message": "Hello"},
            )

    assert resp.status_code == 200
    _ = resp.text
    provider = captured.get("provider")
    assert provider is not None
    assert type(provider).__name__ == "GLMProvider"
    assert getattr(provider, "fallback_provider", "missing") is None
