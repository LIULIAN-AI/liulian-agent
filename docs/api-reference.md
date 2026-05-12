# API 参考

> **注意**：本文件为手写版本,后续将由 FastAPI 的 OpenAPI spec 自动生成（通过 MkDocs 或 Swagger UI）。
> 运行时 API 文档：`http://127.0.0.1:8000/docs`（Swagger UI）/ `http://127.0.0.1:8000/redoc`（ReDoc）。

## 接口列表

### `POST /agent/chat`

基于 SSE 的流式聊天接口。

**请求体：**

```json
{
  "conversation_id": "可选，会话ID",
  "message": "What banks are in Hong Kong?",
  "context": {"page": "bank-info", "sort_id": "ABC"},
  "history": [{"role": "user", "content": "previous message"}]
}
```

**可用请求头：**

- `X-Demo-Mode: 1`：强制进入 demo 脚本模式
- `X-User-Region: HK`：声明请求区域（用于模型区域策略）

**SSE 事件：**

| 事件 | 数据示例 | 说明 |
|---|---|---|
| `thinking` | `{"message":"..."}` | 人类可读进度（部分快捷路径可跳过） |
| `trace` | `{"step":"intent","detail":"..."}` | 中间推理步骤（含 `intent` / `planner` / `tool_cache` / `context_shortcut` / `suggestions`） |
| `intent` | `{"intent":"...","entities":[...]}` | 意图识别结果 |
| `tool_call` | `{"tool":"...","input":{...}}` | 工具调用元数据 |
| `tool_result` | `{"tool":"...","output":{...}}` | 工具执行结果 |
| `chunk` | `{"text":"..."}` | 分片文本（demo链路常见） |
| `references` | `[{"title":"...","url":"..."}]` | 参考来源 |
| `suggestions` | `["...","..."]` | 追问建议 |
| `error` | `{"message":"...","stage":"agent_loop"}` | 运行错误 |
| `done` | `null` | 结束信号 |

> 说明：对于简单问候或已注入组件上下文可直接回答的问题，服务会走低延迟快捷路径，可能直接返回 `response`（并附 `suggestions`），不再触发完整的 LLM 意图识别与工具规划链路。

### `GET /health`

健康检查接口。

**响应示例：**

```json
{
  "status": "ok",
  "version": "0.1.0",
  "llm_provider": "GLMProvider",
  "data_source_mode": "csv"
}
```

### `GET /agent/settings`

读取当前演示控制设置（需传 `key`）。

### `POST /agent/settings/provider`

切换运行期 provider（需传 `key`）。

```json
{
  "provider": "glm"
}
```
