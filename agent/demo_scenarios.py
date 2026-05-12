from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, AsyncIterator


@dataclass
class DemoScenario:
    id: str
    trigger: dict[str, Any] = field(default_factory=dict)
    pipeline: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class DemoScenarios:
    scenarios: list[DemoScenario]
    fallback: DemoScenario


@dataclass(frozen=True)
class DemoBankData:
    alias_to_sort_id: dict[str, str] = field(default_factory=dict)


def _normalize_text(value: str) -> str:
    return " ".join(value.lower().split())


def _tokenize_text(value: str) -> str:
    return " ".join(re.findall(r"[a-z0-9']+", value.lower()))


def _iter_aliases(value: str) -> set[str]:
    aliases: set[str] = set()
    normalized = _normalize_text(value)
    if normalized:
        aliases.add(normalized)
    tokenized = _tokenize_text(value)
    if tokenized:
        aliases.add(tokenized)
    return aliases


def _normalize_pipeline(pipeline: list[dict[str, Any]], scenario_id: str) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for index, event in enumerate(pipeline):
        if not isinstance(event, dict):
            raise ValueError(f"Scenario {scenario_id} event #{index} is not an object")
        event_type = event.get("type")
        if not isinstance(event_type, str) or not event_type.strip():
            raise ValueError(f"Scenario {scenario_id} event #{index} is missing a valid type")
        payload = dict(event)
        if "data" not in payload:
            payload["data"] = None
        normalized.append(payload)
    return normalized


def _build_scenario(raw: dict[str, Any], *, fallback: bool = False) -> DemoScenario:
    scenario_id = raw.get("id")
    if not isinstance(scenario_id, str) or not scenario_id.strip():
        raise ValueError("Every demo scenario must include a non-empty id")

    pipeline = raw.get("pipeline")
    if not isinstance(pipeline, list) or not pipeline:
        raise ValueError(f"Scenario {scenario_id} must include a non-empty pipeline")

    trigger = raw.get("trigger", {})
    if not fallback and not isinstance(trigger, dict):
        raise ValueError(f"Scenario {scenario_id} trigger must be an object")

    return DemoScenario(
        id=scenario_id.strip(),
        trigger={} if fallback else trigger,
        pipeline=_normalize_pipeline(pipeline, scenario_id.strip()),
    )


def load_scenarios(path: str | Path) -> DemoScenarios:
    fixture_path = Path(path)
    with fixture_path.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    scenarios_raw = payload.get("scenarios")
    fallback_raw = payload.get("fallback")
    if not isinstance(scenarios_raw, list):
        raise ValueError("demo_scenarios.json must contain a scenarios array")
    if not isinstance(fallback_raw, dict):
        raise ValueError("demo_scenarios.json must contain a fallback scenario")

    scenarios = [_build_scenario(raw) for raw in scenarios_raw]
    fallback = _build_scenario(fallback_raw, fallback=True)
    return DemoScenarios(scenarios=scenarios, fallback=fallback)


def load_bank_data(path: str | Path | None) -> DemoBankData:
    if path is None:
        return DemoBankData()

    fixture_path = Path(path)
    with fixture_path.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    banks_raw = payload.get("banks")
    if not isinstance(banks_raw, list):
        raise ValueError("demo_bank_data.json must contain a banks array")

    alias_to_sort_id: dict[str, str] = {}
    for bank in banks_raw:
        if not isinstance(bank, dict):
            raise ValueError("Every bank fixture entry must be an object")

        sort_id_raw = bank.get("sort_id")
        if not isinstance(sort_id_raw, str) or not sort_id_raw.strip():
            raise ValueError("Every bank fixture entry must include sort_id")
        sort_id = sort_id_raw.strip().upper()

        raw_aliases = [sort_id_raw, bank.get("name"), bank.get("full_name")]
        for raw_alias in raw_aliases:
            if not isinstance(raw_alias, str) or not raw_alias.strip():
                continue
            for alias in _iter_aliases(raw_alias):
                alias_to_sort_id[alias] = sort_id

    return DemoBankData(alias_to_sort_id=alias_to_sort_id)


def _resolve_sort_id(value: str | None, bank_data: DemoBankData) -> str:
    if not isinstance(value, str) or not value.strip():
        return ""

    for alias in _iter_aliases(value):
        mapped = bank_data.alias_to_sort_id.get(alias)
        if mapped:
            return mapped

    raw = value.strip()
    if re.fullmatch(r"[a-zA-Z0-9_-]+", raw):
        return raw.upper()
    return ""


def _extract_sort_id(context: dict[str, Any] | None, bank_data: DemoBankData) -> str:
    if not isinstance(context, dict):
        return ""

    def _find_candidate(source: dict[str, Any]) -> str:
        for keys in (
            ("sort_id", "sortId"),
            ("bank_sort_id", "bankSortId"),
            ("bank_name", "bankName", "name"),
            ("full_name", "fullName"),
        ):
            for key in keys:
                value = source.get(key)
                resolved = _resolve_sort_id(value, bank_data)
                if resolved:
                    return resolved
        return ""

    direct = _find_candidate(context)
    if direct:
        return direct

    nested = context.get("data")
    if isinstance(nested, dict):
        return _find_candidate(nested)

    return ""


