"""Startup-time cache of the data source catalog.

Preloads `list_tables` + `get_schema` for each table so the agent loop can seed
its per-turn tool cache without issuing redundant tool calls. Also produces a
compact summary string suitable for the planner system prompt, nudging the LLM
toward the right table on the first planner step.

This is deliberately a best-effort cache: if the loader fails (backend down,
CSV dir missing), the agent falls back to the legacy list_tables + get_schema
tool flow.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from datasource.client import DataSourceClient

logger = logging.getLogger(__name__)


class CatalogCache:
    def __init__(self) -> None:
        self._tables: dict[str, Any] = {}
        self._schemas: dict[str, dict[str, Any]] = {}
        self._loaded: bool = False

    @property
    def loaded(self) -> bool:
        return self._loaded

    @property
    def table_names(self) -> list[str]:
        tables = self._tables.get("tables") if isinstance(self._tables, dict) else None
        if not isinstance(tables, list):
            return []
        names: list[str] = []
        for entry in tables:
            if isinstance(entry, dict):
                name = entry.get("name")
                if isinstance(name, str) and name.strip():
                    names.append(name.strip())
            elif isinstance(entry, str) and entry.strip():
                names.append(entry.strip())
        return names

    async def refresh(
        self,
        ds_client: DataSourceClient,
        *,
        max_tables: int = 64,
        per_table_timeout: float = 5.0,
    ) -> None:
        """Fetch catalog from the datasource. Safe to call multiple times."""
        try:
            tables_payload = await asyncio.wait_for(
                ds_client.list_tables(), timeout=per_table_timeout
            )
        except Exception:
            logger.exception("CatalogCache: list_tables failed; cache will remain empty")
            self._tables = {}
            self._schemas = {}
            self._loaded = False
            return

        self._tables = tables_payload if isinstance(tables_payload, dict) else {}
        schemas: dict[str, dict[str, Any]] = {}
        for table in self.table_names[:max_tables]:
            try:
                schema = await asyncio.wait_for(
                    ds_client.get_schema(table), timeout=per_table_timeout
                )
            except Exception:
                logger.warning("CatalogCache: get_schema(%s) failed; skipping", table)
                continue
            if isinstance(schema, dict):
                schemas[table] = schema
        self._schemas = schemas
        self._loaded = True

    def seed_tool_cache(self) -> dict[str, dict[str, Any]]:
        """Return a dict compatible with agent.loop.tool_output_cache."""
        if not self._loaded:
            return {}
        seeded: dict[str, dict[str, Any]] = {}
        list_tables_key = _tool_cache_key("db_reader", {"action": "list_tables"})
        seeded[list_tables_key] = self._tables
        for table, schema in self._schemas.items():
            key = _tool_cache_key("db_reader", {"action": "get_schema", "table": table})
            seeded[key] = schema
        return seeded

    def compact_summary(self, *, max_columns_per_table: int = 12) -> str:
        """Render a dense catalog description for inclusion in planner prompts."""
        if not self._loaded:
            return ""
        lines: list[str] = []
        tables_list = self._tables.get("tables") if isinstance(self._tables, dict) else []
        descriptions: dict[str, str] = {}
        if isinstance(tables_list, list):
            for entry in tables_list:
                if isinstance(entry, dict):
                    name = entry.get("name")
                    if isinstance(name, str):
                        desc = entry.get("description")
                        if isinstance(desc, str):
                            descriptions[name] = desc

        for table, schema in self._schemas.items():
            columns = _columns_from_schema(schema)[:max_columns_per_table]
            description = descriptions.get(table, "")
            header = f"- {table}"
            if description:
                header += f" ({description})"
            if columns:
                header += ": " + ", ".join(columns)
            lines.append(header)
        if not lines:
            return ""
        return "Known tables (preloaded):\n" + "\n".join(lines)


def _columns_from_schema(schema: dict[str, Any]) -> list[str]:
    names: list[str] = []
    columns = schema.get("columns") if isinstance(schema, dict) else None
    if not isinstance(columns, list):
        return names
    for entry in columns:
        if isinstance(entry, dict):
            name = entry.get("name")
            if isinstance(name, str) and name.strip():
                names.append(name.strip())
        elif isinstance(entry, str) and entry.strip():
            names.append(entry.strip())
    return names


def _tool_cache_key(tool_name: str, tool_input: dict[str, Any]) -> str:
    # Must match agent.loop._tool_cache_key exactly — duplicated here to avoid
    # a circular import between agent.loop and agent.catalog_cache.
    normalized_input = json.dumps(tool_input, sort_keys=True, ensure_ascii=False, default=str)
    return f"{tool_name}:{normalized_input}"
