import json
from typing import Any

_SUMMARIZER_BASE = """Summarize the data results into a clear, concise answer for the user.

Rules:
- Reference specific data values with their source (table name, entity name).
- Never invent data that is not in the provided results.
- If data is missing or null, say so explicitly.
- For numbers, use appropriate formatting (commas, currency symbols, percentages).
- Keep the response under 200 words unless the data requires more.
- Conversation meta-queries: if the user is asking about the chat itself — "summarize our chat", "what did we talk about", "recap our conversation", "what did I ask earlier", etc. — ANSWER DIRECTLY from the provided `Chat history` block. The history is embedded in this prompt; NEVER say "I don't have access to the chat history". If the history is empty, say "This is the start of our conversation — nothing to summarize yet" and offer a next step."""

_TIER_SUFFIX = {
    "retail": """

User tier: RETAIL (individual user).
Style: friendly, concise, focus on practical takeaways. Use plain language. Highlight key conclusions first, then supporting data. Avoid jargon — if a financial term is unavoidable, add a brief parenthetical explanation.""",
    "enterprise": """

User tier: ENTERPRISE (professional/institutional user).
Style: precise, data-dense, analytical. Include full source citations with table names and row identifiers. Use standard financial terminology without simplification. When comparing entities, present structured tables. Include relevant caveats, confidence notes, and regulatory references (e.g., HKMA circular numbers) where applicable.""",
}


def _get_summarizer_system(user_tier: str = "retail") -> str:
    return _SUMMARIZER_BASE + _TIER_SUFFIX.get(user_tier, _TIER_SUFFIX["retail"])


def build_summarizer_messages(
    query: str,
    intent: str,
    tool_results: list[dict[str, Any]],
    context: dict | None = None,
    chat_history: list[dict[str, str]] | None = None,
    user_tier: str = "retail",
) -> list[dict]:
    user = f"User query: {query}\nIntent: {intent}\nTool results: {json.dumps(tool_results)}\n"
    if context:
        user += f"Component context: {json.dumps(context)}\n"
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
                "Chat history (oldest→newest, current user query excluded):\n"
                + "\n".join(turns)
                + "\n"
            )
    system = _get_summarizer_system(user_tier)
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
