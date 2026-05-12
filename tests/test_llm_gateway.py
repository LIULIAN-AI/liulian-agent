from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from llm.config import (
    LLMConfig,
    AgentConfig,
    AppConfig,
    PresentationConfig,
    ProviderSpec,
    SpringBootConfig,
)
from llm.gateway import (
    ChainEntry,
    LLMGateway,
    LLMGatewayError,
    build_gateway_from_config,
)


@dataclass
class _RecorderProvider:
    name: str
    responses: list[object] = field(default_factory=list)
    calls: list[dict] = field(default_factory=list)

    async def complete(
        self,
        messages: list[dict],
        json_mode: bool = False,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ) -> dict:
        self.calls.append(
            {
                "messages": messages,
                "json_mode": json_mode,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
        )
        if not self.responses:
            raise RuntimeError(f"{self.name} has no queued responses")
        next_response = self.responses.pop(0)
        if isinstance(next_response, Exception):
            raise next_response
        return next_response


class _FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def _entry(name: str, provider, gemini: bool = False) -> ChainEntry:
    return ChainEntry(name=name, provider=provider, gemini_family=gemini)


def _success(content: str = "ok", model: str = "mock-model") -> dict:
    class _Usage:
        prompt_tokens = 1
        completion_tokens = 2

    return {"content": content, "model": model, "usage": _Usage(), "latency_ms": 3}


@pytest.mark.asyncio
async def test_gateway_returns_first_successful_provider():
    p1 = _RecorderProvider("p1", [_success("first")])
    p2 = _RecorderProvider("p2", [_success("second")])
    gateway = LLMGateway(
        chains={"CH": [_entry("p1", p1), _entry("p2", p2)]},
        default_region="CH",
    )
    raw, decision = await gateway.complete(messages=[{"role": "user", "content": "hi"}])
    assert raw["content"] == "first"
    assert decision.used == "p1"
    assert decision.chain == ["p1", "p2"]
    assert decision.errors == {}
    assert len(p2.calls) == 0


@pytest.mark.asyncio
async def test_gateway_falls_back_on_transient_failure_and_applies_cooldown():
    clock = _FakeClock()
    p1 = _RecorderProvider("p1", [RuntimeError("429 rate limit exceeded"), _success("later-ok")])
    p2 = _RecorderProvider("p2", [_success("second"), _success("second-again")])
    gateway = LLMGateway(
        chains={"CH": [_entry("p1", p1), _entry("p2", p2)]},
        default_region="CH",
        cooldown_seconds=30.0,
        clock=clock,
    )
    raw, decision = await gateway.complete(messages=[{"role": "user", "content": "hi"}])
    assert raw["content"] == "second"
    assert decision.used == "p2"
    assert "p1" in decision.errors

    clock.advance(5)
    raw2, decision2 = await gateway.complete(messages=[{"role": "user", "content": "hi"}])
    assert decision2.used == "p2"
    assert "p1" in decision2.skipped
    assert decision2.errors.get("p1") == "cooldown_active"

    clock.advance(30)
    raw3, decision3 = await gateway.complete(messages=[{"role": "user", "content": "hi"}])
    assert decision3.used == "p1"
    assert "p1" not in decision3.skipped


@pytest.mark.asyncio
async def test_gateway_skips_gemini_family_in_blocked_region():
    gemini = _RecorderProvider("gemini", [_success("gemini-resp")])
    glm = _RecorderProvider("glm", [_success("glm-resp")])
    gateway = LLMGateway(
        chains={
            "CH": [_entry("gemini", gemini, gemini=True), _entry("glm", glm)],
            "HK": [_entry("gemini", gemini, gemini=True), _entry("glm", glm)],
        },
        default_region="CH",
        blocked_regions_for_gemini=("HK", "CN"),
    )
    raw_ch, decision_ch = await gateway.complete(
        messages=[{"role": "user", "content": "x"}], request_region="CH"
    )
    assert decision_ch.used == "gemini"
    assert decision_ch.gemini_blocked is False

    raw_hk, decision_hk = await gateway.complete(
        messages=[{"role": "user", "content": "x"}], request_region="HK"
    )
    assert decision_hk.used == "glm"
    assert decision_hk.gemini_blocked is True
    assert "gemini" not in decision_hk.chain


@pytest.mark.asyncio
async def test_gateway_raises_when_all_providers_fail():
    p1 = _RecorderProvider("p1", [RuntimeError("timeout")])
    p2 = _RecorderProvider("p2", [RuntimeError("server busy")])
    gateway = LLMGateway(
        chains={"CH": [_entry("p1", p1), _entry("p2", p2)]},
        default_region="CH",
    )
    with pytest.raises(LLMGatewayError) as excinfo:
        await gateway.complete(messages=[{"role": "user", "content": "hi"}])
    assert "p1" in excinfo.value.decision.errors
    assert "p2" in excinfo.value.decision.errors


@pytest.mark.asyncio
async def test_gateway_unknown_region_falls_back_to_default():
    p = _RecorderProvider("p", [_success("ok")])
    gateway = LLMGateway(
        chains={"CH": [_entry("p", p)]},
        default_region="CH",
    )
    raw, decision = await gateway.complete(
        messages=[{"role": "user", "content": "x"}], request_region="US"
    )
    assert decision.region == "CH"
    assert decision.used == "p"


def test_build_gateway_from_config_returns_none_without_chains():
    config = AppConfig(
        agent=AgentConfig(max_tool_calls=8, max_query_rows=200, timeout_seconds=120),
        llm=LLMConfig(
            provider="glm",
            model="glm-4.7-flash",
            fallback_models=[],
            base_url="https://open.bigmodel.cn/api/paas/v4",
            api_key="x",
            temperature=0.0,
            max_tokens=2048,
            timeout_seconds=60,
        ),
        spring_boot=SpringBootConfig(base_url="http://x", internal_api_key="x"),
        presentation=PresentationConfig(),
    )
    assert build_gateway_from_config(config) is None


def test_build_gateway_from_config_builds_known_providers():
    config = AppConfig(
        agent=AgentConfig(max_tool_calls=8, max_query_rows=200, timeout_seconds=120),
        llm=LLMConfig(
            provider="glm",
            model="glm-4.7-flash",
            fallback_models=[],
            base_url="https://open.bigmodel.cn/api/paas/v4",
            api_key="x",
            temperature=0.0,
            max_tokens=2048,
            timeout_seconds=60,
            chains={
                "CH": [
                    ProviderSpec(name="gemini", models=["gemini-2.5-flash"], api_key="gkey"),
                    ProviderSpec(
                        name="claude", models=["claude-haiku-4-5-20251001"], api_key="ckey"
                    ),
                    ProviderSpec(name="glm", models=["glm-4.7-flash"], api_key="zkey"),
                ]
            },
            default_region="CH",
        ),
        spring_boot=SpringBootConfig(base_url="http://x", internal_api_key="x"),
        presentation=PresentationConfig(),
    )
    gateway = build_gateway_from_config(
        config,
        blocked_regions_env="CN,HK",
        default_region_env="CH",
    )
    assert gateway is not None
    assert gateway.regions() == ["CH"]
