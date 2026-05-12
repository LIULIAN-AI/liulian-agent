from __future__ import annotations

import time
from dataclasses import dataclass

import httpx


@dataclass
class OllamaProvider:
    base_url: str = "http://localhost:11434"
    model: str = "qwen3.5:7b-q4_K_M"
    timeout: int = 60

    async def complete(
        self,
        messages: list[dict],
        json_mode: bool = False,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ) -> dict:
        payload: dict = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        if json_mode:
            payload["format"] = "json"

        start = time.monotonic()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(f"{self.base_url}/api/chat", json=payload)
            resp.raise_for_status()

        data = resp.json()
        latency = int((time.monotonic() - start) * 1000)

        @dataclass
        class _Usage:
            prompt_tokens: int = 0
            completion_tokens: int = 0

        usage = _Usage(
            prompt_tokens=data.get("prompt_eval_count", 0),
            completion_tokens=data.get("eval_count", 0),
        )
        return {
            "content": data["message"]["content"],
            "model": data.get("model", self.model),
            "usage": usage,
            "latency_ms": latency,
        }
