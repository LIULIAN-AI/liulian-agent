from __future__ import annotations

import json
from typing import Any

from agent.error_log import coerce_to_dict, record_recoverable_error
from agent.state import AgentState
from llm.harness import call_llm
from prompts.intent import build_intent_messages

VALID_INTENTS = {
    "data_lookup",
    "comparison",
    "calculation",
    "analysis",
    "conversation",
    "account_opening",
}
VALID_SEGMENTS = {"retail", "corporate"}
VALID_ENTITY_TYPES = {"personal", "business"}


async def classify_intent(state: AgentState, provider: Any) -> dict[str, Any]:
    messages = build_intent_messages(state.user_query, state.context)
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
            event="intent.json_decode_error",
            query=state.user_query,
            raw=raw_content,
            recovered=False,
            strategy="fallback_default",
            session_id=state.conversation_id,
        )
        return {
            "intent": "conversation",
            "entities": [],
            "metrics": [],
            "customer_segment": None,
            "account_opening": None,
        }

    # Try to coerce non-dict payloads (e.g. ``[{...}]``) into a usable dict
    # before falling back. Persist a record either way so the upcoming
    # admin platform has visibility into LLM-output drift.
    result, strategy = coerce_to_dict(parsed)
    if strategy != "already_dict":
        record_recoverable_error(
            event="intent.non_dict_response",
            query=state.user_query,
            raw=parsed,
            recovered=result is not None,
            strategy=strategy,
            session_id=state.conversation_id,
        )
    if result is None:
        return {
            "intent": "conversation",
            "entities": [],
            "metrics": [],
            "customer_segment": None,
            "account_opening": None,
        }

    if result.get("intent") not in VALID_INTENTS:
        result["intent"] = "conversation"
    result.setdefault("entities", [])
    result.setdefault("metrics", [])
    segment = result.get("customer_segment")
    if isinstance(segment, str):
        segment = segment.strip().lower()
    if segment not in VALID_SEGMENTS:
        segment = None
    result["customer_segment"] = segment

    account_opening = result.get("account_opening")
    if isinstance(account_opening, dict):
        entity_type = account_opening.get("entity_type")
        if isinstance(entity_type, str):
            entity_type = entity_type.strip().lower()
        if entity_type not in VALID_ENTITY_TYPES:
            entity_type = None
        registration_region = account_opening.get("registration_region")
        if not isinstance(registration_region, str) or not registration_region.strip():
            registration_region = None
        else:
            registration_region = registration_region.strip()
        target_open_region = account_opening.get("target_open_region")
        if not isinstance(target_open_region, str) or not target_open_region.strip():
            target_open_region = None
        else:
            target_open_region = target_open_region.strip()
        raw_needs = account_opening.get("special_needs") or []
        if isinstance(raw_needs, str):
            raw_needs = [raw_needs]
        special_needs = [
            str(n).strip().lower()
            for n in raw_needs
            if isinstance(n, (str, int, float)) and str(n).strip()
        ]
        result["account_opening"] = {
            "entity_type": entity_type,
            "registration_region": registration_region,
            "target_open_region": target_open_region,
            "special_needs": special_needs,
        }
    else:
        result["account_opening"] = None
    return result
