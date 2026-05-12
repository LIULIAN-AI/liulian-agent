from __future__ import annotations

import csv
from pathlib import Path

import pytest

from datasource.client import DataSourceClient


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    if not rows:
        raise ValueError("rows cannot be empty")
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


@pytest.fixture
def csv_root(tmp_path: Path) -> Path:
    _write_csv(
        tmp_path / "bank_profile.csv",
        [
            {"company_sort_id": "1", "bank_name": "HSBC", "country": "Hong Kong"},
            {"company_sort_id": "2", "bank_name": "ZA Bank", "country": "Hong Kong"},
        ],
    )
    _write_csv(
        tmp_path / "financials.csv",
        [
            {"company_sort_id": "1", "bank_name": "HSBC", "market_cap": "120B"},
            {"company_sort_id": "2", "bank_name": "ZA Bank", "market_cap": "5B"},
        ],
    )
    return tmp_path


@pytest.mark.asyncio
async def test_csv_mode_list_tables_reads_local_files(csv_root: Path):
    client = DataSourceClient(mode="csv", csv_root=csv_root)
    result = await client.list_tables()

    names = {item["name"] for item in result["tables"]}
    assert names == {"bank_profile", "financials"}

    await client.close()


@pytest.mark.asyncio
async def test_csv_mode_get_schema_returns_columns_and_sample(csv_root: Path):
    client = DataSourceClient(mode="csv", csv_root=csv_root)
    result = await client.get_schema("financials", sample_rows=1)

    assert result["table"] == "financials"
    assert [col["name"] for col in result["columns"]] == [
        "company_sort_id",
        "bank_name",
        "market_cap",
    ]
    assert result["sample"][0]["bank_name"] == "HSBC"

    await client.close()


@pytest.mark.asyncio
async def test_csv_mode_query_supports_case_insensitive_eq_filter(csv_root: Path):
    client = DataSourceClient(mode="csv", csv_root=csv_root)
    result = await client.query(
        table="bank_profile",
        columns=["bank_name", "country"],
        filters=[{"column": "bank_name", "op": "eq", "value": "hsbc"}],
        limit=50,
    )

    assert result["columns"] == ["bank_name", "country"]
    assert result["rows"] == [["HSBC", "Hong Kong"]]
    assert result["total_matched"] == 1
    assert result["truncated"] is False

    await client.close()


@pytest.mark.asyncio
async def test_csv_mode_query_relaxes_eq_to_contains_when_no_exact_match(tmp_path: Path):
    _write_csv(
        tmp_path / "banks.csv",
        [
            {"company_sort_id": "1", "bank_name": "HSBC Hong Kong", "country": "Hong Kong"},
            {"company_sort_id": "2", "bank_name": "ZA Bank", "country": "Hong Kong"},
        ],
    )
    client = DataSourceClient(mode="csv", csv_root=tmp_path)
    result = await client.query(
        table="banks",
        columns=["bank_name"],
        filters=[{"column": "bank_name", "op": "eq", "value": "hsbc"}],
        limit=50,
    )

    assert result["rows"] == [["HSBC Hong Kong"]]
    assert result["total_matched"] == 1
    await client.close()


@pytest.mark.asyncio
async def test_csv_mode_query_accepts_tuple_like_filter_items(tmp_path: Path):
    _write_csv(
        tmp_path / "banks.csv",
        [
            {"company_sort_id": "1", "bank_name": "ZA Bank", "country": "Hong Kong"},
            {"company_sort_id": "2", "bank_name": "HSBC", "country": "Hong Kong"},
        ],
    )
    client = DataSourceClient(mode="csv", csv_root=tmp_path)
    result = await client.query(
        table="banks",
        columns=["bank_name"],
        filters=[["bank_name", "eq", "za bank"]],
        limit=50,
    )

    assert result["rows"] == [["ZA Bank"]]
    assert result["total_matched"] == 1
    await client.close()
