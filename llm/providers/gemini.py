from __future__ import annotations

import time
import logging
from dataclasses import dataclass, field
from typing import Any

import httpx

logger = logging.getLogger(__name__)


@dataclass
class GeminiTokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0


@dataclass
class GeminiProvider:
    api_key: str | None
    models: list[str] = field(default_factory=lambda: ["gemini-2.5-pro"])
    base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    timeout: int = 60
    transport: httpx.AsyncBaseTransport | None = None

    def __post_init__(self) -> None:
        cleaned_models = [model.strip() for model in self.models if model and model.strip()]
        if not cleaned_models:
            raise ValueError("Gemini provider requires at least one model")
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
            raise ValueError("GEMINI_API_KEY is required when llm.provider is set to gemini")
        if self._contains_surrogate(api_key):
            raise ValueError(
                "GEMINI_API_KEY contains invalid Unicode characters. "
                "Please re-export it as plain UTF-8 text."
            )

        payload = self._build_payload(
            messages=messages,
            json_mode=json_mode,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        last_error: RuntimeError | None = None

        for model in self.models:
            if self._contains_surrogate(model):
                raise ValueError(f"Gemini model name contains invalid Unicode characters: {model!r}")
            start = time.monotonic()
            async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as client:
                response = await client.post(self._build_url(model, api_key), json=payload)

            if response.status_code >= 400:
                error_status, error_message = self._parse_error(response)
                if self._should_fallback(response.status_code, error_status):
                    logger.warning(
                        "Gemini model %s failed with %s (%s), trying fallback model",
                        model,
                        response.status_code,
                        error_status or "UNKNOWN",
                    )
                    last_error = RuntimeError(
                        f"Gemini model {model} failed with {response.status_code}: {error_message}"
                    )
                    continue
                raise RuntimeError(
                    f"Gemini request failed for model {model} with {response.status_code}: "
                    f"{error_message}"
                )

            data = response.json()
            content = self._extract_text(data)
            usage_meta = data.get("usageMetadata", {})
            logger.info("Gemini model %s succeeded", model)
            return {
                "content": content,
                "model": model,
                "usage": GeminiTokenUsage(
                    prompt_tokens=int(usage_meta.get("promptTokenCount", 0) or 0),
                    completion_tokens=int(usage_meta.get("candidatesTokenCount", 0) or 0),
                ),
                "latency_ms": int((time.monotonic() - start) * 1000),
            }

        if last_error is not None:
            raise RuntimeError(f"All Gemini models failed. Last error: {last_error}") from last_error
        raise RuntimeError("All Gemini models failed with unknown error")

    def _build_payload(
        self,
        messages: list[dict],
        json_mode: bool,
        temperature: float,
        max_tokens: int,
    ) -> dict[str, Any]:
        system_prompts: list[str] = []
        contents: list[dict[str, Any]] = []

        for message in messages:
            role = str(message.get("role", "user")).strip().lower()
            content = self._sanitize_text(str(message.get("content", "")))
            if not content:
                continue
            if role == "system":
                system_prompts.append(content)
                continue
            gemini_role = "model" if role == "assistant" else "user"
            contents.append({"role": gemini_role, "parts": [{"text": content}]})

        if not contents:
            contents.append({"role": "user", "parts": [{"text": "Please continue."}]})

        generation_config: dict[str, Any] = {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
        }
        if json_mode:
            generation_config["responseMimeType"] = "application/json"

        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": generation_config,
        }
        if system_prompts:
            payload["systemInstruction"] = {"parts": [{"text": "\n\n".join(system_prompts)}]}
        return payload

    @staticmethod
    def _sanitize_text(value: str) -> str:
        # Replace lone surrogate code points to avoid UTF-8 encoding failures in JSON payloads.
        return "".join("\uFFFD" if 0xD800 <= ord(ch) <= 0xDFFF else ch for ch in value)

    @staticmethod
    def _contains_surrogate(value: str) -> bool:
        return any(0xD800 <= ord(ch) <= 0xDFFF for ch in value)

    def _build_url(self, model: str, api_key: str) -> str:
        return f"{self.base_url.rstrip('/')}/models/{model}:generateContent?key={api_key}"

    @staticmethod
    def _parse_error(response: httpx.Response) -> tuple[str, str]:
        try:
            body = response.json()
        except ValueError:
            return "", (response.text or "Unknown error")
        error = body.get("error", {}) if isinstance(body, dict) else {}
        status = str(error.get("status", "")).upper()
        message = str(error.get("message", "")).strip() or "Unknown error"
        return status, message

    @staticmethod
    def _should_fallback(status_code: int, error_status: str) -> bool:
        retryable_status_codes = {429, 500, 502, 503, 504}
        retryable_error_statuses = {
            "RESOURCE_EXHAUSTED",
            "UNAVAILABLE",
            "DEADLINE_EXCEEDED",
            "INTERNAL",
        }
        if status_code in retryable_status_codes:
            return True
        return error_status in retryable_error_statuses

    @staticmethod
    def _extract_text(data: dict[str, Any]) -> str:
        candidates = data.get("candidates", [])
        for candidate in candidates:
            content = candidate.get("content", {})
            parts = content.get("parts", [])
            texts = [part.get("text", "") for part in parts if isinstance(part, dict)]
            merged = "".join(texts).strip()
            if merged:
                return merged
        raise RuntimeError("Gemini response did not include candidate text")
