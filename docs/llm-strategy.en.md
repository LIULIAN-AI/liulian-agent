# LLM Strategy (English)

## Default runtime strategy (Gemini-first, CH deployment)

Current default provider in `config.yaml`:

1. `gemini-2.5-flash` (primary)
2. `gemini-2.5-flash-lite` (same-provider fallback)
3. `gemini-2.5-pro` (same-provider fallback)

Gemini failures (quota/rate/network/server) trigger fallback logic.

> **Change history**: Switched from GLM-first to Gemini-first on 2026-04-26, aligned with the company's Swiss (CH) incorporation and deployment strategy.

## Geo-aware provider chains

`config.yaml` section `llm.chains` defines per-region provider priority:

| Region | Priority chain | Notes |
|--------|---------------|-------|
| **CH** (Switzerland, default) | Gemini → Claude → GLM | European deployment, Gemini lowest latency |
| **CN** (Mainland China) | GLM → Claude | Gemini unavailable, GLM primary |
| **HK** (Hong Kong) | GLM → Claude | Gemini restricted, GLM primary |

Models per chain:

- **Gemini**: `gemini-2.5-flash`, `gemini-2.5-flash-lite`
- **Claude**: `claude-haiku-4-5-20251001`
- **GLM**: `glm-4.7-flash`, `glm-4-flash`

> Note: The agent main loop currently still uses the top-level `llm.provider` from `config.yaml`. Geo-aware chains are consumed by `llm.gateway.LLMGateway` and will be wired into the main loop in P2.

## Region policy

To handle regional Gemini restrictions (e.g., CN/HK), the runtime applies a region-aware provider policy:

- `AGENT_DEPLOYMENT_REGION`: deployment region code (default: `CH`)
- `AGENT_GEMINI_BLOCKED_REGIONS`: blocked list for Gemini (default: `CN,HK`)
- `X-User-Region`: optional per-request override (higher priority than deployment region)

Behavior in blocked regions:

1. If active provider is `glm`: keep GLM but disable GLM→Gemini fallback.
2. If active provider is `gemini`: switch to `glm` (when available).
3. If region is not blocked: run normal chain (Gemini-first).

## Local fallback option

For local-only/offline testing, switch provider via `/agent/settings/provider`:

- provider: `ollama`
- default local model: `qwen3.5:7b-q4_K_M`

## Demo mode option

When `NEOBANKER_DEMO_MODE=1` (or request header `X-Demo-Mode: 1`), the chat route uses scripted fixtures and does not call external LLM APIs.
