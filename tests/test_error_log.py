"""Tests for the persistent error log + JSON-coercion recovery helpers.

Also exercises the new list-recovery paths in ``intent.py`` and ``planner.py``
end-to-end through the MockProvider so we know the wiring works.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent.error_log import coerce_to_dict, record_recoverable_error
from agent.intent import classify_intent
from agent.planner import next_step
from agent.state import AgentState
from llm.providers.mock import MockProvider
from tools.registry import ToolRegistry


@pytest.fixture
def error_log_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "agent-errors.jsonl"
    monkeypatch.setenv("AGENT_ERROR_LOG_PATH", str(path))
    return path


@pytest.fixture
def mock_provider():
    return MockProvider()


@pytest.fixture
def registry():
    r = ToolRegistry()

    async def noop(x):
        return {}

    r.register("db_reader", "Read data from database", {"type": "object"}, noop)
    return r


def _make_state(query: str = "test query") -> AgentState:
    return AgentState(
        conversation_id="conv-test",
        user_query=query,
        context=None,
        messages=[{"role": "user", "content": query}],
    )


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


# ---------- coerce_to_dict ----------


def test_coerce_already_dict():
    result, strategy = coerce_to_dict({"a": 1})
    assert result == {"a": 1}
    assert strategy == "already_dict"


def test_coerce_unwraps_singleton_list():
    result, strategy = coerce_to_dict([{"action": "respond", "message": "hi"}])
    assert result == {"action": "respond", "message": "hi"}
    assert strategy == "unwrap_singleton_list"


def test_coerce_merges_list_of_dicts():
    result, strategy = coerce_to_dict([{"action": "respond"}, {"message": "hi"}])
    assert result == {"action": "respond", "message": "hi"}
    assert strategy == "merge_list_of_dicts"


def test_coerce_returns_none_for_scalar():
    result, strategy = coerce_to_dict("just a string")
    assert result is None
    assert strategy == "none"


def test_coerce_returns_none_for_list_of_scalars():
    result, strategy = coerce_to_dict([1, 2, 3])
    assert result is None
    assert strategy == "none"


# ---------- record_recoverable_error ----------


def test_record_writes_jsonl_entry(error_log_path: Path):
    record_recoverable_error(
        event="planner.non_dict_response",
        query="What is X?",
        raw=[{"action": "respond"}],
        recovered=True,
        strategy="unwrap_singleton_list",
        session_id="abc-123",
    )
    entries = _read_jsonl(error_log_path)
    assert len(entries) == 1
    entry = entries[0]
    assert entry["event"] == "planner.non_dict_response"
    assert entry["session_id"] == "abc-123"
    assert entry["recovered"] is True
    assert entry["strategy"] == "unwrap_singleton_list"
    assert "ts" in entry
    assert entry["query_preview"] == "What is X?"


def test_record_truncates_oversize_payload(error_log_path: Path):
    huge = "x" * 5000
    record_recoverable_error(
        event="test.huge",
        query="q",
        raw=huge,
        recovered=False,
        strategy="none",
    )
    entry = _read_jsonl(error_log_path)[0]
    assert "truncated" in entry["payload_preview"]
    assert len(entry["payload_preview"]) < 1100


def test_record_swallows_io_errors(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    bad_path = tmp_path / "no-such-dir" / "errors.jsonl"
    monkeypatch.setenv("AGENT_ERROR_LOG_PATH", str(bad_path))
    # Make mkdir fail too:
    monkeypatch.setattr(
        "agent.error_log.Path.mkdir",
        lambda *a, **kw: (_ for _ in ()).throw(OSError("nope")),
    )
    # Should not raise
    record_recoverable_error(
        event="test.io_failure",
        query="q",
        raw="r",
        recovered=False,
        strategy="none",
    )


# ---------- intent.py list-recovery wiring ----------


async def test_intent_recovers_singleton_list(mock_provider, error_log_path: Path):
    mock_provider.set_response(
        "classify",
        json.dumps([{"intent": "data_lookup", "entities": ["ZA Bank"], "metrics": ["ROE"]}]),
    )
    result = await classify_intent(_make_state("Tell me about ZA Bank"), mock_provider)
    assert result["intent"] == "data_lookup"
    assert "ZA Bank" in result["entities"]
    entries = _read_jsonl(error_log_path)
    assert len(entries) == 1
    assert entries[0]["event"] == "intent.non_dict_response"
    assert entries[0]["recovered"] is True
    assert entries[0]["strategy"] == "unwrap_singleton_list"


async def test_intent_logs_unrecoverable_scalar(mock_provider, error_log_path: Path):
    mock_provider.set_response("classify", json.dumps("just a string"))
    result = await classify_intent(_make_state(), mock_provider)
    assert result["intent"] == "conversation"
    entries = _read_jsonl(error_log_path)
    assert len(entries) == 1
    assert entries[0]["recovered"] is False
    assert entries[0]["strategy"] == "none"


async def test_intent_logs_json_decode_error(mock_provider, error_log_path: Path):
    mock_provider.set_response("classify", "not valid json {{{")
    result = await classify_intent(_make_state(), mock_provider)
    assert result["intent"] == "conversation"
    entries = _read_jsonl(error_log_path)
    assert len(entries) == 1
    assert entries[0]["event"] == "intent.json_decode_error"


async def test_intent_no_log_on_clean_dict_response(mock_provider, error_log_path: Path):
    mock_provider.set_response(
        "classify",
        json.dumps({"intent": "conversation", "entities": [], "metrics": []}),
    )
    await classify_intent(_make_state(), mock_provider)
    assert _read_jsonl(error_log_path) == []


# ---------- planner.py list-recovery wiring ----------


async def test_planner_recovers_singleton_list(mock_provider, registry, error_log_path: Path):
    mock_provider.set_response(
        "default",
        json.dumps([{"action": "respond", "message": "Here is the answer"}]),
    )
    result = await next_step(_make_state(), mock_provider, registry, intent="conversation")
    assert result["action"] == "respond"
    assert result["message"] == "Here is the answer"
    entries = _read_jsonl(error_log_path)
    assert len(entries) == 1
    assert entries[0]["event"] == "planner.non_dict_response"
    assert entries[0]["recovered"] is True


async def test_planner_returns_error_for_unrecoverable(
    mock_provider, registry, error_log_path: Path
):
    mock_provider.set_response("default", json.dumps([1, 2, 3]))
    result = await next_step(_make_state(), mock_provider, registry, intent="conversation")
    assert result["action"] == "error"
    entries = _read_jsonl(error_log_path)
    assert len(entries) == 1
    assert entries[0]["recovered"] is False
