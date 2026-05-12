from __future__ import annotations

import json

from prompts.summarizer import _get_summarizer_system, build_summarizer_messages


class TestGetSummarizerSystem:
    def test_retail_tier_includes_friendly_style(self):
        system = _get_summarizer_system("retail")
        assert "RETAIL" in system
        assert "friendly" in system.lower()
        assert "plain language" in system.lower()

    def test_enterprise_tier_includes_analytical_style(self):
        system = _get_summarizer_system("enterprise")
        assert "ENTERPRISE" in system
        assert "analytical" in system.lower()
        assert "data-dense" in system.lower()

    def test_unknown_tier_falls_back_to_retail(self):
        system = _get_summarizer_system("unknown_tier")
        assert "RETAIL" in system
        assert "ENTERPRISE" not in system

    def test_default_tier_is_retail(self):
        system = _get_summarizer_system()
        assert "RETAIL" in system

    def test_base_rules_always_present(self):
        for tier in ("retail", "enterprise"):
            system = _get_summarizer_system(tier)
            assert "Summarize the data results" in system
            assert "Never invent data" in system
            assert "200 words" in system

    def test_conversation_meta_query_rule_present(self):
        system = _get_summarizer_system("retail")
        assert "summarize our chat" in system.lower() or "conversation" in system.lower()
        assert "Chat history" in system


class TestBuildSummarizerMessages:
    def test_returns_system_and_user_messages(self):
        msgs = build_summarizer_messages(
            query="What is ZA Bank revenue?",
            intent="data_lookup",
            tool_results=[{"table": "financials", "rows": [["ZA Bank", "5B"]]}],
        )
        assert len(msgs) == 2
        assert msgs[0]["role"] == "system"
        assert msgs[1]["role"] == "user"

    def test_user_message_contains_query_and_intent(self):
        msgs = build_summarizer_messages(
            query="Compare banks",
            intent="comparison",
            tool_results=[],
        )
        user_content = msgs[1]["content"]
        assert "Compare banks" in user_content
        assert "comparison" in user_content

    def test_user_message_contains_tool_results_as_json(self):
        results = [{"table": "financials", "rows": [["ZA Bank", "5B"]]}]
        msgs = build_summarizer_messages(
            query="revenue",
            intent="data_lookup",
            tool_results=results,
        )
        user_content = msgs[1]["content"]
        assert json.dumps(results) in user_content

    def test_context_included_when_provided(self):
        ctx = {"component": "overview", "bankName": "Mox Bank"}
        msgs = build_summarizer_messages(
            query="tell me about this bank",
            intent="general",
            tool_results=[],
            context=ctx,
        )
        user_content = msgs[1]["content"]
        assert "Component context" in user_content
        assert "Mox Bank" in user_content

    def test_context_omitted_when_none(self):
        msgs = build_summarizer_messages(
            query="hello",
            intent="general",
            tool_results=[],
            context=None,
        )
        user_content = msgs[1]["content"]
        assert "Component context" not in user_content

    def test_chat_history_included_when_provided(self):
        history = [
            {"role": "user", "content": "What is ZA Bank?"},
            {"role": "assistant", "content": "ZA Bank is a virtual bank in HK."},
        ]
        msgs = build_summarizer_messages(
            query="summarize our chat",
            intent="general",
            tool_results=[],
            chat_history=history,
        )
        user_content = msgs[1]["content"]
        assert "Chat history" in user_content
        assert "ZA Bank is a virtual bank" in user_content

    def test_chat_history_omitted_when_none(self):
        msgs = build_summarizer_messages(
            query="hello",
            intent="general",
            tool_results=[],
            chat_history=None,
        )
        user_content = msgs[1]["content"]
        assert "Chat history" not in user_content

    def test_chat_history_omitted_when_empty(self):
        msgs = build_summarizer_messages(
            query="hello",
            intent="general",
            tool_results=[],
            chat_history=[],
        )
        user_content = msgs[1]["content"]
        assert "Chat history" not in user_content

    def test_chat_history_truncates_to_last_20(self):
        history = [{"role": "user", "content": f"Question {i}"} for i in range(30)]
        msgs = build_summarizer_messages(
            query="summarize",
            intent="general",
            tool_results=[],
            chat_history=history,
        )
        user_content = msgs[1]["content"]
        assert "Question 10" in user_content
        assert "Question 29" in user_content
        assert "Question 0" not in user_content

    def test_chat_history_filters_invalid_roles(self):
        history = [
            {"role": "user", "content": "valid question"},
            {"role": "system", "content": "system prompt should be skipped"},
            {"role": "assistant", "content": "valid answer"},
            {"role": "", "content": "empty role skipped"},
            {"role": "user", "content": ""},
        ]
        msgs = build_summarizer_messages(
            query="recap",
            intent="general",
            tool_results=[],
            chat_history=history,
        )
        user_content = msgs[1]["content"]
        assert "valid question" in user_content
        assert "valid answer" in user_content
        assert "system prompt should be skipped" not in user_content
        assert "empty role skipped" not in user_content

    def test_chat_history_truncates_long_content(self):
        long_msg = "A" * 2000
        history = [{"role": "user", "content": long_msg}]
        msgs = build_summarizer_messages(
            query="recap",
            intent="general",
            tool_results=[],
            chat_history=history,
        )
        user_content = msgs[1]["content"]
        assert "A" * 800 in user_content
        assert "A" * 801 not in user_content

    def test_enterprise_tier_system_message(self):
        msgs = build_summarizer_messages(
            query="compare revenue",
            intent="comparison",
            tool_results=[],
            user_tier="enterprise",
        )
        assert "ENTERPRISE" in msgs[0]["content"]

    def test_retail_tier_is_default(self):
        msgs = build_summarizer_messages(
            query="hello",
            intent="general",
            tool_results=[],
        )
        assert "RETAIL" in msgs[0]["content"]
