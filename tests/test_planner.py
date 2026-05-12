import json
import pytest

from agent.planner import next_step
from agent.state import AgentState, ToolCallRecord
from llm.providers.mock import MockProvider
from tools.registry import ToolRegistry


@pytest.fixture
def mock_provider():
    return MockProvider()


@pytest.fixture
def registry():
    r = ToolRegistry()

    async def noop(x):
        return {}

    r.register("db_reader", "Read data from database", {"type": "object"}, noop)
    r.register("calculator", "Perform calculations", {"type": "object"}, noop)
    return r


def _make_state(query: str, tool_calls: list | None = None) -> AgentState:
    return AgentState(
        conversation_id="test",
        user_query=query,
        context=None,
        messages=[{"role": "user", "content": query}],
        tool_calls=tool_calls or [],
    )


async def test_next_step_call_tool(mock_provider, registry):
    mock_provider.set_response(
        "default",
        json.dumps(
            {
                "action": "call_tool",
                "tool": "db_reader",
                "input": {"action": "list_tables"},
            }
        ),
    )
    state = _make_state("What is ZA Bank's market cap?")
    result = await next_step(
        state,
        mock_provider,
        registry,
        intent="data_lookup",
    )
    assert result["action"] == "call_tool"
    assert result["tool"] == "db_reader"


async def test_next_step_respond(mock_provider, registry):
    mock_provider.set_response(
        "default",
        json.dumps(
            {
                "action": "respond",
                "response": "ZA Bank's market cap is HKD 5 billion.",
            }
        ),
    )
    state = _make_state("What is ZA Bank's market cap?")
    state.tool_calls = [
        ToolCallRecord(
            tool="db_reader",
            input={"action": "query"},
            output={"rows": [["ZA Bank", "5B"]]},
            duration_ms=100,
            timestamp="2026-04-07T10:00:00Z",
        ),
    ]
    result = await next_step(state, mock_provider, registry, intent="data_lookup")
    assert result["action"] == "respond"
    assert "5 billion" in result["response"]


async def test_next_step_malformed_json(mock_provider, registry):
    mock_provider.set_response("default", "totally not json")
    state = _make_state("test")
    result = await next_step(state, mock_provider, registry, intent="data_lookup")
    assert result["action"] == "error"


def test_planner_system_prompt_encodes_entity_filter_rule():
    """M3-C: planner prompt must instruct entity-name filtering."""
    from prompts.planner import NEXT_STEP_SYSTEM

    lowered = NEXT_STEP_SYSTEM.lower()
    assert "entity filtering" in lowered
    assert "bank_name" in lowered
    assert "name-like" in lowered or "name column" in lowered
    assert "zero-row recovery" in lowered
    assert "contains" in lowered


async def test_next_step_forwards_customer_segment_hint_to_llm(mock_provider, registry):
    """M4: when intent_result has customer_segment, planner prompt must
    surface it as an Intent hint so the LLM can inject a segment filter."""
    captured: dict[str, list[dict]] = {}

    async def spy(messages, **kwargs):
        captured["messages"] = messages
        return {
            "content": '{"action": "respond", "response": "ok"}',
            "model": "mock",
            "usage": type("U", (), {"prompt_tokens": 1, "completion_tokens": 1})(),
            "latency_ms": 0,
        }

    mock_provider.complete = spy
    state = _make_state("What retail products does ZA Bank offer?")
    state.intent_result = {
        "intent": "data_lookup",
        "entities": ["ZA Bank"],
        "metrics": ["products"],
        "customer_segment": "retail",
    }
    await next_step(state, mock_provider, registry, intent="data_lookup")

    user_content = captured["messages"][1]["content"]
    assert "Intent hints" in user_content
    assert "retail" in user_content


