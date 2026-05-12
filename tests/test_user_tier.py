"""Tests for M4 user tier (retail vs enterprise) differentiation."""

from prompts.summarizer import _get_summarizer_system, build_summarizer_messages
from prompts.planner import build_next_step_messages


def test_summarizer_retail_style():
    system = _get_summarizer_system("retail")
    assert "RETAIL" in system
    assert "plain language" in system.lower()
    assert "concise" in system.lower()


def test_summarizer_enterprise_style():
    system = _get_summarizer_system("enterprise")
    assert "ENTERPRISE" in system
    assert "data-dense" in system.lower()
    assert "citations" in system.lower()
    assert "HKMA" in system


def test_summarizer_defaults_to_retail():
    system = _get_summarizer_system()
    assert "RETAIL" in system


def test_summarizer_unknown_tier_falls_back_to_retail():
    system = _get_summarizer_system("unknown")
    assert "RETAIL" in system


def test_build_summarizer_messages_passes_tier():
    messages = build_summarizer_messages(
        query="test",
        intent="data_lookup",
        tool_results=[],
        user_tier="enterprise",
    )
    system_content = messages[0]["content"]
    assert "ENTERPRISE" in system_content


def test_build_next_step_messages_accepts_tier():
    messages = build_next_step_messages(
        query="test",
        intent="data_lookup",
        tool_calls=[],
        tools_json="[]",
        user_tier="enterprise",
    )
    assert len(messages) == 2
    assert "user_tier" in messages[0]["content"].lower() or "tier" in messages[0]["content"].lower()


def test_planner_system_contains_tier_instructions():
    messages = build_next_step_messages(
        query="test", intent="data_lookup", tool_calls=[], tools_json="[]"
    )
    system = messages[0]["content"]
    assert "user tier adaptation" in system.lower()
    assert "retail" in system.lower()
    assert "enterprise" in system.lower()


def test_normalize_tier_in_chat_router():
    from routers.chat import _normalize_tier

    assert _normalize_tier(None) == "retail"
    assert _normalize_tier("") == "retail"
    assert _normalize_tier("retail") == "retail"
    assert _normalize_tier("enterprise") == "enterprise"
    assert _normalize_tier("ENTERPRISE") == "enterprise"
    assert _normalize_tier("  Retail  ") == "retail"
    assert _normalize_tier("unknown") == "retail"
    assert _normalize_tier("admin") == "retail"
