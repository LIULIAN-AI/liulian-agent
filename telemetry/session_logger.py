from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from pathlib import Path
from typing import Any

from agent.state import AgentState


def _is_truthy(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


class SessionLogger:
    def __init__(self, directory: str | Path, enabled: bool) -> None:
        self._directory = Path(directory)
        self._enabled = enabled
        self._lock = threading.Lock()

    @classmethod
    def from_env(cls) -> "SessionLogger":
        enabled_raw = os.getenv("AGENT_SESSION_LOG_ENABLED", "1")
        directory_raw = os.getenv("AGENT_SESSION_LOG_DIR")
        if directory_raw is None:
            legacy_path = os.getenv("AGENT_SESSION_LOG_PATH")
            if legacy_path:
                if str(legacy_path).strip().endswith(".jsonl"):
                    directory_raw = str(Path(legacy_path).parent)
                else:
                    directory_raw = str(legacy_path)
            else:
                directory_raw = "logs/sessions"
        return cls(directory=directory_raw.strip() or "logs/sessions", enabled=_is_truthy(enabled_raw))

    def log_chat_session(
        self,
        *,
        request_payload: dict[str, Any],
        request_metadata: dict[str, Any],
        timing: dict[str, Any],
        state: AgentState,
        events: list[dict[str, Any]],
    ) -> None:
        if not self._enabled:
            return

        history = request_payload.get("history", [])
        component_context_events = [
            item
            for item in history
            if isinstance(item, dict) and str(item.get("role") or "").strip().lower() == "context"
        ]

        record = {
            "logged_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "conversation_id": state.conversation_id,
            "request_id": request_metadata.get("request_id"),
            "request_metadata": request_metadata,
            "timing": timing,
            "session": {
                "user_input": request_payload.get("message", ""),
                "bot_input": {
                    "context": request_payload.get("context"),
                    "history": history,
                    "messages": state.messages,
                },
                "component_context_events": component_context_events,
            },
            "agent": {
                "intent_result": state.intent_result,
                "tool_calls": [
                    {
                        "tool": call.tool,
                        "input": call.input,
                        "output": call.output,
                        "duration_ms": call.duration_ms,
                        "timestamp": call.timestamp,
                    }
                    for call in state.tool_calls
                ],
                "bot_output": {
                    "status": state.status,
                    "answer": state.result,
                    "error": state.error,
                    "suggestions": state.suggestions,
                },
                "token_usage": {
                    "prompt_tokens": state.token_usage.prompt_tokens,
                    "completion_tokens": state.token_usage.completion_tokens,
                    "total_tokens": state.token_usage.total_tokens,
                },
                "events": events,
            },
        }

        self._append(state.conversation_id, record)

    def _append(self, session_id: str, payload: dict[str, Any]) -> None:
        try:
            self._directory.mkdir(parents=True, exist_ok=True)
            filename = self._session_filename(session_id)
            file_path = self._directory / filename
            line = json.dumps(payload, ensure_ascii=False, default=str)
            with self._lock:
                with file_path.open("a", encoding="utf-8") as output:
                    output.write(line + "\n")
        except OSError:
            return

    @staticmethod
    def _session_filename(session_id: str) -> str:
        raw = str(session_id or "").strip()
        normalized = re.sub(r"[^0-9A-Za-z._-]+", "_", raw)
        normalized = normalized.strip("._")
        if not normalized:
            digest = hashlib.sha1(raw.encode("utf-8", errors="replace")).hexdigest()[:12]
            normalized = f"session-{digest}"
        return f"{normalized}.jsonl"