async def test_next_step_omits_hints_when_segment_is_none(mock_provider, registry):
    """Null/missing customer_segment must not leak a `customer_segment` key into
    the Intent hints block (the block itself may still appear for other hints
    like `web_search_mode`)."""
    captured: dict[str, list[dict]] = {}

    async def spy(messages, **kwargs):
        captured["messages"] = messages
        return {
            "content": '{"action": "respond", "response": "ok"}',
            "model": "mock",
            "usage": type("U", (), {"prompt_tokens": 1, "completion_tokens": 1})(),
            "latency_ms": 0,
        }

    mock_provider.complete = spy
    state = _make_state("Compare ZA Bank and Mox Bank on ROE")
    state.intent_result = {
        "intent": "comparison",
        "entities": ["ZA Bank", "Mox Bank"],
        "metrics": ["ROE"],
        "customer_segment": None,
    }
    await next_step(state, mock_provider, registry, intent="comparison")

    user_content = captured["messages"][1]["content"]
    assert "customer_segment" not in user_content


def test_planner_system_prompt_encodes_customer_segment_rule():
    """M4: planner prompt must instruct segment filtering when hint present."""
    from prompts.planner import NEXT_STEP_SYSTEM

    lowered = NEXT_STEP_SYSTEM.lower()
    assert "customer-segment filtering" in lowered or "customer_segment" in lowered
    assert "retail" in lowered
    assert "corporate" in lowered


async def test_next_step_forwards_account_opening_hint_to_llm(mock_provider, registry):
    """M5: when intent_result contains account_opening axes, planner prompt
    must surface them as Intent hints so the LLM can call bank_matcher."""
    captured: dict[str, list[dict]] = {}

    async def spy(messages, **kwargs):
        captured["messages"] = messages
        return {
            "content": '{"action": "respond", "response": "ok"}',
            "model": "mock",
            "usage": type("U", (), {"prompt_tokens": 1, "completion_tokens": 1})(),
            "latency_ms": 0,
        }

    mock_provider.complete = spy
    state = _make_state("Japanese resident, want HK bank account for remittance")
    state.intent_result = {
        "intent": "account_opening",
        "entities": [],
        "metrics": [],
        "customer_segment": "retail",
        "account_opening": {
            "entity_type": "personal",
            "registration_region": "JP",
            "target_open_region": "HK",
            "special_needs": ["remittance"],
        },
    }
    await next_step(state, mock_provider, registry, intent="account_opening")

    user_content = captured["messages"][1]["content"]
    assert "Intent hints" in user_content
    assert "account_opening" in user_content
    assert "HK" in user_content
    assert "remittance" in user_content


async def test_next_step_forwards_context_entity_hint(mock_provider, registry):
    """P1 fix: when chat context carries a bank_name, planner must expose it as
    `context_entity` hint so the LLM queries the DB by that name instead of
    answering from thin context."""
    captured: dict[str, list[dict]] = {}

    async def spy(messages, **kwargs):
        captured["messages"] = messages
        return {
            "content": '{"action": "respond", "response": "ok"}',
            "model": "mock",
            "usage": type("U", (), {"prompt_tokens": 1, "completion_tokens": 1})(),
            "latency_ms": 0,
        }

    mock_provider.complete = spy
    state = AgentState(
        conversation_id="test",
        user_query="Who is the CEO?",
        context={"component": "products", "bankName": "ZA Bank", "productName": "Nova Account"},
        messages=[{"role": "user", "content": "Who is the CEO?"}],
    )
    await next_step(state, mock_provider, registry, intent="data_lookup")

    user_content = captured["messages"][1]["content"]
    assert "Intent hints" in user_content
    assert "context_entity" in user_content
    assert "ZA Bank" in user_content


def test_planner_system_prompt_encodes_context_entity_rule():
    """P1 fix: planner prompt must instruct the LLM to fall back to DB lookup
    using `context_entity` when the user asks an attribute missing from context."""
    from prompts.planner import NEXT_STEP_SYSTEM

    lowered = NEXT_STEP_SYSTEM.lower()
    assert "context entity fallback" in lowered or "context_entity" in lowered
    assert (
        "not already present in the provided" in NEXT_STEP_SYSTEM.lower()
        or "not already" in lowered
    )
    assert "ceo" in lowered


def test_planner_system_prompt_encodes_account_opening_rule():
    """M5: planner prompt must instruct bank_matcher usage and provenance caveat."""
    from prompts.planner import NEXT_STEP_SYSTEM

    lowered = NEXT_STEP_SYSTEM.lower()
    assert "account_opening" in lowered
    assert "bank_matcher" in lowered
    assert "human-verified" in lowered or "data_provenance" in lowered


