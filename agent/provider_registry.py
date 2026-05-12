from __future__ import annotations

import os
from threading import RLock
from typing import Any

from llm.config import AppConfig
from llm.providers.gemini import GeminiProvider
from llm.providers.glm import GLMProvider
from llm.providers.mock import MockProvider
from llm.providers.ollama import OllamaProvider


class ProviderRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, Any] = {}
        self._active_provider: str | None = None
        self._lock = RLock()

    @staticmethod
    def _normalize_name(name: str) -> str:
        normalized = name.strip().lower()
        if not normalized:
            raise ValueError("Provider name cannot be empty")
        return normalized

    def register(self, name: str, provider: Any) -> None:
        normalized = self._normalize_name(name)
        with self._lock:
            if normalized in self._providers:
                raise ValueError(f"Provider already registered: {normalized}")
            self._providers[normalized] = provider
            if self._active_provider is None:
                self._active_provider = normalized

    def list_providers(self) -> list[str]:
        with self._lock:
            return list(self._providers.keys())

    def get(self, name: str) -> Any:
        normalized = self._normalize_name(name)
        with self._lock:
            if normalized not in self._providers:
                raise KeyError(normalized)
            return self._providers[normalized]

    def set_active(self, name: str) -> None:
        normalized = self._normalize_name(name)
        with self._lock:
            if normalized not in self._providers:
                raise KeyError(normalized)
            self._active_provider = normalized

    def get_active_name(self) -> str | None:
        with self._lock:
            return self._active_provider

    def get_active_provider(self) -> Any:
        with self._lock:
            if self._active_provider is None:
                return None
            return self._providers[self._active_provider]


def build_provider_registry(config: AppConfig) -> ProviderRegistry:
    registry = ProviderRegistry()
    if config.llm.provider == "gemini":
        fallback_models = [model for model in config.llm.fallback_models if model != config.llm.model]
        gemini_models = [config.llm.model, *fallback_models]
        gemini_base_url = config.llm.base_url
        gemini_api_key = config.llm.api_key
    else:
        gemini_models = ["gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.5-flash-lite"]
        gemini_base_url = "https://generativelanguage.googleapis.com/v1beta"
        gemini_api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    gemini_provider = GeminiProvider(
        api_key=gemini_api_key,
        models=gemini_models,
        base_url=gemini_base_url,
        timeout=config.llm.timeout_seconds,
    )
    registry.register(
        "gemini",
        gemini_provider,
    )

    if config.llm.provider == "glm":
        fallback_models = [model for model in config.llm.fallback_models if model != config.llm.model]
        glm_models = [config.llm.model, *fallback_models]
        glm_base_url = config.llm.base_url
        glm_api_key = config.llm.api_key
    else:
        glm_models = ["glm-4.7-flash", "glm-4-flash"]
        glm_base_url = os.getenv("ZHIPUAI_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
        glm_api_key = os.getenv("ZHIPUAI_API_KEY") or os.getenv("GLM_API_KEY")
    registry.register(
        "glm",
        GLMProvider(
            api_key=glm_api_key,
            models=glm_models,
            base_url=glm_base_url,
            timeout=config.llm.timeout_seconds,
            fallback_provider=gemini_provider,
        ),
    )
    if config.llm.provider == "ollama":
        ollama_base_url = config.llm.base_url
        ollama_model = config.llm.model
    else:
        ollama_base_url = "http://localhost:11434"
        ollama_model = "qwen3.5:7b-q4_K_M"
    registry.register(
        "ollama",
        OllamaProvider(
            base_url=ollama_base_url,
            model=ollama_model,
            timeout=config.llm.timeout_seconds,
        ),
    )
    registry.register("mock", MockProvider())
    try:
        registry.set_active(config.llm.provider)
    except KeyError as exc:
        raise ValueError(f"Unsupported provider: {config.llm.provider}") from exc
    return registry
