from agent.state import AgentState, ToolCallRecord, TokenUsage


def test_agent_state_creation():
    state = AgentState(
        conversation_id="conv-1",
        user_query="What is ZA Bank's market cap?",
        context=None,
        messages=[{"role": "user", "content": "What is ZA Bank's market cap?"}],
    )
    assert state.conversation_id == "conv-1"
    assert state.status == "running"
    assert state.tool_calls == []
    assert state.suggestions == []
    assert state.result is None
    assert state.error is None
    assert state.token_usage.prompt_tokens == 0
    assert state.token_usage.completion_tokens == 0


def test_token_usage_accumulate():
    usage = TokenUsage()
    usage.accumulate(prompt=100, completion=50)
    usage.accumulate(prompt=200, completion=75)
    assert usage.prompt_tokens == 300
    assert usage.completion_tokens == 125
    assert usage.total_tokens == 425


def test_tool_call_record_creation():
    record = ToolCallRecord(
        tool="db_reader",
        input={"action": "list_tables"},
        output={"tables": ["company"]},
        duration_ms=150,
        timestamp="2026-04-07T10:00:00Z",
    )
    assert record.tool == "db_reader"
    assert record.duration_ms == 150


def test_agent_state_with_context():
    state = AgentState(
        conversation_id="conv-2",
        user_query="Tell me about this bank",
        context={"component": "about", "data": {"bank_name": "ZA Bank"}},
        messages=[],
    )
    assert state.context["component"] == "about"
    assert state.context["data"]["bank_name"] == "ZA Bank"
