from __future__ import annotations

import ast
import math
import operator
import statistics
from typing import Any

_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval(expr: str) -> float:
    """Evaluate a math expression using AST parsing. Never uses eval()."""
    tree = ast.parse(expr, mode="eval")

    def _eval_node(node: ast.expr) -> float:
        if isinstance(node, ast.Expression):
            return _eval_node(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp):
            op_fn = _SAFE_OPS.get(type(node.op))
            if op_fn is None:
                raise ValueError(f"Unsupported operator: {type(node.op).__name__}")
            return op_fn(_eval_node(node.left), _eval_node(node.right))
        if isinstance(node, ast.UnaryOp):
            op_fn = _SAFE_OPS.get(type(node.op))
            if op_fn is None:
                raise ValueError(f"Unsupported unary operator: {type(node.op).__name__}")
            return op_fn(_eval_node(node.operand))
        raise ValueError(f"Unsupported expression node: {type(node).__name__}")

    return _eval_node(tree)


async def calculate(input_data: dict[str, Any]) -> dict[str, Any]:
    op = input_data.get("operation")

    if op == "arithmetic":
        return _arithmetic(input_data["expression"])
    elif op == "statistics":
        return _statistics(input_data["stat"], input_data["data"])
    elif op == "comparison":
        return _comparison(input_data["compare"])
    else:
        return {"error": f"Unknown operation: {op}"}


def _arithmetic(expression: str) -> dict[str, Any]:
    try:
        result = _safe_eval(expression)
        if math.isinf(result) or math.isnan(result):
            return {"error": f"Result is {result} for expression: {expression}"}
        return {
            "operation": "arithmetic",
            "expression": expression,
            "result": result,
            "steps": [f"{expression} = {result}"],
        }
    except ZeroDivisionError:
        return {"error": f"Division by zero in expression: {expression}"}
    except (ValueError, SyntaxError) as e:
        return {"error": f"Invalid expression '{expression}': {e}"}


def _statistics(stat: str, data: list) -> dict[str, Any]:
    if not data:
        return {"error": "Cannot compute statistics on empty data"}

    nums = [float(x) for x in data]
    stat_fns = {
        "mean": statistics.mean,
        "median": statistics.median,
        "min": min,
        "max": max,
        "sum": sum,
        "std": statistics.stdev if len(nums) > 1 else lambda _: 0.0,
    }
    fn = stat_fns.get(stat)
    if fn is None:
        return {"error": f"Unknown stat function: {stat}"}

    result = fn(nums)
    return {
        "operation": "statistics",
        "stat": stat,
        "data_count": len(nums),
        "result": result,
        "steps": [f"{stat}({len(nums)} values) = {result}"],
    }


def _comparison(compare: dict[str, Any]) -> dict[str, Any]:
    # Canonical shape: {entities: [...], metrics: [...], data: {entity: {metric: value}}}
    if "entities" in compare and "metrics" in compare and "data" in compare:
        entities = compare["entities"]
        metrics = compare["metrics"]
        data = compare["data"]
        table = []
        for entity in entities:
            row = {"entity": entity}
            entity_data = data.get(entity, {}) if isinstance(data, dict) else {}
            for metric in metrics:
                row[metric] = (
                    entity_data.get(metric, "N/A") if isinstance(entity_data, dict) else "N/A"
                )
            table.append(row)
        return {
            "operation": "comparison",
            "entities": entities,
            "metrics": metrics,
            "table": table,
        }

    # Ranking shape: {type: "min"|"max"|"rank", data: [{label, value}]}
    if "data" in compare and isinstance(compare["data"], list):
        items = []
        for item in compare["data"]:
            if not isinstance(item, dict):
                continue
            label = item.get("label") or item.get("entity") or item.get("name")
            value = item.get("value")
            if label is None or value is None:
                continue
            try:
                items.append({"label": str(label), "value": float(value)})
            except (TypeError, ValueError):
                continue
        if not items:
            return {"error": "Comparison 'data' list is empty or malformed (need [{label, value}])"}
        kind = (compare.get("type") or "rank").lower()
        reverse = kind == "max"
        ranked = sorted(items, key=lambda x: x["value"], reverse=reverse)
        extreme = ranked[0] if kind in {"min", "max"} else None
        return {
            "operation": "comparison",
            "type": kind,
            "ranked": ranked,
            **({"winner": extreme} if extreme else {}),
            "steps": [f"{kind}({len(ranked)} values)"],
        }

    # Flat map shape: {"<entity>": <number>, ...}
    numeric_entries = [
        (str(k), v)
        for k, v in compare.items()
        if isinstance(v, (int, float)) and not isinstance(v, bool)
    ]
    if numeric_entries and len(numeric_entries) == len(compare):
        ranked = sorted(
            ({"label": k, "value": float(v)} for k, v in numeric_entries),
            key=lambda x: x["value"],
        )
        return {
            "operation": "comparison",
            "type": "rank",
            "ranked": ranked,
            "steps": [f"rank({len(ranked)} entries) by value ascending"],
        }

    # Pairwise shape: {a, b, entity_a?, entity_b?, metric?}
    if "a" in compare and "b" in compare:
        try:
            a = float(compare["a"])
            b = float(compare["b"])
        except (TypeError, ValueError):
            return {"error": "Pairwise 'a' and 'b' must be numeric"}
        label_a = compare.get("entity_a") or "a"
        label_b = compare.get("entity_b") or "b"
        metric = compare.get("metric") or "value"
        return {
            "operation": "comparison",
            "type": "pairwise",
            "metric": metric,
            "table": [
                {"entity": label_a, metric: a},
                {"entity": label_b, metric: b},
            ],
            "diff": a - b,
            "steps": [f"{label_a}.{metric}={a}, {label_b}.{metric}={b}, diff={a - b}"],
        }

    return {
        "error": (
            "Unknown comparison shape. Expected one of: "
            "{entities, metrics, data} | {type, data:[{label,value}]} | {a, b, entity_a?, entity_b?}"
        )
    }
