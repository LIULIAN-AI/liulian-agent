from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from typing import Any

from agent.catalog_cache import CatalogCache
from agent.context_memory import extract_context_entity, extract_latest_context_data
from agent.conversation_cache import ConversationMemory, EntitySnapshot
from agent.error_log import record_recoverable_error
from agent.intent import classify_intent
from agent.intent_shortcuts import detect_shortcut_intent
from agent.planner import next_step
from agent.state import AgentState, ToolCallRecord
from agent.suggestions import generate_suggestions
from datasource.client import DataSourceClient
from tools.station_matcher import match_stations
from tools.query_forecasts import query_forecasts
from tools.recommend_model import recommend_model
from tools.compute_metric import compute_metric
from tools.create_alert_rule import create_alert_rule
from tools.web_search import web_search
from agent.reliability import synthesize_reliability
from tools.registry import ToolRegistry

logger = logging.getLogger(__name__)


_BANK_NAME_COLUMN_CANDIDATES = (
    "bank_name",
    "bankname",
    "name",
    "company_name",
    "companyname",
    "full_name",
    "fullname",
)
_TABLE_FIELD_LABELS: dict[str, str] = {
    "ceo": "CEO",
    "founder": "Founder",
    "market_cap": "Market cap",
    "revenue": "Revenue",
    "country": "Country",
    "location": "Location",
    "founded": "Founded",
    "established_time": "Established",
    "company_size": "Company size",
}


def _is_meaningful_snapshot_value(value: str) -> bool:
    normalized = value.strip().lower()
    return normalized not in {"", "-", "/", ".", "n/a", "na", "null", "none"}


def _provider_has_missing_api_key(provider: Any) -> bool:
    if not hasattr(provider, "api_key"):
        return False
    api_key = getattr(provider, "api_key")
    if api_key is None:
        return True
    if isinstance(api_key, str) and not api_key.strip():
        return True
    return False


def _extract_bank_name_from_query(query: str) -> str | None:
    normalized = query.strip()
    if not normalized:
        return None

    patterns = (
        r"tell me about(?: the)? (?P<bank>.+)$",
        r"what do you know about(?: the)? (?P<bank>.+)$",
        r"介绍一下(?P<bank>.+)$",
        r"说说(?P<bank>.+)$",
    )
    for pattern in patterns:
        match = re.search(pattern, normalized, flags=re.IGNORECASE)
        if not match:
            continue
        bank = match.group("bank").strip().strip("?.!,;: ")
        if bank:
            return bank
    return None


def _extract_table_name(entry: Any) -> str:
    if isinstance(entry, dict):
        name = entry.get("name")
        return str(name).strip() if isinstance(name, str) else ""
    return str(entry).strip() if isinstance(entry, str) else ""


def _extract_column_names(schema: dict[str, Any]) -> list[str]:
    result: list[str] = []
    for entry in schema.get("columns", []):
        if isinstance(entry, dict):
            name = entry.get("name")
            if isinstance(name, str) and name.strip():
                result.append(name.strip())
        elif isinstance(entry, str) and entry.strip():
            result.append(entry.strip())
    return result


def _pick_bank_name_column(columns: list[str]) -> str | None:
    lowered_lookup = {column.lower(): column for column in columns}
    for candidate in _BANK_NAME_COLUMN_CANDIDATES:
        if candidate in lowered_lookup:
            return lowered_lookup[candidate]
    return None


def _select_lookup_columns(columns: list[str], bank_name_column: str) -> list[str]:
    selected: list[str] = [bank_name_column]
    for column in _TABLE_FIELD_LABELS:
        for existing in columns:
            if existing.lower() == column and existing not in selected:
                selected.append(existing)

    for column in columns:
        if column not in selected:
            selected.append(column)
        if len(selected) >= 8:
            break
    return selected


def _row_to_dict(columns: list[str], row: Any) -> dict[str, Any]:
    if isinstance(row, dict):
        return row
    if isinstance(row, list):
        return {columns[index]: row[index] for index in range(min(len(columns), len(row)))}
    return {}


