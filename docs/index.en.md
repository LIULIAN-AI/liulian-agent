# Neobanker Agent

AI-powered banking analyst assistant built with FastAPI. Multi-model routing (GLM / Gemini / Anthropic), 5-stage AI pipeline, card injection, 5-level confidence system.

## Quick Start

````bash
# Clone and setup
git clone git@github.com:neo-banker/neobanker-agent.git
cd neobanker-agent
uv sync

# Run tests
uv run pytest -v

# Run locally
uv run uvicorn main:app --reload --port 8000

# Health check
curl http://localhost:8000/health
````

## Documentation Map

### By role

| You are | Start here |
|---|---|
| **CEO / Investor** | [`audiences/ceo/`](audiences/ceo/) — quarterly baseline + weekly briefing |
| **Engineer** | [`audiences/engineering/README.en.md`](audiences/engineering/README.en.md) — engineering ops manual |
| **Marketing / BD** | [`audiences/marketing/demo-playbook.en.md`](audiences/marketing/demo-playbook.en.md) — demo scripts |
| **End user** | [`audiences/user/user-guide.en.md`](audiences/user/user-guide.en.md) — product manual |
| **Compliance** | [`audiences/compliance/compliance-brief.en.md`](audiences/compliance/compliance-brief.en.md) — HKMA mapping |

### Technical docs

- [Architecture](architecture.en.md) — 3-layer services + agent pipeline + module index
- [Environment Setup](environment-setup.en.md) — config.yaml + .env + deployment vars
- [API Reference](api-reference.en.md) — endpoint docs (runtime: `/docs` Swagger UI)
- [LLM Strategy](llm-strategy.en.md) — multi-model routing + regional restrictions
- [Deployment](deployment.en.md) — systemd + GitHub Actions
- [Development](development.en.md) — local dev quickstart
- [Dev Updates](developer-updates.en.md) — weekly archived changelogs

### Planning & standards

- [Master Plan](workspace/plans/MASTER_PLAN.md) — H/M/G/T v3 schema
- [Standards](standards/README.md) — 10+ enforced rules
- [Docs Index](README.md) — full file structure + who reads what
