# Deployment

Before deploying, complete the full checklist in: [`Environment Setup`](environment-setup.md)

---

## 0. Manual Operations Checklist (All Services)

> These steps **must be performed manually** — they cannot be automated by CI/CD or code. Check each item on every fresh deployment or environment migration.

### Agent Server

| # | Action | Details | Verify |
|---|--------|---------|--------|
| A1 | Create/update `/etc/neobanker-agent.env` | Fill in all API keys and runtime params | `cat /etc/neobanker-agent.env \| grep -c '='` |
| A2 | Install `uv` (official installer) | `curl -LsSf https://astral.sh/uv/install.sh \| sh` | `uv --version` |
| A3 | Install Playwright Chromium | `playwright install chromium` (needed for web search) | `ls ~/.cache/ms-playwright/chromium*` |
| A4 | Install/enable systemd service | `sudo cp neobanker-agent.service /etc/systemd/system/ && sudo systemctl enable neobanker-agent` | `systemctl status neobanker-agent` |
| A5 | Create log directories | `mkdir -p ~/neobanker/agent/logs/{runtime,sessions}` | `ls ~/neobanker/agent/logs/` |
| A6 | CSV data directory in place | Ensure `AGENT_CSV_DATA_ROOT` dir exists with data | `ls $AGENT_CSV_DATA_ROOT/*.csv \| wc -l` |

### GitHub Repository Settings

| # | Action | Details | Verify |
|---|--------|---------|--------|
| G1 | GitHub Actions Secrets | Add `SSH_HOST`, `SSH_PORT`, `SSH_USERNAME`, `DEPLOY_SSH_KEY` in agent repo Settings → Secrets | Check recent deployment in Actions tab |
| G2 | GitHub Advanced Security | Enable in agent repo Settings → Security → Code scanning | Green check in Settings |

### Frontend Server

| # | Action | Details | Verify |
|---|--------|---------|--------|
| F1 | Create `.env.local` | Fill in `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`, `CLERK_SECRET_KEY`, `NEXT_PUBLIC_AGENT_BASE_URL` | `npm run build` succeeds |
| F2 | Configure reverse proxy | Point domain to Next.js port 3000 (Nginx/Caddy) | `curl -I https://your-domain/homepage` |

### Full `/etc/neobanker-agent.env` Variables

```bash
# ── Required (service won't start) ──
AGENT_INTERNAL_KEY=<backend internal API key>
GEMINI_API_KEY=<Gemini primary API key (CH deployment default)>

# ── Recommended (feature completeness) ──
ZHIPUAI_API_KEY=<GLM API key (CN/HK regional provider)>
NEOBANKER_PRESENTATION_KEY=<presentation API auth key>
AGENT_DATA_SOURCE_MODE=csv
AGENT_CSV_DATA_ROOT=/home/<user>/neobanker/agent/import_data/csv_data
AGENT_CORS_ALLOWED_ORIGINS=https://<your-frontend-domain>
AGENT_DEPLOYMENT_REGION=CH
AGENT_GEMINI_BLOCKED_REGIONS=CN,HK

# ── Optional (have defaults) ──
NEOBANKER_DEMO_MODE=0
AGENT_SESSION_LOG_ENABLED=1
AGENT_SESSION_LOG_DIR=/home/<user>/neobanker/agent/logs/sessions
AGENT_ERROR_LOG_PATH=/home/<user>/neobanker/agent/logs/runtime/agent-errors.jsonl
AGENT_ENABLE_SWAGGER=false
```

> See [`environment-setup.md` §7](environment-setup.md) for detailed variable descriptions.

---

## Automated (neoctl)

```bash
# From neobanker_platform directory
cd neoctl && uv sync
uv run neoctl deploy agent
```