def _resolve_snapshot_name(bank_name: str, row: dict[str, Any], bank_column: str) -> str:
    return str(row.get(bank_column) or bank_name).strip() or bank_name


def _collect_snapshot_details(row: dict[str, Any]) -> list[str]:
    details: list[str] = []
    for key, label in _TABLE_FIELD_LABELS.items():
        value = None
        for row_key, row_value in row.items():
            if isinstance(row_key, str) and row_key.lower() == key:
                value = row_value
                break
        if value is None:
            continue
        text = str(value).strip()
        if not _is_meaningful_snapshot_value(text):
            continue
        details.append(f"{label}: {text}")
    return details


def _render_row_snapshot(bank_name: str, row: dict[str, Any], bank_column: str) -> str:
    resolved_name = _resolve_snapshot_name(bank_name, row, bank_column)
    details = _collect_snapshot_details(row)
    if not details:
        return f"I found {resolved_name} in local data, but no additional profile fields are available."
    return f"I found {resolved_name} in local data. " + "; ".join(details[:5]) + "."


async def _answer_without_llm(query: str, ds_client: DataSourceClient) -> str | None:
    bank_name = _extract_bank_name_from_query(query)
    if not bank_name:
        return None

    tables_payload = await ds_client.list_tables()
    tables = tables_payload.get("tables", [])
    if not isinstance(tables, list):
        return None

    fallback_message: str | None = None

    for table_entry in tables:
        table_name = _extract_table_name(table_entry)
        if not table_name:
            continue

        schema = await ds_client.get_schema(table_name)
        columns = _extract_column_names(schema)
        if not columns:
            continue

        bank_column = _pick_bank_name_column(columns)
        if not bank_column:
            continue

        lookup_columns = _select_lookup_columns(columns, bank_column)
        for operator in ("eq", "contains"):
            result = await ds_client.query(
                table=table_name,
                columns=lookup_columns,
                filters=[{"column": bank_column, "op": operator, "value": bank_name}],
                limit=1,
            )
            rows = result.get("rows", [])
            if not isinstance(rows, list) or not rows:
                continue
            output_columns = result.get("columns")
            normalized_columns = (
                output_columns if isinstance(output_columns, list) else lookup_columns
            )
            row_data = _row_to_dict(normalized_columns, rows[0])
            if row_data:
                details = _collect_snapshot_details(row_data)
                resolved_name = _resolve_snapshot_name(bank_name, row_data, bank_column)
                if details:
                    return f"I found {resolved_name} in local data. " + "; ".join(details[:5]) + "."
                if fallback_message is None:
                    fallback_message = (
                        f"I found {resolved_name} in local data, "
                        "but no additional profile fields are available."
                    )
    return fallback_message


def _build_missing_llm_setup_message() -> str:
    return (
        "LLM provider key is missing. Please configure ZHIPUAI_API_KEY "
        "(or GEMINI_API_KEY as fallback) and restart the agent. "
        "You can still use context-card follow-up questions in the meantime."
    )


def _build_missing_key_finance_suggestions(query: str) -> list[str]:
    bank_name = _extract_bank_name_from_query(query)
    if bank_name:
        return [
            f"What are {bank_name}'s key products and customer segments?",
            f"How has {bank_name}'s revenue trend changed over recent periods?",
            f"What are the major risk factors for {bank_name} this year?",
        ]
    return [
        "Compare two digital banks on revenue, profitability, and customer scale.",
        "Summarize the latest operating trend for this bank.",
        "List the most important risk indicators to monitor for this bank.",
    ]


def _tool_cache_key(tool_name: str, tool_input: dict[str, Any]) -> str:
    normalized_input = json.dumps(tool_input, sort_keys=True, ensure_ascii=False, default=str)
    return f"{tool_name}:{normalized_input}"


