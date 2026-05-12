from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class MockTokenUsage:
    prompt_tokens: int = 10
    completion_tokens: int = 10


@dataclass
class MockProvider:
    _responses: dict[str, str] = field(default_factory=dict)

    def set_response(self, pattern: str, response: str) -> None:
        self._responses[pattern] = response

    async def complete(
        self,
        messages: list[dict],
        json_mode: bool = False,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ) -> dict:
        start = time.monotonic()
        all_text = " ".join(m.get("content", "") for m in messages)
        # Check specific patterns first, fall back to "default" last
        default_response = self._responses.get("default")
        for pattern, response in self._responses.items():
            if pattern != "default" and pattern in all_text:
                elapsed = int((time.monotonic() - start) * 1000)
                return {
                    "content": response,
                    "model": "mock",
                    "usage": MockTokenUsage(),
                    "latency_ms": elapsed,
                }
        if default_response is not None:
            elapsed = int((time.monotonic() - start) * 1000)
            return {
                "content": default_response,
                "model": "mock",
                "usage": MockTokenUsage(),
                "latency_ms": elapsed,
            }
        raise KeyError(f"No mock response matched. Text searched: {all_text[:100]}")
