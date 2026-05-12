import pytest
import httpx

from llm.providers.mock import MockProvider
from datasource.client import DataSourceClient


@pytest.fixture(autouse=True)
def _isolate_session_log(monkeypatch, tmp_path):
    """B2 fix: prevent test runs from polluting the real logs/sessions/
    directory with fake answers like "ok" or "Test response". Redirect the
    session log dir to a per-test tmp_path and disable logging by default;
    tests that exercise the session logger explicitly override these via
    ``patch.dict(os.environ, ...)`` at runtime."""
    monkeypatch.setenv("AGENT_SESSION_LOG_ENABLED", "0")
    monkeypatch.setenv("AGENT_SESSION_LOG_DIR", str(tmp_path / "sessions"))


class MockSpringBootTransport(httpx.AsyncBaseTransport):
    """Simulates Spring Boot internal API responses."""

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if "/internal/agent/tables" in path:
            return httpx.Response(
                200,
                json={
                    "tables": [
                        {
                            "name": "company",
                            "description": "Company profiles",
                            "columns": 40,
                            "rows": 575,
                        },
                        {
                            "name": "financials",
                            "description": "Financial metrics",
                            "columns": 20,
                            "rows": 500,
                        },
                        {
                            "name": "company_product",
                            "description": "Banking products",
                            "columns": 10,
                            "rows": 300,
                        },
                        {
                            "name": "staff_management",
                            "description": "Management team",
                            "columns": 7,
                            "rows": 800,
                        },
                        {
                            "name": "staff_shareholder",
                            "description": "Shareholders",
                            "columns": 6,
                            "rows": 400,
                        },
                        {
                            "name": "marketing_media_info",
                            "description": "Marketing data",
                            "columns": 28,
                            "rows": 500,
                        },
                    ]
                },
            )
        if "/internal/agent/schema/" in path:
            table = path.split("/")[-1]
            return httpx.Response(
                200,
                json={
                    "table": table,
                    "columns": [
                        {"name": "bank_name", "type": "VARCHAR", "nullable": False},
                        {"name": "market_cap", "type": "VARCHAR", "nullable": True},
                        {"name": "funding_rounds", "type": "VARCHAR", "nullable": True},
                    ],
                    "sample": [
                        {"bank_name": "ZA Bank", "market_cap": "5B", "funding_rounds": "Series C"},
                    ],
                },
            )
        if "/internal/agent/query" in path:
            return httpx.Response(
                200,
                json={
                    "table": "financials",
                    "columns": ["bank_name", "market_cap"],
                    "rows": [["ZA Bank", "5B"], ["Mox Bank", "3B"]],
                    "total_matched": 2,
                    "truncated": False,
                },
            )
        return httpx.Response(404, json={"error": "not found"})


@pytest.fixture
def mock_spring_boot_client():
    transport = MockSpringBootTransport()
    http_client = httpx.AsyncClient(transport=transport, base_url="http://test:8080")
    return DataSourceClient(client=http_client, api_key="test-key")


@pytest.fixture
def mock_llm_provider():
    return MockProvider()
