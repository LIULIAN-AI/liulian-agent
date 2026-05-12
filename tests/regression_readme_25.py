"""Live regression harness for the 25 demo questions in README.

Runs each question against a running agent (default http://127.0.0.1:8000/agent/chat),
parses SSE, and writes a markdown report to docs/regression-readme-25.md.

Usage:
    python tests/regression_readme_25.py [--base http://127.0.0.1:8000]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import httpx

QUESTIONS: list[tuple[str, str]] = [
    ("1.1 Profile", "Tell me about the ZA Bank"),
    ("1.2 Profile", "What are ZA Bank's website, SWIFT code, and bank code?"),
    ("1.3 Profile", "When was Livi Bank founded, and what is its current status?"),
    ("1.4 Profile", "Is weLab Bank a public company, and where is it located?"),
    ("1.5 Profile", "Compare ZA Bank and Livi Bank on location, founded_time, and bank_code."),
    ("2.1 Financials", "Compare ZA Bank and LIVI Bank revenue and value_profit_or_loss."),
    ("2.2 Financials", "What is the top three bank with the most value_profit_or_loss?"),
    (
        "2.3 Financials",
        "For ZA Bank, show if_break_even, break_even_point, value_profit_or_loss, and book_value.",
    ),
    (
        "2.4 Financials",
        "Rank ZA Bank, Livi Bank, and Fusion Bank by book_value (highest to lowest).",
    ),
    (
        "2.5 Financials",
        "Among ZA Bank, Livi Bank, weLab Bank, Ant Bank, Fusion Bank, Airstarbank, and PAO Bank, which bank has the smallest loss by absolute value_profit_or_loss?",
    ),
    (
        "3.1 Marketing",
        "What are ZA Bank's Google Play downloads, Google Play star, and App Store star?",
    ),
    (
        "3.2 Marketing",
        "Compare ZA Bank and Livi Bank on user_num, google_play_downloads, app_downloads, and app_store_star.",
    ),
    (
        "3.3 Marketing",
        "Among ZA Bank, Livi Bank, weLab Bank, Fusion Bank, and PAO Bank, which one has the highest app_store_star?",
    ),
    (
        "3.4 Marketing",
        "Which bank has the highest google_play_star among ZA Bank, Livi Bank, weLab Bank, Airstarbank, Ant Bank, Fusion Bank, and PAO Bank?",
    ),
    (
        "3.5 Marketing",
        "For Livi Bank, summarize Google Play vs App Store metrics (downloads, comments, and star ratings).",
    ),
    (
        "4.1 Products",
        "For company_sort_id=1 (ZA Bank), list 5 product_name values from the product table.",
    ),
    (
        "4.2 Products",
        "For company_sort_id=6 (Livi Bank), list 5 product_name values and their product_type.",
    ),
    (
        "4.3 Management",
        "For company_sort_id=1 (ZA Bank), list 5 management members with management_title and director_type.",
    ),
    (
        "4.4 News",
        "For company_sort_id=6 (Livi Bank), list the latest 3 news titles with update_time and authority.",
    ),
    (
        "4.5 Counts",
        "Compare the product counts of company_sort_id=1 (ZA Bank) and company_sort_id=6 (Livi Bank).",
    ),
    ("5.1 Calc", "Calculate the difference in value_profit_or_loss between ZA Bank and Livi Bank."),
    (
        "5.2 Calc",
        "Calculate the average value_profit_or_loss for ZA Bank, Livi Bank, weLab Bank, Ant Bank, Fusion Bank, Airstarbank, and PAO Bank.",
    ),
    ("5.3 Calc", "Calculate the difference between ZA Bank's Google Play star and App Store star."),
    (
        "5.4 Calc",
        "Calculate the ratio of ZA Bank's Google Play downloads to Livi Bank's Google Play downloads.",
    ),
    (
        "5.5 Calc",
        "Calculate the average app_store_star for ZA Bank, Livi Bank, weLab Bank, Fusion Bank, and PAO Bank.",
    ),
]


@dataclass
class RunResult:
    label: str
    question: str
    conversation_id: str = ""
    elapsed: float = 0.0
    answer: str = ""
    error: str = ""
    events: int = 0
    tool_calls: list[str] = field(default_factory=list)


async def run_one(client: httpx.AsyncClient, base: str, label: str, question: str) -> RunResult:
    result = RunResult(label=label, question=question)
    started = time.monotonic()
    chunks: list[str] = []
    try:
        async with client.stream(
            "POST",
            f"{base}/agent/chat",
            json={"message": question, "history": []},
            timeout=httpx.Timeout(180.0, connect=10.0),
        ) as response:
            response.raise_for_status()
            event_type = None
            async for line in response.aiter_lines():
                if not line:
                    continue
                if line.startswith("event: "):
                    event_type = line[len("event: ") :].strip()
                    result.events += 1
                    continue
                if line.startswith("data: "):
                    payload_raw = line[len("data: ") :]
                    try:
                        payload = json.loads(payload_raw)
                    except json.JSONDecodeError:
                        continue
                    if event_type in {"response", "chunk"} and isinstance(payload, dict):
                        text = payload.get("text") or payload.get("content") or ""
                        if text:
                            chunks.append(str(text))
                    elif event_type == "trace" and isinstance(payload, dict):
                        step = payload.get("step") or ""
                        if step == "tool_call":
                            tool = (payload.get("detail") or "").split(" ")[0]
                            if tool:
                                result.tool_calls.append(tool)
                    elif event_type == "done" and isinstance(payload, dict):
                        result.conversation_id = payload.get("conversation_id") or ""
                        final = payload.get("final_answer") or payload.get("answer")
                        if final and not chunks:
                            chunks.append(str(final))
    except httpx.HTTPError as exc:
        result.error = f"HTTP error: {exc}"
    except Exception as exc:  # noqa: BLE001
        result.error = f"{type(exc).__name__}: {exc}"
    result.elapsed = time.monotonic() - started
    result.answer = "".join(chunks).strip()
    return result


def render_report(results: list[RunResult], base: str, total_elapsed: float) -> str:
    lines: list[str] = []
    lines.append("# Regression report: 25 README demo questions")
    lines.append("")
    lines.append(f"- Agent: `{base}`")
    lines.append(f"- Total questions: {len(results)}")
    lines.append(f"- Total wall time: {total_elapsed:.1f}s")
    fail_count = sum(1 for r in results if r.error or not r.answer)
    lines.append(f"- Failures: {fail_count}")
    lines.append("")
    lines.append("| # | Label | Time (s) | Events | Status | Answer preview |")
    lines.append("|---|-------|---------:|-------:|--------|----------------|")
    for idx, r in enumerate(results, start=1):
        status = "ERROR" if r.error else ("EMPTY" if not r.answer else "OK")
        preview = (r.answer[:120] + "…") if len(r.answer) > 120 else r.answer
        preview = preview.replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {idx} | {r.label} | {r.elapsed:.1f} | {r.events} | {status} | {preview} |")
    lines.append("")
    lines.append("## Details")
    for idx, r in enumerate(results, start=1):
        lines.append("")
        lines.append(f"### {idx}. {r.label}")
        lines.append(f"- **Q**: {r.question}")
        lines.append(f"- conversation_id: `{r.conversation_id}`")
        lines.append(f"- elapsed: {r.elapsed:.1f}s, events: {r.events}")
        if r.tool_calls:
            lines.append(f"- tool_calls: {', '.join(r.tool_calls)}")
        if r.error:
            lines.append(f"- **error**: `{r.error}`")
        if r.answer:
            lines.append("- answer:")
            lines.append("")
            for ln in r.answer.splitlines() or [r.answer]:
                lines.append(f"  > {ln}")
        else:
            lines.append("- answer: _(empty)_")
    return "\n".join(lines) + "\n"


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument(
        "--output",
        default=str(Path(__file__).resolve().parent.parent / "docs" / "regression-readme-25.md"),
    )
    parser.add_argument("--limit", type=int, default=0, help="If >0, only run first N questions")
    args = parser.parse_args()

    questions = QUESTIONS if args.limit <= 0 else QUESTIONS[: args.limit]
    results: list[RunResult] = []
    started = time.monotonic()
    async with httpx.AsyncClient() as client:
        for label, question in questions:
            print(f"→ {label}: {question[:80]}")
            result = await run_one(client, args.base, label, question)
            status = "ERROR" if result.error else ("EMPTY" if not result.answer else "OK")
            print(f"   {status}  {result.elapsed:.1f}s  events={result.events}")
            results.append(result)
    total = time.monotonic() - started

    report = render_report(results, args.base, total)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")
    print(f"Wrote report: {output_path}")
    fail_count = sum(1 for r in results if r.error or not r.answer)
    return 1 if fail_count else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
