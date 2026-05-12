from __future__ import annotations

from agent.provider_registry import build_provider_registry
from llm.config import AgentConfig, AppConfig, LLMConfig, PresentationConfig, SpringBootConfig


def _build_app_config(provider: str = "gemini") -> AppConfig:
    return AppConfig(
        agent=AgentConfig(max_tool_calls=10, max_query_rows=200, timeout_seconds=120),
        llm=LLMConfig(
            provider=provider,
            model="gemini-2.5-pro",
            fallback_models=["gemini-2.5-flash", "gemini-2.5-flash-lite"],
            base_url="https://generativelanguage.googleapis.com/v1beta",
            api_key="test-key",
            temperature=0.0,
            max_tokens=2048,
            timeout_seconds=60,
        ),
        spring_boot=SpringBootConfig(base_url="http://localhost:8080", internal_api_key="test-key"),
        presentation=PresentationConfig(passkey_env="NEOBANKER_PRESENTATION_KEY"),
    )


def test_build_provider_registry_registers_gemini_with_fallback_chain():
    registry = build_provider_registry(_build_app_config())

    assert set(registry.list_providers()) == {"ollama", "mock", "gemini", "glm"}
    assert registry.get_active_name() == "gemini"

    provider = registry.get_active_provider()
    assert type(provider).__name__ == "GeminiProvider"
    assert provider.models == ["gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.5-flash-lite"]


def test_build_provider_registry_rejects_unknown_provider():
    config = _build_app_config(provider="unknown-provider")

    try:
        build_provider_registry(config)
    except ValueError as exc:  # pragma: no cover - assertion branch
        assert "Unsupported provider" in str(exc)
    else:  # pragma: no cover - assertion branch
        raise AssertionError("Expected ValueError for unsupported provider")


def test_build_provider_registry_activates_glm_and_wires_gemini_fallback():
    config = _build_app_config(provider="glm")
    config.llm.model = "glm-4.7-flash"
    config.llm.fallback_models = ["glm-4-flash"]
    config.llm.base_url = "https://open.bigmodel.cn/api/paas/v4"
    config.llm.api_key = "glm-key"

    registry = build_provider_registry(config)
    assert registry.get_active_name() == "glm"

    provider = registry.get_active_provider()
    assert type(provider).__name__ == "GLMProvider"
    assert provider.models == ["glm-4.7-flash", "glm-4-flash"]
    assert type(provider.fallback_provider).__name__ == "GeminiProvider"
