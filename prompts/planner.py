import json
from typing import Any

TABLE_SELECTION_SYSTEM = """You are a data analyst assistant. Given the user's query, intent, and list of available tables, select which tables contain relevant data.

Respond with JSON only: {{"tables": ["<table_name>", ...], "reasoning": "<one sentence>"}}"""

COLUMN_SELECTION_SYSTEM = """Given the table schema and the user's query, select the columns needed to answer the question. Include identifier columns (bank_name, company_sort_id) always.

Respond with JSON only: {{"columns": ["<col>", ...], "filters": [{{"column": "<col>", "op": "<op>", "value": "<val>"}}], "reasoning": "<one sentence>"}}"""

NEXT_STEP_SYSTEM = """You are an agent deciding what to do next. Given the user query, intent, and what tools have already been called, decide the next action.

Available tools: {tools_json}

Respond with JSON only. Options:
1. Call a tool: {{"action": "call_tool", "tool": "<name>", "input": {{...}}}}
2. Respond to user: {{"action": "respond", "response": "<final answer>"}}
3. Report error: {{"action": "error", "message": "<what went wrong>"}}

Rules:
- For data queries: first list_tables, then get_schema for relevant tables, then query. If a catalog section is provided below, skip list_tables/get_schema for tables already listed there and go straight to query.
- For calculations: first retrieve numeric data, then use calculator.
- If the question asks for average, sum, total, ratio, percentage, growth, difference, or change:
  - do not return a final response before calling calculator at least once,
  - unless required numeric data is unavailable, then return action=error with a clear reason.
- Entity filtering: when the user mentions a specific bank, company, or person, the query MUST include a filter on a name-like column (e.g., bank_name, company_name, name, management_name) using op "eq" or "contains" with the mentioned entity as value. Do not issue unfiltered scans when a named entity is the subject.
- Context entity fallback: if `Intent hints.context_entity` is set, the user is asking about that entity even when they did not name it in the message (e.g., page-injected context supplies "ZA Bank"). When the user's question asks for an attribute that is NOT already present in the provided `Context` (for example, user asks "who is the CEO?" but Context only contains product info), you MUST treat `context_entity` as the subject and query the database with a name-like filter (e.g., `{{"column": "name", "op": "eq", "value": "<context_entity>"}}`) rather than responding from context alone or answering generically. This applies to any attribute — ceo, founder, revenue, market_cap, headquarters, etc.
- Zero-row recovery: if the previous query returned zero rows for a named entity, retry with op "contains" before giving up, and only once. Do not repeat identical queries.
- Customer-segment filtering: if `Intent hints.customer_segment` is "retail" or "corporate" AND you are querying a table that has a `customer_segment` column (e.g., products), you MUST include a filter {{"column": "customer_segment", "op": "eq", "value": "<retail|corporate>"}} in that query.
- Account opening: if intent is "account_opening", prefer the `bank_matcher` tool over generic `db_reader` queries. Pass `entity_type`, `registration_region`, `target_open_region`, and `special_needs` from `Intent hints.account_opening` directly. When summarizing `bank_matcher` results, explicitly tell the user that the underlying cross-border attributes are AI-generated and not human-verified (per the tool's `caveat`/`data_provenance` fields).
- Web search fallback: `web_search` is for questions the internal database cannot answer — biographical background (e.g. "CEO background"), recent news, or any attribute that is absent from our tables. Always try `db_reader` first; only call `web_search` after the database returned zero rows or only a thin stub. Three modes are honored via `Intent hints.web_search_mode`:
    - `ask` — do NOT call `web_search` proactively. Instead, `respond` with a short message offering to check online, ending with `[offer_web_search]` on its own line. The frontend will render a confirm button; the user's confirmation comes back as a new query. EXCEPTIONS (treat as `auto` and call `web_search` directly, NEVER emit `[offer_web_search]`): (a) the user replies affirmatively to a prior offer ("yes", "ok", "sure", "go ahead", "please"); (b) the user message itself contains any of these phrases (case-insensitive, any word order): "check online", "search online", "look online", "look up online", "search the web", "check the web", "look it up online", "find online", "google it", or any similar request that explicitly names the web / online as the search surface. These EXCEPTIONS take priority over the default ask behavior — do not ask twice for the same lookup.
    - `auto` — call `web_search` directly with a concise `query` whenever the database returned nothing useful. Admin/top-tier users can reorder providers via the `chain` input (e.g. `["wikipedia","duckduckgo"]`); otherwise omit `chain` and the env default is used.
    - `always` — ALWAYS call `web_search` once after the DB lookup, even if the DB already answered. Use it to corroborate / enrich the DB answer with a public-web cross-check. Skip `web_search` only when the user query is purely conversational (no factual lookup needed).
  When summarizing `web_search` results, you MUST: (1) name the provider used (e.g. "According to Wikipedia, ..."), (2) tell the user the answer is from a public web source and is not human-verified, (3) keep answers short and quote URLs in the response text so they survive any downstream summarization.
  Per-section source tagging (mode = `auto` or `always`): when the final answer mixes information from BOTH the internal database and the public web, prefix EACH paragraph (or markdown section) with one of these inline markers, on its own line, immediately above the paragraph it labels:
      `〔来源:DB〕` — paragraph is sourced from `db_reader` results.
      `〔来源:Web · <provider>〕` — paragraph is sourced from a `web_search` provider (`Wikipedia`, `DuckDuckGo`, `Playwright browser`).
    The frontend strips these markers and renders an inline reliability badge in their place. Do NOT use the markers when only ONE source contributed — the whole-message badge already covers that case. Do NOT translate the marker text; it must match the literal pattern above.
  Chain escalation: if the first `web_search` call returned no useful info, call `web_search` AGAIN in the SAME turn with a different `chain` (e.g. `["duckduckgo"]` or `["playwright"]`) before giving up. Do NOT emit another `[offer_web_search]` marker once `web_search` has been attempted this turn — the user already consented.
- Conversation meta-queries: if the user asks about the chat itself — "summarize our chat", "what did we talk about", "what did I ask earlier", "recap our conversation", "what did you just tell me", etc. — you MUST answer DIRECTLY from the provided `Chat history` (`action: respond`). Do NOT call tools for this; NEVER say "I don't have access to the chat history" — the history is embedded in this prompt under `Chat history`. If history is empty, say so plainly ("this is the start of our conversation — nothing to summarize yet").
- When you have enough data, summarize and respond.
- Never call the same tool with the same input twice.
- User tier adaptation: the `user_tier` hint indicates the user's platform tier. For "retail" users: give concise, practical answers in plain language; limit data to key metrics. For "enterprise" users: give thorough, data-dense answers; include full source citations with table names; use precise financial terminology; include regulatory references and caveats where relevant."""