def _entity_from_query_call(
    tool_input: dict[str, Any], tool_output: dict[str, Any]
) -> EntitySnapshot | None:
    """Capture an active entity from a successful single-row query.

    A follow-up-friendly entity is one that was explicitly filtered on a
    name-like column and returned exactly one hit. Multi-row results are
    too ambiguous for implicit context reuse.
    """
    if tool_input.get("action") != "query":
        return None
    filters = tool_input.get("filters") or []
    name_value: str | None = None
    name_column: str | None = None
    for candidate in filters:
        if not isinstance(candidate, dict):
            continue
        column = str(candidate.get("column", "")).strip()
        if not column:
            continue
        if column.lower() not in _BANK_NAME_COLUMN_CANDIDATES:
            continue
        value = candidate.get("value")
        if isinstance(value, str) and value.strip():
            name_column = column
            name_value = value.strip()
            break
    if not name_column or not name_value:
        return None
    rows = tool_output.get("rows") if isinstance(tool_output, dict) else None
    if not isinstance(rows, list) or len(rows) != 1:
        return None
    columns = tool_output.get("columns") if isinstance(tool_output, dict) else None
    if not isinstance(columns, list):
        return None
    row_dict = _row_to_dict([str(c) for c in columns], rows[0])
    if not row_dict:
        return None
    resolved_name = _resolve_snapshot_name(name_value, row_dict, name_column)
    return EntitySnapshot(
        name=resolved_name,
        source_table=str(tool_input.get("table", "")).strip(),
        name_column=name_column,
        row=row_dict,
    )


def _entity_to_context_payload(entity: EntitySnapshot) -> dict[str, Any]:
    """Flatten a stored entity snapshot into the shape _answer_from_context expects."""
    payload: dict[str, Any] = {}
    for key, value in entity.row.items():
        if not isinstance(key, str):
            continue
        text = str(value).strip() if value is not None else ""
        if not _is_meaningful_snapshot_value(text):
            continue
        payload[key] = text
    payload.setdefault("bankName", entity.name)
    payload.setdefault("name", entity.name)
    return payload


def _context_follow_up_suggestions(context_data: dict[str, Any] | None) -> list[str]:
    entity = extract_context_entity(context_data) or "this bank"
    suggestions = [
        f"What is {entity}'s revenue trend?",
        f"How does {entity} compare with peers?",
        f"What are the key risks for {entity}?",
    ]
    if context_data and context_data.get("ceo"):
        suggestions.insert(1, f"What is {entity} CEO's background?")
    return suggestions[:5]


# Markers that indicate the user wants an attribute deeper than the plain
# identifier cached in an injected snapshot (e.g., "CEO's background" instead
# of "who is the CEO"). When any of these appear, the shallow shortcut must
# decline so the planner can actually fetch the richer answer.
_ATTRIBUTE_DEEPENER_KEYWORDS: tuple[str, ...] = (
    "background",
    "bio",
    "biography",
    "experience",
    "career",
    "history of",
    "profile",
    "more about",
    "tell me more",
    "details",
    "previous",
    "achievement",
    "education",
    "qualification",
    "story",
    "journey",
    "背景",
    "履历",
    "经历",
    "资历",
    "简历",
    "教育",
    "故事",
)


def _query_asks_for_deeper_attribute(normalized_query: str) -> bool:
    """Return True when the query asks for a deeper attribute than a plain
    identifier (e.g., a CEO's background vs. the CEO's name). Cached snapshots
    usually carry only the identifier, so deeper questions must defer to the
    planner."""
    return any(marker in normalized_query for marker in _ATTRIBUTE_DEEPENER_KEYWORDS)


