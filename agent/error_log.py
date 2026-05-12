"""Structured persistent log for recoverable / opaque LLM-runtime errors.

Lives at ``logs/runtime/agent-errors.jsonl`` (one JSON object per line) so the
upcoming admin platform can ``tail -F`` or ingest it directly. Each record is
self-contained: the original raw payload preview, the recovery strategy that
won (if any), the user query, and the conversation id.

The writer is best-effort and **never** raises — logging an error must not
itself break the agent loop.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_DEFAULT_LOG_PATH = Path("logs/runtime/agent-errors.jsonl")
_PAYLOAD_PREVIEW_LIMIT = 1000

_write_lock = threading.Lock()


def _resolve_path() -> Path:
    override = os.getenv("AGENT_ERROR_LOG_PATH")
    return Path(override) if override else _DEFAULT_LOG_PATH


def _preview(value: Any) -> str:
    if value is None:
        return ""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    if len(text) > _PAYLOAD_PREVIEW_LIMIT:
        return (
            text[:_PAYLOAD_PREVIEW_LIMIT]
            + f"…<truncated {len(text) - _PAYLOAD_PREVIEW_LIMIT} chars>"
        )
    return text


def record_recoverable_error(
    *,
    event: str,
    query: str | None,
    raw: Any,
    recovered: bool,
    strategy: str,
    session_id: str | None = None,
    extra: dict[str, Any] | None = None,
) -> None:
    """Append a structured entry. Best-effort; swallows all I/O errors.

    Args:
        event: short slug, e.g. ``"intent.non_dict_response"``.
        query: the original user query (may be ``None``).
        raw: the offending raw payload (truncated to a preview before write).
        recovered: whether downstream code managed to salvage the response.
        strategy: human-readable name of the recovery path
            (``"unwrap_singleton_list"``, ``"fallback_default"``, ``"none"``).
        session_id: conversation id for cross-referencing session JSONLs.
        extra: arbitrary additional context.
    """
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "session_id": session_id,
        "query_preview": _preview(query)[:300],
        "payload_preview": _preview(raw),
        "recovered": recovered,
        "strategy": strategy,
    }
    if extra:
        record["extra"] = extra

    path = _resolve_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(record, ensure_ascii=False, default=str)
        with _write_lock:
            with path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
    except Exception:
        logger.exception("Failed to append agent error log entry")


def coerce_to_dict(value: Any) -> tuple[dict[str, Any] | None, str]:
    """Best-effort recovery of a JSON-decoded payload into a dict.

    Returns ``(dict_or_none, strategy_name)``.

    Strategies, in order:
      * ``"already_dict"`` — value was a dict already.
      * ``"unwrap_singleton_list"`` — value is a 1-element list whose only
        item is a dict (a common LLM mode where the model wraps the planned
        action in an array).
      * ``"merge_list_of_dicts"`` — value is a list of dicts; we shallow-merge
        them left-to-right so later entries win. Useful when the model
        emits ``[{"action": "respond"}, {"message": "..."}]``.
      * ``"none"`` — no recovery possible.
    """
    if isinstance(value, dict):
        return value, "already_dict"
    if isinstance(value, list):
        if len(value) == 1 and isinstance(value[0], dict):
            return value[0], "unwrap_singleton_list"
        if value and all(isinstance(item, dict) for item in value):
            merged: dict[str, Any] = {}
            for item in value:
                merged.update(item)
            return merged, "merge_list_of_dicts"
    return None, "none"
