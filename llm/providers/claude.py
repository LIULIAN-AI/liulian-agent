from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

logger = logging.getLogger(__name__)


DEFAULT_ANTHROPIC_BASE_URL = "https://api.anthropic.com/v1"
DEFAULT_ANTHROPIC_VERSION = "2023-06-01"


@dataclass
class ClaudeTokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0


@dataclass
class ClaudeProvider:
    api_key: str | None
    models: list[str] = field(default_factory=lambda: ["claude-haiku-4-5-20251001"])
    base_url: str = DEFAULT_ANTHROPIC_BASE_URL
    anthropic_version: str = DEFAULT_ANTHROPIC_VERSION
    timeout: int = 60
    transport: httpx.AsyncBaseTransport | None = None
    enable_prompt_caching: bool = True

    def __post_init__(self) -> None:
        cleaned_models = [model.strip() for model in self.models if model and model.strip()]
        if not cleaned_models:
            raise ValueError("Claude provider requires at least one model")
        self.models = cleaned_models

    async def complete(
        self,
        messages: list[dict],
        json_mode: bool = False,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ) -> dict:
        api_key = (self.api_key or "").strip()
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY is required when using the Claude provider")
        if self._contains_surrogate(api_key):
            raise ValueError(
                "ANTHROPIC_API_KEY contains invalid Unicode characters. "
                "Please re-export it as plain UTF-8 text."
            )

        payload = self._build_payload(
            messages=messages,
            json_mode=json_mode,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        headers = {
            "x-api-key": api_key,
            "anthropic-version": self.anthropic_version,
            "content-type": "application/json",
        }
        endpoint = f"{self.base_url.rstrip('/')}/messages"
        last_error: RuntimeError | None = None

        for model in self.models:
            if self._contains_surrogate(model):
                raise ValueError(
                    f"Claude model name contains invalid Unicode characters: {model!r}"
                )
            payload["model"] = model
            start = time.monotonic()

            try:
                async with httpx.AsyncClient(
                    timeout=self.timeout, transport=self.transport
                ) as client:
                    response = await client.post(endpoint, headers=headers, json=payload)
            except (
                httpx.ConnectError,
                httpx.ConnectTimeout,
                httpx.ReadTimeout,
                httpx.NetworkError,
            ) as exc:
                logger.warning(
                    "Claude model %s network error, trying fallback model: %s", model, exc
                )
                last_error = RuntimeError(f"Claude network error for {model}: {exc}")
                continue

            if response.status_code >= 400:
                error_type, error_message = self._parse_error(response)
                logger.warning(
                    "Claude model %s failed with %s (%s): %s",
                    model,
                    response.status_code,
                    error_type or "UNKNOWN",
                    error_message,
                )
                last_error = RuntimeError(
                    f"Claude model {model} failed with {response.status_code}: {error_message}"
                )
                if self._should_retry_with_next_model(response.status_code, error_type):
                    continue
                break

            data = response.json()
            try:
                content = self._extract_text(data)
            except RuntimeError as exc:
                logger.warning("Claude model %s returned unparseable content: %s", model, exc)
                last_error = RuntimeError(f"Claude content parse error for {model}: {exc}")
                continue
            usage = data.get("usage", {}) if isinstance(data, dict) else {}
            input_tokens = int(usage.get("input_tokens", 0) or 0)
            cached_input = int(usage.get("cache_read_input_tokens", 0) or 0)
            return {
                "content": content,
                "model": data.get("model", model),
                "usage": ClaudeTokenUsage(
                    prompt_tokens=input_tokens + cached_input,
                    completion_tokens=int(usage.get("output_tokens", 0) or 0),
                ),
                "latency_ms": int((time.monotonic() - start) * 1000),
            }

        if last_error is not None:
            raise RuntimeError(
                f"All Claude models failed. Last error: {last_error}"
            ) from last_error
        raise RuntimeError("All Claude models failed with unknown error")

    def _build_payload(
        self,
        messages: list[dict],
        json_mode: bool,
        temperature: float,
        max_tokens: int,
    ) -> dict[str, Any]:
        system_parts: list[str] = []
        conversation: list[dict[str, Any]] = []

        for message in messages:
            role = str(message.get("role", "user")).strip().lower()
            content = self._sanitize_text(str(message.get("content", "")))
            if not content:
                continue
            if role == "system":
                system_parts.append(content)
                continue
            anthropic_role = "assistant" if role == "assistant" else "user"
            conversation.append({"role": anthropic_role, "content": content})

        if not conversation:
            conversation.append({"role": "user", "content": "Please continue."})

        if json_mode:
            instruction = (
                "Respond with a single JSON object only. "
                "No prose, no markdown fences, no commentary."
            )
            system_parts.append(instruction)

        payload: dict[str, Any] = {
            "messages": conversation,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if system_parts:
            system_text = "\n\n".join(system_parts)
            if self.enable_prompt_caching:
                payload["system"] = [
                    {
                        "type": "text",
                        "text": system_text,
                        "cache_control": {"type": "ephemeral"},
                    }
                ]
            else:
                payload["system"] = system_text
        return payload

    @staticmethod
    def _sanitize_text(value: str) -> str:
        return "".join("\ufffd" if 0xD800 <= ord(ch) <= 0xDFFF else ch for ch in value)

    @staticmethod
    def _contains_surrogate(value: str) -> bool:
        return any(0xD800 <= ord(ch) <= 0xDFFF for ch in value)

    @staticmethod
    def _parse_error(response: httpx.Response) -> tuple[str, str]:
        try:
            body = response.json()
        except ValueError:
            return "", response.text or "Unknown error"
        error = body.get("error", {}) if isinstance(body, dict) else {}
        error_type = str(error.get("type", "")).strip().lower()
        error_message = str(error.get("message", "")).strip() or "Unknown error"
        return error_type, error_message

    @staticmethod
    def _should_retry_with_next_model(status_code: int, error_type: str) -> bool:
        if status_code in {429, 500, 502, 503, 504, 529}:
            return True
        retryable_types = {"overloaded_error", "rate_limit_error", "api_error"}
        return error_type in retryable_types

    @staticmethod
    def _extract_text(data: dict[str, Any]) -> str:
        content_blocks = data.get("content", [])
        if isinstance(content_blocks, str):
            text = content_blocks.strip()
            if text:
                return text
            raise RuntimeError("Claude response content string was empty")
        if not isinstance(content_blocks, list):
            raise RuntimeError("Claude response missing content blocks")
        parts: list[str] = []
        for block in content_blocks:
            if not isinstance(block, dict):
                continue
            if block.get("type") != "text":
                continue
            text = block.get("text")
            if isinstance(text, str) and text.strip():
                parts.append(text.strip())
        merged = "\n".join(parts).strip()
        if merged:
            return merged
        raise RuntimeError("Claude response did not include any text blocks")
