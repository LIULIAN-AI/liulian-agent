from __future__ import annotations

import json
from typing import Any

from agent.context_memory import extract_context_entity, extract_latest_context_data
from agent.state import AgentState
from llm.harness import call_llm
from prompts.suggestions import build_suggestions_messages


def _build_history_summary(state: AgentState) -> str:
    snippets: list[str] = []
    for message in state.messages[-8:]:
        role = str(message.get("role", "")).strip().lower()
        content = str(message.get("content", "")).strip()
        if not content:
            continue
        if role == "context":
            snippets.append(f"context={content[:120]}")
        elif role in {"user", "assistant"}:
            snippets.append(f"{role}={content[:120]}")
    return " | ".join(snippets)


_TEMPLATES: dict[str, dict[str, list[str]]] = {
    "enterprise": {
        "en": [
            "What is {entity}'s capital adequacy ratio vs peers?",
            "Compare {entity}'s fee income structure with top 3 competitors.",
            "What regulatory actions or HKMA circulars affect {entity}?",
            "Show {entity}'s full product matrix by customer segment.",
        ],
        "zh-CN": [
            "{entity} 的资本充足率与同业相比如何？",
            "对比 {entity} 与前三大竞争对手的手续费收入结构。",
            "有哪些监管措施或金管局通函影响 {entity}？",
            "按客户细分展示 {entity} 的完整产品矩阵。",
        ],
        "zh-HK": [
            "{entity} 嘅資本充足率同同業相比點樣？",
            "對比 {entity} 同前三大競爭對手嘅手續費收入結構。",
            "有邊啲監管措施或金管局通函影響 {entity}？",
            "按客戶細分展示 {entity} 嘅完整產品矩陣。",
        ],
    },
    "retail": {
        "en": [
            "What is {entity}'s latest revenue trend?",
            "How does {entity} compare with key competitors?",
            "What are the main risks for {entity}?",
            "Show key products and pricing for {entity}.",
        ],
        "zh-CN": [
            "{entity} 最新的收入趋势是什么？",
            "{entity} 与主要竞争对手相比如何？",
            "{entity} 面临的主要风险有哪些？",
            "展示 {entity} 的核心产品和定价。",
        ],
        "zh-HK": [
            "{entity} 最新嘅收入趨勢係點？",
            "{entity} 同主要競爭對手相比點樣？",
            "{entity} 面對嘅主要風險有邊啲？",
            "展示 {entity} 嘅核心產品同定價。",
        ],
    },
    "ceo": {
        "en": ["What is {entity} CEO's background?"],
        "zh-CN": ["{entity} CEO 的背景是什么？"],
        "zh-HK": ["{entity} CEO 嘅背景係點？"],
    },
}


def _resolve_locale(locale: str | None) -> str:
    if not locale:
        return "en"
    normalized = locale.lower().strip()
    if normalized.startswith("zh-hk") or normalized.startswith("zh-tw"):
        return "zh-HK"
    if normalized.startswith("zh"):
        return "zh-CN"
    return "en"


def _build_rule_based_suggestions(
    state: AgentState,
    entities: list[str],
    user_tier: str = "retail",
    locale: str | None = None,
) -> list[str]:
    context_data = extract_latest_context_data(state.context, state.messages)
    context_entity = extract_context_entity(context_data)
    primary_entity = (entities[0] if entities else "") or context_entity

    if not primary_entity:
        return []

    lang = _resolve_locale(locale)
    tier_key = "enterprise" if user_tier == "enterprise" else "retail"
    templates = _TEMPLATES[tier_key].get(lang, _TEMPLATES[tier_key]["en"])
    suggestions = [t.replace("{entity}", primary_entity) for t in templates]

    if context_data and context_data.get("ceo"):
        ceo_templates = _TEMPLATES["ceo"].get(lang, _TEMPLATES["ceo"]["en"])
        suggestions.insert(1, ceo_templates[0].replace("{entity}", primary_entity))

    deduplicated: list[str] = []
    seen: set[str] = set()
    for item in suggestions:
        normalized = item.strip()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        deduplicated.append(normalized)
        if len(deduplicated) >= 5:
            break
    return deduplicated


async def generate_suggestions(
    state: AgentState,
    provider: Any,
    entities: list[str],
    user_tier: str = "retail",
    locale: str | None = None,
) -> list[str]:
    rule_based = _build_rule_based_suggestions(
        state, entities=entities, user_tier=user_tier, locale=locale
    )
    if len(rule_based) >= 3:
        return rule_based

    history_summary = _build_history_summary(state)
    messages = build_suggestions_messages(
        query=state.user_query,
        result_summary=state.result or "",
        entities=entities,
        history_summary=history_summary,
    )

    response = await call_llm(messages=messages, provider=provider, json_mode=True)
    state.token_usage.accumulate(
        prompt=response.usage.prompt_tokens,
        completion=response.usage.completion_tokens,
    )

    try:
        result = json.loads(response.content)
        suggestions = result.get("suggestions", [])
        if isinstance(suggestions, list) and all(isinstance(s, str) for s in suggestions):
            return suggestions[:5]
    except (json.JSONDecodeError, TypeError):
        pass

    return []
