# Agent System Architecture

> **Chinese version**: [`architecture.md`](architecture.md)

## Table of Contents

- [Overall Structure](#overall-structure) — three-layer service topology
- [Request Pipeline](#request-pipeline) — HTTP → Intent → Planning → Tool → Response → SSE
- [Module Details](#module-details) — each Python module's responsibility and implementation
  - [Entry main.py](#entry-mainpy) — FastAPI startup, route registration, lifecycle
  - [agent/loop.py](#agentlooppy) — core execution loop
  - [agent/intent.py](#agentintentpy) — intent classifier
  - [agent/planner.py](#agentplannerpy) — tool orchestration decisions
  - [agent/state.py](#agentstatepy) — session state management
  - [agent/provider_registry.py](#agentprovider_registrypy) — thread-safe provider registration
  - [agent/provider_policy.py](#agentprovider_policypy) — geo-routing policy
  - [agent/conversation_cache.py](#agentconversation_cachepy) — cross-turn cache and entity memory
  - [agent/catalog_cache.py](#agentcatalog_cachepy) — startup data catalog preload
  - [agent/context_memory.py](#agentcontext_memorypy) — frontend context injection
  - [agent/demo_scenarios.py](#agentdemo_scenariospy) — demo mode
  - [agent/reliability.py](#agentreliabilitypy) — 5-level source reliability
  - [agent/suggestions.py](#agentsuggestionsspy) — recommended question generation
  - [agent/intent_shortcuts.py](#agentintent_shortcutspy) — lightweight intent shortcuts
  - [agent/error_log.py](#agenterror_logpy) — structured error logging
- [LLM Layer](#llm-layer) — multi-provider abstraction and gateway
  - [llm/config.py](#llmconfigpy) — configuration loading and dotenv parsing
  - [llm/harness.py](#llmharnesspy) — LLM call wrapper
  - [llm/gateway.py](#llmgatewaypy) — multi-region provider chain gateway
  - [llm/providers/](#llmproviders) — Gemini / GLM / Claude / Ollama / Mock
- [Tool System](#tool-system) — registry-based tool execution
- [Data Layer](#data-layer) — CSV / Backend / Auto three modes
- [Prompt System](#prompt-system) — intent, planning, summarizer, suggestions
- [Telemetry and Logging](#telemetry-and-logging) — session audit + error tracking
- [Design Patterns Summary](#design-patterns-summary) — key architectural decisions

---

## Overall Structure

```mermaid
graph LR
    subgraph "Dev / Application Server"
        FE["Frontend<br/>Next.js :3000"]
        BE["Backend<br/>Spring Boot :8080"]
        AG["Agent<br/>FastAPI :8000"]
    end

    FE -->|SSE /agent/chat| AG
    FE -->|API| BE
    AG -->|HTTPS| LLM["LLM Providers<br/>Gemini / GLM / Claude"]
    AG -->|read| DS["Data Layer<br/>CSV / Backend API"]
    AG -->|write| LOG["Audit Logs<br/>JSONL"]
```

| Service | Stack | Port | Responsibility |
|---|---|---|---|
| **Frontend** | Next.js 14 (TypeScript) | 3000 | User interface, AI assistant, Canvas, card injection |
| **Backend** | Spring Boot 3.1 (Java 17) | 8080 | Bank data CRUD, MySQL, Elasticsearch |
| **Agent** | FastAPI (Python 3.11+) | 8000 | AI conversation, intent recognition, tool calls, LLM routing |

## Request Pipeline

```mermaid
graph TD
    REQ["POST /agent/chat<br/>SSE streaming response"] --> SC["Shortcut detection<br/>Greeting / context cache / no-key fallback"]
    SC -->|hit| RESP
    SC -->|miss| INT["Intent classification<br/>LLM Call #1"]
    INT -->|conversation| SUM["Conversation summary<br/>Direct LLM response"]
    INT -->|data_lookup / comparison / ...| LOOP["Tool loop"]
    LOOP --> PLAN["Planner decision<br/>LLM Call #N"]
    PLAN -->|call_tool| EXEC["Tool execution<br/>db_reader / calculator / web_search / bank_matcher"]
    EXEC --> CACHE["Cache result<br/>In-turn + cross-turn + Catalog"]
    CACHE --> LOOP
    PLAN -->|respond| RESP["Response assembly"]
    SUM --> RESP
    RESP --> REL["Reliability assessment<br/>5-level source attribution"]
    REL --> SUG["Recommended questions<br/>3 next-step suggestions"]
    SUG --> SSE["SSE event stream<br/>thinking → trace → intent → tool_call → response → done"]
```

### SSE Event Types

| Event | Data | Stage |
|---|---|---|
| `thinking` | `{"message": "..."}` | Processing started |
| `trace` | `{"step": "intent\|planner\|tool", "detail": "..."}` | Debug trace |
| `intent` | `{"intent": "data_lookup", "entities": [...], ...}` | Intent result |
| `tool_call` | `{"tool": "db_reader", "input": {...}}` | Tool invocation |
| `tool_result` | `{"tool": "db_reader", "output": {...}}` | Tool return |
| `response` | `{"text": "...", "references": [...], "reliability": {...}}` | Final answer |
| `suggestions` | `["suggestion1", "suggestion2", "suggestion3"]` | Recommended questions |
| `done` | `null` | Stream end |

---

## Module Details

### Entry main.py

FastAPI application entry point, responsible for:

- **Lifecycle management** (`lifespan()`): load config → init Provider Registry → create DataSourceClient → init ConversationMemory → preload CatalogCache → configure CORS
- **Route registration**: `/health`, `/agent/chat` (SSE), `/agent/settings/*`
- **Module-level accessors**: `get_provider()`, `get_ds_client()`, `get_provider_registry()` and other global singleton access

### agent/loop.py

Core execution loop, orchestrating the entire request flow:

1. **Shortcut path**: greeting detection → context shortcut answer → no-API-key fallback
2. **Intent classification**: call `classify_intent()` to get intent + entities + metrics
3. **Tool loop**: repeatedly call planner → execute tool → cache result, until planner returns `respond`
4. **Safety boundary**: `max_tool_calls` (default 10) prevents infinite loops
5. **Cache cascade**: before each tool call, check in-turn cache → ConversationMemory → CatalogCache

### agent/intent.py

Intent classifier, the first LLM call:

- **Input**: user message + frontend-injected context
- **Output**: structured JSON
  ```
  intent: data_lookup | comparison | calculation | analysis | conversation | account_opening
  entities: ["ZA Bank", ...]
  metrics: ["revenue", "CEO", ...]
  customer_segment: retail | corporate | null
  account_opening: {entity_type, registration_region, target_open_region, special_needs} | null
  ```
- **Fault tolerance**: JSON parse failure → fallback to `conversation` intent

### agent/planner.py

Tool orchestration decisions, called each iteration within the loop:

- **Input**: user query + intent + existing tool results + available tool list + Catalog summary + conversation history
- **Output**: `{action: "call_tool"|"respond"|"error", tool: "...", input: {...}, response: "..."}`
- **Strategy**: DB first → zero-row retry (eq→contains) → web_search fallback → entity filtering → customer segment filtering

### agent/state.py

Session state data classes:

- `AgentState`: conversation_id, messages, tool_calls, token_usage, context, result
- `TokenUsage`: prompt_tokens + completion_tokens, accumulated across LLM calls
- `ToolCallRecord`: tool name, input, output, duration, cache-hit flag

### agent/provider_registry.py

Thread-safe (RLock) provider registry:

- `register(name, provider)` — register a Provider instance
- `set_active(name)` — switch the active Provider
- `get_active_provider()` — get the currently active instance
- Supports runtime switching via the settings API

### agent/provider_policy.py

Geo-routing policy:

- Request header `X-User-Region` takes priority over env var `AGENT_DEPLOYMENT_REGION`
- When hitting `AGENT_GEMINI_BLOCKED_REGIONS` (default CN,HK):
  - Disables GLM→Gemini fallback
  - Active `gemini` auto-switches back to `glm`

### agent/conversation_cache.py

Cross-turn session cache (TTL + LRU):

- **Tool output cache**: stored by `(tool_name, serialized_input)` key
- **Active entity snapshot**: single-row query results stored as EntitySnapshot, enabling shortcut answers for follow-up questions
- Default TTL 600 seconds, thread-safe

### agent/catalog_cache.py

Startup data catalog preload:

- On startup calls `list_tables()` + per-table `get_schema()`
- Stored in memory, injected into tool cache at request time (avoids repeated list_tables)
- Generates Compact Summary for planner to reference table structures
- Silent fallback on failure — does not block startup

### agent/context_memory.py

Frontend context injection handler:

- Frontend passes card data via POST body `context` field
- Extracts `component` (card type) + `data` (field values)
- Supports shallow shortcut answers (e.g., "Who is the CEO?" → answer directly from context.data)
- Deep questions (e.g., "CEO's background") detected via deepener keywords, routed to planner

### agent/demo_scenarios.py

Demo mode script engine:

- Activated via `X-Demo-Mode: 1` request header or `NEOBANKER_DEMO_MODE=1` env var
- Reads pre-orchestrated scenarios from `fixtures/demo_scenarios.json`
- `DemoScenarioMatcher` matches scenarios by context + keywords
- On match, emits SSE events in pipeline order without real LLM calls

### agent/reliability.py

5-level source reliability assessment:

| Level | Meaning | Source Examples |
|---|---|---|
| `verified` | Human-verified | HKMA license data, SEC filings |
| `official` | Official disclosure | Bank annual reports, press releases |
| `reference` | Authoritative reference | Wikipedia, Reuters, Bloomberg |
| `web` | General web | Generic search results |
| `ai_generated` | AI-generated | LLM reasoning, synthetic data |

`synthesize_reliability()` derives overall reliability from tool call history → frontend renders badges.

### agent/suggestions.py

Recommended question generation:

- Based on user intent + entities + user_tier + locale, calls LLM to generate 3 suggestions
- Without LLM, falls back to rule engine (entity-based preset templates)

### agent/intent_shortcuts.py

Lightweight intent shortcut replies:

- Greetings ("hello"/"hi"/"hey") → fixed reply, no LLM call
- Thanks ("thanks"/"thank you") → fixed reply
- Capability inquiry ("what can you do"/"help") → fixed reply

### agent/error_log.py

Structured error recording:

- `record_recoverable_error()` — appends JSONL to `logs/runtime/agent-errors.jsonl`
- Records: timestamp, error_class, provider, model, payload_preview, stack_excerpt
- Thread-lock protected, payload truncated to 1000 characters

---

## LLM Layer

### llm/config.py

Configuration loading and dotenv parsing:

- Loads from `config.yaml` + `.env` + environment variables
- Supports `${ENV_VAR}` interpolation
- Key aliases: `GOOGLE_API_KEY` → `GEMINI_API_KEY`, `GLM_API_KEY` → `ZHIPUAI_API_KEY`
- Outputs `AppConfig` dataclass (containing LLMConfig / AgentConfig / SpringBootConfig / PresentationConfig)

### llm/harness.py

LLM call wrapper layer:

- `call_llm(provider, messages, json_mode, ...)` → `LLMResponse`
- Unicode surrogate character sanitization (prevents UTF-8 encoding errors)
- Unified error handling + token_usage accumulation
- `LLMResponse` = content + model + usage + latency_ms

### llm/gateway.py

Multi-region provider chain gateway (LLMGateway):

- Configured via `config.yaml` `llm.chains` with regional chains:
  - CH: Gemini → Claude → GLM
  - CN: GLM → Claude
  - HK: GLM → Claude
- Transient fault detection + 60-second cooldown period
- Gemini auto-skipped in blocked regions
- Raises `LLMGatewayError` when all chains fail

### llm/providers/

Unified interface `async complete(messages, json_mode, temperature, max_tokens) → dict`:

| Provider | File | Primary Model | Notes |
|---|---|---|---|
| **Gemini** | `gemini.py` | `gemini-2.5-flash` | In-provider fallback (flash → flash-lite → pro) |
| **GLM** | `glm.py` | `glm-4-flash` | Configurable Gemini fallback |
| **Claude** | `claude.py` | `claude-3.5-sonnet` | Anthropic SDK |
| **Ollama** | `ollama.py` | `qwen3.5:7b` | Local inference |
| **Mock** | `mock.py` | — | Testing only |

---

## Tool System

### tools/registry.py

Registry-based tool management:

```python
ToolDef(name, description, input_schema, fn)
ToolRegistry.register(name, description, input_schema, fn)
ToolRegistry.list_tools() → [{name, description, parameters}, ...]
```

### Built-in Tools

| Tool | File | Functionality |
|---|---|---|
| `db_reader` | `tools/db_reader.py` | List queries (list_tables / get_schema / query) |
| `calculator` | `tools/calculator.py` | Arithmetic / statistics / comparison |
| `web_search` | `tools/web_search.py` | Public web search (Wikipedia → DuckDuckGo → Playwright) |
| `bank_matcher` | `tools/bank_matcher.py` | Cross-border account opening recommendation (entity type + region + special needs → ranking) |

---

## Data Layer

### datasource/client.py + datasource/csv_store.py

Three data source modes:

| Mode | Meaning | Use Case |
|---|---|---|
| `csv` | Local CSV only | Development / no-backend stage |
| `backend` | HTTP calls to Spring Boot `/internal/agent/*` | Production (backend ready) |
| `auto` | Try backend first, fall back to CSV | Transition period |

CSV Store features: auto-discover `.csv` files, parse on demand, supports eq / contains / gt / lt filters.

---

## Prompt System

| Prompt | File | Purpose |
|---|---|---|
| **INTENT_SYSTEM** | `prompts/intent.py` | Intent classification + entity extraction + segment detection |
| **NEXT_STEP_SYSTEM** | `prompts/planner.py` | Tool orchestration decisions + search strategy + entity filter rules |
| **Summarizer** | `prompts/summarizer.py` | Natural language summary of conversation intent (style adjusted by user_tier) |
| **Suggestions** | `prompts/suggestions.py` | Recommended question generation (locale-adapted) |

Prompt features:

- **User tier adaptation**: retail = concise and friendly; enterprise = thorough analysis
- **Source attribution**: planner inserts `[Source:DB]` / `[Source:Web · Provider]` in mixed-source answers
- **History injection**: takes last 20 conversation turns, filters invalid roles, truncates overly long content

---

## Telemetry and Logging

### telemetry/session_logger.py

Structured audit log for each request:

- Writes to `logs/sessions/<conversation_id>.jsonl`
- Records: request metadata, IP, user_agent, region, tier, provider decision, all SSE events, duration, token usage

### agent/error_log.py

Recoverable error log:

- Writes to `logs/runtime/agent-errors.jsonl`
- Captures: JSON decode failures, non-dict responses, provider errors
- Purpose: monitor LLM output drift, integrate with log collectors for alerting

---

## Design Patterns Summary

| Pattern | Implementation | Purpose |
|---|---|---|
| **Provider Registry** | `provider_registry.py` — RLock + dict | Thread-safe multi-provider management + runtime switching |
| **Geo-Routing** | `provider_policy.py` + `gateway.py` | Select provider chain by region, compliance-block Gemini |
| **Three-Level Cache** | In-turn dict → ConversationMemory → CatalogCache | Reduce duplicate tool calls and LLM requests |
| **Context Shortcut Path** | `context_memory.py` + `intent_shortcuts.py` | Zero LLM calls for simple questions |
| **5-Level Reliability** | `reliability.py` | Attribute data source confidence to every answer |
| **Graceful Degradation** | CatalogCache silent failure / no-API-key local query / tool failure logging | No single-point failure blocks the entire service |
| **Registry-Based Tools** | `tools/registry.py` | New tools just implement a function + register, automatically available to planner |

---

## Detailed References

- [Environment Setup](environment-setup.en.md) — full local/server configuration
- [LLM Strategy](llm-strategy.en.md) — multi-model routing details
- [Deployment](deployment.en.md) — server deployment steps
- [Client Demo Guide](client-demo-guide.en.md) — feature demo for investors/clients