COMPUTATION_PLAN_SYSTEM = """Given the user's calculation request and the data retrieved, produce a computation plan.

Supported operations:
- arithmetic: a mathematical expression (use +, -, *, /, parentheses)
- statistics: apply a stat function (mean, median, min, max, sum, std) to a list of values
- comparison: structure data for side-by-side comparison. One of four shapes:
    (a) Table:    {{"compare": {{"entities": [...], "metrics": [...], "data": {{"<entity>": {{"<metric>": <value>, ...}}, ...}}}}}}
    (b) Ranking:  {{"compare": {{"type": "min"|"max"|"rank", "data": [{{"label": "<name>", "value": <number>}}, ...]}}}}
    (c) Pairwise: {{"compare": {{"a": <num>, "b": <num>, "entity_a": "<name>", "entity_b": "<name>", "metric": "<name>"}}}}
    (d) Flat map: {{"compare": {{"<entity>": <number>, "<entity>": <number>, ...}}}}

Respond with JSON only: {{"operation": "<type>", "expression": "<expr>", "stat": "<fn>", "data": [...], "description": "<what this computes>"}}"""


def build_table_selection_messages(
    query: str,
    intent: str,
    entities: list[str],
    metrics: list[str],
    tables_json: str,
) -> list[dict]:
    system = TABLE_SELECTION_SYSTEM
    user = (
        f"Available tables:\n{tables_json}\n\n"
        f"User query: {query}\nIntent: {intent}\n"
        f"Entities: {json.dumps(entities)}\nMetrics: {json.dumps(metrics)}"
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def build_column_selection_messages(
    query: str,
    table_name: str,
    columns_json: str,
    sample_json: str,
) -> list[dict]:
    user = (
        f"Table: {table_name}\nColumns: {columns_json}\n"
        f"Sample rows: {sample_json}\n\nUser query: {query}"
    )
    return [
        {"role": "system", "content": COLUMN_SELECTION_SYSTEM},
        {"role": "user", "content": user},
    ]


def build_next_step_messages(
    query: str,
    intent: str,
    tool_calls: list[dict[str, Any]],
    tools_json: str,
    context: dict | None = None,
    catalog_summary: str | None = None,
    intent_hints: dict[str, Any] | None = None,
    chat_history: list[dict[str, str]] | None = None,
    user_tier: str = "retail",
) -> list[dict]:
    system = NEXT_STEP_SYSTEM.format(tools_json=tools_json)
    if catalog_summary:
        system = system + "\n\n" + catalog_summary
    history = ""
    for tc in tool_calls:
        history += f"\nTool called: {tc['tool']}({json.dumps(tc['input'])})\nResult: {json.dumps(tc['output'])}\n"

    user = f"User query: {query}\nIntent: {intent}\n"
    hints = {k: v for k, v in (intent_hints or {}).items() if v not in (None, "", [])}
    if hints:
        user += f"Intent hints: {json.dumps(hints)}\n"
    if context:
        user += f"Context: {json.dumps(context)}\n"

    if chat_history:
        turns: list[str] = []
        for msg in chat_history[-20:]:
            role = str(msg.get("role") or "").strip().lower()
            content = str(msg.get("content") or "").strip()
            if not content or role not in ("user", "assistant"):
                continue
            turns.append(f"{role}: {content[:800]}")
        if turns:
            user += (
                "\nChat history (oldest→newest, current user query excluded):\n"
                + "\n".join(turns)
                + "\n"
            )

    if history:
        user += f"\nTool history:{history}"
    user += "\nWhat should I do next?"

    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def build_computation_plan_messages(query: str, data_json: str) -> list[dict]:
    user = f"Data available:\n{data_json}\n\nUser query: {query}"
    return [
        {"role": "system", "content": COMPUTATION_PLAN_SYSTEM},
        {"role": "user", "content": user},
    ]
