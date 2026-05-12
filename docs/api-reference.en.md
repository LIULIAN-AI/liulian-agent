# API Reference

> **Note**: This file is manually authored and will eventually be auto-generated from FastAPI's OpenAPI spec (via MkDocs or Swagger UI).
> Runtime API docs: `http://127.0.0.1:8000/docs` (Swagger UI) / `http://127.0.0.1:8000/redoc` (ReDoc).

## Endpoints

### `POST /agent/chat`

Streaming chat endpoint using Server-Sent Events (SSE).

**Optional headers:**

- `X-Demo-Mode: 1` — force demo fixtures for this request
- `X-User-Region: HK` — provide request region for provider policy

**Request body:**

```json
{
  "conversation_id": "optional-uuid",
  "message": "What banks are in Hong Kong?",
  "context": {"page": "bank-info", "sort_id": "ABC"},
  "history": [{"role": "user", "content": "previous message"}]
}
```

**SSE Events:**

| Event | Data | Description |
|-------|------|-------------|
| `thinking` | `{"message":"..."}` | Human-readable progress status (may be skipped on fast paths) |
| `trace` | `{"step": "intent", "detail": "..."}` | Agent reasoning step (`intent` / `planner` / `tool_cache` / `context_shortcut` / `suggestions`) |
| `intent` | `{"intent":"...","entities":[...]}` | Intent classification result |
| `tool_call` | `{"tool":"...","input":{...}}` | Tool invocation metadata |
| `tool_result` | `{"tool":"...","output":{...}}` | Tool execution result |
| `chunk` | `{"text": "..."}` | Streaming response text |
| `references` | `[{"title": "...", "url": "..."}]` | Source references |
| `suggestions` | `["Follow-up 1", "Follow-up 2"]` | Suggested next queries |
| `error` | `{"message":"...","stage":"agent_loop"}` | Runtime error details for debugging |
| `done` | `null` | Completion signal |

> Note: for simple greetings and context-answerable follow-ups, the service can take a low-latency fast path and emit `response` (and `suggestions`) directly without the full LLM intent/tool planning chain.

### `GET /health`

Health check endpoint.

**Response:**

```json
{
  "status": "ok",
  "version": "0.1.0",
  "llm_provider": "GeminiProvider",
  "data_source_mode": "csv"
}
```
