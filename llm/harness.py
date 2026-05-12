from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

from agent.state import TokenUsage


class LLMError(Exception):
    pass


@dataclass
class LLMResponse:
    content: str
    model: str
    usage: TokenUsage
    latency_ms: int


def _sanitize_text(value: str) -> str:
    return "".join("\uFFFD" if 0xD800 <= ord(ch) <= 0xDFFF else ch for ch in value)


def _sanitize_messages(messages: list[dict[str, str]]) -> list[dict[str, str]]:
    sanitized_messages: list[dict[str, str]] = []
    for message in messages:
        sanitized = dict(message)
        content = sanitized.get("content")
        if isinstance(content, str):
            sanitized["content"] = _sanitize_text(content)
        sanitized_messages.append(sanitized)
    return sanitized_messages


async def call_llm(
    messages: list[dict[str, str]],
    provider: Any,
    model: str | None = None,
    json_mode: bool = False,
    temperature: float = 0.0,
    max_tokens: int = 2048,
) -> LLMResponse:
    start = time.monotonic()
    sanitized_messages = _sanitize_messages(messages)
    try:
        raw = await provider.complete(
            messages=sanitized_messages,
            json_mode=json_mode,
            temperature=temperature,
            max_tokens=max_tokens,
        )
    except KeyError as e:
        raise LLMError(f"No mock response matched: {e}") from e
    except Exception as e:
        provider_name = type(provider).__name__
        provider_module = type(provider).__module__
        raise LLMError(
            f"LLM call failed [provider={provider_name} module={provider_module}]: {e}"
        ) from e

    latency = int((time.monotonic() - start) * 1000)
    usage = TokenUsage(
        prompt_tokens=getattr(raw["usage"], "prompt_tokens", 0),
        completion_tokens=getattr(raw["usage"], "completion_tokens", 0),
    )
    return LLMResponse(
        content=raw["content"],
        model=raw.get("model", "unknown"),
        usage=usage,
        latency_ms=latency,
    )