def _answer_from_context(query: str, context_data: dict[str, Any] | None) -> str | None:
    if not context_data:
        return None

    normalized = query.strip().lower()
    if not normalized:
        return None

    # Deep-attribute rules first — if the snapshot actually carries the richer
    # field, answer from it (richer than the plain identifier).
    deep_rules: list[tuple[list[str], tuple[str, ...], str]] = [
        (
            [
                "ceo background",
                "ceo's background",
                "ceo bio",
                "ceo's bio",
                "ceo experience",
                "ceo's experience",
                "ceo profile",
                "ceo 背景",
                "ceo 履历",
                "ceo 经历",
            ],
            ("ceoBackground", "ceo_background", "ceoBio", "ceo_bio", "ceoProfile"),
            "CEO background",
        ),
        (
            ["founder background", "founder bio", "founder experience", "创始人背景", "创始人履历"],
            ("founderBackground", "founder_background", "founderBio"),
            "founder background",
        ),
    ]

    # Shallow identifier rules — only fire when the user is NOT asking for a
    # deeper attribute the snapshot does not carry.
    shallow_rules: list[tuple[list[str], tuple[str, ...], str]] = [
        (["ceo"], ("ceo",), "CEO"),
        (["founder"], ("founder",), "founder"),
        (
            ["established", "founded", "成立"],
            ("establishedTime", "founded", "established_time"),
            "established time",
        ),
        (["revenue", "营收", "收入"], ("revenue",), "revenue"),
        (["location", "located", "where", "哪里", "在哪"], ("location",), "location"),
        (
            ["company size", "employees", "staff", "规模", "员工"],
            ("companySize", "employees"),
            "company size",
        ),
        (["bank code", "代码", "bankcode"], ("bankCode", "bank_code"), "bank code"),
        (["swift"], ("bankSwift", "bank_swift", "swift"), "SWIFT code"),
    ]

    entity = extract_context_entity(context_data)

    for keywords, data_keys, label in deep_rules:
        if not any(keyword in normalized for keyword in keywords):
            continue
        for data_key in data_keys:
            value = context_data.get(data_key)
            if isinstance(value, str) and value.strip():
                if entity:
                    return f"Based on current context, {entity}'s {label} is {value.strip()}."
                return f"Based on current context, the {label} is {value.strip()}."

    # The user asked for more than a plain identifier but the snapshot does
    # not carry the richer field — defer to the planner instead of returning
    # the cached identifier as a wrong answer (B1 bug).
    if _query_asks_for_deeper_attribute(normalized):
        return None

    for keywords, data_keys, label in shallow_rules:
        if not any(keyword in normalized for keyword in keywords):
            continue
        for data_key in data_keys:
            value = context_data.get(data_key)
            if isinstance(value, str) and value.strip():
                if entity:
                    return f"Based on current context, {entity}'s {label} is {value.strip()}."
                return f"Based on current context, the {label} is {value.strip()}."
    return None


