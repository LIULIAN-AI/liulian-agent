# LLM 策略

## 默认运行策略（Gemini 优先，CH 部署）

`config.yaml` 当前默认是 Gemini（瑞士部署）：

1. `gemini-2.5-flash`（主模型）
2. `gemini-2.5-flash-lite`（同 provider 回退）
3. `gemini-2.5-pro`（同 provider 回退）

当 Gemini 出现配额、限流、网络或服务异常时，系统会进入回退逻辑。

> **变更历史**: 2026-04-26 由 GLM 优先切换至 Gemini 优先，配合公司注册地（瑞士）的部署策略。

## 地域感知 Provider 链（Geo-Aware Chains）

`config.yaml` 的 `llm.chains` 定义了按区域的 provider 优先级链：

| 区域 | 优先级链 | 说明 |
|------|---------|------|
| **CH**（瑞士，默认） | Gemini → Claude → GLM | 欧洲部署，Gemini 最优延迟 |
| **CN**（中国大陆） | GLM → Claude | Gemini 不可用，GLM 优先 |
| **HK**（香港） | GLM → Claude | Gemini 受限，GLM 优先 |

每条链内的模型列表：

- **Gemini**: `gemini-2.5-flash`, `gemini-2.5-flash-lite`
- **Claude**: `claude-haiku-4-5-20251001`
- **GLM**: `glm-4.7-flash`, `glm-4-flash`

> 注意：Agent 主循环目前仍使用 `config.yaml` 顶层 `llm.provider` 指定的 provider。地域感知链由 `llm.gateway.LLMGateway` 消费，待 P2 阶段接入主循环。

## 区域限制策略

为避免 Gemini 在部分区域不可用导致对话失败，系统有区域策略层：

- `AGENT_DEPLOYMENT_REGION`：部署区域（默认 `CH`）
- `AGENT_GEMINI_BLOCKED_REGIONS`：禁止 Gemini 的区域列表（默认 `CN,HK`）
- 请求头 `X-User-Region`：单请求区域提示（优先级高于部署区域）

### 运行行为

1. 若当前区域命中禁止列表，且活动 provider 为 `glm`  
   → 继续用 GLM，但**禁用 GLM→Gemini 回退**。
2. 若当前区域命中禁止列表，且活动 provider 为 `gemini`  
   → 自动切换到 `glm`（如可用），并禁用 Gemini 回退。
3. 若当前区域不在禁止列表  
   → 按常规链路运行（Gemini 优先）。

这样可以在 CN/HK 等区域稳定避免 Gemini 受限问题，同时 CH 部署默认享受 Gemini 的低延迟。

## 本地离线备选

可通过 `/agent/settings/provider` 切换 `ollama` 进行本地离线测试：

- provider: `ollama`
- 默认模型：`qwen3.5:7b-q4_K_M`

## Demo 模式

当 `NEOBANKER_DEMO_MODE=1`（或请求头 `X-Demo-Mode: 1`）时，聊天接口返回脚本化 demo 响应，不调用外部 LLM API。

## 英文副本

英文版见：`llm-strategy.en.md`
