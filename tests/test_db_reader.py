import pytest
import httpx

from datasource.client import DataSourceClient
from tools.db_reader import db_read


class MockTransport(httpx.AsyncBaseTransport):
    def __init__(self, responses: dict[str, dict]):
        self._responses = responses

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        for pattern, resp_data in self._responses.items():
            if pattern in path:
                return httpx.Response(
                    status_code=resp_data.get("status", 200),
                    json=resp_data.get("json", {}),
                )
        return httpx.Response(status_code=404, json={"error": "not found"})


@pytest.fixture
def mock_client():
    transport = MockTransport({
        "/internal/agent/tables": {
            "json": {
                "tables": [
                    {"name": "company", "description": "Company profiles", "columns": 40, "rows": 575},
                    {"name": "financials", "description": "Financial data", "columns": 20, "rows": 500},
                ]
            }
        },
        "/internal/agent/schema/company": {
            "json": {
                "table": "company",
                "columns": [
                    {"name": "name", "type": "VARCHAR", "nullable": False},
                    {"name": "location", "type": "VARCHAR", "nullable": True},
                ],
                "sample": [{"name": "ZA Bank", "location": "Hong Kong"}],
            }
        },
        "/internal/agent/query": {
            "json": {
                "table": "company",
                "columns": ["name", "location"],
                "rows": [["ZA Bank", "Hong Kong"], ["Mox Bank", "Hong Kong"]],
                "total_matched": 2,
                "truncated": False,
            }
        },
    })
    http_client = httpx.AsyncClient(transport=transport, base_url="http://test:8080")
    return DataSourceClient(client=http_client, api_key="test-key")


async def test_list_tables(mock_client):
    result = await mock_client.list_tables()
    assert len(result["tables"]) == 2
    assert result["tables"][0]["name"] == "company"


async def test_get_schema(mock_client):
    result = await mock_client.get_schema("company", sample_rows=3)
    assert result["table"] == "company"
    assert len(result["columns"]) == 2


async def test_query(mock_client):
    result = await mock_client.query(
        table="company",
        columns=["name", "location"],
        filters=[{"column": "location", "op": "eq", "value": "Hong Kong"}],
        limit=50,
    )
    assert len(result["rows"]) == 2
    assert result["total_matched"] == 2


async def test_db_read_list_tables(mock_client):
    result = await db_read({"action": "list_tables"}, client=mock_client)
    assert "tables" in result


async def test_db_read_get_schema(mock_client):
    result = await db_read(
        {"action": "get_schema", "table": "company"},
        client=mock_client,
    )
    assert result["table"] == "company"


async def test_db_read_query(mock_client):
    result = await db_read(
        {
            "action": "query",
            "table": "company",
            "columns": ["name", "location"],
            "filters": [{"column": "location", "op": "eq", "value": "Hong Kong"}],
            "limit": 50,
        },
        client=mock_client,
    )
    assert len(result["rows"]) == 2


async def test_db_read_invalid_action(mock_client):
    result = await db_read({"action": "drop_table"}, client=mock_client)
    assert "error" in result
