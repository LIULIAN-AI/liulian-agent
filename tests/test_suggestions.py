import json
import pytest

from agent.suggestions import generate_suggestions
from agent.state import AgentState
from llm.providers.mock import MockProvider


@pytest.fixture
def mock_provider():
    return MockProvider()


async def test_generate_suggestions(mock_provider):
    mock_provider.set_response(
        "default",
        json.dumps({
            "suggestions": [
                "How does ZA Bank's market cap compare to Mox Bank?",
                "What is ZA Bank's total funding raised?",
                "Which Hong Kong bank has the highest market cap?",
            ]
        }),
    )
    state = AgentState(
        conversation_id="test",
        user_query="What is ZA Bank's market cap?",
        context=None,
        messages=[],
        result="ZA Bank's market cap is HKD 5 billion.",
    )
    suggestions = await generate_suggestions(
        state, mock_provider, entities=["ZA Bank"],
    )
    assert len(suggestions) >= 3
    assert all(isinstance(s, str) for s in suggestions)


async def test_generate_suggestions_malformed_json(mock_provider):
    mock_provider.set_response("default", "not json")
    state = AgentState(
        conversation_id="test",
        user_query="test",
        context=None,
        messages=[],
        result="some result",
    )
    suggestions = await generate_suggestions(state, mock_provider, entities=[])
    assert suggestions == []


async def test_generate_suggestions_uses_rule_based_output_with_context_without_llm():
    class NoLLMProvider:
        async def complete(self, messages, **kwargs):
            raise AssertionError("rule-based suggestions should skip LLM call")

    state = AgentState(
        conversation_id="test-context",
        user_query="Who is the CEO?",
        context=None,
        messages=[
            {
                "role": "context",
                "content": json.dumps(
                    {"component": "about", "data": {"bankName": "ZA Bank", "ceo": "Ada Lee"}}
                ),
            }
        ],
        result="ZA Bank CEO is Ada Lee.",
    )

    suggestions = await generate_suggestions(state, NoLLMProvider(), entities=[])

    assert len(suggestions) >= 3
    assert any("ZA Bank" in item for item in suggestions)
