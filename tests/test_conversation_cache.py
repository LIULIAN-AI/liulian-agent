from __future__ import annotations

import pytest

from agent.conversation_cache import ConversationMemory, EntitySnapshot


class _FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def test_record_and_snapshot_tool_output_roundtrip():
    clock = _FakeClock()
    mem = ConversationMemory(ttl_seconds=60, clock=clock)
    mem.record_tool_output("conv-1", "db_reader:list_tables", {"tables": [{"name": "x"}]})
    mem.record_tool_output("conv-1", "db_reader:get_schema:x", {"columns": []})

    snapshot = mem.snapshot_tool_outputs("conv-1")
    assert set(snapshot.keys()) == {
        "db_reader:list_tables",
        "db_reader:get_schema:x",
    }
    assert snapshot["db_reader:list_tables"]["tables"][0]["name"] == "x"


def test_snapshot_is_isolated_between_conversations():
    mem = ConversationMemory()
    mem.record_tool_output("conv-a", "k", {"v": 1})
    mem.record_tool_output("conv-b", "k", {"v": 2})
    assert mem.snapshot_tool_outputs("conv-a")["k"]["v"] == 1
    assert mem.snapshot_tool_outputs("conv-b")["k"]["v"] == 2


def test_ttl_expiry_drops_stale_conversations():
    clock = _FakeClock()
    mem = ConversationMemory(ttl_seconds=30, clock=clock)
    mem.record_tool_output("conv-1", "k", {"v": 1})
    assert mem.snapshot_tool_outputs("conv-1")

    clock.advance(31)
    assert mem.snapshot_tool_outputs("conv-1") == {}


def test_touch_on_read_defers_ttl_expiry():
    clock = _FakeClock()
    mem = ConversationMemory(ttl_seconds=30, clock=clock)
    mem.record_tool_output("conv-1", "k", {"v": 1})

    clock.advance(20)
    assert mem.snapshot_tool_outputs("conv-1")  # touches last_touched

    clock.advance(20)
    assert mem.snapshot_tool_outputs("conv-1")  # still within 30s of last touch


def test_max_entries_per_conversation_evicts_oldest():
    mem = ConversationMemory(max_entries_per_conversation=2)
    mem.record_tool_output("c", "k1", {"v": 1})
    mem.record_tool_output("c", "k2", {"v": 2})
    mem.record_tool_output("c", "k3", {"v": 3})

    snapshot = mem.snapshot_tool_outputs("c")
    assert "k1" not in snapshot
    assert set(snapshot.keys()) == {"k2", "k3"}


def test_max_conversations_evicts_oldest_conversation():
    clock = _FakeClock()
    mem = ConversationMemory(max_conversations=2, clock=clock)
    mem.record_tool_output("a", "k", {"v": 1})
    clock.advance(1)
    mem.record_tool_output("b", "k", {"v": 2})
    clock.advance(1)
    mem.record_tool_output("c", "k", {"v": 3})

    assert mem.snapshot_tool_outputs("a") == {}
    assert mem.snapshot_tool_outputs("b") != {}
    assert mem.snapshot_tool_outputs("c") != {}


def test_active_entity_roundtrip():
    mem = ConversationMemory()
    assert mem.get_active_entity("conv-1") is None

    snap = EntitySnapshot(
        name="ZA Bank",
        source_table="financials",
        name_column="bank_name",
        row={"bank_name": "ZA Bank", "ceo": "Ronald Iu"},
    )
    mem.set_active_entity("conv-1", snap)
    loaded = mem.get_active_entity("conv-1")
    assert loaded is not None
    assert loaded.name == "ZA Bank"
    assert loaded.row["ceo"] == "Ronald Iu"


def test_empty_conversation_id_is_noop():
    mem = ConversationMemory()
    mem.record_tool_output("", "k", {"v": 1})
    assert mem.snapshot_tool_outputs("") == {}
    mem.set_active_entity("", EntitySnapshot(name="x", source_table="t", name_column="n"))
    assert mem.get_active_entity("") is None


def test_invalid_ttl_raises():
    with pytest.raises(ValueError):
        ConversationMemory(ttl_seconds=0)
    with pytest.raises(ValueError):
        ConversationMemory(max_entries_per_conversation=0)
    with pytest.raises(ValueError):
        ConversationMemory(max_conversations=0)
