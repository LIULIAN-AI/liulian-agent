"""B1 regression: context shortcut must not reuse a cached identifier
(e.g., the CEO's name) when the user follows up asking for a deeper
attribute (background, experience, biography).
"""

from __future__ import annotations

import asyncio
import json

import httpx
import pytest

from agent.loop import _answer_from_context, _query_asks_for_deeper_attribute, run_agent
from agent.state import AgentState
from datasource.client import DataSourceClient


# ---------------------------------------------------------------------------
# Pure-function tests for _answer_from_context and the deepener detector
# ---------------------------------------------------------------------------


def test_shallow_ceo_name_returns_from_snapshot():
    context = {"bankName": "ZA Bank", "ceo": "Ada Lee"}
    assert _answer_from_context("Who is the CEO?", context) == (
        "Based on current context, ZA Bank's CEO is Ada Lee."
    )


def test_background_question_declines_when_snapshot_lacks_the_field():
    """Before B1 fix, this returned the CEO's name. Must now decline."""
    context = {"bankName": "ZA Bank", "ceo": "Ada Lee"}
    assert _answer_from_context("What is the CEO's background?", context) is None


def test_background_question_uses_snapshot_when_deep_field_present():
    context = {
        "bankName": "ZA Bank",
        "ceo": "Ada Lee",
        "ceoBackground": "Former CFO at HSBC HK; 15 years in retail banking.",
    }
    answer = _answer_from_context("What is the CEO's background?", context)
    assert answer is not None
    assert "Former CFO" in answer
    assert "ZA Bank" in answer


def test_experience_keyword_declines_shallow_ceo():
    context = {"bankName": "ZA Bank", "ceo": "Ada Lee"}
    assert _answer_from_context("What's the CEO's experience?", context) is None


def test_bio_keyword_declines_shallow_ceo():
    context = {"bankName": "ZA Bank", "ceo": "Ada Lee"}
    assert _answer_from_context("CEO bio please", context) is None


def test_chinese_deepener_declines_shallow_ceo():
    context = {"bankName": "ZA Bank", "ceo": "Ada Lee"}
    assert _answer_from_context("CEO 的履历", context) is None
    assert _answer_from_context("CEO 背景", context) is None


def test_shallow_ceo_still_works_for_plain_identifier_question():
    """Regression: make sure we didn't break the baseline shortcut."""
    context = {"bankName": "ZA Bank", "ceo": "Ada Lee"}
    for query in ("who is the CEO", "CEO?", "who's the CEO of ZA Bank"):
        assert _answer_from_context(query, context) is not None


def test_founder_background_flow_matches_ceo_flow():
    context = {"bankName": "ZA Bank", "founder": "John Doe"}
    assert _answer_from_context("Who is the founder?", context) is not None
    assert _answer_from_context("What is the founder's background?", context) is None


def test_location_question_unaffected_by_deepener_detector():
    context = {"bankName": "ZA Bank", "location": "Hong Kong"}
    assert _answer_from_context("Where is it located?", context) is not None


def test_revenue_question_still_answered():
    context = {"bankName": "ZA Bank", "revenue": "10B"}
    assert _answer_from_context("What is the revenue?", context) is not None


def test_deepener_detector_hits_english_and_chinese_markers():
    assert _query_asks_for_deeper_attribute("what is his background")
    assert _query_asks_for_deeper_attribute("tell me more about the ceo")
    assert _query_asks_for_deeper_attribute("ceo 履历")
    assert not _query_asks_for_deeper_attribute("who is the ceo")
    assert not _query_asks_for_deeper_attribute("what is the revenue")


# ---------------------------------------------------------------------------
# Integration: run_agent must not answer "background" from cached snapshot
# ---------------------------------------------------------------------------


class _QueryTransport(httpx.AsyncBaseTransport):
    """Minimal transport used only to satisfy DataSourceClient construction
    in the integration test; the test asserts the planner path is taken by
    checking that an LLM call is attempted, not that any tool executes.
    """

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"tables": []})


@pytest.fixture
def ds_client():
    transport = _QueryTransport()
    http = httpx.AsyncClient(transport=transport, base_url="http://test:8080")
    return DataSourceClient(client=http, api_key="k")


async def test_background_followup_escalates_to_planner(ds_client):
    """End-to-end: when the card injects {ceo: "Ada Lee"} and the user asks
    for the CEO's background, run_agent MUST call the LLM (planner path)
    rather than returning the cached name via the shortcut."""

    llm_calls: list[str] = []

    class _RecordingProvider:
        async def complete(self, messages, **kwargs):
            llm_calls.append(str(messages)[:200])
            # Intent classifier is called first; return a data_lookup so we
            # progress past it but don't actually need tool execution here.
            return {
                "content": json.dumps(
                    {"intent": "data_lookup", "entities": ["ZA Bank"], "metrics": ["background"]}
                ),
                "model": "mock",
                "usage": type("U", (), {"prompt_tokens": 1, "completion_tokens": 1})(),
                "latency_ms": 0,
            }

    state = AgentState(
        conversation_id="b1-regression",
        user_query="What is the CEO's background?",
        context=None,
        messages=[
            {
                "role": "context",
                "content": json.dumps(
                    {
                        "component": "about",
                        "data": {"bankName": "ZA Bank", "ceo": "Ada Lee"},
                    }
                ),
            },
            {"role": "user", "content": "What is the CEO's background?"},
        ],
    )
    queue: asyncio.Queue = asyncio.Queue()

    await run_agent(state, queue, _RecordingProvider(), ds_client, max_tool_calls=1)

    # The shortcut must NOT have short-circuited with the cached CEO name.
    assert state.result != "Based on current context, ZA Bank's CEO is Ada Lee."
    # At least one LLM call must have been attempted (planner path engaged).
    assert llm_calls, "planner must be invoked; shortcut must not answer"

    # Drain the queue and verify the decline trace was emitted.
    events: list[dict] = []
    while not queue.empty():
        events.append(queue.get_nowait())
    decline = [
        e
        for e in events
        if e["type"] == "trace" and e["data"].get("step") == "context_shortcut_decline"
    ]
    assert decline, "expected a context_shortcut_decline trace when deepener detected"


async def test_name_followup_still_uses_shortcut(ds_client):
    """Regression guard: plain "who is the CEO" must STILL hit the shortcut
    and must NOT call the LLM (baseline M2 behavior preserved)."""

    class _NoLLMProvider:
        async def complete(self, messages, **kwargs):
            raise AssertionError("shortcut should have answered without LLM")

    state = AgentState(
        conversation_id="b1-baseline",
        user_query="Who is the CEO?",
        context=None,
        messages=[
            {
                "role": "context",
                "content": json.dumps(
                    {
                        "component": "about",
                        "data": {"bankName": "ZA Bank", "ceo": "Ada Lee"},
                    }
                ),
            },
            {"role": "user", "content": "Who is the CEO?"},
        ],
    )
    queue: asyncio.Queue = asyncio.Queue()

    await run_agent(state, queue, _NoLLMProvider(), ds_client, max_tool_calls=1)

    assert state.status == "completed"
    assert "Ada Lee" in (state.result or "")
    assert len(state.tool_calls) == 0