def _infer_sort_id_from_message(
    normalized_message: str,
    message_tokens: set[str],
    bank_data: DemoBankData,
) -> str:
    best_sort_id = ""
    best_score = 0
    for alias, sort_id in bank_data.alias_to_sort_id.items():
        score = _keyword_score(normalized_message, message_tokens, alias)
        if score > best_score:
            best_score = score
            best_sort_id = sort_id
    return best_sort_id


def _keyword_score(
    normalized_message: str,
    message_tokens: set[str],
    keyword: str,
) -> int:
    normalized_keyword = " ".join(keyword.lower().split())
    if not normalized_keyword:
        return 0

    if " " in normalized_keyword:
        return len(normalized_keyword) if normalized_keyword in normalized_message else 0

    return len(normalized_keyword) if normalized_keyword in message_tokens else 0


@dataclass
class DemoScenarioMatcher:
    scenarios: DemoScenarios
    bank_data: DemoBankData = field(default_factory=DemoBankData)

    @classmethod
    def from_file(
        cls,
        path: str | Path,
        bank_data_path: str | Path | None = None,
    ) -> "DemoScenarioMatcher":
        return cls(
            scenarios=load_scenarios(path),
            bank_data=load_bank_data(bank_data_path),
        )

    def match(self, message: str, context: dict[str, Any] | None = None) -> DemoScenario:
        normalized_message = " ".join((message or "").lower().split())
        message_tokens = set(re.findall(r"[a-z0-9']+", normalized_message))

        context_sort_id = _extract_sort_id(context, self.bank_data)
        if not context_sort_id:
            context_sort_id = _infer_sort_id_from_message(
                normalized_message,
                message_tokens,
                self.bank_data,
            )

        best_match: DemoScenario | None = None
        best_score: tuple[int, int, int] | None = None

        for index, scenario in enumerate(self.scenarios.scenarios):
            trigger = scenario.trigger if isinstance(scenario.trigger, dict) else {}
            keywords_raw = trigger.get("message_contains", [])
            if not isinstance(keywords_raw, list):
                keywords_raw = []
            keywords = [
                keyword.strip().lower()
                for keyword in keywords_raw
                if isinstance(keyword, str) and keyword.strip()
            ]

            keyword_score = max(
                (
                    _keyword_score(normalized_message, message_tokens, keyword)
                    for keyword in keywords
                ),
                default=0,
            )
            if keywords and keyword_score == 0:
                continue

            required_sort_id = trigger.get("context_sort_id", "")
            required_sort_id = (
                required_sort_id.strip().upper() if isinstance(required_sort_id, str) else ""
            )
            if required_sort_id and required_sort_id != context_sort_id:
                continue

            context_score = 1 if required_sort_id else 0
            score = (context_score, keyword_score, -index)

            if best_score is None or score > best_score:
                best_match = scenario
                best_score = score

        return best_match or self.scenarios.fallback


_DEMO_SUGGESTIONS: dict[str, dict[str, str]] = {
    "Tell me about this bank": {
        "zh-CN": "介绍一下这家银行",
        "zh-HK": "介紹吓呢間銀行",
    },
    "What services does this bank offer?": {
        "zh-CN": "这家银行提供哪些服务？",
        "zh-HK": "呢間銀行提供咩服務？",
    },
    "Compare HSBC and Standard Chartered": {
        "zh-CN": "对比汇丰和渣打",
        "zh-HK": "比較匯豐同渣打",
    },
    "How many branches does HSBC have?": {
        "zh-CN": "汇丰有多少家分行？",
        "zh-HK": "匯豐有幾多間分行？",
    },
    "What are HSBC's mortgage options?": {
        "zh-CN": "汇丰有哪些按揭选择？",
        "zh-HK": "匯豐有咩按揭選擇？",
    },
    "Add BOCHK to the comparison": {
        "zh-CN": "加入中银香港进行对比",
        "zh-HK": "加入中銀香港做比較",
    },
}


def _resolve_demo_locale(locale: str | None) -> str:
    """Map an Accept-Language header value to en / zh-CN / zh-HK."""
    if not locale:
        return "en"
    normalized = locale.lower().strip()
    if normalized.startswith("zh-hk") or normalized.startswith("zh-tw"):
        return "zh-HK"
    if normalized.startswith("zh"):
        return "zh-CN"
    return "en"


def _translate_suggestions(data: Any, lang: str) -> Any:
    """Translate a suggestions data payload if lang is not English."""
    if lang == "en" or not isinstance(data, list):
        return data
    return [
        _DEMO_SUGGESTIONS.get(item, {}).get(lang, item) if isinstance(item, str) else item
        for item in data
    ]


async def run_demo_pipeline(
    scenario: DemoScenario,
    delay_ms: int = 80,
    locale: str | None = None,
) -> AsyncIterator[dict[str, Any]]:
    if delay_ms < 0:
        raise ValueError("delay_ms must be >= 0")

    lang = _resolve_demo_locale(locale)

    for event in scenario.pipeline:
        if delay_ms:
            await asyncio.sleep(delay_ms / 1000)
        event_data = event.get("data")
        if event["type"] == "suggestions":
            event_data = _translate_suggestions(event_data, lang)
        yield {"type": event["type"], "data": event_data}
