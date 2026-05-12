# Agent 系统架构

> **英文版**: [`architecture.en.md`](architecture.en.md)

## 目录

- [总体结构](#总体结构) — 三层服务拓扑
- [请求流水线](#请求流水线) — HTTP → 意图 → 规划 → 工具 → 响应 → SSE
- [模块详解](#模块详解) — 每个 Python 模块的职责与实现
  - [入口 main.py](#入口-mainpy) — FastAPI 启动、路由注册、生命周期
  - [agent/loop.py](#agentlooppy) — 核心执行循环
  - [agent/intent.py](#agentintentpy) — 意图分类器
  - [agent/planner.py](#agentplannerpy) — 工具编排决策
  - [agent/state.py](#agentstatepy) — 会话状态管理
  - [agent/provider_registry.py](#agentprovider_registrypy) — 线程安全的 Provider 注册
  - [agent/provider_policy.py](#agentprovider_policypy) — 地域路由策略
  - [agent/conversation_cache.py](#agentconversation_cachepy) — 跨轮缓存与实体记忆
  - [agent/catalog_cache.py](#agentcatalog_cachepy) — 启动时数据目录预加载
  - [agent/context_memory.py](#agentcontext_memorypy) — 前端上下文注入
  - [agent/demo_scenarios.py](#agentdemo_scenariospy) — 演示模式
  - [agent/reliability.py](#agentreliabilitypy) — 5 级来源可信度
  - [agent/suggestions.py](#agentsuggestionsspy) — 推荐问题生成
  - [agent/intent_shortcuts.py](#agentintent_shortcutspy) — 轻量意图快捷回复
  - [agent/error_log.py](#agenterror_logpy) — 结构化错误日志
- [LLM 层](#llm-层) — 多 Provider 抽象与网关
  - [llm/config.py](#llmconfigpy) — 配置加载与 dotenv 解析
  - [llm/harness.py](#llmharnesspy) — LLM 调用封装
  - [llm/gateway.py](#llmgatewaypy) — 多区域 Provider 链网关
  - [llm/providers/](#llmproviders) — Gemini / GLM / Claude / Ollama / Mock
- [工具系统](#工具系统) — 注册式工具执行
- [数据层](#数据层) — CSV / Backend / Auto 三模式
- [Prompt 系统](#prompt-系统) — 意图、规划、摘要、建议
- [遥测与日志](#遥测与日志) — 会话审计 + 错误追踪
- [设计模式总结](#设计模式总结) — 关键架构决策

---

## 总体结构

```mermaid
graph LR
    subgraph "开发/应用服务器"
        FE["Frontend<br/>Next.js :3000"]
        BE["Backend<br/>Spring Boot :8080"]
        AG["Agent<br/>FastAPI :8000"]
    end

    FE -->|SSE /agent/chat| AG
    FE -->|API| BE
    AG -->|HTTPS| LLM["LLM Providers<br/>Gemini / GLM / Claude"]
    AG -->|读取| DS["数据层<br/>CSV / Backend API"]
    AG -->|写入| LOG["审计日志<br/>JSONL"]
```

| 服务 | 技术栈 | 端口 | 职责 |
|---|---|---|---|
| **Frontend** | Next.js 14 (TypeScript) | 3000 | 用户界面、AI 助手、Canvas、卡片注入 |
| **Backend** | Spring Boot 3.1 (Java 17) | 8080 | 银行数据 CRUD、MySQL、Elasticsearch |
| **Agent** | FastAPI (Python 3.11+) | 8000 | AI 对话、意图识别、工具调用、LLM 路由 |

## 请求流水线

```mermaid
graph TD
    REQ["POST /agent/chat<br/>SSE 流式响应"] --> SC["快捷路径检测<br/>问候 / 上下文缓存 / 无 Key 降级"]
    SC -->|命中| RESP
    SC -->|未命中| INT["🎯 意图分类<br/>LLM Call #1"]
    INT -->|conversation| SUM["📝 会话摘要<br/>直接 LLM 回答"]
    INT -->|data_lookup / comparison / ...| LOOP["🔄 工具循环"]
    LOOP --> PLAN["规划器决策<br/>LLM Call #N"]
    PLAN -->|call_tool| EXEC["工具执行<br/>db_reader / calculator / web_search / bank_matcher"]
    EXEC --> CACHE["缓存结果<br/>本轮 + 跨轮 + Catalog"]
    CACHE --> LOOP
    PLAN -->|respond| RESP["📊 响应组装"]
    SUM --> RESP
    RESP --> REL["可信度评估<br/>5 级来源标注"]
    REL --> SUG["推荐问题<br/>3 条下一步建议"]
    SUG --> SSE["SSE 事件流<br/>thinking → trace → intent → tool_call → response → done"]
```

### SSE 事件类型

| 事件 | 数据 | 阶段 |
|---|---|---|
| `thinking` | `{"message": "..."}` | 处理开始 |
| `trace` | `{"step": "intent\|planner\|tool", "detail": "..."}` | 调试跟踪 |
| `intent` | `{"intent": "data_lookup", "entities": [...], ...}` | 意图结果 |
| `tool_call` | `{"tool": "db_reader", "input": {...}}` | 工具调用 |
| `tool_result` | `{"tool": "db_reader", "output": {...}}` | 工具返回 |
| `response` | `{"text": "...", "references": [...], "reliability": {...}}` | 最终回答 |
| `suggestions` | `["建议1", "建议2", "建议3"]` | 推荐问题 |
| `done` | `null` | 流结束 |

---

## 模块详解

### 入口 main.py

FastAPI 应用入口，负责：

- **生命周期管理**（`lifespan()`）：加载配置 → 初始化 Provider Registry → 创建 DataSourceClient → 初始化 ConversationMemory → 预加载 CatalogCache → 配置 CORS
- **路由注册**：`/health`、`/agent/chat`（SSE）、`/agent/settings/*`
- **模块级访问器**：`get_provider()`、`get_ds_client()`、`get_provider_registry()` 等全局单例访问

### agent/loop.py

核心执行循环，串联整个请求处理：

1. **快捷路径**：问候检测 → 上下文快捷回答 → 无 API Key 降级
2. **意图分类**：调用 `classify_intent()` 获取 intent + entities + metrics
3. **工具循环**：反复调用 planner → 执行工具 → 缓存结果，直到 planner 返回 `respond`
4. **安全边界**：`max_tool_calls`（默认 10）防止死循环
5. **缓存层叠**：每次工具调用前检查 本轮缓存 → ConversationMemory → CatalogCache

### agent/intent.py

意图分类器，第一次 LLM 调用：

- **输入**：用户消息 + 前端注入上下文
- **输出**：结构化 JSON
  ```
  intent: data_lookup | comparison | calculation | analysis | conversation | account_opening
  entities: ["ZA Bank", ...]
  metrics: ["revenue", "CEO", ...]
  customer_segment: retail | corporate | null
  account_opening: {entity_type, registration_region, target_open_region, special_needs} | null
  ```
- **容错**：JSON 解析失败 → 降级为 `conversation` 意图

### agent/planner.py

工具编排决策，循环内每轮调用：

- **输入**：用户查询 + 意图 + 已有工具结果 + 可用工具列表 + Catalog 摘要 + 历史对话
- **输出**：`{action: "call_tool"|"respond"|"error", tool: "...", input: {...}, response: "..."}`
- **策略**：DB 优先 → 零行重试（eq→contains）→ web_search 兜底 → 实体过滤 → 客户分群过滤

### agent/state.py

会话状态数据类：

- `AgentState`：conversation_id、messages、tool_calls、token_usage、context、result
- `TokenUsage`：prompt_tokens + completion_tokens，跨 LLM 调用累加
- `ToolCallRecord`：工具名、输入、输出、耗时、缓存命中标记

### agent/provider_registry.py

线程安全（RLock）的 Provider 注册表：

- `register(name, provider)` — 注册 Provider 实例
- `set_active(name)` — 切换活跃 Provider
- `get_active_provider()` — 获取当前活跃实例
- 支持运行时通过 settings API 切换

### agent/provider_policy.py

地域路由策略：

- 请求头 `X-User-Region` 优先于环境变量 `AGENT_DEPLOYMENT_REGION`
- 命中 `AGENT_GEMINI_BLOCKED_REGIONS`（默认 CN,HK）时：
  - 禁用 GLM→Gemini 回退
  - 活跃 `gemini` 自动切回 `glm`

### agent/conversation_cache.py

跨轮会话缓存（TTL + LRU）：

- **工具输出缓存**：按 `(tool_name, serialized_input)` 键存储
- **活跃实体快照**：单行查询结果存为 EntitySnapshot，支持后续追问快捷回答
- 默认 TTL 600 秒，线程安全

### agent/catalog_cache.py

启动时数据目录预加载：

- 启动时调用 `list_tables()` + 逐表 `get_schema()`
- 存入内存，请求时注入工具缓存（避免重复 list_tables）
- 生成 Compact Summary 供 planner 参考表结构
- 失败时静默降级，不阻塞启动

### agent/context_memory.py

前端上下文注入处理：

- 前端通过 POST body 的 `context` 字段传入卡片数据
- 提取 `component`（卡片类型）+ `data`（字段值）
- 支持浅层快捷回答（如 "CEO 是谁？" → 直接从 context.data 回答）
- 深层问题（如 "CEO 的背景"）检测到 deepener 关键词后交给 planner

### agent/demo_scenarios.py

演示模式脚本引擎：

- 通过 `X-Demo-Mode: 1` 请求头或 `NEOBANKER_DEMO_MODE=1` 环境变量激活
- 读取 `fixtures/demo_scenarios.json` 中的预编排场景
- `DemoScenarioMatcher` 按上下文 + 关键词匹配场景
- 匹配后按 pipeline 顺序发射 SSE 事件，不走真实 LLM

### agent/reliability.py

5 级来源可信度评估：

| 级别 | 含义 | 来源举例 |
|---|---|---|
| `verified` | 人工核验 | HKMA 牌照数据、SEC 文件 |
| `official` | 官方披露 | 银行年报、新闻稿 |
| `reference` | 权威参考 | Wikipedia、Reuters、Bloomberg |
| `web` | 一般网络 | 通用搜索结果 |
| `ai_generated` | AI 生成 | LLM 推理、合成数据 |

`synthesize_reliability()` 从工具调用历史推导整体可信度 → 前端渲染徽章。

### agent/suggestions.py

推荐问题生成：

- 根据用户意图 + 实体 + user_tier + locale 调用 LLM 生成 3 条建议
- 无 LLM 时降级到规则引擎（基于实体的预设模板）

### agent/intent_shortcuts.py

轻量意图快捷回复：

- 问候语（"你好"/"hi"/"hey"）→ 固定回复，不走 LLM
- 致谢（"谢谢"/"thanks"）→ 固定回复
- 能力问询（"你能做什么"/"help"）→ 固定回复

### agent/error_log.py

结构化错误记录：

- `record_recoverable_error()` — 追加 JSONL 到 `logs/runtime/agent-errors.jsonl`
- 记录：timestamp、error_class、provider、model、payload_preview、stack_excerpt
- 线程锁保护，payload 截断到 1000 字符

---

## LLM 层

### llm/config.py

配置加载与 dotenv 解析：

- 从 `config.yaml` + `.env` + 环境变量加载
- 支持 `${ENV_VAR}` 插值
- Key 别名：`GOOGLE_API_KEY` → `GEMINI_API_KEY`，`GLM_API_KEY` → `ZHIPUAI_API_KEY`
- 输出 `AppConfig` 数据类（含 LLMConfig / AgentConfig / SpringBootConfig / PresentationConfig）

### llm/harness.py

LLM 调用封装层：

- `call_llm(provider, messages, json_mode, ...)` → `LLMResponse`
- Unicode 代理字符清洗（防止 UTF-8 编码错误）
- 统一错误处理 + token_usage 累加
- `LLMResponse` = content + model + usage + latency_ms

### llm/gateway.py

多区域 Provider 链网关（LLMGateway）：

- 按 `config.yaml` 中 `llm.chains` 配置区域链：
  - CH: Gemini → Claude → GLM
  - CN: GLM → Claude
  - HK: GLM → Claude
- 瞬态故障检测 + 60 秒冷却期
- Gemini 在受限区域自动跳过
- 全链失败时抛 `LLMGatewayError`

### llm/providers/

统一接口 `async complete(messages, json_mode, temperature, max_tokens) → dict`：

| Provider | 文件 | 主模型 | 特点 |
|---|---|---|---|
| **Gemini** | `gemini.py` | `gemini-2.5-flash` | 同 provider 内 fallback（flash → flash-lite → pro） |
| **GLM** | `glm.py` | `glm-4-flash` | 可配置 Gemini 回退 |
| **Claude** | `claude.py` | `claude-3.5-sonnet` | Anthropic SDK |
| **Ollama** | `ollama.py` | `qwen3.5:7b` | 本地推理 |
| **Mock** | `mock.py` | — | 测试用 |

---

## 工具系统

### tools/registry.py

注册式工具管理：

```python
ToolDef(name, description, input_schema, fn)
ToolRegistry.register(name, description, input_schema, fn)
ToolRegistry.list_tools() → [{name, description, parameters}, ...]
```

### 内建工具

| 工具 | 文件 | 功能 |
|---|---|---|
| `db_reader` | `tools/db_reader.py` | 列表查询（list_tables / get_schema / query） |
| `calculator` | `tools/calculator.py` | 算术 / 统计 / 对比（arithmetic / statistics / comparison） |
| `web_search` | `tools/web_search.py` | 公网搜索（Wikipedia → DuckDuckGo → Playwright） |
| `bank_matcher` | `tools/bank_matcher.py` | 跨境开户推荐（实体类型 + 区域 + 特殊需求 → 排名） |

---

## 数据层

### datasource/client.py + datasource/csv_store.py

三种数据源模式：

| 模式 | 含义 | 适用场景 |
|---|---|---|
| `csv` | 纯本地 CSV 读取 | 开发 / 无后端阶段 |
| `backend` | HTTP 调用 Spring Boot `/internal/agent/*` | 生产（后端就绪） |
| `auto` | 先尝试 backend，失败回退 CSV | 过渡期 |

CSV Store 特性：自动发现 `.csv` 文件、按需解析、支持 eq / contains / gt / lt 过滤。

---

## Prompt 系统

| Prompt | 文件 | 用途 |
|---|---|---|
| **INTENT_SYSTEM** | `prompts/intent.py` | 意图分类 + 实体抽取 + 分群检测 |
| **NEXT_STEP_SYSTEM** | `prompts/planner.py` | 工具编排决策 + 搜索策略 + 实体过滤规则 |
| **Summarizer** | `prompts/summarizer.py` | 会话意图的自然语言摘要（按 user_tier 调整风格） |
| **Suggestions** | `prompts/suggestions.py` | 推荐问题生成（按 locale 适配） |

Prompt 特性：

- **用户层级适配**：retail = 简洁友好；enterprise = 详尽分析
- **来源标注**：planner 在混合来源回答中插入 `〔来源:DB〕` / `〔来源:Web · Provider〕`
- **历史注入**：截取最近 20 轮对话，过滤无效角色，截断过长内容

---

## 遥测与日志

### telemetry/session_logger.py

每次请求的结构化审计日志：

- 写入 `logs/sessions/<conversation_id>.jsonl`
- 记录：请求元信息、IP、user_agent、区域、层级、provider 决策、所有 SSE 事件、耗时、token 使用量

### agent/error_log.py

可恢复错误日志：

- 写入 `logs/runtime/agent-errors.jsonl`
- 捕获：JSON 解码失败、非 dict 响应、provider 错误
- 用途：监控 LLM 输出漂移、接入日志收集器告警

---

## 设计模式总结

| 模式 | 实现 | 作用 |
|---|---|---|
| **Provider Registry** | `provider_registry.py` — RLock + dict | 线程安全多 Provider 管理 + 运行时切换 |
| **地域路由** | `provider_policy.py` + `gateway.py` | 按区域选择 Provider 链，合规屏蔽 Gemini |
| **三级缓存** | 本轮 dict → ConversationMemory → CatalogCache | 减少重复工具调用和 LLM 请求 |
| **上下文快捷路径** | `context_memory.py` + `intent_shortcuts.py` | 简单问题零 LLM 调用直接回答 |
| **5 级可信度** | `reliability.py` | 每条回答标注数据来源可信程度 |
| **优雅降级** | CatalogCache 失败静默 / 无 API Key 本地查询 / 工具失败记录 | 不因单点故障阻塞整体服务 |
| **注册式工具** | `tools/registry.py` | 新工具只需实现函数 + 注册，自动进入 planner 可用列表 |

---

## 详细参考

- [环境配置](environment-setup.md) — 完整本地/服务器配置
- [LLM 策略](llm-strategy.md) — 多模型路由详情
- [部署](deployment.md) — 服务器部署步骤
- [客户演示指南](client-demo-guide.md) — 面向投资人/客户的功能演示
