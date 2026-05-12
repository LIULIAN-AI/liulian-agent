from __future__ import annotations

import pytest

from agent.intent_shortcuts import detect_shortcut_intent


@pytest.mark.parametrize(
    "query",
    [
        "hi",
        "Hello",
        "HEY",
        "你好",
        "嗨",
        "哈喽",
        "早上好",
        "晚安",
        "在吗?",
        "hello!",
        "hi there",
        "hey bot",
    ],
)
def test_greetings_are_shortcutted(query):
    result = detect_shortcut_intent(query)
    assert result is not None
    assert result.kind == "greeting"
    assert result.reply
    assert result.suggestions


@pytest.mark.parametrize(
    "query",
    ["thanks", "Thank you", "谢谢", "多谢!", "辛苦了"],
)
def test_thanks_are_shortcutted(query):
    result = detect_shortcut_intent(query)
    assert result is not None
    assert result.kind == "thanks"


@pytest.mark.parametrize(
    "query",
    [
        "what can you do",
        "help",
        "你能做什么",
        "介绍一下你自己",
        "who are you",
    ],
)
def test_capabilities_are_shortcutted(query):
    result = detect_shortcut_intent(query)
    assert result is not None
    assert result.kind == "capabilities"
    assert "银行" in result.reply or "bank" in result.reply.lower()


@pytest.mark.parametrize(
    "query",
    [
        "Tell me about ZA Bank",
        "Compare Mox and WeLab",
        "Who is the CEO of HSBC?",
        "What is ZA Bank's market cap?",
        "revenue",
        "hi, what is ZA Bank's revenue?",
        "",
        "   ",
    ],
)
def test_real_questions_pass_through(query):
    assert detect_shortcut_intent(query) is None
