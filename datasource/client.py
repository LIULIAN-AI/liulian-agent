from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import httpx

from datasource.csv_store import CSVDataSource

logger = logging.getLogger(__name__)


DEFAULT_CSV_ROOT = Path(__file__).resolve().parent.parent / "import_data" / "csv_data"


class DataSourceClient:
    def __init__(
        self,
        client: httpx.AsyncClient | None = None,
        base_url: str = "http://localhost:8080",
        api_key: str = "",
        mode: str | None = None,
        csv_root: str | Path | None = None,
    ) -> None:
        if mode is None and client is not None:
            resolved_mode = "backend"
        else:
            resolved_mode = (mode or os.getenv("AGENT_DATA_SOURCE_MODE", "csv")).strip().lower()

        if resolved_mode not in {"csv", "backend", "auto"}:
            raise ValueError(f"Unsupported data source mode: {resolved_mode}")

        self._mode = resolved_mode
        csv_path = Path(csv_root) if csv_root is not None else Path(
            os.getenv("AGENT_CSV_DATA_ROOT", str(DEFAULT_CSV_ROOT))
        )
        self._csv_source = CSVDataSource(csv_path) if resolved_mode in {"csv", "auto"} else None
        self._client = (
            client
            if client is not None
            else (
                httpx.AsyncClient(
                    base_url=base_url,
                    headers={"X-Agent-Key": api_key},
                    timeout=30,
                )
                if resolved_mode in {"backend", "auto"}
                else None
            )
        )

    @property
    def mode(self) -> str:
        return self._mode

    async def list_tables(self) -> dict[str, Any]:
        if self._mode == "csv":
            return await self._csv_source.list_tables()
        if self._mode == "backend":
            return await self._list_tables_backend()
        return await self._with_auto_fallback(lambda: self._list_tables_backend(), lambda: self._csv_source.list_tables())

    async def get_schema(self, table: str, sample_rows: int = 3) -> dict[str, Any]:
        if self._mode == "csv":
            return await self._csv_source.get_schema(table, sample_rows=sample_rows)
        if self._mode == "backend":
            return await self._get_schema_backend(table, sample_rows=sample_rows)
        return await self._with_auto_fallback(
            lambda: self._get_schema_backend(table, sample_rows=sample_rows),
            lambda: self._csv_source.get_schema(table, sample_rows=sample_rows),
        )

    async def query(
        self,
        table: str,
        columns: list[str],
        filters: list[dict] | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        if self._mode == "csv":
            return await self._csv_source.query(
                table=table,
                columns=columns,
                filters=filters or [],
                limit=limit,
            )
        if self._mode == "backend":
            return await self._query_backend(
                table=table,
                columns=columns,
                filters=filters or [],
                limit=limit,
            )
        return await self._with_auto_fallback(
            lambda: self._query_backend(
                table=table,
                columns=columns,
                filters=filters or [],
                limit=limit,
            ),
            lambda: self._csv_source.query(
                table=table,
                columns=columns,
                filters=filters or [],
                limit=limit,
            ),
        )

    async def _list_tables_backend(self) -> dict[str, Any]:
        backend_client = self._require_backend_client()
        resp = await backend_client.get("/internal/agent/tables")
        resp.raise_for_status()
        return resp.json()

    async def _get_schema_backend(self, table: str, sample_rows: int = 3) -> dict[str, Any]:
        backend_client = self._require_backend_client()
        resp = await backend_client.get(
            f"/internal/agent/schema/{table}",
            params={"sampleRows": sample_rows},
        )
        resp.raise_for_status()
        return resp.json()

    async def _query_backend(
        self,
        table: str,
        columns: list[str],
        filters: list[dict] | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        backend_client = self._require_backend_client()
        payload = {
            "table": table,
            "columns": columns,
            "filters": filters or [],
            "limit": limit,
        }
        resp = await backend_client.post("/internal/agent/query", json=payload)
        resp.raise_for_status()
        return resp.json()

    async def _with_auto_fallback(self, backend_call, csv_call) -> dict[str, Any]:
        try:
            return await backend_call()
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout, httpx.NetworkError) as exc:
            logger.warning("Backend datasource unavailable, falling back to CSV: %s", exc)
            return await csv_call()

    def _require_backend_client(self) -> httpx.AsyncClient:
        if self._client is None:
            raise RuntimeError("Backend datasource client is not configured")
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
