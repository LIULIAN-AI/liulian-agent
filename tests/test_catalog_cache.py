from __future__ import annotations

import httpx

from agent.catalog_cache import CatalogCache
from datasource.client import DataSourceClient


class _CatalogTransport(httpx.AsyncBaseTransport):
    def __init__(self) -> None:
        self.calls: dict[str, int] = {"tables": 0, "schema": 0}

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if "tables" in path:
            self.calls["tables"] += 1
            return httpx.Response(
                200,
                json={
                    "tables": [
                        {
                            "name": "financials",
                            "description": "Financial data",
                            "columns": 2,
                            "rows": 1,
                        },
                        {
                            "name": "management",
                            "description": "Management info",
                            "columns": 3,
                            "rows": 5,
                        },
                    ]
                },
            )
        if "schema" in path:
            self.calls["schema"] += 1
            table = path.rsplit("/", 1)[-1]
            columns = (
                [{"name": "bank_name"}, {"name": "ceo"}, {"name": "market_cap"}]
                if table == "financials"
                else [
                    {"name": "company_sort_id"},
                    {"name": "management_name"},
                    {"name": "management_title"},
                ]
            )
            return httpx.Response(200, json={"table": table, "columns": columns, "sample": []})
        return httpx.Response(404, json={"error": "not found"})


def _ds_client() -> tuple[DataSourceClient, _CatalogTransport]:
    transport = _CatalogTransport()
    http = httpx.AsyncClient(transport=transport, base_url="http://test:8080")
    return DataSourceClient(client=http, api_key="k"), transport


async def test_refresh_loads_tables_and_schemas():
    cache = CatalogCache()
    assert cache.loaded is False
    client, transport = _ds_client()
    await cache.refresh(client)
    assert cache.loaded is True
    assert set(cache.table_names) == {"financials", "management"}
    assert transport.calls == {"tables": 1, "schema": 2}


async def test_seed_tool_cache_shape_matches_agent_loop():
    from agent.loop import _tool_cache_key as loop_tool_cache_key

    cache = CatalogCache()
    client, _ = _ds_client()
    await cache.refresh(client)

    seeded = cache.seed_tool_cache()

    list_key = loop_tool_cache_key("db_reader", {"action": "list_tables"})
    fin_key = loop_tool_cache_key("db_reader", {"action": "get_schema", "table": "financials"})
    mgmt_key = loop_tool_cache_key("db_reader", {"action": "get_schema", "table": "management"})

    assert list_key in seeded
    assert fin_key in seeded
    assert mgmt_key in seeded
    assert seeded[list_key]["tables"][0]["name"] == "financials"
    assert any(c["name"] == "ceo" for c in seeded[fin_key]["columns"])


async def test_compact_summary_includes_table_and_columns():
    cache = CatalogCache()
    client, _ = _ds_client()
    await cache.refresh(client)
    summary = cache.compact_summary()

    assert "Known tables" in summary
    assert "financials" in summary
    assert "management" in summary
    assert "bank_name" in summary
    assert "management_title" in summary


def test_unloaded_cache_returns_empty_seed_and_summary():
    cache = CatalogCache()
    assert cache.seed_tool_cache() == {}
    assert cache.compact_summary() == ""
    assert cache.table_names == []


class _FailingTransport(httpx.AsyncBaseTransport):
    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom"})


async def test_refresh_tolerates_list_tables_failure():
    cache = CatalogCache()
    http = httpx.AsyncClient(transport=_FailingTransport(), base_url="http://test:8080")
    client = DataSourceClient(client=http, api_key="k")
    await cache.refresh(client)
    assert cache.loaded is False
    assert cache.seed_tool_cache() == {}