async def test_next_step_includes_catalog_summary_when_provided(mock_provider, registry):
    """M3-B: catalog_summary must reach the LLM system prompt so the planner
    can skip list_tables/get_schema for preloaded tables."""
    captured: dict[str, list[dict]] = {}

    async def spy(messages, **kwargs):
        captured["messages"] = messages
        return {
            "content": '{"action": "respond", "response": "ok"}',
            "model": "mock",
            "usage": type("U", (), {"prompt_tokens": 1, "completion_tokens": 1})(),
            "latency_ms": 0,
        }

    mock_provider.complete = spy
    state = _make_state("Who is the CEO of ZA Bank?")
    await next_step(
        state,
        mock_provider,
        registry,
        intent="data_lookup",
        catalog_summary="Known tables (preloaded):\n- financials: bank_name, ceo",
    )

    system_content = captured["messages"][0]["content"]
    assert "Known tables (preloaded)" in system_content
    assert "financials" in system_content


def test_planner_system_prompt_encodes_web_search_rule():
    """T5: planner prompt must instruct `web_search` usage + provenance caveat."""
    from prompts.planner import NEXT_STEP_SYSTEM

    lowered = NEXT_STEP_SYSTEM.lower()
    assert "web_search" in lowered
    assert "wikipedia" in lowered or "public web" in lowered
    assert "ask" in lowered and "auto" in lowered
    assert "[offer_web_search]" in NEXT_STEP_SYSTEM
    assert "human-verified" in lowered or "not human-verified" in lowered


async def test_next_step_forwards_web_search_mode_hint(mock_provider, registry, monkeypatch):
    """T5: web_search_mode from env must flow into Intent hints."""
    monkeypatch.setenv("AGENT_WEB_SEARCH_MODE", "auto")
    captured: dict[str, list[dict]] = {}

    async def spy(messages, **kwargs):
        captured["messages"] = messages
        return {
            "content": '{"action": "respond", "response": "ok"}',
            "model": "mock",
            "usage": type("U", (), {"prompt_tokens": 1, "completion_tokens": 1})(),
            "latency_ms": 0,
        }

    mock_provider.complete = spy
    state = _make_state("What is the CEO's background?")
    await next_step(state, mock_provider, registry, intent="data_lookup")

    user_content = captured["messages"][1]["content"]
    assert "Intent hints" in user_content
    assert "web_search_mode" in user_content
    assert "auto" in user_content


async def test_next_step_includes_chat_history(mock_provider, registry):
    """Planner must receive prior user/assistant turns so it can answer
    conversation meta-queries like 'summarize our chat'."""
    captured: dict[str, list[dict]] = {}

    async def spy(messages, **kwargs):
        captured["messages"] = messages
        return {
            "content": '{"action": "respond", "response": "Here is a summary."}',
            "model": "mock",
            "usage": type("U", (), {"prompt_tokens": 1, "completion_tokens": 1})(),
            "latency_ms": 0,
        }

    mock_provider.complete = spy

    state = AgentState(
        conversation_id="conv-summary",
        user_query="Can you summarize our chat?",
        context=None,
        messages=[
            {"role": "user", "content": "Tell me about ZA Bank"},
            {"role": "assistant", "content": "ZA Bank is a Hong Kong virtual bank…"},
            {"role": "user", "content": "Who is the CEO?"},
            {"role": "assistant", "content": "Calvin Ng took over in 2024."},
            {"role": "user", "content": "Can you summarize our chat?"},
        ],
    )

    await next_step(state, mock_provider, registry, intent="general")
    user_content = captured["messages"][1]["content"]

    assert "Chat history" in user_content
    assert "ZA Bank is a Hong Kong virtual bank" in user_content
    assert "Calvin Ng" in user_content
    assert "Who is the CEO?" in user_content


def test_next_step_system_has_conversation_meta_rule():
    from prompts.planner import NEXT_STEP_SYSTEM

    lowered = NEXT_STEP_SYSTEM.lower()
    assert "conversation meta-quer" in lowered or "conversation meta-queries" in lowered
    assert "chat history" in lowered
    assert "do not have access" in lowered or "don't have access" in lowered
