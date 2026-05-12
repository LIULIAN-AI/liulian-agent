import pytest

from tools.registry import ToolRegistry


@pytest.fixture
def registry():
    return ToolRegistry()


async def dummy_tool(input_data: dict) -> dict:
    return {"result": "ok"}


def test_register_and_get(registry):
    registry.register(
        name="test_tool",
        description="A test tool",
        input_schema={"type": "object", "properties": {"x": {"type": "string"}}},
        fn=dummy_tool,
    )
    tool = registry.get("test_tool")
    assert tool.name == "test_tool"
    assert tool.description == "A test tool"


def test_get_nonexistent_raises(registry):
    with pytest.raises(KeyError, match="no_such_tool"):
        registry.get("no_such_tool")


def test_duplicate_register_raises(registry):
    registry.register("t", "desc", {}, dummy_tool)
    with pytest.raises(ValueError, match="already registered"):
        registry.register("t", "desc2", {}, dummy_tool)


def test_list_tools(registry):
    registry.register("a", "tool a", {"type": "object"}, dummy_tool)
    registry.register("b", "tool b", {"type": "object"}, dummy_tool)
    tools = registry.list_tools()
    assert len(tools) == 2
    names = {t["name"] for t in tools}
    assert names == {"a", "b"}
    assert all("description" in t and "parameters" in t for t in tools)


def test_list_tools_empty(registry):
    assert registry.list_tools() == []
