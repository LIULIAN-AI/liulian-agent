from __future__ import annotations

import json

import httpx
import pytest

from llm.providers.gemini import GeminiProvider


class GeminiSequenceTransport(httpx.AsyncBaseTransport):
    def __init__(self) -> None:
        self.called_models: list[str] = []
        self.json_mode_seen = False

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        model_segment = request.url.path.split("/models/")[1]
        model_name = model_segment.split(":generateContent")[0]
        self.called_models.append(model_name)

        payload = json.loads(request.content.decode("utf-8"))
        generation_config = payload.get("generationConfig", {})
        if generation_config.get("responseMimeType") == "application/json":
            self.json_mode_seen = True

        if model_name == "gemini-2.5-pro":
            return httpx.Response(
                429,
                json={
                    "error": {
                        "status": "RESOURCE_EXHAUSTED",
                        "message": "Quota exceeded",
                    }
                },
            )

        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [{"text": "你好，这里是 Gemini fallback response"}],
                        }
                    }
                ],
                "usageMetadata": {
                    "promptTokenCount": 12,
                    "candidatesTokenCount": 18,
                },
            },
        )


class GeminiCaptureTransport(httpx.AsyncBaseTransport):
    def __init__(self) -> None:
        self.request_payload: dict | None = None

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.request_payload = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [{"text": "ok"}],
                        }
                    }
                ],
                "usageMetadata": {
                    "promptTokenCount": 3,
                    "candidatesTokenCount": 2,
                },
            },
        )


@pytest.mark.asyncio
async def test_gemini_provider_falls_back_to_next_model_on_quota_error():
    transport = GeminiSequenceTransport()
    provider = GeminiProvider(
        api_key="test-key",
        models=["gemini-2.5-pro", "gemini-2.5-flash"],
        transport=transport,
    )

    response = await provider.complete(
        messages=[{"role": "user", "content": "say hello"}],
        json_mode=True,
        temperature=0.1,
        max_tokens=128,
    )

    assert transport.called_models == ["gemini-2.5-pro", "gemini-2.5-flash"]
    assert transport.json_mode_seen is True
    assert response["model"] == "gemini-2.5-flash"
    assert "你好" in response["content"]
    assert response["usage"].prompt_tokens == 12
    assert response["usage"].completion_tokens == 18


@pytest.mark.asyncio
async def test_gemini_provider_raises_when_api_key_missing():
    provider = GeminiProvider(
        api_key="",
        models=["gemini-2.5-pro"],
    )

    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        await provider.complete(messages=[{"role": "user", "content": "hi"}])


@pytest.mark.asyncio
async def test_gemini_provider_sanitizes_surrogate_characters_in_messages():
    transport = GeminiCaptureTransport()
    provider = GeminiProvider(
        api_key="test-key",
        models=["gemini-2.5-pro"],
        transport=transport,
    )

    response = await provider.complete(
        messages=[{"role": "user", "content": "\udce4bad"}],
    )

    assert response["content"] == "ok"
    assert transport.request_payload is not None
    sent_text = transport.request_payload["contents"][0]["parts"][0]["text"]
    assert sent_text != "\udce4bad"


@pytest.mark.asyncio
async def test_gemini_provider_raises_clear_error_for_surrogate_in_api_key():
    provider = GeminiProvider(
        api_key="\udce4badkey",
        models=["gemini-2.5-pro"],
    )

    with pytest.raises(ValueError, match="GEMINI_API_KEY contains invalid"):
        await provider.complete(messages=[{"role": "user", "content": "hello"}])
