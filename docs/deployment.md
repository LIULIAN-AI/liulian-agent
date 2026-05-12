# 部署指南

部署前请先完成完整配置清单：[`Environment Setup`](environment-setup.md)

---

## 0. 服务器部署手动操作总清单

> 以下操作**必须由人工执行**，无法由 CI/CD 或代码自动完成。每次新部署或环境迁移时逐项检查。

### Agent 服务器

| # | 操作 | 详细说明 | 验证方式 |
|---|------|---------|---------|
| A1 | 创建/更新 `/etc/neobanker-agent.env` | 填入所有 API Key 和运行参数 | `cat /etc/neobanker-agent.env \| grep -c '='` |
| A2 | 安装 `uv`（官方安装器） | `curl -LsSf https://astral.sh/uv/install.sh \| sh` | `uv --version` |
| A3 | 安装 Playwright Chromium | `playwright install chromium`（在线搜索依赖） | `ls ~/.cache/ms-playwright/chromium*` |
| A4 | 安装/启用 systemd 服务 | `sudo cp neobanker-agent.service /etc/systemd/system/ && sudo systemctl enable neobanker-agent` | `systemctl status neobanker-agent` |
| A5 | 创建日志目录 | `mkdir -p ~/neobanker/agent/logs/{runtime,sessions}` | `ls ~/neobanker/agent/logs/` |
| A6 | CSV 数据目录就位 | 确保 `AGENT_CSV_DATA_ROOT` 指向的目录存在且有数据 | `ls $AGENT_CSV_DATA_ROOT/*.csv \| wc -l` |

### GitHub 仓库设置

| # | 操作 | 详细说明 | 验证方式 |
|---|------|---------|---------|
| G1 | GitHub Actions Secrets | 在 agent repo Settings → Secrets 添加 `SSH_HOST`、`SSH_PORT`、`SSH_USERNAME`、`DEPLOY_SSH_KEY` | Actions 页面查看最近部署是否成功 |
| G2 | GitHub Advanced Security | 在 agent repo Settings → Security → Code scanning 启用 | Settings 页面确认绿色勾 |

### 前端服务器

| # | 操作 | 详细说明 | 验证方式 |
|---|------|---------|---------|
| F1 | 创建 `.env.local` | 填入 `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`、`CLERK_SECRET_KEY`、`NEXT_PUBLIC_AGENT_BASE_URL` | `npm run build` 成功 |
| F2 | 配置反向代理（Nginx 等） | 将域名指向 Next.js 的 3000 端口 | `curl -I https://your-domain/homepage` |

### `/etc/neobanker-agent.env` 完整变量清单

```bash
# ── 必填（服务无法启动） ──
AGENT_INTERNAL_KEY=<后端 internal API key>
GEMINI_API_KEY=<Gemini 主 API key（CH 部署默认 provider）>

# ── 推荐填写（功能完整性） ──
ZHIPUAI_API_KEY=<GLM API key（CN/HK 区域 provider）>
NEOBANKER_PRESENTATION_KEY=<演示/展示 API 鉴权 key>
AGENT_DATA_SOURCE_MODE=csv
AGENT_CSV_DATA_ROOT=/home/<user>/neobanker/agent/import_data/csv_data
AGENT_CORS_ALLOWED_ORIGINS=https://<your-frontend-domain>
AGENT_DEPLOYMENT_REGION=CH
AGENT_GEMINI_BLOCKED_REGIONS=CN,HK

# ── 可选（有默认值） ──
NEOBANKER_DEMO_MODE=0
AGENT_SESSION_LOG_ENABLED=1
AGENT_SESSION_LOG_DIR=/home/<user>/neobanker/agent/logs/sessions
AGENT_ERROR_LOG_PATH=/home/<user>/neobanker/agent/logs/runtime/agent-errors.jsonl
AGENT_ENABLE_SWAGGER=false
```

> 详细每个变量的含义见 [`environment-setup.md` §7](environment-setup.md#7-llm-与鉴权配置逐项说明)。

---

## 自动部署（neoctl）

```bash
# 在 neobanker_platform 目录下
cd neoctl && uv sync
uv run neoctl deploy agent
```

## 手动部署（推荐流程）

### 前置条件

- Python 3.11+ 与 `uv`
- 服务器可用 `systemd`
- 可用的 Gemini Key（主 provider）；GLM Key（CN/HK 区域回退）
- 具备 SSH 部署权限

### 1) GitHub Actions Secrets

`Agent CD`（`.github/workflows/deploy.yml`）需要：

| Secret | 说明 |
|---|---|
| `SSH_HOST` | 部署服务器地址 |
| `SSH_PORT` | SSH 端口（如 `10022`） |
| `SSH_USERNAME` | SSH 用户 |
| `DEPLOY_SSH_KEY` | 部署私钥 |

### 2) 服务器环境变量文件

创建 `/etc/neobanker-agent.env`，完整变量清单见[上方 §0](#etcneobanker-agentenv-完整变量清单)。

### 3) 代码与服务部署

```bash
# SSH 到服务器
ssh -p 10022 user@app-server-ip

cd ~/neobanker/agent
git pull origin main
uv sync

# 首次安装 systemd
sudo cp neobanker-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable neobanker-agent

# 重启
sudo systemctl restart neobanker-agent
sudo systemctl status neobanker-agent --no-pager
```

### 4) 健康检查

```bash
# 应显示 GeminiProvider（CH 部署）或 GLMProvider（CN/HK 部署）
curl -sS http://127.0.0.1:8000/health | jq .
```

## 为什么部署使用 systemd

详见 [`environment-setup.md` §4](environment-setup.md#4-为什么部署用-systemctl不直接-uv-run-uvicorn---)。

## `uv` 缺失时处理

详见 [`environment-setup.md` §2 步骤 1](environment-setup.md#步骤-1安装基础工具)。

## 区域限制策略验证

### CH 默认场景（瑞士部署）

1. 设置 `AGENT_DEPLOYMENT_REGION=CH`
2. `config.yaml` 中 `llm.provider=gemini`

预期：`/health` 显示 `GeminiProvider`，正常调用 Gemini API。

### CN/HK 场景（区域受限部署）

1. 设置 `AGENT_DEPLOYMENT_REGION=HK`（或 `CN`）
2. 设置 `AGENT_GEMINI_BLOCKED_REGIONS=CN,HK`
3. 请求时带 `X-User-Region: HK`（可选）

预期：

- `glm` 仍可用
- GLM→Gemini 回退在该区域被禁用
- `gemini` 作为活动 provider 时会自动切回 `glm`（若可用）

## 故障排查

| 问题 | 处理 |
|---|---|
| `/health` 异常 | `journalctl -u neobanker-agent -n 100 --no-pager` |
| GLM 鉴权失败 | 检查 `ZHIPUAI_API_KEY` 并重启服务 |
| Gemini 报区域限制 | 检查 `AGENT_DEPLOYMENT_REGION` 与 `AGENT_GEMINI_BLOCKED_REGIONS` |
| `utf-8 ... surrogates not allowed` | 重新导出 API Key（纯 UTF-8 文本） |
| 数据查询连接失败 | 切 `AGENT_DATA_SOURCE_MODE=csv` 并确认 CSV 目录 |
| 端口冲突 | `sudo lsof -i :8000` |

## 英文副本

英文版见：`deployment.en.md`
