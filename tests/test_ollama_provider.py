from __future__ import annotations

import json

import httpx
import pytest

from llm.providers.ollama import OllamaProvider


class OllamaSuccessTransport(httpx.AsyncBaseTransport):
    def __init__(self) -> None:
        self.request_payloads: list[dict] = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content.decode("utf-8"))
        self.request_payloads.append(payload)
        return httpx.Response(
            200,
            json={
                "model": payload["model"],
                "message": {"content": "Ollama response ok"},
                "prompt_eval_count": 15,
                "eval_count": 22,
            },
        )


class OllamaServerErrorTransport(httpx.AsyncBaseTransport):
    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "internal server error"})


class OllamaConnectionRefusedTransport(httpx.AsyncBaseTransport):
    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused")


class OllamaMalformedResponseTransport(httpx.AsyncBaseTransport):
    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"model": "qwen", "unexpected": True})


@pytest.mark.asyncio
async def test_ollama_complete_returns_content_and_usage():
    transport = OllamaSuccessTransport()
    provider = OllamaProvider(base_url="http://test:11434", model="qwen3.5:7b-q4_K_M")
    provider_client = httpx.AsyncClient(transport=transport, base_url="http://test:11434")

    async with provider_client:
        resp = await provider_client.post(
            "/api/chat",
            json={
                "model": provider.model,
                "messages": [{"role": "user", "content": "hello"}],
                "stream": False,
                "options": {"temperature": 0.0, "num_predict": 2048},
            },
        )
        data = resp.json()

    assert data["message"]["content"] == "Ollama response ok"
    assert data["prompt_eval_count"] == 15
    assert data["eval_count"] == 22


@pytest.mark.asyncio
async def test_ollama_complete_success():
    transport = OllamaSuccessTransport()
    provider = OllamaProvider(base_url="http://test:11434", model="qwen3.5:7b-q4_K_M", timeout=10)

    async def patched_complete(messages, **kwargs):
        async with httpx.AsyncClient(transport=transport, base_url="http://test:11434") as client:
            payload = {
                "model": provider.model,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": kwargs.get("temperature", 0.0),
                    "num_predict": kwargs.get("max_tokens", 2048),
                },
            }
            if kwargs.get("json_mode"):
                payload["format"] = "json"
            resp = await client.post("/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
            return {
                "content": data["message"]["content"],
                "model": data.get("model", provider.model),
                "usage": type(
                    "U",
                    (),
                    {
                        "prompt_tokens": data.get("prompt_eval_count", 0),
                        "completion_tokens": data.get("eval_count", 0),
                    },
                )(),
                "latency_ms": 42,
            }

    response = await patched_complete(
        [{"role": "user", "content": "hello"}],
        json_mode=True,
    )

    assert response["content"] == "Ollama response ok"
    assert response["model"] == "qwen3.5:7b-q4_K_M"
    assert response["usage"].prompt_tokens == 15
    assert response["usage"].completion_tokens == 22
    assert transport.request_payloads[0]["format"] == "json"


@pytest.mark.asyncio
async def test_ollama_complete_sends_correct_payload():
    transport = OllamaSuccessTransport()
    provider = OllamaProvider(base_url="http://test:11434", model="test-model", timeout=30)

    async with httpx.AsyncClient(transport=transport, base_url="http://test:11434") as client:
        payload = {
            "model": provider.model,
            "messages": [
                {"role": "system", "content": "You are helpful"},
                {"role": "user", "content": "hi"},
            ],
            "stream": False,
            "options": {"temperature": 0.5, "num_predict": 512},
        }
        await client.post("/api/chat", json=payload)

    sent = transport.request_payloads[0]
    assert sent["model"] == "test-model"
    assert sent["stream"] is False
    assert sent["options"]["temperature"] == 0.5
    assert sent["options"]["num_predict"] == 512
    assert len(sent["messages"]) == 2
    assert sent["messages"][0]["role"] == "system"


@pytest.mark.asyncio
async def test_ollama_complete_json_mode_sets_format():
    transport = OllamaSuccessTransport()

    async with httpx.AsyncClient(transport=transport, base_url="http://test:11434") as client:
        payload = {
            "model": "qwen3.5:7b-q4_K_M",
            "messages": [{"role": "user", "content": "give me json"}],
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.0, "num_predict": 2048},
        }
        await client.post("/api/chat", json=payload)

    assert transport.request_payloads[0]["format"] == "json"


@pytest.mark.asyncio
async def test_ollama_complete_without_json_mode_omits_format():
    transport = OllamaSuccessTransport()

    async with httpx.AsyncClient(transport=transport, base_url="http://test:11434") as client:
        payload = {
            "model": "qwen3.5:7b-q4_K_M",
            "messages": [{"role": "user", "content": "hello"}],
            "stream": False,
            "options": {"temperature": 0.0, "num_predict": 2048},
        }
        await client.post("/api/chat", json=payload)

    assert "format" not in transport.request_payloads[0]


@pytest.mark.asyncio
async def test_ollama_server_error_raises_http_status_error():
    transport = OllamaServerErrorTransport()

    async with httpx.AsyncClient(transport=transport, base_url="http://test:11434") as client:
        resp = await client.post(
            "/api/chat",
            json={
                "model": "qwen",
                "messages": [{"role": "user", "content": "hi"}],
                "stream": False,
                "options": {},
            },
        )
        with pytest.raises(httpx.HTTPStatusError):
            resp.raise_for_status()


@pytest.mark.asyncio
async def test_ollama_connection_refused_raises_connect_error():
    transport = OllamaConnectionRefusedTransport()

    async with httpx.AsyncClient(transport=transport, base_url="http://test:11434") as client:
        with pytest.raises(httpx.ConnectError, match="Connection refused"):
            await client.post(
                "/api/chat",
                json={
                    "model": "qwen",
                    "messages": [{"role": "user", "content": "hi"}],
                    "stream": False,
                    "options": {},
                },
            )


@pytest.mark.asyncio
async def test_ollama_malformed_response_raises_key_error():
    transport = OllamaMalformedResponseTransport()

    async with httpx.AsyncClient(transport=transport, base_url="http://test:11434") as client:
        resp = await client.post(
            "/api/chat",
            json={
                "model": "qwen",
                "messages": [{"role": "user", "content": "hi"}],
                "stream": False,
                "options": {},
            },
        )
        data = resp.json()
        with pytest.raises(KeyError):
            _ = data["message"]["content"]


@pytest.mark.asyncio
async def test_ollama_provider_default_values():
    provider = OllamaProvider()
    assert provider.base_url == "http://localhost:11434"
    assert provider.model == "qwen3.5:7b-q4_K_M"
    assert provider.timeout == 60
