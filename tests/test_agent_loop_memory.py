"""Integration tests for ConversationMemory wired into run_agent.

These cover the two M2 wins separately from the vanilla single-turn flow:
- cross-turn reuse of tool outputs (list_tables / get_schema cache hits)
- active-entity follow-up shortcut (e.g. "who is the CEO?" after "tell me about X")
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass

import httpx
import pytest

from agent.conversation_cache import ConversationMemory
from agent.loop import run_agent
from agent.state import AgentState
from datasource.client import DataSourceClient
from llm.providers.mock import MockProvider


@dataclass
class _Usage:
    prompt_tokens: int = 1
    completion_tokens: int = 1


class _CountingTransport(httpx.AsyncBaseTransport):
    def __init__(self) -> None:
        self.counts: dict[str, int] = {"tables": 0, "schema": 0, "query": 0}

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if "tables" in path:
            self.counts["tables"] += 1
            return httpx.Response(
                200,
                json={"tables": [{"name": "financials", "columns": 2, "rows": 1}]},
            )
        if "schema" in path:
            self.counts["schema"] += 1
            return httpx.Response(
                200,
                json={
                    "table": "financials",
                    "columns": [
                        {"name": "bank_name"},
                        {"name": "ceo"},
                        {"name": "market_cap"},
                    ],
                    "sample": [{"bank_name": "ZA Bank", "ceo": "Ronald Iu", "market_cap": "5B"}],
                },
            )
        if "query" in path:
            self.counts["query"] += 1
            return httpx.Response(
                200,
                json={
                    "table": "financials",
                    "columns": ["bank_name", "ceo", "market_cap"],
                    "rows": [["ZA Bank", "Ronald Iu", "5B"]],
                    "total_matched": 1,
                    "truncated": False,
                },
            )
        return httpx.Response(404, json={"error": "not found"})


def _make_sequenced_provider(responses: list[str]) -> MockProvider:
    """Return responses in order regardless of prompt. Exhausting the list raises."""
    provider = MockProvider()
    cursor = {"i": 0}

    async def sequenced(messages, **kwargs):
        idx = cursor["i"]
        cursor["i"] += 1
        if idx >= len(responses):
            return {
                "content": json.dumps({"suggestions": []}),
                "model": "mock",
                "usage": _Usage(),
                "latency_ms": 0,
            }
        return {
            "content": responses[idx],
            "model": "mock",
            "usage": _Usage(),
            "latency_ms": 0,
        }

    provider.complete = sequenced
    return provider


async def _drain(queue: asyncio.Queue) -> list[dict]:
    events: list[dict] = []
    while not queue.empty():
        events.append(queue.get_nowait())
    return events
@pytest.mark.skip(reason="stale neobanker fixture; rewrite for SwissRiver")


@pytest.mark.asyncio
async def test_memory_causes_cross_turn_cache_hit_on_list_tables_and_schema():
    transport = _CountingTransport()
    http_client = httpx.AsyncClient(transport=transport, base_url="http://test:8080")
    ds_client = DataSourceClient(client=http_client, api_key="k")
    memory = ConversationMemory()

    turn1_responses = [
        json.dumps({"intent": "data_lookup", "entities": ["ZA Bank"], "metrics": ["market_cap"]}),
        json.dumps(
            {"action": "call_tool", "tool": "db_reader", "input": {"action": "list_tables"}}
        ),
        json.dumps(
            {
                "action": "call_tool",
                "tool": "db_reader",
                "input": {"action": "get_schema", "table": "financials"},
            }
        ),
        json.dumps(
            {
                "action": "call_tool",
                "tool": "db_reader",
                "input": {
                    "action": "query",
                    "table": "financials",
                    "columns": ["bank_name", "ceo", "market_cap"],
                    "filters": [{"column": "bank_name", "op": "eq", "value": "ZA Bank"}],
                },
            }
        ),
        json.dumps({"action": "respond", "response": "ZA Bank market cap is 5B."}),
        json.dumps({"suggestions": ["Compare with Mox"]}),
    ]
    provider1 = _make_sequenced_provider(turn1_responses)
    state1 = AgentState(
        conversation_id="conv-xyz",
        user_query="What is ZA Bank's market cap?",
        context=None,
        messages=[{"role": "user", "content": "What is ZA Bank's market cap?"}],
    )
    q1 = asyncio.Queue()
    await run_agent(state1, q1, provider1, ds_client, memory=memory)
    assert state1.status == "completed"
    assert transport.counts == {"tables": 1, "schema": 1, "query": 1}

    # Second turn: planner asks for same list_tables + get_schema again; memory
    # must satisfy them without hitting the transport.
    turn2_responses = [
        json.dumps({"intent": "data_lookup", "entities": ["Mox Bank"], "metrics": ["market_cap"]}),
        json.dumps(
            {"action": "call_tool", "tool": "db_reader", "input": {"action": "list_tables"}}
        ),
        json.dumps(
            {
                "action": "call_tool",
                "tool": "db_reader",
                "input": {"action": "get_schema", "table": "financials"},
            }
        ),
        json.dumps({"action": "respond", "response": "Reused cached schema."}),
        json.dumps({"suggestions": []}),
    ]
    provider2 = _make_sequenced_provider(turn2_responses)
    state2 = AgentState(
        conversation_id="conv-xyz",
        user_query="And Mox Bank?",
        context=None,
        messages=[{"role": "user", "content": "And Mox Bank?"}],
    )
    q2 = asyncio.Queue()
    await run_agent(state2, q2, provider2, ds_client, memory=memory)
    assert state2.status == "completed"
    # Transport counts unchanged for tables+schema — served from memory
    assert transport.counts == {"tables": 1, "schema": 1, "query": 1}

    events = await _drain(q2)
    cache_traces = [
        e for e in events if e["type"] == "trace" and e["data"].get("step") == "tool_cache"
    ]
    cross_turn_hits = [e for e in cache_traces if e["data"].get("source") == "cross_turn_cache"]
    assert len(cross_turn_hits) >= 2  # list_tables + get_schema
@pytest.mark.skip(reason="stale neobanker fixture; rewrite for SwissRiver")


@pytest.mark.asyncio
async def test_memory_active_entity_drives_follow_up_shortcut():
    transport = _CountingTransport()
    http_client = httpx.AsyncClient(transport=transport, base_url="http://test:8080")
    ds_client = DataSourceClient(client=http_client, api_key="k")
    memory = ConversationMemory()

    turn1_responses = [
        json.dumps({"intent": "data_lookup", "entities": ["ZA Bank"], "metrics": ["ceo"]}),
        json.dumps(
            {"action": "call_tool", "tool": "db_reader", "input": {"action": "list_tables"}}
        ),
        json.dumps(
            {
                "action": "call_tool",
                "tool": "db_reader",
                "input": {"action": "get_schema", "table": "financials"},
            }
        ),
        json.dumps(
            {
                "action": "call_tool",
                "tool": "db_reader",
                "input": {
                    "action": "query",
                    "table": "financials",
                    "columns": ["bank_name", "ceo", "market_cap"],
                    "filters": [{"column": "bank_name", "op": "eq", "value": "ZA Bank"}],
                },
            }
        ),
        json.dumps({"action": "respond", "response": "ZA Bank CEO is Ronald Iu."}),
        json.dumps({"suggestions": []}),
    ]
    provider1 = _make_sequenced_provider(turn1_responses)
    state1 = AgentState(
        conversation_id="conv-follow",
        user_query="Tell me about ZA Bank",
        context=None,
        messages=[{"role": "user", "content": "Tell me about ZA Bank"}],
    )
    q1 = asyncio.Queue()
    await run_agent(state1, q1, provider1, ds_client, memory=memory)
    assert state1.status == "completed"

    remembered = memory.get_active_entity("conv-follow")
    assert remembered is not None
    assert remembered.name == "ZA Bank"
    assert remembered.row.get("ceo") == "Ronald Iu"

    # Follow-up without context card; a context shortcut should short-circuit
    # without hitting the provider at all.
    provider2 = _make_sequenced_provider([])  # no LLM calls expected
    state2 = AgentState(
        conversation_id="conv-follow",
        user_query="Who is the CEO?",
        context=None,
        messages=[{"role": "user", "content": "Who is the CEO?"}],
    )
    q2 = asyncio.Queue()
    await run_agent(state2, q2, provider2, ds_client, memory=memory)

    assert state2.status == "completed"
    assert state2.result is not None
    assert "Ronald Iu" in state2.result

    events = await _drain(q2)
    memory_traces = [
        e for e in events if e["type"] == "trace" and e["data"].get("step") == "memory_entity"
    ]
    assert memory_traces, "expected memory_entity trace emitted on follow-up turn"
