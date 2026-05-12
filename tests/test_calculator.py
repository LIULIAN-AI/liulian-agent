from tools.calculator import calculate


async def test_arithmetic_basic():
    result = await calculate(
        {
            "operation": "arithmetic",
            "expression": "1500000 / 575",
        }
    )
    assert abs(result["result"] - 2608.6956521739) < 0.01
    assert result["operation"] == "arithmetic"
    assert len(result["steps"]) > 0


async def test_arithmetic_complex():
    result = await calculate(
        {
            "operation": "arithmetic",
            "expression": "(100 + 200) * 3 - 50",
        }
    )
    assert result["result"] == 850.0


async def test_arithmetic_division_by_zero():
    result = await calculate(
        {
            "operation": "arithmetic",
            "expression": "100 / 0",
        }
    )
    assert "error" in result


async def test_arithmetic_rejects_dangerous():
    result = await calculate(
        {
            "operation": "arithmetic",
            "expression": "__import__('os').system('ls')",
        }
    )
    assert "error" in result


async def test_statistics_mean():
    result = await calculate(
        {
            "operation": "statistics",
            "stat": "mean",
            "data": [10, 20, 30, 40, 50],
        }
    )
    assert result["result"] == 30.0


async def test_statistics_median():
    result = await calculate(
        {
            "operation": "statistics",
            "stat": "median",
            "data": [1, 3, 5, 7, 9],
        }
    )
    assert result["result"] == 5


async def test_statistics_empty_data():
    result = await calculate(
        {
            "operation": "statistics",
            "stat": "mean",
            "data": [],
        }
    )
    assert "error" in result


async def test_statistics_std():
    result = await calculate(
        {
            "operation": "statistics",
            "stat": "std",
            "data": [2, 4, 4, 4, 5, 5, 7, 9],
        }
    )
    assert result["result"] > 0


async def test_comparison():
    result = await calculate(
        {
            "operation": "comparison",
            "compare": {
                "entities": ["ZA Bank", "Mox Bank"],
                "metrics": ["market_cap", "employees"],
                "data": {
                    "ZA Bank": {"market_cap": 5000, "employees": 500},
                    "Mox Bank": {"market_cap": 3000, "employees": 300},
                },
            },
        }
    )
    assert result["operation"] == "comparison"
    assert len(result["table"]) == 2
    assert result["table"][0]["entity"] == "ZA Bank"


async def test_unknown_operation():
    result = await calculate(
        {
            "operation": "unknown_op",
        }
    )
    assert "error" in result


async def test_comparison_ranking_shape_min():
    result = await calculate(
        {
            "operation": "comparison",
            "compare": {
                "type": "min",
                "data": [
                    {"label": "ZA Bank", "value": 225524000},
                    {"label": "Ant Bank", "value": 180262000},
                    {"label": "PAO Bank", "value": 180750000},
                ],
            },
        }
    )
    assert result["operation"] == "comparison"
    assert result["type"] == "min"
    assert result["winner"]["label"] == "Ant Bank"
    assert result["ranked"][0]["label"] == "Ant Bank"


async def test_comparison_ranking_shape_max():
    result = await calculate(
        {
            "operation": "comparison",
            "compare": {
                "type": "max",
                "data": [
                    {"label": "A", "value": 1},
                    {"label": "B", "value": 3},
                    {"label": "C", "value": 2},
                ],
            },
        }
    )
    assert result["winner"]["label"] == "B"


async def test_comparison_pairwise_shape():
    result = await calculate(
        {
            "operation": "comparison",
            "compare": {
                "a": 16,
                "b": 15,
                "metric": "product count",
                "entity_a": "ZA Bank",
                "entity_b": "Livi Bank",
            },
        }
    )
    assert result["operation"] == "comparison"
    assert result["type"] == "pairwise"
    assert result["diff"] == 1
    assert len(result["table"]) == 2


async def test_comparison_flat_map_shape():
    result = await calculate(
        {
            "operation": "comparison",
            "compare": {
                "ZA Bank": 15,
                "Livi Bank": 16,
            },
        }
    )
    assert result["operation"] == "comparison"
    assert result["type"] == "rank"
    labels = [r["label"] for r in result["ranked"]]
    assert labels == ["ZA Bank", "Livi Bank"]


async def test_comparison_unknown_shape_returns_error():
    result = await calculate(
        {
            "operation": "comparison",
            "compare": {"foo": "bar"},
        }
    )
    assert "error" in result
