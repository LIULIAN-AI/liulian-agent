from __future__ import annotations

from typing import Any

from datasource.client import DataSourceClient


async def db_read(input_data: dict[str, Any], client: DataSourceClient) -> dict[str, Any]:
    action = input_data.get("action")

    if action == "list_tables":
        return await client.list_tables()

    elif action == "get_schema":
        table = input_data.get("table", "")
        sample_rows = input_data.get("sample_rows", 3)
        return await client.get_schema(table, sample_rows=sample_rows)

    elif action == "query":
        return await client.query(
            table=input_data["table"],
            columns=input_data.get("columns", []),
            filters=input_data.get("filters", []),
            limit=input_data.get("limit", 50),
        )

    else:
        return {"error": f"Unknown db_reader action: {action}"}
