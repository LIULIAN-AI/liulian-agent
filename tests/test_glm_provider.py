from __future__ import annotations

import json
from dataclasses import dataclass

import httpx
import pytest

from llm.providers.glm import GLMProvider


class GLMSequenceTransport(httpx.AsyncBaseTransport):
    def __init__(self) -> None:
        self.called_models: list[str] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content.decode("utf-8"))
        model = payload["model"]
        self.called_models.append(model)

        if model == "glm-4.7-flash":
            return httpx.Response(
                429,
                json={"error": {"code": "rate_limit_exceeded", "message": "too many requests"}},
            )

        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "GLM response ok"}}],
                "usage": {"prompt_tokens": 11, "completion_tokens": 19},
            },
        )


class GLMFailTransport(httpx.AsyncBaseTransport):
    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            503,
            json={"error": {"code": "server_busy", "message": "server busy"}},
        )


@pytest.mark.asyncio
async def test_glm_provider_falls_back_to_next_glm_model():
    transport = GLMSequenceTransport()
    provider = GLMProvider(
        api_key="glm-key",
        models=["glm-4.7-flash", "glm-4-flash"],
        transport=transport,
    )

    response = await provider.complete(
        messages=[{"role": "user", "content": "hello"}],
        json_mode=True,
    )

    assert transport.called_models == ["glm-4.7-flash", "glm-4-flash"]
    assert response["content"] == "GLM response ok"
    assert response["model"] == "glm-4-flash"
    assert response["usage"].prompt_tokens == 11
    assert response["usage"].completion_tokens == 19


@pytest.mark.asyncio
async def test_glm_provider_falls_back_to_gemini_provider_when_glm_unavailable():
    @dataclass
    class _Usage:
        prompt_tokens: int = 5
        completion_tokens: int = 7

    class GeminiFallback:
        async def complete(self, messages, json_mode=False, temperature=0.0, max_tokens=2048):
            return {
                "content": "Gemini fallback response",
                "model": "gemini-2.5-flash",
                "usage": _Usage(),
                "latency_ms": 3,
            }

    provider = GLMProvider(
        api_key="glm-key",
        models=["glm-4.7-flash"],
        transport=GLMFailTransport(),
        fallback_provider=GeminiFallback(),
    )

    response = await provider.complete(
        messages=[{"role": "user", "content": "hello"}],
    )

    assert response["content"] == "Gemini fallback response"
    assert response["model"] == "gemini-2.5-flash"


@pytest.mark.asyncio
async def test_glm_provider_requires_api_key():
    provider = GLMProvider(api_key="", models=["glm-4.7-flash"])

    with pytest.raises(ValueError, match="ZHIPUAI_API_KEY"):
        await provider.complete(messages=[{"role": "user", "content": "hi"}])


@pytest.mark.asyncio
async def test_glm_provider_extracts_text_from_list_content_payload():
    class ListContentTransport(httpx.AsyncBaseTransport):
        async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "content": [
                                    {"type": "output_text", "text": "ZA Bank revenue data available"}
                                ]
                            }
                        }
                    ],
                    "usage": {"prompt_tokens": 9, "completion_tokens": 12},
                },
            )

    provider = GLMProvider(
        api_key="glm-key",
        models=["glm-4.7-flash"],
        transport=ListContentTransport(),
    )

    response = await provider.complete(messages=[{"role": "user", "content": "hello"}])
    assert response["content"] == "ZA Bank revenue data available"


@pytest.mark.asyncio
async def test_glm_provider_falls_back_when_response_has_no_extractable_content():
    class EmptyContentTransport(httpx.AsyncBaseTransport):
        async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": []}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1},
                },
            )

    @dataclass
    class _Usage:
        prompt_tokens: int = 2
        completion_tokens: int = 3

    class GeminiFallback:
        async def complete(self, messages, json_mode=False, temperature=0.0, max_tokens=2048):
            return {
                "content": "fallback works",
                "model": "gemini-2.5-flash",
                "usage": _Usage(),
                "latency_ms": 2,
            }

    provider = GLMProvider(
        api_key="glm-key",
        models=["glm-4.7-flash"],
        transport=EmptyContentTransport(),
        fallback_provider=GeminiFallback(),
    )

    response = await provider.complete(messages=[{"role": "user", "content": "hello"}])
    assert response["content"] == "fallback works"
    assert response["model"] == "gemini-2.5-flash"
