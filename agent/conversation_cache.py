"""Per-conversation short-term memory.

Two concerns share one store because they share the same lifecycle
(conversation_id) and the same TTL:

1. Tool output cache — keyed by (conversation_id, tool+input-hash). Avoids
   repeating schema / list_tables lookups across turns. The agent loop already
   caches within a single turn via an in-process dict; this extends the same
   shape across turns.

2. Active entity — the most recently resolved bank/company for a conversation,
   together with a trimmed snapshot of its last row. Used by the context
   shortcut when a follow-up question lacks an explicit component card
   (e.g. "who is the CEO?" following "tell me about ZA Bank").

The cache is process-local and thread-safe via a single lock. For multi-worker
deployments this must be replaced by a shared store (Redis in Phase P4);
the interface is kept minimal so the swap is mechanical.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any


DEFAULT_TTL_SECONDS = 600.0
DEFAULT_MAX_ENTRIES_PER_CONV = 64
DEFAULT_MAX_CONVERSATIONS = 2048


@dataclass
class EntitySnapshot:
    name: str
    source_table: str
    name_column: str
    row: dict[str, Any] = field(default_factory=dict)


@dataclass
class _ConversationEntry:
    tool_outputs: dict[str, dict[str, Any]] = field(default_factory=dict)
    entity: EntitySnapshot | None = None
    last_touched: float = 0.0


class ConversationMemory:
    """In-memory TTL cache for tool outputs and active entity per conversation."""

    def __init__(
        self,
        ttl_seconds: float = DEFAULT_TTL_SECONDS,
        max_entries_per_conversation: int = DEFAULT_MAX_ENTRIES_PER_CONV,
        max_conversations: int = DEFAULT_MAX_CONVERSATIONS,
        clock: Any = time.monotonic,
    ) -> None:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        if max_entries_per_conversation <= 0:
            raise ValueError("max_entries_per_conversation must be positive")
        if max_conversations <= 0:
            raise ValueError("max_conversations must be positive")
        self._ttl = ttl_seconds
        self._max_entries = max_entries_per_conversation
        self._max_conversations = max_conversations
        self._store: dict[str, _ConversationEntry] = {}
        self._lock = threading.Lock()
        self._clock = clock

    def _sweep_locked(self) -> None:
        now = self._clock()
        expired = [
            cid for cid, entry in self._store.items() if now - entry.last_touched > self._ttl
        ]
        for cid in expired:
            self._store.pop(cid, None)

        while len(self._store) > self._max_conversations:
            oldest = min(self._store.items(), key=lambda kv: kv[1].last_touched)[0]
            self._store.pop(oldest, None)

    def _touch_locked(self, conversation_id: str) -> _ConversationEntry:
        entry = self._store.get(conversation_id)
        if entry is None:
            entry = _ConversationEntry()
            self._store[conversation_id] = entry
        entry.last_touched = self._clock()
        return entry

    def snapshot_tool_outputs(self, conversation_id: str) -> dict[str, dict[str, Any]]:
        if not conversation_id:
            return {}
        with self._lock:
            self._sweep_locked()
            entry = self._store.get(conversation_id)
            if entry is None:
                return {}
            entry.last_touched = self._clock()
            return dict(entry.tool_outputs)

    def record_tool_output(
        self,
        conversation_id: str,
        cache_key: str,
        output: dict[str, Any],
    ) -> None:
        if not conversation_id or not cache_key:
            return
        with self._lock:
            self._sweep_locked()
            entry = self._touch_locked(conversation_id)
            entry.tool_outputs[cache_key] = output
            if len(entry.tool_outputs) > self._max_entries:
                overflow = len(entry.tool_outputs) - self._max_entries
                for stale_key in list(entry.tool_outputs.keys())[:overflow]:
                    entry.tool_outputs.pop(stale_key, None)

    def get_active_entity(self, conversation_id: str) -> EntitySnapshot | None:
        if not conversation_id:
            return None
        with self._lock:
            self._sweep_locked()
            entry = self._store.get(conversation_id)
            if entry is None:
                return None
            entry.last_touched = self._clock()
            return entry.entity

    def set_active_entity(self, conversation_id: str, entity: EntitySnapshot) -> None:
        if not conversation_id or entity is None:
            return
        with self._lock:
            self._sweep_locked()
            cached = self._touch_locked(conversation_id)
            cached.entity = entity

    def drop(self, conversation_id: str) -> None:
        if not conversation_id:
            return
        with self._lock:
            self._store.pop(conversation_id, None)

    def __len__(self) -> int:
        with self._lock:
            return len(self._store)
