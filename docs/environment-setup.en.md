# Agent Environment Setup (English)

This page is the English duplicate of `environment-setup.md`.

## 1) Configuration locations

| Location | Purpose | Required |
|---|---|---|
| `config.yaml` | Core runtime behavior (provider/model/tool limits/timeouts) | Yes |
| Process env vars (`export`, `.env`) | API keys, datasource mode, demo switch, CORS, logs | Yes |
| `/etc/neobanker-agent.env` | Production env injection for systemd service | Yes (server) |
| GitHub Actions Secrets | SSH deploy connectivity | Yes (CD) |
| `neobanker-agent.service` | Service lifecycle on server | Yes (prod recommended) |

## 2) Local setup

```bash
apt install -y jq net-tools iproute2
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

git clone git@github.com:neo-banker/neobanker-agent.git
cd neobanker-agent
uv venv
source .venv/bin/activate
uv sync --all-extras
```

Recommended env:

```bash
export AGENT_INTERNAL_KEY=change-me-in-dev
export GEMINI_API_KEY=<gemini-key>    # CH deployment default provider
export ZHIPUAI_API_KEY=<glm-key>      # CN/HK regional fallback
export AGENT_DATA_SOURCE_MODE=csv
export AGENT_CSV_DATA_ROOT=import_data/csv_data
export AGENT_CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8080
export NEOBANKER_DEMO_MODE=0
export AGENT_SESSION_LOG_ENABLED=1
export AGENT_SESSION_LOG_DIR=logs/sessions

# Region policy (for Gemini-restricted areas)
export AGENT_DEPLOYMENT_REGION=HK
export AGENT_GEMINI_BLOCKED_REGIONS=CN,HK

mkdir -p logs/runtime logs/sessions
```

Recommended persistent approach: create project-root `.env` (auto-loaded by Agent)

```bash
cp .env.example .env
# Edit .env and fill at least:
# GEMINI_API_KEY=<gemini-key> # CH deployment primary (or GOOGLE_API_KEY)
# ZHIPUAI_API_KEY=<glm-key>   # CN/HK regional fallback (or GLM_API_KEY)
```

> Note: restart the Agent process after editing `.env`.

Run:

```bash
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000 > logs/runtime/agent.log 2>&1 &
echo $! > logs/runtime/agent.pid
curl -sS http://127.0.0.1:8000/health | jq .
tail -n 200 logs/runtime/agent.log
```

## 3) Server setup

Create `/etc/neobanker-agent.env` — see [`deployment.en.md` §0](deployment.en.md#full-etcneobanker-agentenv-variables) for the full variable list and `sudo tee` template.

Install service:

```bash
cd ~/neobanker/agent
uv venv
source .venv/bin/activate
uv sync --all-extras
sudo cp neobanker-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable neobanker-agent
sudo systemctl restart neobanker-agent
sudo systemctl status neobanker-agent --no-pager
```

## 4) Demo mode behavior

- `NEOBANKER_DEMO_MODE=1` enables scripted demo responses globally.
- `X-Demo-Mode: 1` enables demo mode per request.

## 5) Region policy behavior

- Request header `X-User-Region` has higher priority than `AGENT_DEPLOYMENT_REGION`.
- If region is in `AGENT_GEMINI_BLOCKED_REGIONS`:
  1. active `glm` keeps running but disables GLM→Gemini fallback.
  2. active `gemini` is switched to `glm` (when available).

> **Default deployment**: CH (Switzerland) → Gemini-first. For CN/HK deployments, set `AGENT_DEPLOYMENT_REGION` accordingly and the system auto-switches to GLM. See `llm-strategy.en.md`.

## 6) Logging

| Variable | Meaning |
|---|---|
| `AGENT_SESSION_LOG_ENABLED` | Enable/disable session logging |
| `AGENT_SESSION_LOG_DIR` | Per-session JSONL output directory |
| `AGENT_SESSION_LOG_PATH` | Legacy compatibility path (only used when DIR is unset) |

Default development paths:

- Runtime log: `logs/runtime/agent.log`
- Session logs: `logs/sessions/<conversation_id>.jsonl`

## 6.5) Agent cache & conversation memory

| Variable | Meaning | Default |
|---|---|---|
| `AGENT_CATALOG_CACHE_DISABLED` | Skip startup catalog preload (`list_tables` + per-table `get_schema`). Set to `1`/`true`/`yes` to disable; cold starts then pay two extra LLM roundtrips. | unset (enabled) |
| `AGENT_CONVERSATION_CACHE_TTL_SECONDS` | `ConversationMemory` TTL in seconds; controls how long cross-turn tool output cache and active-entity snapshots live. | `600` |

Notes:

- `CatalogCache` refreshes once at application startup. Restart the agent after schema changes. On failure it degrades gracefully; the agent falls back to the standard `list_tables`/`get_schema` tool flow.
- `ConversationMemory` uses TTL + LRU eviction; once a conversation expires it no longer hits the shortcut path and re-engages the LLM.

## 8) Docker development environment — port mapping

All services run inside Docker container `my-ubuntu-dev`. The container must map 3 ports to the host:

| Container port | Host port | Service |
|---------------|-----------|---------|
| 3000 | 3000 | Frontend (Next.js dev server) |
| 8000 | 8000 | Agent (uvicorn) |
| 8080 | 8080 | Backend (Spring Boot) |

```bash
# Create container with port mapping (first time)
docker run -d --name my-ubuntu-dev \
  -p 3000:3000 -p 8000:8000 -p 8080:8080 \
  -v <workspace-root>:/workspace \
  <image-name>

# Verify port mapping
docker port my-ubuntu-dev

# Start services inside container
docker exec my-ubuntu-dev bash -lc "cd /workspace/repos/neobanker-frontend-MVP-V3 && npm run dev"
docker exec my-ubuntu-dev bash -lc "cd /workspace/repos/neobanker-agent && uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000"
```

Access frontend from host browser at `http://127.0.0.1:3000`.

## 9) One-time migration from `/workspace/logs`

```bash
mkdir -p /workspace/repos/neobanker-agent/logs/runtime
mkdir -p /workspace/repos/neobanker-agent/logs/sessions

if [ -f /workspace/logs/agent.log ]; then
  mv /workspace/logs/agent.log /workspace/repos/neobanker-agent/logs/runtime/agent.log
fi
if [ -f /workspace/logs/agent.pid ]; then
  mv /workspace/logs/agent.pid /workspace/repos/neobanker-agent/logs/runtime/agent.pid
fi

find /workspace/repos/neobanker-agent/logs -maxdepth 1 -type f -name '*.jsonl' -exec mv {} /workspace/repos/neobanker-agent/logs/sessions/ \;

ln -sfn /workspace/repos/neobanker-agent/logs/runtime/agent.log /workspace/logs/agent.log
ln -sfn /workspace/repos/neobanker-agent/logs/runtime/agent.pid /workspace/logs/agent.pid
```
