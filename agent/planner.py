from __future__ import annotations

import json
import os
from typing import Any

from agent.context_memory import extract_context_entity
from agent.error_log import coerce_to_dict, record_recoverable_error
from agent.state import AgentState
from llm.harness import call_llm
from prompts.planner import build_next_step_messages
from tools.registry import ToolRegistry


_FRONTEND_TO_PLANNER_MODE = {
    # Frontend-facing values come from the X-Online-Mode header. They are
    # mapped to the canonical planner vocabulary so the prompt rules
    # below can stay in one place. "fallback" preserves the legacy `auto`
    # behaviour (auto-call web_search when DB returns nothing); "always"
    # is new and forces a parallel web_search alongside the DB lookup.
    "ask": "ask",
    "fallback": "auto",
    "always": "always",
}


def _web_search_mode(state_override: str | None = None) -> str:
    """Resolve the planner's web-search policy.

    Priority order:
      1. Explicit per-request override from the X-Online-Mode header
         (carried on AgentState.online_mode).
      2. AGENT_WEB_SEARCH_MODE env var (legacy operator-facing knob).
      3. "ask" — preserves the original UX where the user is offered a
         confirm-button before any web call.
    """
    if state_override:
        mapped = _FRONTEND_TO_PLANNER_MODE.get(state_override.strip().lower())
        if mapped:
            return mapped
    mode = (os.getenv("AGENT_WEB_SEARCH_MODE") or "ask").strip().lower()
    if mode in ("ask", "auto", "always"):
        return mode
    return "ask"


async def next_step(
    state: AgentState,
    provider: Any,
    registry: ToolRegistry,
    intent: str,
    catalog_summary: str | None = None,
    user_tier: str = "retail",
) -> dict[str, Any]:
    tools_json = json.dumps(registry.list_tools())
    tool_call_dicts = [
        {"tool": tc.tool, "input": tc.input, "output": tc.output} for tc in state.tool_calls
    ]

    intent_hints: dict[str, Any] = {}
    if state.intent_result:
        segment = state.intent_result.get("customer_segment")
        if segment in ("retail", "corporate"):
            intent_hints["customer_segment"] = segment
        account_opening = state.intent_result.get("account_opening")
        if isinstance(account_opening, dict) and any(
            account_opening.get(k)
            for k in ("entity_type", "registration_region", "target_open_region", "special_needs")
        ):
            intent_hints["account_opening"] = account_opening

    context_entity = extract_context_entity(state.context)
    if context_entity:
        intent_hints["context_entity"] = context_entity

    intent_hints["web_search_mode"] = _web_search_mode(state.online_mode)
    intent_hints["user_tier"] = user_tier

    chat_history = [
        msg
        for msg in state.messages[:-1]
        if isinstance(msg, dict) and msg.get("role") in ("user", "assistant")
    ]

    messages = build_next_step_messages(
        query=state.user_query,
        intent=intent,
        tool_calls=tool_call_dicts,
        tools_json=tools_json,
        context=state.context,
        catalog_summary=catalog_summary,
        intent_hints=intent_hints or None,
        chat_history=chat_history or None,
        user_tier=user_tier,
    )

    response = await call_llm(messages=messages, provider=provider, json_mode=True)
    state.token_usage.accumulate(
        prompt=response.usage.prompt_tokens,
        completion=response.usage.completion_tokens,
    )

    raw_content = response.content
    try:
        parsed = json.loads(raw_content)
    except json.JSONDecodeError:
        record_recoverable_error(
            event="planner.json_decode_error",
            query=state.user_query,
            raw=raw_content,
            recovered=False,
            strategy="fallback_default",
            session_id=state.conversation_id,
        )
        return {
            "action": "error",
            "message": f"LLM returned invalid JSON: {raw_content[:200]}",
        }

    # Try to coerce non-dict payloads. The most common drift mode is the LLM
    # wrapping its single planned action in a one-element array, which we
    # can safely unwrap. Always log so we can monitor frequency.
    result, strategy = coerce_to_dict(parsed)
    if strategy != "already_dict":
        record_recoverable_error(
            event="planner.non_dict_response",
            query=state.user_query,
            raw=parsed,
            recovered=result is not None,
            strategy=strategy,
            session_id=state.conversation_id,
        )
    if result is None:
        return {
            "action": "error",
            "message": f"LLM returned non-object JSON: {str(parsed)[:200]}",
        }

    action = result.get("action")
    if action not in ("call_tool", "respond", "error"):
        return {"action": "error", "message": f"Unknown action from LLM: {action}"}

    return result
