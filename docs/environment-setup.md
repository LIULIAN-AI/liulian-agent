# Agent 环境配置指南（详细版）

本页按前端环境配置文档风格整理，覆盖 Agent 运行所需的**全部手动配置**：  
包括本地开发、服务器部署、CI/CD 密钥、演示开关（0/1）、数据源模式、日志，以及每个配置项”在哪里配、是什么意思、什么时候必须配”。

## 目录

- [§1 配置放在哪里](#1-先看配置放在哪里非常重要) — 5 个配置位置的用途与必要性
- [§2 本地开发配置](#2-本地开发逐步配置) — 步骤 1-5 完整本地搭建流程
  - [步骤 1 安装基础工具](#步骤-1安装基础工具) — uv / jq / net-tools
  - [步骤 2 克隆并初始化](#步骤-2克隆并初始化项目) — git clone + uv sync
  - [步骤 3 本地环境变量](#步骤-3设置本地环境变量) — .env 逐项说明
  - [步骤 4 启动 Agent](#步骤-4启动-agent开发模式) — uvicorn --reload
  - [步骤 5 验证服务](#步骤-5验证服务) — health check + Swagger UI
- [§2.1 旧日志迁移](#21-旧日志迁移到-agent-仓库目录开发环境) — 开发环境日志路径迁移
- [§3 服务器部署配置](#3-服务器部署逐步配置systemd-托管) — systemd 托管完整流程
- [§4 为什么用 systemctl](#4-为什么部署用-systemctl不直接-uv-run-uvicorn---) — 对比后台进程方案
- [§5 演示模式配置](#5-演示模式配置01-与覆盖规则) — 全局开关 / 请求头覆盖 / 优先级
- [§6 数据源模式](#6-数据源模式配置必须理解) — CSV vs Postgres 切换逻辑
- [§7 LLM 与鉴权配置](#7-llm-与鉴权配置逐项说明) — config.yaml + API key + 地域策略
- [§8 日志与可观测性](#8-日志与可观测性配置) — 审计日志 + 运行错误 + 缓存配置
- [§9 前后端联调对齐项](#9-前后端联调时的对齐项避免踩坑) — CORS / Base URL / 端口
- [§10 上线前检查清单](#10-一次性检查清单上线前务必逐项确认) — 逐项确认矩阵

---

## 1) 先看配置放在哪里（非常重要）

| 配置位置 | 用途 | 典型场景 | 是否必须 |
|---|---|---|---|
| `config.yaml`（仓库内） | Agent 行为参数（provider/model/timeout/tool call） | 所有环境 | 是 |
| 进程环境变量（`export` / `.env`） | 接口密钥、数据源、演示开关、CORS、日志等 | 本地开发 | 是（至少核心项） |
| `/etc/neobanker-agent.env`（服务器） | systemd 启动时注入环境变量 | 服务器部署 | 是（生产推荐） |
| GitHub Actions 密钥（仓库设置） | 部署机 SSH 连接信息 | 自动部署/CD | 是（使用 CD 时） |
| `neobanker-agent.service` | systemd 服务定义（如何拉起 uvicorn） | 服务器部署 | 是（生产推荐） |

---

## 2) 本地开发：逐步配置

### 步骤 1：安装基础工具

```bash
apt install -y jq net-tools iproute2
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv --version
```

> 说明：`uv` 使用官方安装器（不是 pip），与我们当前部署流程保持一致。

### 步骤 2：克隆并初始化项目

```bash
git clone git@github.com:neo-banker/neobanker-agent.git
cd neobanker-agent
uv venv
source .venv/bin/activate
uv sync --all-extras
playwright install chromium
```

> `playwright install chromium` 下载 Chromium 无头浏览器二进制文件，供在线搜索兜底（`web_search` 工具的 playwright 链路）使用。`uv sync` 只安装 Python 包，不含浏览器本体——必须单独执行一次。

### 步骤 3：设置本地环境变量

最少建议（按你当前链路）：

```bash
export AGENT_INTERNAL_KEY=change-me-in-dev
export GEMINI_API_KEY=<your-gemini-key>    # CH 部署默认 provider
export ZHIPUAI_API_KEY=<your-glm-key>     # CN/HK 区域回退
export AGENT_DATA_SOURCE_MODE=csv
export AGENT_CSV_DATA_ROOT=import_data/csv_data
export NEOBANKER_DEMO_MODE=0
export AGENT_CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8080
export AGENT_DEPLOYMENT_REGION=CH
export AGENT_GEMINI_BLOCKED_REGIONS=CN,HK
export AGENT_SESSION_LOG_ENABLED=1
export AGENT_SESSION_LOG_DIR=logs/sessions

mkdir -p logs/runtime logs/sessions
```

推荐（持久化）方式：在仓库根目录创建 `.env`（Agent 会自动读取）

```bash
cp .env.example .env
# 编辑 .env，至少填这两项：
# GEMINI_API_KEY=<your-gemini-key> # CH 部署主 provider（或 GOOGLE_API_KEY）
# ZHIPUAI_API_KEY=<your-glm-key>   # CN/HK 区域回退（或 GLM_API_KEY）
```

> 注意：修改 `.env` 后需要重启 Agent 进程才能生效。

### 步骤 4：启动 Agent（开发模式）

```bash
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000 > logs/runtime/agent.log 2>&1 &
echo $! > logs/runtime/agent.pid
```

### 步骤 5：验证服务

```bash
curl -sS http://127.0.0.1:8000/health | jq .
tail -n 200 logs/runtime/agent.log
```

---

## 2.1) 旧日志迁移到 Agent 仓库目录（开发环境）

若你之前把 Agent 日志写在 `/workspace/logs`，可以执行一次迁移：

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

> 迁移后，开发环境统一约定：  
> - 运行日志：`neobanker-agent/logs/runtime/agent.log`  
> - 会话日志：`neobanker-agent/logs/sessions/<conversation_id>.jsonl`

---

## 3) 服务器部署：逐步配置（systemd 托管）

### 步骤 1：配置 GitHub Actions 密钥（用于 CD）

仓库 `Settings -> Secrets and variables -> Actions` 添加：

| Secret 名称 | 作用 |
|---|---|
| `SSH_HOST` | 部署服务器地址 |
| `SSH_PORT` | SSH 端口（例如 `10022`） |
| `SSH_USERNAME` | SSH 用户名 |
| `DEPLOY_SSH_KEY` | 部署私钥 |

### 步骤 2：在服务器写 `/etc/neobanker-agent.env`

完整变量清单及 `sudo tee` 命令模板见 [`deployment.md` §0](deployment.md#etcneobanker-agentenv-完整变量清单)。各变量含义见本文 [§7](#7-llm-与鉴权配置逐项说明)。

### 步骤 3：确保服务器上的 uv 可用（官方安装器）

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv --version
```

### 步骤 4：安装/启用 systemd 服务

```bash
cd ~/neobanker/agent
uv venv
source .venv/bin/activate
uv sync --all-extras
playwright install chromium

sudo cp neobanker-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable neobanker-agent
sudo systemctl restart neobanker-agent
sudo systemctl status neobanker-agent --no-pager
```

### 步骤 5：健康检查

```bash
curl -sS http://127.0.0.1:8000/health | jq .
```

---

## 4) 为什么部署用 systemctl，不直接 `uv run uvicorn ... &`？

你记忆中的命令（`uv run uvicorn --reload ... &`）是**开发/临时运行**方式。  
生产建议使用 `systemd`，因为它有：

- 进程崩溃自动拉起（`Restart=always`）
- 机器重启后自动启动
- 统一服务管理（`start/stop/restart/status`）
- 统一日志（`journalctl -u neobanker-agent`）

注意：`systemctl` 管理的服务本体仍是 **uvicorn**，不是别的进程模型。

---

## 5) 演示模式配置（0/1 与覆盖规则）

### 全局开关（环境变量）

- `NEOBANKER_DEMO_MODE=1`：开启脚本化 demo 回复（不走真实 LLM）
- `NEOBANKER_DEMO_MODE=0`：关闭 demo，走真实模型链路

### 单次请求开关（请求头）

- `X-Demo-Mode: 1` 可在单请求层面开启 demo

### 优先级说明

- 只要请求头或环境变量任一触发 demo，chat 路径会走 demo pipeline。

---

## 6) 数据源模式配置（必须理解）

`AGENT_DATA_SOURCE_MODE` 可选：

1. `csv`（默认）  
   只读本地 CSV，最稳，适合你当前“SQL 未完全就绪”阶段。
2. `backend`  
   只调用后端 `/internal/agent/*` 接口。
3. `auto`  
   优先 backend，连接失败自动回退 CSV。

`AGENT_CSV_DATA_ROOT` 指向 CSV 根目录（默认：`import_data/csv_data`）。

---

## 7) LLM 与鉴权配置（逐项说明）

### `config.yaml` 中关键字段

| 路径 | 含义 | 示例 |
|---|---|---|
| `llm.provider` | 默认模型提供方 | `gemini`（CH 部署） |
| `llm.model` | 主模型 | `gemini-2.5-flash` |
| `llm.fallback_models` | 同 provider 内回退模型列表 | `gemini-2.5-flash-lite`, `gemini-2.5-pro` |
| `llm.base_url` | 提供方 API base URL | `https://generativelanguage.googleapis.com/v1beta` |
| `llm.api_key` | 取环境变量的 key | `${GEMINI_API_KEY}` |
| `llm.default_region` | 默认部署区域 | `CH` |
| `llm.chains` | 地域感知 provider 链（CH/CN/HK） | 见 `llm-strategy.md` |
| `spring_boot.base_url` | 后端地址 | `http://localhost:8080` |
| `spring_boot.internal_api_key` | 后端 internal API key | `${AGENT_INTERNAL_KEY}` |

### 环境变量中的 Key 关系

| 变量 | 作用 |
|---|---|
| `GEMINI_API_KEY` | Gemini 主 Key（CH 部署默认 provider） |
| `GOOGLE_API_KEY` | Gemini 兼容别名（后备读取） |
| `ZHIPUAI_API_KEY` | GLM Key（CN/HK 区域 provider） |
| `GLM_API_KEY` | GLM 兼容别名（后备读取） |
| `ZHIPUAI_BASE_URL` | GLM base URL 覆盖（可选） |
| `NEOBANKER_PRESENTATION_KEY` | 演示/展示 API 鉴权 Key（`/presentation/*` 端点使用） |
| `AGENT_DEPLOYMENT_REGION` | 部署区域（如 `HK`） |
| `AGENT_GEMINI_BLOCKED_REGIONS` | Gemini 禁用区域列表（默认 `CN,HK`） |

### 区域策略说明（Gemini 地域受限场景）

当请求区域命中 `AGENT_GEMINI_BLOCKED_REGIONS` 时：

1. 若当前 provider 为 `glm`，系统会禁用 GLM→Gemini 回退；
2. 若当前 provider 为 `gemini`，系统会自动切回 `glm`（可用时）；
3. 请求头 `X-User-Region` 优先于 `AGENT_DEPLOYMENT_REGION`。

> **默认部署**: CH（瑞士）→ Gemini 优先。CN/HK 部署需将 `AGENT_DEPLOYMENT_REGION` 改为对应区域码，系统会自动切换到 GLM。详见 `llm-strategy.md`。

---

## 8) 日志与可观测性配置

| 变量 | 含义 | 默认 |
|---|---|---|
| `AGENT_SESSION_LOG_ENABLED` | 是否开启会话日志 | `1` |
| `AGENT_SESSION_LOG_DIR` | 会话日志目录（按会话分文件） | `logs/sessions` |
| `AGENT_SESSION_LOG_PATH` | 旧版兼容路径（仅在未设置 DIR 时生效） | 默认不设置 |
| `AGENT_ERROR_LOG_PATH` | 运行错误结构化日志路径（`agent/error_log.py`） | `logs/runtime/agent-errors.jsonl` |
| `AGENT_ENABLE_SWAGGER` | Swagger UI / ReDoc / OpenAPI JSON 路由开关 | `true`（生产建议 `false`） |

日志包含：请求元信息、耗时、工具输入输出、SSE 事件流、最终回答。

### 8.1 运行错误结构化日志（`agent-errors.jsonl`）

`agent/error_log.py` 提供 `record_recoverable_error(...)` 接口，把可恢复 / 不透明的 LLM 运行错误以 JSONL 追加写入：

- **路径**：`AGENT_ERROR_LOG_PATH`（默认 `logs/runtime/agent-errors.jsonl`）
- **写入策略**：append-only + 线程锁；payload 预览上限 `1000` 字符
- **典型字段**：`timestamp`、`error_class`、`error_message`、`provider`、`model`、`request_id`、`payload_preview`、`stack_excerpt`
- **用途**：本地排障 + 后续接入日志收集器（loki / datadog / cloudwatch）做长期归档与告警

---

## 8.5) Agent 缓存与会话记忆配置

| 变量 | 含义 | 默认 |
|---|---|---|
| `AGENT_CATALOG_CACHE_DISABLED` | 禁用启动时的数据目录预加载（`list_tables` + 各表 `get_schema`）；设为 `1`/`true`/`yes` 跳过预载，冷启动会多走 2 轮 LLM | 未设置（启用） |
| `AGENT_CONVERSATION_CACHE_TTL_SECONDS` | `ConversationMemory` TTL（秒）；控制跨轮工具结果缓存与活跃实体快照的保留时长 | `600` |

说明：

- `CatalogCache` 只在应用启动时 `refresh` 一次；如数据表结构发生变化需重启 Agent。失败时容错，Agent 退回到标准 `list_tables`/`get_schema` 工具链。
- `ConversationMemory` 采用 TTL + LRU；过期或 LRU 淘汰后会话不再命中短路，重新走 LLM 路径。

---

## 9) 前后端联调时的”对齐项”（避免踩坑）

1. 前端若直连 Agent：  
   `NEXT_PUBLIC_CHAT_TRANSPORT=agent` 且 `NEXT_PUBLIC_AGENT_BASE_URL` 指向 Agent 地址。
2. 前端若走后端代理：  
   `NEXT_PUBLIC_CHAT_TRANSPORT=backend`，并保证 backend `/api/chat/stream` 可用。
3. Agent 的 `AGENT_CORS_ALLOWED_ORIGINS` 必须包含前端域名（含端口）。
4. backend 模式下，Agent `AGENT_INTERNAL_KEY` 需与 backend 内部接口鉴权一致。

### 9.1) Docker 容器开发环境端口映射

所有服务运行在 Docker 容器 `my-ubuntu-dev` 内部。容器启动时需映射 3 个端口到主机：

| 容器端口 | 主机端口 | 服务 |
|---------|---------|------|
| 3000 | 3000 | Frontend（Next.js dev server） |
| 8000 | 8000 | Agent（uvicorn） |
| 8080 | 8080 | Backend（Spring Boot） |

```bash
# 创建容器时指定端口映射（首次）
docker run -d --name my-ubuntu-dev \
  -p 3000:3000 -p 8000:8000 -p 8080:8080 \
  -v <workspace-root>:/workspace \
  <image-name>

# 验证端口映射
docker port my-ubuntu-dev

# 容器内启动服务
docker exec my-ubuntu-dev bash -lc “cd /workspace/repos/neobanker-frontend-MVP-V3 && npm run dev”
docker exec my-ubuntu-dev bash -lc “cd /workspace/repos/neobanker-agent && uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000”
```

主机浏览器访问 `http://127.0.0.1:3000` 即可使用前端。

---

## 10) 一次性检查清单（上线前务必逐项确认）

- [ ] `uv` 可执行且在 PATH
- [ ] `playwright install chromium` 已执行（`web_search` 在线搜索依赖 Chromium 无头浏览器）
- [ ] `/etc/neobanker-agent.env` 已创建且 Key 非空
- [ ] `AGENT_DATA_SOURCE_MODE` 与你当前阶段一致（建议 `csv`）
- [ ] `AGENT_CSV_DATA_ROOT` 路径真实存在
- [ ] `AGENT_CORS_ALLOWED_ORIGINS` 包含前端地址
- [ ] `NEOBANKER_DEMO_MODE` 按环境设置为 `0` 或 `1`
- [ ] `neobanker-agent.service` 已 enable，`systemctl status` 正常
- [ ] `/health` 返回正常
