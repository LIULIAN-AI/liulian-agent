from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def _normalize_table_name(file_stem: str) -> str:
    normalized = re.sub(r"[^0-9a-zA-Z]+", "_", file_stem.strip().lower())
    normalized = re.sub(r"_+", "_", normalized).strip("_")
    return normalized or "table"


def _normalize_header(header: str | None, index: int) -> str:
    value = (header or "").strip()
    return value if value else f"column_{index + 1}"


def _normalize_text(value: Any) -> str:
    return str(value).strip().lower()


@dataclass
class CSVTable:
    name: str
    path: Path
    columns: list[str]
    rows: list[dict[str, str]]


class CSVDataSource:
    def __init__(self, csv_root: str | Path) -> None:
        self._root = Path(csv_root)
        self._tables: dict[str, CSVTable] | None = None

    async def list_tables(self) -> dict[str, Any]:
        tables = self._load_tables()
        payload = []
        for table in sorted(tables.values(), key=lambda item: item.name):
            payload.append(
                {
                    "name": table.name,
                    "description": f"CSV file: {table.path.name}",
                    "columns": len(table.columns),
                    "rows": len(table.rows),
                }
            )
        return {"tables": payload}

    async def get_schema(self, table: str, sample_rows: int = 3) -> dict[str, Any]:
        item = self._get_table(table)
        sample_limit = max(int(sample_rows), 0)
        sample = item.rows[:sample_limit] if sample_limit else []
        return {
            "table": item.name,
            "columns": [
                {"name": column, "type": "TEXT", "nullable": True}
                for column in item.columns
            ],
            "sample": sample,
        }

    async def query(
        self,
        table: str,
        columns: list[str],
        filters: list[Any] | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        item = self._get_table(table)
        requested_columns = [col for col in columns if col in item.columns] or item.columns
        all_filters = filters or []

        matched_rows = [row for row in item.rows if self._match_filters(row, all_filters)]
        if not matched_rows and all_filters:
            relaxed_filters = self._build_relaxed_filters(all_filters)
            matched_rows = [row for row in item.rows if self._match_filters(row, relaxed_filters)]
        total_matched = len(matched_rows)

        cap = max(int(limit), 0)
        capped_rows = matched_rows[:cap] if cap else []
        response_rows = [[row.get(column, "") for column in requested_columns] for row in capped_rows]

        return {
            "table": item.name,
            "columns": requested_columns,
            "rows": response_rows,
            "total_matched": total_matched,
            "truncated": total_matched > len(capped_rows),
        }

    def _build_relaxed_filters(self, filters: list[Any]) -> list[dict]:
        relaxed: list[dict] = []
        for item in filters:
            normalized = self._normalize_filter_item(item)
            if normalized is None:
                continue
            copied = dict(normalized)
            op = copied["op"]
            value = copied["value"]
            if op in {"eq", "="} and isinstance(value, str):
                copied["op"] = "contains"
            relaxed.append(copied)
        return relaxed

    def _get_table(self, table: str) -> CSVTable:
        lookup = _normalize_table_name(table)
        item = self._load_tables().get(lookup)
        if item is None:
            raise KeyError(f"Unknown CSV table: {table}")
        return item

    def _load_tables(self) -> dict[str, CSVTable]:
        if self._tables is not None:
            return self._tables

        if not self._root.exists() or not self._root.is_dir():
            raise FileNotFoundError(f"CSV data directory not found: {self._root}")

        loaded: dict[str, CSVTable] = {}
        for csv_file in sorted(self._root.glob("*.csv")):
            table_name = _normalize_table_name(csv_file.stem)
            columns: list[str] = []
            rows: list[dict[str, str]] = []

            with csv_file.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames is None:
                    continue

                columns = [
                    _normalize_header(header, index)
                    for index, header in enumerate(reader.fieldnames)
                ]
                source_columns = list(reader.fieldnames)

                for raw_row in reader:
                    row: dict[str, str] = {}
                    for index, source_column in enumerate(source_columns):
                        normalized_column = columns[index]
                        row[normalized_column] = str(raw_row.get(source_column) or "").strip()
                    rows.append(row)

            loaded[table_name] = CSVTable(
                name=table_name,
                path=csv_file,
                columns=columns,
                rows=rows,
            )

        self._tables = loaded
        return loaded

    def _match_filters(self, row: dict[str, str], filters: list[Any]) -> bool:
        for item in filters:
            normalized = self._normalize_filter_item(item)
            if normalized is None:
                continue

            column = normalized["column"]
            op = normalized["op"]
            value = normalized["value"]
            cell = row.get(column, "")

            if op in {"eq", "="}:
                if _normalize_text(cell) != _normalize_text(value):
                    return False
            elif op in {"ne", "neq", "!="}:
                if _normalize_text(cell) == _normalize_text(value):
                    return False
            elif op in {"contains", "like"}:
                if _normalize_text(value) not in _normalize_text(cell):
                    return False
            elif op == "in":
                candidates = value if isinstance(value, list) else [value]
                normalized_candidates = {_normalize_text(candidate) for candidate in candidates}
                if _normalize_text(cell) not in normalized_candidates:
                    return False
            elif op in {"gt", "gte", "lt", "lte"}:
                left = self._to_number(cell)
                right = self._to_number(value)
                if left is None or right is None:
                    return False
                if op == "gt" and not (left > right):
                    return False
                if op == "gte" and not (left >= right):
                    return False
                if op == "lt" and not (left < right):
                    return False
                if op == "lte" and not (left <= right):
                    return False
            else:
                return False
        return True

    @staticmethod
    def _normalize_filter_item(item: Any) -> dict[str, Any] | None:
        if isinstance(item, dict):
            column = str(item.get("column") or "").strip()
            if not column:
                return None
            return {
                "column": column,
                "op": str(item.get("op") or "eq").strip().lower(),
                "value": item.get("value"),
            }

        if isinstance(item, (list, tuple)):
            if len(item) >= 3:
                column, op, value = item[0], item[1], item[2]
            elif len(item) == 2:
                column, op, value = item[0], "eq", item[1]
            else:
                return None
            column_text = str(column or "").strip()
            if not column_text:
                return None
            return {
                "column": column_text,
                "op": str(op or "eq").strip().lower(),
                "value": value,
            }

        return None

    @staticmethod
    def _to_number(value: Any) -> float | None:
        text = str(value or "").replace(",", "").strip()
        if not text:
            return None
        try:
            return float(text)
        except ValueError:
            return None
