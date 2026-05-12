from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

from llm.config import AppConfig, ProviderSpec
from llm.providers.claude import ClaudeProvider
from llm.providers.gemini import GeminiProvider
from llm.providers.glm import GLMProvider
from llm.providers.mock import MockProvider
from llm.providers.ollama import OllamaProvider

logger = logging.getLogger(__name__)


DEFAULT_COOLDOWN_SECONDS = 60.0
DEFAULT_BLOCKED_REGIONS = ("CN", "HK")


class _ProviderLike(Protocol):
    async def complete(
        self,
        messages: list[dict],
        json_mode: bool = ...,
        temperature: float = ...,
        max_tokens: int = ...,
    ) -> dict: ...


@dataclass
class ChainEntry:
    name: str
    provider: Any
    gemini_family: bool = False


@dataclass
class GatewayDecision:
    region: str
    chain: list[str]
    used: str = ""
    skipped: list[str] = field(default_factory=list)
    errors: dict[str, str] = field(default_factory=dict)
    gemini_blocked: bool = False


class LLMGatewayError(RuntimeError):
    def __init__(self, message: str, decision: GatewayDecision) -> None:
        super().__init__(message)
        self.decision = decision


class LLMGateway:
    """Region-aware provider chain with cooldown on rate-limit / network errors.

    Stateless across calls except for an in-memory cooldown table keyed by
    provider chain-name. Safe to share across requests.
    """

    def __init__(
        self,
        chains: dict[str, list[ChainEntry]],
        default_region: str,
        blocked_regions_for_gemini: tuple[str, ...] = DEFAULT_BLOCKED_REGIONS,
        cooldown_seconds: float = DEFAULT_COOLDOWN_SECONDS,
        clock: Any = time.monotonic,
    ) -> None:
        if not chains:
            raise ValueError("LLMGateway requires at least one region chain")
        self._chains = {region.upper(): list(entries) for region, entries in chains.items()}
        for region, entries in self._chains.items():
            if not entries:
                raise ValueError(f"LLMGateway chain for region {region} is empty")
        self._default_region = (default_region or "").strip().upper()
        if self._default_region and self._default_region not in self._chains:
            raise ValueError(
                f"LLMGateway default_region {self._default_region} not present in chains"
            )
        self._blocked_regions = tuple(r.upper() for r in blocked_regions_for_gemini)
        self._cooldown_seconds = cooldown_seconds
        self._cooldown_until: dict[str, float] = {}
        self._clock = clock

    def regions(self) -> list[str]:
        return list(self._chains.keys())

    def _resolve_region(self, request_region: str | None) -> str:
        candidate = (request_region or "").strip().upper()
        if candidate and candidate in self._chains:
            return candidate
        if self._default_region:
            return self._default_region
        return next(iter(self._chains))

    def _filter_chain(self, region: str) -> list[ChainEntry]:
        entries = self._chains[region]
        if region in self._blocked_regions:
            return [entry for entry in entries if not entry.gemini_family]
        return list(entries)

    def _cooldown_active(self, name: str) -> bool:
        deadline = self._cooldown_until.get(name)
        if deadline is None:
            return False
        if self._clock() >= deadline:
            self._cooldown_until.pop(name, None)
            return False
        return True

    def _trigger_cooldown(self, name: str) -> None:
        self._cooldown_until[name] = self._clock() + self._cooldown_seconds

    async def complete(
        self,
        messages: list[dict],
        json_mode: bool = False,
        temperature: float = 0.0,
        max_tokens: int = 2048,
        request_region: str | None = None,
    ) -> tuple[dict, GatewayDecision]:
        region = self._resolve_region(request_region)
        chain = self._filter_chain(region)
        decision = GatewayDecision(
            region=region,
            chain=[entry.name for entry in chain],
            gemini_blocked=region in self._blocked_regions,
        )
        if not chain:
            raise LLMGatewayError(
                f"No providers available for region {region} after filtering", decision
            )

        last_error: Exception | None = None
        for entry in chain:
            if self._cooldown_active(entry.name):
                decision.skipped.append(entry.name)
                decision.errors[entry.name] = "cooldown_active"
                continue
            try:
                raw = await entry.provider.complete(
                    messages=messages,
                    json_mode=json_mode,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                decision.errors[entry.name] = type(exc).__name__ + ": " + str(exc)
                if _is_transient_failure(exc):
                    self._trigger_cooldown(entry.name)
                    logger.warning(
                        "Gateway provider %s transient failure (cooldown %.0fs): %s",
                        entry.name,
                        self._cooldown_seconds,
                        exc,
                    )
                    continue
                logger.warning("Gateway provider %s non-retryable failure: %s", entry.name, exc)
                continue
            decision.used = entry.name
            return raw, decision

        raise LLMGatewayError(
            f"All providers in region {region} failed: {decision.errors}",
            decision,
        ) from last_error


def _is_transient_failure(exc: Exception) -> bool:
    if isinstance(
        exc,
        (httpx.ConnectError, httpx.ConnectTimeout, httpx.ReadTimeout, httpx.NetworkError),
    ):
        return True
    message = str(exc).lower()
    for needle in (
        "429",
        "rate",
        "quota",
        "overload",
        "unavailable",
        "timeout",
        "temporar",
        "resource_exhausted",
        "server busy",
    ):
        if needle in message:
            return True
    return False


def _resolve_env(name: str) -> str | None:
    value = os.getenv(name)
    if value:
        return value
    aliases = {
        "ANTHROPIC_API_KEY": ("CLAUDE_API_KEY",),
        "GEMINI_API_KEY": ("GOOGLE_API_KEY",),
        "ZHIPUAI_API_KEY": ("GLM_API_KEY",),
    }
    for alias in aliases.get(name, ()):
        alt = os.getenv(alias)
        if alt:
            return alt
    return None


def _build_provider_from_spec(spec: ProviderSpec, timeout_default: int) -> tuple[Any, bool]:
    """Returns (provider_instance, is_gemini_family)."""
    name = spec.name
    timeout = spec.timeout_seconds or timeout_default
    if name == "gemini":
        provider = GeminiProvider(
            api_key=spec.api_key or _resolve_env("GEMINI_API_KEY"),
            models=list(spec.models),
            base_url=spec.base_url or "https://generativelanguage.googleapis.com/v1beta",
            timeout=timeout,
        )
        return provider, True
    if name == "claude" or name == "anthropic":
        provider = ClaudeProvider(
            api_key=spec.api_key or _resolve_env("ANTHROPIC_API_KEY"),
            models=list(spec.models),
            base_url=spec.base_url or "https://api.anthropic.com/v1",
            timeout=timeout,
        )
        return provider, False
    if name == "glm":
        provider = GLMProvider(
            api_key=spec.api_key or _resolve_env("ZHIPUAI_API_KEY"),
            models=list(spec.models),
            base_url=spec.base_url or "https://open.bigmodel.cn/api/paas/v4",
            timeout=timeout,
            fallback_provider=None,
        )
        return provider, False
    if name == "ollama":
        provider = OllamaProvider(
            base_url=spec.base_url or "http://localhost:11434",
            model=spec.models[0],
            timeout=timeout,
        )
        return provider, False
    if name == "mock":
        return MockProvider(), False
    raise ValueError(f"Unsupported provider name in chain: {name}")


def build_gateway_from_config(
    config: AppConfig,
    blocked_regions_env: str | None = None,
    default_region_env: str | None = None,
    cooldown_seconds: float = DEFAULT_COOLDOWN_SECONDS,
) -> LLMGateway | None:
    """Construct an LLMGateway from llm.chains config, or return None if not configured.

    Does NOT modify or replace the legacy provider registry; callers decide when
    to consult the gateway.
    """
    if not config.llm.chains:
        return None

    chains: dict[str, list[ChainEntry]] = {}
    for region, specs in config.llm.chains.items():
        entries: list[ChainEntry] = []
        for spec in specs:
            provider, gemini_family = _build_provider_from_spec(spec, config.llm.timeout_seconds)
            entries.append(
                ChainEntry(name=spec.name, provider=provider, gemini_family=gemini_family)
            )
        chains[region.upper()] = entries

    blocked_raw = (
        blocked_regions_env
        if blocked_regions_env is not None
        else os.getenv("AGENT_GEMINI_BLOCKED_REGIONS")
    )
    if blocked_raw:
        parsed = tuple(item.strip().upper() for item in blocked_raw.split(",") if item.strip())
        blocked = parsed or DEFAULT_BLOCKED_REGIONS
    else:
        blocked = DEFAULT_BLOCKED_REGIONS

    resolved_default = (
        (
            (
                default_region_env
                if default_region_env is not None
                else os.getenv("AGENT_DEPLOYMENT_REGION")
            )
            or config.llm.default_region
            or ""
        )
        .strip()
        .upper()
    )

    return LLMGateway(
        chains=chains,
        default_region=resolved_default,
        blocked_regions_for_gemini=blocked,
        cooldown_seconds=cooldown_seconds,
    )
