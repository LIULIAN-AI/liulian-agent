from __future__ import annotations

from agent.provider_policy import parse_blocked_regions, resolve_provider_for_request
from agent.provider_registry import build_provider_registry
from llm.config import AgentConfig, AppConfig, LLMConfig, PresentationConfig, SpringBootConfig


def _build_app_config(provider: str = "glm") -> AppConfig:
    if provider == "gemini":
        model = "gemini-2.5-pro"
        fallback_models = ["gemini-2.5-flash"]
        base_url = "https://generativelanguage.googleapis.com/v1beta"
        api_key = "gemini-key"
    else:
        model = "glm-4.7-flashx"
        fallback_models = ["glm-4.7-flash"]
        base_url = "https://open.bigmodel.cn/api/paas/v4"
        api_key = "glm-key"
    return AppConfig(
        agent=AgentConfig(max_tool_calls=10, max_query_rows=200, timeout_seconds=120),
        llm=LLMConfig(
            provider=provider,
            model=model,
            fallback_models=fallback_models,
            base_url=base_url,
            api_key=api_key,
            temperature=0.0,
            max_tokens=2048,
            timeout_seconds=60,
        ),
        spring_boot=SpringBootConfig(base_url="http://localhost:8080", internal_api_key="test-key"),
        presentation=PresentationConfig(passkey_env="NEOBANKER_PRESENTATION_KEY"),
    )


def test_parse_blocked_regions_uses_default_cn_hk():
    assert parse_blocked_regions(None) == {"CN", "HK"}


def test_resolve_provider_for_request_disables_gemini_fallback_in_blocked_region():
    registry = build_provider_registry(_build_app_config(provider="glm"))
    provider, decision = resolve_provider_for_request(
        registry=registry,
        request_region="hk",
        deployment_region="",
        blocked_regions_raw="CN,HK",
    )

    assert type(provider).__name__ == "GLMProvider"
    assert provider.fallback_provider is None
    assert decision.gemini_blocked is True
    assert decision.effective_region == "HK"
    assert decision.active_provider == "glm"
    assert decision.selected_provider == "glm"


def test_resolve_provider_for_request_switches_off_gemini_when_region_blocked():
    registry = build_provider_registry(_build_app_config(provider="gemini"))
    provider, decision = resolve_provider_for_request(
        registry=registry,
        request_region="CN",
        deployment_region="",
        blocked_regions_raw="CN,HK",
    )

    assert decision.active_provider == "gemini"
    assert decision.selected_provider == "glm"
    assert type(provider).__name__ == "GLMProvider"
    assert provider.fallback_provider is None


def test_resolve_provider_for_request_keeps_active_provider_when_region_allowed():
    registry = build_provider_registry(_build_app_config(provider="glm"))
    active_provider = registry.get_active_provider()
    provider, decision = resolve_provider_for_request(
        registry=registry,
        request_region="SG",
        deployment_region="HK",
        blocked_regions_raw="CN,HK",
    )

    assert decision.gemini_blocked is False
    assert decision.effective_region == "SG"
    assert provider is active_provider
