"""Integration test: CatalogCache seeds run_agent so list_tables/get_schema
hit cache immediately, driving an SSE `tool_cache` trace without touching the
transport even on the first turn of a fresh conversation.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass

import httpx
import pytest

from agent.catalog_cache import CatalogCache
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
                json={"tables": [{"name": "financials", "columns": 3, "rows": 1}]},
            )
        if "schema" in path:
            self.counts["schema"] += 1
            return httpx.Response(
                200,
                json={
                    "table": "financials",
                    "columns": [{"name": "bank_name"}, {"name": "ceo"}, {"name": "market_cap"}],
                    "sample": [],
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


def _sequenced_provider(responses: list[str]) -> MockProvider:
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
async def test_catalog_cache_satisfies_list_tables_and_schema_without_transport():
    transport = _CountingTransport()
    http_client = httpx.AsyncClient(transport=transport, base_url="http://test:8080")
    ds_client = DataSourceClient(client=http_client, api_key="k")

    catalog = CatalogCache()
    await catalog.refresh(ds_client)
    # The catalog load itself calls list_tables + get_schema once each.
    assert transport.counts == {"tables": 1, "schema": 1, "query": 0}

    responses = [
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
                    "columns": ["bank_name", "ceo"],
                    "filters": [{"column": "bank_name", "op": "eq", "value": "ZA Bank"}],
                },
            }
        ),
        json.dumps({"action": "respond", "response": "ZA Bank CEO is Ronald Iu."}),
        json.dumps({"suggestions": []}),
    ]
    provider = _sequenced_provider(responses)

    state = AgentState(
        conversation_id="conv-catalog",
        user_query="Who is the CEO of ZA Bank?",
        context=None,
        messages=[{"role": "user", "content": "Who is the CEO of ZA Bank?"}],
    )
    q = asyncio.Queue()
    await run_agent(state, q, provider, ds_client, catalog_cache=catalog)

    assert state.status == "completed"
    # list_tables and get_schema should be served from catalog seed, not transport.
    assert transport.counts == {"tables": 1, "schema": 1, "query": 1}

    events = await _drain(q)
    cache_traces = [
        e for e in events if e["type"] == "trace" and e["data"].get("step") == "tool_cache"
    ]
    assert len(cache_traces) >= 2
