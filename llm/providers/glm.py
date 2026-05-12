from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

logger = logging.getLogger(__name__)


@dataclass
class GLMTokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0


@dataclass
class GLMProvider:
    api_key: str | None
    models: list[str] = field(default_factory=lambda: ["glm-4.7-flash"])
    base_url: str = "https://open.bigmodel.cn/api/paas/v4"
    timeout: int = 60
    transport: httpx.AsyncBaseTransport | None = None
    fallback_provider: Any | None = None

    def __post_init__(self) -> None:
        cleaned_models = [model.strip() for model in self.models if model and model.strip()]
        if not cleaned_models:
            raise ValueError("GLM provider requires at least one model")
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
            raise ValueError("ZHIPUAI_API_KEY is required when llm.provider is set to glm")
        if self._contains_surrogate(api_key):
            raise ValueError(
                "ZHIPUAI_API_KEY contains invalid Unicode characters. "
                "Please re-export it as plain UTF-8 text."
            )

        payload = self._build_payload(
            messages=messages,
            json_mode=json_mode,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        endpoint = f"{self.base_url.rstrip('/')}/chat/completions"
        last_error: RuntimeError | None = None

        for model in self.models:
            if self._contains_surrogate(model):
                raise ValueError(f"GLM model name contains invalid Unicode characters: {model!r}")
            payload["model"] = model
            start = time.monotonic()

            try:
                async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as client:
                    response = await client.post(endpoint, headers=headers, json=payload)
            except (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout, httpx.NetworkError) as exc:
                logger.warning("GLM model %s network error, trying fallback model: %s", model, exc)
                last_error = RuntimeError(f"GLM network error for {model}: {exc}")
                continue

            if response.status_code >= 400:
                error_code, error_message = self._parse_error(response)
                logger.warning(
                    "GLM model %s failed with %s (%s): %s",
                    model,
                    response.status_code,
                    error_code or "UNKNOWN",
                    error_message,
                )
                last_error = RuntimeError(
                    f"GLM model {model} failed with {response.status_code}: {error_message}"
                )
                if self._should_retry_with_next_model(response.status_code, error_code, error_message):
                    continue
                break

            data = response.json()
            try:
                content = self._extract_text(data)
            except RuntimeError as exc:
                logger.warning("GLM model %s returned unparseable content: %s", model, exc)
                last_error = RuntimeError(f"GLM content parse error for {model}: {exc}")
                continue
            usage = data.get("usage", {})
            return {
                "content": content,
                "model": model,
                "usage": GLMTokenUsage(
                    prompt_tokens=int(usage.get("prompt_tokens", 0) or 0),
                    completion_tokens=int(usage.get("completion_tokens", 0) or 0),
                ),
                "latency_ms": int((time.monotonic() - start) * 1000),
            }

        if self.fallback_provider is not None:
            logger.warning("GLM unavailable, falling back to Gemini provider")
            return await self.fallback_provider.complete(
                messages=messages,
                json_mode=json_mode,
                temperature=temperature,
                max_tokens=max_tokens,
            )

        if last_error is not None:
            raise RuntimeError(f"All GLM models failed. Last error: {last_error}") from last_error
        raise RuntimeError("All GLM models failed with unknown error")

    def _build_payload(
        self,
        messages: list[dict],
        json_mode: bool,
        temperature: float,
        max_tokens: int,
    ) -> dict[str, Any]:
        payload_messages: list[dict[str, str]] = []
        for message in messages:
            role = str(message.get("role", "user")).strip().lower()
            content = str(message.get("content", ""))
            if not content:
                continue
            if role not in {"system", "user", "assistant"}:
                role = "user"
            payload_messages.append({"role": role, "content": content})

        if not payload_messages:
            payload_messages.append({"role": "user", "content": "Please continue."})

        payload: dict[str, Any] = {
            "messages": payload_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        return payload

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
        error_code = str(error.get("code", "")).strip().lower()
        error_message = str(error.get("message", "")).strip() or "Unknown error"
        return error_code, error_message

    @staticmethod
    def _should_retry_with_next_model(
        status_code: int,
        error_code: str,
        error_message: str,
    ) -> bool:
        if status_code in {429, 500, 502, 503, 504}:
            return True
        retryable_codes = {
            "rate_limit_exceeded",
            "insufficient_quota",
            "resource_exhausted",
            "server_busy",
            "service_unavailable",
        }
        if error_code in retryable_codes:
            return True
        message = error_message.lower()
        return "rate" in message or "quota" in message or "busy" in message or "temporarily" in message

    @staticmethod
    def _extract_text(data: dict[str, Any]) -> str:
        choices = data.get("choices", [])
        for choice in choices:
            if not isinstance(choice, dict):
                continue
            message = choice.get("message", {})
            if not isinstance(message, dict):
                continue
            content = message.get("content")
            if isinstance(content, str) and content.strip():
                return content.strip()
            if isinstance(content, dict):
                text = content.get("text")
                if isinstance(text, str) and text.strip():
                    return text.strip()
            if isinstance(content, list):
                text_parts: list[str] = []
                for part in content:
                    if isinstance(part, str) and part.strip():
                        text_parts.append(part.strip())
                        continue
                    if isinstance(part, dict):
                        part_text = part.get("text")
                        if isinstance(part_text, str) and part_text.strip():
                            text_parts.append(part_text.strip())
                merged = "\n".join(text_parts).strip()
                if merged:
                    return merged
        raise RuntimeError("GLM response did not include assistant content")
