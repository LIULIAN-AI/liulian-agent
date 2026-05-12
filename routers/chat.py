from __future__ import annotations

import asyncio
import json
import os
import time
from uuid import uuid4

from fastapi import APIRouter, Header, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from agent.demo_scenarios import DemoScenario
from agent.demo_scenarios import run_demo_pipeline
from agent.loop import run_agent
from agent.provider_policy import resolve_provider_for_request
from agent.state import AgentState
from telemetry.session_logger import SessionLogger

router = APIRouter()


class ChatRequest(BaseModel):
    conversation_id: str | None = Field(
        default=None,
        description="Existing conversation ID to continue, or null for a new conversation",
    )
    message: str = Field(..., description="User message text")
    context: dict | None = Field(
        default=None, description="Injected frontend context card data (component name + fields)"
    )
    history: list[dict] = Field(
        default_factory=list, description="Previous conversation turns in [{role, content}] format"
    )


def _is_truthy(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _to_sse(event: dict) -> str:
    event_type = event["type"]
    event_data = json.dumps(event.get("data"))
    return f"event: {event_type}\ndata: {event_data}\n\n"


def _demo_unavailable_scenario() -> DemoScenario:
    return DemoScenario(
        id="demo-unavailable",
        pipeline=[
            {
                "type": "trace",
                "data": {"step": "intent", "detail": "Demo mode active without fixtures"},
            },
            {
                "type": "chunk",
                "data": {
                    "text": (
                        "Demo mode is enabled, but scripted fixtures are unavailable. "
                        "Please verify demo fixture files are present."
                    )
                },
            },
            {
                "type": "suggestions",
                "data": [
                    "Tell me about this bank",
                    "What services does this bank offer?",
                    "Compare HSBC and Standard Chartered",
                ],
            },
            {"type": "done", "data": {"conversation_id": "demo-unavailable"}},
        ],
    )


def _demo_response(request: ChatRequest, locale: str | None = None) -> StreamingResponse:
    from main import get_demo_matcher

    matcher = get_demo_matcher()
    scenario = (
        matcher.match(request.message, context=request.context)
        if matcher is not None
        else _demo_unavailable_scenario()
    )

    async def event_stream():
        async for event in run_demo_pipeline(scenario, locale=locale):
            yield _to_sse(event)
            if event["type"] == "done":
                break

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


_VALID_TIERS = {"retail", "enterprise"}
_VALID_ONLINE_MODES = {"always", "fallback", "ask"}


def _normalize_tier(raw: str | None) -> str:
    """Normalize user tier header to a known value, defaulting to retail."""
    if raw and raw.strip().lower() in _VALID_TIERS:
        return raw.strip().lower()
    return "retail"


def _normalize_online_mode(raw: str | None) -> str | None:
    """X-Online-Mode header → planner web-search policy. Returns None when
    absent or unrecognised, letting the planner fall through to its env
    default (legacy AGENT_WEB_SEARCH_MODE)."""
    if raw and raw.strip().lower() in _VALID_ONLINE_MODES:
        return raw.strip().lower()
    return None


def _live_response(
    request: ChatRequest,
    http_request: Request,
    x_user_region: str | None = None,
    x_user_tier: str | None = None,
    x_online_mode: str | None = None,
) -> StreamingResponse:
    event_queue: asyncio.Queue = asyncio.Queue()
    emitted_events: list[dict] = []
    session_logger = SessionLogger.from_env()
    started_monotonic = time.monotonic()
    request_received_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    forwarded_for = http_request.headers.get("x-forwarded-for", "")
    if forwarded_for.strip():
        client_ip = forwarded_for.split(",")[0].strip()
    else:
        client_ip = http_request.headers.get("x-real-ip", "").strip() or (
            (http_request.client.host or "").strip() if http_request.client is not None else ""
        )
    request_id = http_request.headers.get("x-request-id", "").strip() or str(uuid4())
    user_agent = http_request.headers.get("user-agent", "").strip()
    accept_language = http_request.headers.get("accept-language", "").strip() or None

    online_mode = _normalize_online_mode(x_online_mode)
    state = AgentState(
        conversation_id=request.conversation_id or str(uuid4()),
        user_query=request.message,
        context=request.context,
        messages=request.history + [{"role": "user", "content": request.message}],
        online_mode=online_mode,
    )

    # Provider and client are created from config at app startup.
    from main import (
        get_app_config,
        get_catalog_cache,
        get_conversation_memory,
        get_ds_client,
        get_provider,
        get_provider_registry,
    )

    provider_registry = get_provider_registry()
    if provider_registry is not None:
        provider, provider_decision = resolve_provider_for_request(
            registry=provider_registry,
            request_region=x_user_region,
            deployment_region=os.getenv("AGENT_DEPLOYMENT_REGION"),
            blocked_regions_raw=os.getenv("AGENT_GEMINI_BLOCKED_REGIONS"),
        )
    else:
        provider = get_provider()
        provider_decision = None
    ds_client = get_ds_client()
    app_config = get_app_config()
    max_tool_calls = app_config.agent.max_tool_calls if app_config is not None else 10
    conversation_memory = get_conversation_memory()
    catalog_cache = get_catalog_cache()

    user_tier = _normalize_tier(x_user_tier)

    task = asyncio.create_task(
        run_agent(
            state,
            event_queue,
            provider,
            ds_client,
            max_tool_calls=max_tool_calls,
            memory=conversation_memory,
            catalog_cache=catalog_cache,
            user_tier=user_tier,
            locale=accept_language,
        )
    )

    async def event_stream():
        try:
            while True:
                get_coro = event_queue.get()
                get_task = asyncio.ensure_future(get_coro)
                finished, _ = await asyncio.wait(
                    {get_task, task}, return_when=asyncio.FIRST_COMPLETED
                )
                if get_task in finished:
                    event = get_task.result()
                    emitted_events.append(event)
                    yield _to_sse(event)
                    if event["type"] == "done":
                        break
                elif task in finished:
                    get_task.cancel()
                    exc = task.exception() if not task.cancelled() else None
                    err_msg = str(exc) if exc else "Agent task ended unexpectedly"
                    error_event = {
                        "type": "response",
                        "data": {"text": f"Internal error: {err_msg}", "references": []},
                    }
                    emitted_events.append(error_event)
                    yield _to_sse(error_event)
                    done_event = {"type": "done", "data": None}
                    emitted_events.append(done_event)
                    yield _to_sse(done_event)
                    break
            if not task.done():
                await task
        finally:
            if not task.done():
                task.cancel()
                try:
                    await task
                except Exception:
                    pass
            response_completed_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            response_duration_ms = int((time.monotonic() - started_monotonic) * 1000)
            session_logger.log_chat_session(
                request_payload={
                    "conversation_id": state.conversation_id,
                    "message": request.message,
                    "context": request.context,
                    "history": request.history,
                },
                request_metadata={
                    "request_id": request_id,
                    "client_ip": client_ip,
                    "user_agent": user_agent,
                    "conversation_id": state.conversation_id,
                    "request_region": (x_user_region or "").strip().upper(),
                    "user_tier": user_tier,
                    "provider_policy": (
                        {
                            "requested_region": provider_decision.requested_region,
                            "deployment_region": provider_decision.deployment_region,
                            "effective_region": provider_decision.effective_region,
                            "gemini_blocked_regions": list(
                                provider_decision.gemini_blocked_regions
                            ),
                            "gemini_blocked": provider_decision.gemini_blocked,
                            "active_provider": provider_decision.active_provider,
                            "selected_provider": provider_decision.selected_provider,
                            "reason": provider_decision.reason,
                        }
                        if provider_decision is not None
                        else None
                    ),
                },
                timing={
                    "request_received_at": request_received_at,
                    "response_completed_at": response_completed_at,
                    "response_duration_ms": response_duration_ms,
                },
                state=state,
                events=emitted_events,
            )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post(
    "/agent/chat",
    summary="Chat with the Neobanker agent",
    description=(
        "Send a user message and receive a streamed SSE response. "
        "Events include `trace`, `chunk`, `references`, `reliability`, "
        "`suggestions`, and `done`. Pass `X-Demo-Mode: 1` for scripted "
        "fixture responses. `Accept-Language` controls locale for demo "
        "suggestions and UI-facing labels."
    ),
    tags=["chat"],
    response_class=StreamingResponse,
)
async def chat(
    request: ChatRequest,
    http_request: Request,
    x_demo_mode: str | None = Header(
        default=None, description="Enable scripted demo mode (1/true/yes)"
    ),
    x_user_region: str | None = Header(
        default=None, description="User region code (e.g. HK, SG, US) for provider routing"
    ),
    x_user_tier: str | None = Header(
        default=None, description="Platform tier: retail or enterprise"
    ),
    x_online_mode: str | None = Header(
        default=None, description="Web search policy: always, fallback, or ask"
    ),
) -> StreamingResponse:
    demo_active = _is_truthy(x_demo_mode) or _is_truthy(os.getenv("NEOBANKER_DEMO_MODE"))
    if demo_active:
        accept_language = http_request.headers.get("accept-language", "").strip() or None
        return _demo_response(request, locale=accept_language)
    return _live_response(
        request,
        http_request,
        x_user_region=x_user_region,
        x_user_tier=x_user_tier,
        x_online_mode=x_online_mode,
    )
