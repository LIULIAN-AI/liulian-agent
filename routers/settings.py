from __future__ import annotations

import os

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from agent.provider_registry import ProviderRegistry

router = APIRouter()


class ProviderSwitchRequest(BaseModel):
    provider: str = Field(..., description="Provider name to activate (e.g. glm, gemini)")


def _is_truthy(value: str | None) -> bool:
    if value is None:
        return False
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _settings_payload(registry: ProviderRegistry) -> dict:
    active_provider = registry.get_active_name()
    demo_mode_enabled = _is_truthy(os.getenv("NEOBANKER_DEMO_MODE"))
    demo_mode_hint = (
        "Demo mode is currently enabled via NEOBANKER_DEMO_MODE."
        if demo_mode_enabled
        else "Set X-Demo-Mode: 1 or NEOBANKER_DEMO_MODE=1 to use scripted demo mode."
    )
    return {
        "provider": active_provider,
        "available_providers": registry.list_providers(),
        "demo_mode_hint": demo_mode_hint,
    }


def _require_access(key: str | None) -> ProviderRegistry:
    from main import get_presentation_key, get_provider_registry

    presentation_key = get_presentation_key()
    if not presentation_key:
        raise HTTPException(status_code=503, detail="Presentation key is not configured")

    if key != presentation_key:
        raise HTTPException(status_code=401, detail="Invalid presentation key")

    registry = get_provider_registry()
    if registry is None:
        raise HTTPException(status_code=503, detail="Provider registry is not configured")

    return registry


@router.get(
    "/agent/settings",
    summary="Get current agent settings",
    description="Returns the active LLM provider, available providers, and demo mode status. Requires a valid presentation key.",
    tags=["settings"],
)
async def get_settings(
    key: str | None = Query(default=None, description="Presentation access key"),
):
    registry = _require_access(key)
    return _settings_payload(registry)


@router.post(
    "/agent/settings/provider",
    summary="Switch active LLM provider",
    description="Hot-swap the LLM provider at runtime (e.g. GLM → Gemini). Requires a valid presentation key.",
    tags=["settings"],
)
async def set_provider(
    request: ProviderSwitchRequest,
    key: str | None = Query(default=None, description="Presentation access key"),
):
    registry = _require_access(key)
    try:
        registry.set_active(request.provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=400, detail=f"Unknown provider: {request.provider}"
        ) from exc
    return {
        "status": "ok",
        "active_provider": registry.get_active_name(),
    }
