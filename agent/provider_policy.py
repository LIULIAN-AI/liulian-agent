from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agent.provider_registry import ProviderRegistry
from llm.providers.glm import GLMProvider


DEFAULT_BLOCKED_REGIONS = {"CN", "HK"}


def _normalize_region(value: str | None) -> str:
    return (value or "").strip().upper()


def parse_blocked_regions(value: str | None) -> set[str]:
    if value is None:
        return set(DEFAULT_BLOCKED_REGIONS)

    regions = {_normalize_region(item) for item in value.split(",")}
    regions = {region for region in regions if region}
    return regions or set(DEFAULT_BLOCKED_REGIONS)


@dataclass(frozen=True)
class ProviderRoutingDecision:
    requested_region: str
    deployment_region: str
    effective_region: str
    gemini_blocked_regions: tuple[str, ...]
    gemini_blocked: bool
    active_provider: str
    selected_provider: str
    reason: str


def _clone_glm_without_fallback(provider: GLMProvider) -> GLMProvider:
    return GLMProvider(
        api_key=provider.api_key,
        models=list(provider.models),
        base_url=provider.base_url,
        timeout=provider.timeout,
        transport=provider.transport,
        fallback_provider=None,
    )


def resolve_provider_for_request(
    registry: ProviderRegistry,
    request_region: str | None,
    deployment_region: str | None,
    blocked_regions_raw: str | None,
) -> tuple[Any, ProviderRoutingDecision]:
    requested_region = _normalize_region(request_region)
    deployment = _normalize_region(deployment_region)
    effective_region = requested_region or deployment

    blocked_regions = parse_blocked_regions(blocked_regions_raw)
    sorted_blocked_regions = tuple(sorted(blocked_regions))
    gemini_blocked = bool(effective_region and effective_region in blocked_regions)

    active_provider = registry.get_active_name() or ""
    selected_provider = active_provider
    reason = "active_provider_selected"
    resolved_provider = registry.get_active_provider()

    if gemini_blocked:
        if active_provider == "gemini":
            try:
                glm_provider = registry.get("glm")
            except KeyError:
                reason = "gemini_blocked_no_glm_available"
            else:
                if isinstance(glm_provider, GLMProvider):
                    resolved_provider = _clone_glm_without_fallback(glm_provider)
                else:
                    resolved_provider = glm_provider
                selected_provider = "glm"
                reason = "gemini_blocked_switch_to_glm"
        elif active_provider == "glm":
            glm_provider = registry.get("glm")
            if isinstance(glm_provider, GLMProvider):
                resolved_provider = _clone_glm_without_fallback(glm_provider)
                reason = "gemini_blocked_disable_glm_fallback"
            else:
                resolved_provider = glm_provider
                reason = "gemini_blocked_glm_provider_without_clone"
        else:
            reason = "gemini_blocked_non_gemini_provider"

    decision = ProviderRoutingDecision(
        requested_region=requested_region,
        deployment_region=deployment,
        effective_region=effective_region,
        gemini_blocked_regions=sorted_blocked_regions,
        gemini_blocked=gemini_blocked,
        active_provider=active_provider,
        selected_provider=selected_provider,
        reason=reason,
    )
    return resolved_provider, decision
