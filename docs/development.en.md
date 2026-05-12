# Development Guide

For full environment variable details and manual configuration locations, see:

- [`Environment Setup`](environment-setup.md)

## Setup

```bash
git clone git@github.com:neo-banker/neobanker-agent.git
cd neobanker-agent
uv sync --all-extras
```

## Running Tests

```bash
# All tests
uv run pytest -v

# Specific test file
uv run pytest tests/test_health.py -v

# With coverage
uv run pytest --cov=. --cov-report=term-missing
```

## Running Locally

```bash
# Prepare required env
export ZHIPUAI_API_KEY=<your-glm-key>
export GEMINI_API_KEY=<your-gemini-key>  # fallback
export AGENT_INTERNAL_KEY=change-me-in-dev

# Start the agent (auto-reloads on file changes)
uv run uvicorn main:app --reload --port 8000

# Test the chat endpoint
curl -X POST http://localhost:8000/agent/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What banks are in Hong Kong?"}'
```

## Building Docs Locally

```bash
# Install MkDocs (included in dev dependencies)
uv run mkdocs serve
# Open http://localhost:8001
```

## Code Style

- Linter: `ruff` (configured in pyproject.toml)
- Python 3.11+ features (type hints, dataclasses)
- Async-first (FastAPI + httpx)

```bash
# Lint
uv run ruff check .

# Format
uv run ruff format .
```