def _build_default_registry(ds_client: DataSourceClient) -> ToolRegistry:
    registry = ToolRegistry()

    async def _station_matcher_fn(input_data: dict) -> dict:
        return await match_stations(input_data, client=ds_client)

    registry.register(
        name="station_matcher",
        description=(
            "Resolve a free-text place name to a known SwissRiver station id. "
            "Fuzzy, alias- and typo-tolerant (e.g. 'Zürich' -> limmat-zurich, 'lucern' -> reuss-luzern)."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "threshold": {"type": "number"},
                "limit": {"type": "integer"},
            },
            "required": ["query"],
        },
        fn=_station_matcher_fn,
    )

    async def _query_forecasts_fn(input_data: dict) -> dict:
        return await query_forecasts(input_data, client=ds_client)

    registry.register(
        name="query_forecasts",
        description=(
            "Query water-level / discharge forecasts for a station. Returns the mean "
            "trajectory plus Q05-Q95 prediction-interval bands for the requested horizon."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "station_id": {"type": "string"},
                "model_id": {"type": "string"},
                "horizon_hours": {"type": "integer"},
            },
        },
        fn=_query_forecasts_fn,
    )

    async def _recommend_model_fn(input_data: dict) -> dict:
        return await recommend_model(input_data, client=ds_client)

    registry.register(
        name="recommend_model",
        description=(
            "Recommend forecasting models for a dataset based on its features "
            "(series length, seasonality, channel count). Returns ranked recommendations."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "dataset_id": {"type": "string"},
                "features": {"type": "object"},
            },
            "required": ["dataset_id"],
        },
        fn=_recommend_model_fn,
    )

    registry.register(
        name="web_search",
        description=(
            "Search the public web for information not in our database (e.g. CEO background, "
            "recent news). Free keyless provider chain (wikipedia -> duckduckgo -> playwright), "
            "reorderable via AGENT_WEB_SEARCH_CHAIN. Every result carries provider_used + "
            "source URLs + reliability_tier. Prefer our database first; call this only when DB "
            "has no answer or only a thin stub."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "limit": {"type": "integer"},
                "chain": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["query"],
        },
        fn=web_search,
    )

    async def _compute_metric_fn(input_data: dict) -> dict:
        return await compute_metric(input_data, client=ds_client)

    registry.register(
        name="compute_metric",
        description=(
            "Compute forecast-quality metrics (MAE, RMSE, coverage@90) from observed "
            "vs predicted series with Q05-Q95 prediction bands."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "observed": {"type": "array", "items": {"type": "number"}},
                "mean": {"type": "array", "items": {"type": "number"}},
                "q05": {"type": "array", "items": {"type": "number"}},
                "q95": {"type": "array", "items": {"type": "number"}},
            },
        },
        fn=_compute_metric_fn,
    )

    async def _create_alert_rule_fn(input_data: dict) -> dict:
        return await create_alert_rule(input_data, client=ds_client)

    registry.register(
        name="create_alert_rule",
        description=(
            "Create an alert rule that fires when a station metric crosses a threshold "
            "(e.g. Q95 discharge > 850 m³/s within the next 72h). Returns the created rule."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "station_id": {"type": "string"},
                "metric": {"type": "string"},
                "operator": {"type": "string", "enum": [">", ">=", "<", "<=", ""]},
                "threshold": {"type": "number"},
                "horizon_hours": {"type": "integer"},
            },
        },
        fn=_create_alert_rule_fn,
    )

    return registry


async def _emit(queue: asyncio.Queue, event_type: str, data: Any) -> None:
    await queue.put({"type": event_type, "data": data})