See the [neoctl documentation](https://github.com/neo-banker/neobanker-agent) for full deployment tool usage.

## Manual Deployment

### Prerequisites

- Python 3.11+ with `uv` installed
- SSH access to App Server (port 10022)
- systemd (for service management)
- Gemini API key (primary provider for CH deployment)
- GLM API key (regional fallback for CN/HK)

### 1. Configure GitHub Actions deployment secrets

`Agent CD` workflow (`.github/workflows/deploy.yml`) requires these repository secrets:

| Secret name | Purpose |
|-------------|---------|
| `SSH_HOST` | Deployment server host/IP |
| `SSH_PORT` | SSH port (e.g., `10022`) |
| `SSH_USERNAME` | SSH login user |
| `DEPLOY_SSH_KEY` | Private SSH key for deployment |

Deployment policy:

- verification runs before every deployment
- automatic deployment runs on `push` to `main`
- optional manual deployment supports selecting a `ref` via `workflow_dispatch`

### 2. Prepare server environment variables

Create `/etc/neobanker-agent.env` — see [§0 full variable list](#full-etcneobanker-agentenv-variables) above for the complete template. This file is loaded by `neobanker-agent.service` through `EnvironmentFile=-/etc/neobanker-agent.env`.

### 3. Deploy code + service

```bash
# 1. SSH to App Server
ssh -p 10022 user@app-server-ip

# 2. Clone or pull latest code
cd ~/neobanker/agent
git pull origin main

# 3. Install dependencies
uv sync

# 4. Verify config.yaml uses gemini + fallback chain
cat config.yaml

# 5. Run tests
uv run pytest -v

# 6. Install systemd service (first time only)
sudo cp neobanker-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable neobanker-agent

# 7. Restart service
sudo systemctl restart neobanker-agent

# 8. Verify
sleep 3
curl -f http://localhost:8000/health
sudo systemctl status neobanker-agent
```

### Why `systemctl` instead of `uv run uvicorn ... &` in deploy?

See [`environment-setup.en.md` §4](environment-setup.en.md#4-why-systemctl-instead-of-uv-run-uvicorn----).

### If `uv` is missing on the server

See [`environment-setup.en.md` §2](environment-setup.en.md#2-local-setup).

### 4. Verify Gemini default path (with regional fallback)

```bash
# Should show current active provider
curl -s http://localhost:8000/health | jq .

# Optional: inspect logs for fallback behavior / API errors
sudo journalctl -u neobanker-agent -n 200 --no-pager
```

### 5. Verify region policy behavior

#### CH default (Swiss deployment)

1. set `AGENT_DEPLOYMENT_REGION=CH`
2. `config.yaml` has `llm.provider=gemini`

Expected: `/health` shows `GeminiProvider`, Gemini API calls work normally.

#### CN/HK (restricted regions)

1. set `AGENT_DEPLOYMENT_REGION=HK` (or `CN`)
2. set `AGENT_GEMINI_BLOCKED_REGIONS=CN,HK`
3. optionally send `X-User-Region: HK` in chat requests

Expected behavior:

- GLM remains available
- GLM→Gemini fallback is disabled in blocked regions
- active `gemini` provider is switched to `glm` when possible

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Health check fails | Check `sudo journalctl -u neobanker-agent -n 50` |
| GLM auth error | Verify `ZHIPUAI_API_KEY` in `/etc/neobanker-agent.env`, then restart service |
| Gemini auth error | Verify `GEMINI_API_KEY` in `/etc/neobanker-agent.env`, then restart service |
| `utf-8 ... surrogates not allowed` | Re-export key envs (`ZHIPUAI_API_KEY` / `GEMINI_API_KEY`) using plain UTF-8/ASCII text, then restart service |
| `All connection attempts failed` from db lookup | Set `AGENT_DATA_SOURCE_MODE=csv` and confirm `AGENT_CSV_DATA_ROOT` points to existing CSV directory |
| Gemini rate limit / quota | Agent tries `llm.fallback_models` within Gemini, then region policy may fall back to GLM |
| Gemini blocked by region | Configure `AGENT_DEPLOYMENT_REGION` and `AGENT_GEMINI_BLOCKED_REGIONS` |
| GLM auth error in CN/HK | Verify `ZHIPUAI_API_KEY`, ensure region policy routes to GLM |
| LLM timeout | Check outbound network access to `open.bigmodel.cn` and `generativelanguage.googleapis.com` |
| Import errors | Run `uv sync` to reinstall dependencies |
| Port in use | `sudo lsof -i :8000` to find conflicting process |
