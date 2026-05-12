from __future__ import annotations

import json
from typing import Any


def extract_latest_context_data(
    explicit_context: dict[str, Any] | None,
    messages: list[dict[str, Any]],
) -> dict[str, Any] | None:
    inline_data = _normalize_context_payload(explicit_context)
    if inline_data:
        return inline_data

    for message in reversed(messages):
        role = str(message.get("role", "")).strip().lower()
        if role != "context":
            continue
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            continue
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            continue
        normalized = _normalize_context_payload(parsed)
        if normalized:
            return normalized
    return None


def extract_context_entity(context_data: dict[str, Any] | None) -> str:
    if not isinstance(context_data, dict):
        return ""
    for key in ("bankName", "bank_name", "companyName", "company_name", "name"):
        value = context_data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _normalize_context_payload(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None

    component = str(raw.get("component", "")).strip().lower()
    if component == "interaction_path":
        return None

    data = raw.get("data")
    if isinstance(data, dict):
        if set(data.keys()) == {"events"}:
            return None
        return data
    return raw