async def run_agent(
    state: AgentState,
    event_queue: asyncio.Queue,
    provider: Any,
    ds_client: DataSourceClient,
    max_tool_calls: int = 10,
    memory: ConversationMemory | None = None,
    catalog_cache: CatalogCache | None = None,
    user_tier: str = "retail",
    locale: str | None = None,
) -> None:
    registry = _build_default_registry(ds_client)
    tool_output_cache: dict[str, dict[str, Any]] = {
        _tool_cache_key(tool_call.tool, tool_call.input): tool_call.output
        for tool_call in state.tool_calls
    }
    catalog_seed: dict[str, dict[str, Any]] = (
        catalog_cache.seed_tool_cache() if catalog_cache is not None else {}
    )
    for cached_key, cached_output in catalog_seed.items():
        tool_output_cache.setdefault(cached_key, cached_output)
    cross_turn_cache: dict[str, dict[str, Any]] = (
        memory.snapshot_tool_outputs(state.conversation_id) if memory is not None else {}
    )
    for cached_key, cached_output in cross_turn_cache.items():
        tool_output_cache.setdefault(cached_key, cached_output)
    catalog_summary = catalog_cache.compact_summary() if catalog_cache is not None else ""
    done_emitted = False

    async def emit_done_once() -> None:
        nonlocal done_emitted
        if done_emitted:
            return
        await _emit(event_queue, "done", None)
        done_emitted = True

    try:
        latest_context_data = extract_latest_context_data(state.context, state.messages)
        if state.context is None and latest_context_data:
            state.context = {"component": "history_context", "data": latest_context_data}

        if latest_context_data is None and memory is not None:
            remembered_entity = memory.get_active_entity(state.conversation_id)
            if remembered_entity is not None:
                latest_context_data = _entity_to_context_payload(remembered_entity)
                if state.context is None:
                    state.context = {
                        "component": "remembered_entity",
                        "data": latest_context_data,
                    }
                await _emit(
                    event_queue,
                    "trace",
                    {
                        "step": "memory_entity",
                        "detail": f"Reusing remembered entity {remembered_entity.name}",
                    },
                )

        shortcut = detect_shortcut_intent(state.user_query)
        if shortcut is not None:
            state.result = shortcut.reply
            state.status = "completed"
            state.suggestions = list(shortcut.suggestions)
            await _emit(
                event_queue,
                "trace",
                {"step": "intent_shortcut", "detail": f"Matched {shortcut.kind} shortcut"},
            )
            await _emit(
                event_queue,
                "response",
                {
                    "text": state.result,
                    "references": [],
                    "reliability": synthesize_reliability(
                        state.tool_calls, context_data=latest_context_data
                    ),
                },
            )
            if state.suggestions:
                await _emit(event_queue, "suggestions", state.suggestions)
            return

        context_answer = _answer_from_context(state.user_query, latest_context_data)
        if context_answer is not None:
            state.result = context_answer
            state.status = "completed"
            state.suggestions = _context_follow_up_suggestions(latest_context_data)
            await _emit(
                event_queue,
                "trace",
                {"step": "context_shortcut", "detail": "Answered directly from injected context"},
            )
            await _emit(
                event_queue,
                "response",
                {
                    "text": state.result,
                    "references": [],
                    "reliability": synthesize_reliability(
                        state.tool_calls, context_data=latest_context_data
                    ),
                },
            )
            if state.suggestions:
                await _emit(event_queue, "suggestions", state.suggestions)
            return
        if latest_context_data is not None and _query_asks_for_deeper_attribute(
            state.user_query.strip().lower()
        ):
            await _emit(
                event_queue,
                "trace",
                {
                    "step": "context_shortcut_decline",
                    "detail": "Deeper attribute requested; deferring to planner",
                },
            )

        if _provider_has_missing_api_key(provider):
            await _emit(
                event_queue,
                "trace",
                {
                    "step": "llm_fallback",
                    "detail": "LLM key is missing, attempting local datasource fallback",
                },
            )
            fallback_answer = await _answer_without_llm(state.user_query, ds_client)
            state.result = fallback_answer or _build_missing_llm_setup_message()
            state.status = "completed"
            state.suggestions = _build_missing_key_finance_suggestions(state.user_query)
            await _emit(
                event_queue,
                "response",
                {
                    "text": state.result,
                    "references": [],
                    "reliability": synthesize_reliability(
                        state.tool_calls, context_data=latest_context_data
                    ),
                },
            )
            await _emit(event_queue, "suggestions", state.suggestions)
            return

        # Step 1: Intent classification
        await _emit(event_queue, "thinking", {"message": "Classifying your question..."})
        await _emit(
            event_queue,
            "trace",
            {"step": "intent", "detail": "Calling LLM for intent classification"},
        )
        intent_result = await classify_intent(state, provider)
        state.intent_result = intent_result
        intent = intent_result["intent"]
        entities = intent_result.get("entities", [])
        await _emit(event_queue, "intent", intent_result)

        # Handle pure conversation
        if intent == "conversation":
            from prompts.summarizer import build_summarizer_messages
            from llm.harness import call_llm

            await _emit(
                event_queue,
                "trace",
                {"step": "conversation", "detail": "Generating conversational response"},
            )
            prior_turns = [
                m
                for m in state.messages[:-1]
                if isinstance(m, dict) and m.get("role") in ("user", "assistant")
            ]
            messages = build_summarizer_messages(
                query=state.user_query,
                intent=intent,
                tool_results=[],
                context=state.context,
                chat_history=prior_turns or None,
                user_tier=user_tier,
            )
            response = await call_llm(messages=messages, provider=provider)
            state.result = response.content
            state.status = "completed"
            state.token_usage.accumulate(
                prompt=response.usage.prompt_tokens,
                completion=response.usage.completion_tokens,
            )
            await _emit(
                event_queue,
                "response",
                {
                    "text": state.result,
                    "references": [],
                    "reliability": synthesize_reliability(
                        state.tool_calls, context_data=latest_context_data
                    ),
                },
            )
            return

        # Step 2: Tool loop
        while state.status == "running":
            await _emit(
                event_queue,
                "trace",
                {"step": "planner", "detail": "Planning next action"},
            )
            decision = await next_step(
                state,
                provider,
                registry,
                intent=intent,
                catalog_summary=catalog_summary or None,
                user_tier=user_tier,
            )

            if decision["action"] == "call_tool":
                tool_name = decision["tool"]
                tool_input = decision["input"]

                try:
                    tool_def = registry.get(tool_name)
                except KeyError:
                    state.error = f"Unknown tool: {tool_name}"
                    state.status = "error"
                    await _emit(event_queue, "error", {"message": state.error})
                    break

                await _emit(event_queue, "tool_call", {"tool": tool_name, "input": tool_input})
                cache_key = _tool_cache_key(tool_name, tool_input)
                if cache_key in tool_output_cache:
                    tool_output = tool_output_cache[cache_key]
                    duration = 0
                    reused_from = (
                        "cross_turn_cache" if cache_key in cross_turn_cache else "in_turn_cache"
                    )
                    await _emit(
                        event_queue,
                        "trace",
                        {
                            "step": "tool_cache",
                            "detail": f"Reused cached output for {tool_name}",
                            "source": reused_from,
                        },
                    )
                else:
                    start = time.monotonic()
                    tool_output = await tool_def.fn(tool_input)
                    duration = int((time.monotonic() - start) * 1000)
                    tool_output_cache[cache_key] = tool_output
                    if memory is not None:
                        memory.record_tool_output(state.conversation_id, cache_key, tool_output)

                if tool_name == "db_reader" and memory is not None:
                    captured = _entity_from_query_call(tool_input, tool_output)
                    if captured is not None:
                        memory.set_active_entity(state.conversation_id, captured)

                record = ToolCallRecord(
                    tool=tool_name,
                    input=tool_input,
                    output=tool_output,
                    duration_ms=duration,
                    timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                )
                state.tool_calls.append(record)
                await _emit(event_queue, "tool_result", {"tool": tool_name, "output": tool_output})

            elif decision["action"] == "respond":
                state.result = decision["response"]
                state.status = "completed"

            elif decision["action"] == "error":
                state.error = decision.get("message", "Unknown error")
                state.status = "error"
                await _emit(event_queue, "error", {"message": state.error})
                break

            # Safety guard
            if len(state.tool_calls) >= max_tool_calls and state.status == "running":
                state.result = (
                    f"Reached maximum of {max_tool_calls} tool calls. "
                    f"Here's what I found so far based on {len(state.tool_calls)} operations."
                )
                state.status = "completed"

        # Step 3: Emit response
        if state.result:
            references = [
                {"tool": tc.tool, "table": tc.input.get("table", "")}
                for tc in state.tool_calls
                if tc.tool == "db_reader" and tc.input.get("action") == "query"
            ]
            reliability = synthesize_reliability(state.tool_calls, context_data=latest_context_data)
            await _emit(
                event_queue,
                "response",
                {
                    "text": state.result,
                    "references": references,
                    "reliability": reliability,
                },
            )

        # Step 4: Suggestions
        if state.status == "completed":
            await _emit(
                event_queue,
                "trace",
                {"step": "suggestions", "detail": "Generating follow-up suggestions"},
            )
            state.suggestions = await generate_suggestions(
                state, provider, entities=entities, user_tier=user_tier, locale=locale
            )
            if state.suggestions:
                await _emit(event_queue, "suggestions", state.suggestions)
    except Exception as exc:
        state.error = f"Agent runtime error: {exc}"
        state.status = "error"
        logger.exception("Agent loop failed")
        record_recoverable_error(
            event="agent_loop.unhandled_exception",
            query=state.user_query,
            raw=f"{type(exc).__name__}: {exc}",
            recovered=False,
            strategy="none",
            session_id=state.conversation_id,
            extra={"stage": "agent_loop"},
        )
        await _emit(event_queue, "error", {"message": state.error, "stage": "agent_loop"})
    finally:
        await emit_done_once()
