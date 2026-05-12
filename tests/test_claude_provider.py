from __future__ import annotations

import json

import httpx
import pytest

from llm.providers.claude import ClaudeProvider


class ClaudeCaptureTransport(httpx.AsyncBaseTransport):
    def __init__(self, response_json: dict, status_code: int = 200) -> None:
        self.response_json = response_json
        self.status_code = status_code
        self.request_payload: dict | None = None
        self.request_headers: dict | None = None

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.request_payload = json.loads(request.content.decode("utf-8"))
        self.request_headers = dict(request.headers)
        return httpx.Response(self.status_code, json=self.response_json)


class ClaudeSequenceTransport(httpx.AsyncBaseTransport):
    def __init__(self, pattern: list[tuple[int, dict]]) -> None:
        self.pattern = list(pattern)
        self.called_models: list[str] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content.decode("utf-8"))
        self.called_models.append(payload.get("model", ""))
        status, body = self.pattern.pop(0)
        return httpx.Response(status, json=body)


@pytest.mark.asyncio
async def test_claude_provider_returns_text_and_usage():
    transport = ClaudeCaptureTransport(
        {
            "content": [{"type": "text", "text": "Hello from Claude"}],
            "model": "claude-haiku-4-5-20251001",
            "usage": {
                "input_tokens": 12,
                "output_tokens": 5,
                "cache_read_input_tokens": 3,
            },
        }
    )
    provider = ClaudeProvider(
        api_key="test-key",
        models=["claude-haiku-4-5-20251001"],
        transport=transport,
    )
    result = await provider.complete(
        messages=[
            {"role": "system", "content": "You are helpful."},
            {"role": "user", "content": "hi"},
        ],
        temperature=0.1,
        max_tokens=100,
    )
    assert result["content"] == "Hello from Claude"
    assert result["model"] == "claude-haiku-4-5-20251001"
    assert result["usage"].prompt_tokens == 15  # input + cache_read
    assert result["usage"].completion_tokens == 5

    assert transport.request_headers is not None
    assert transport.request_headers.get("x-api-key") == "test-key"
    assert transport.request_headers.get("anthropic-version") == "2023-06-01"

    payload = transport.request_payload
    assert payload is not None
    assert payload["model"] == "claude-haiku-4-5-20251001"
    assert payload["max_tokens"] == 100
    # System must be list form with cache_control ephemeral when caching enabled
    assert isinstance(payload["system"], list)
    assert payload["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert "You are helpful." in payload["system"][0]["text"]
    assert payload["messages"] == [{"role": "user", "content": "hi"}]


@pytest.mark.asyncio
async def test_claude_provider_json_mode_appends_instruction():
    transport = ClaudeCaptureTransport(
        {
            "content": [{"type": "text", "text": '{"ok": true}'}],
            "model": "claude-haiku-4-5-20251001",
            "usage": {"input_tokens": 1, "output_tokens": 1},
        }
    )
    provider = ClaudeProvider(
        api_key="k", models=["claude-haiku-4-5-20251001"], transport=transport
    )
    await provider.complete(
        messages=[{"role": "user", "content": "give me json"}],
        json_mode=True,
    )
    assert transport.request_payload is not None
    system_blocks = transport.request_payload["system"]
    joined = system_blocks[0]["text"] if isinstance(system_blocks, list) else system_blocks
    assert "JSON object" in joined


@pytest.mark.asyncio
async def test_claude_provider_falls_back_on_429():
    transport = ClaudeSequenceTransport(
        [
            (429, {"error": {"type": "rate_limit_error", "message": "slow down"}}),
            (
                200,
                {
                    "content": [{"type": "text", "text": "fallback ok"}],
                    "model": "claude-sonnet-4-5",
                    "usage": {"input_tokens": 1, "output_tokens": 1},
                },
            ),
        ]
    )
    provider = ClaudeProvider(
        api_key="k",
        models=["claude-haiku-4-5-20251001", "claude-sonnet-4-5"],
        transport=transport,
    )
    result = await provider.complete(messages=[{"role": "user", "content": "hi"}])
    assert result["content"] == "fallback ok"
    assert transport.called_models == ["claude-haiku-4-5-20251001", "claude-sonnet-4-5"]


@pytest.mark.asyncio
async def test_claude_provider_raises_without_api_key():
    provider = ClaudeProvider(api_key="", models=["claude-haiku-4-5-20251001"])
    with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
        await provider.complete(messages=[{"role": "user", "content": "hi"}])


@pytest.mark.asyncio
async def test_claude_provider_hard_error_does_not_try_next_model():
    transport = ClaudeSequenceTransport(
        [
            (400, {"error": {"type": "invalid_request_error", "message": "bad"}}),
        ]
    )
    provider = ClaudeProvider(
        api_key="k",
        models=["claude-haiku-4-5-20251001", "claude-sonnet-4-5"],
        transport=transport,
    )
    with pytest.raises(RuntimeError):
        await provider.complete(messages=[{"role": "user", "content": "hi"}])
    assert transport.called_models == ["claude-haiku-4-5-20251001"]
