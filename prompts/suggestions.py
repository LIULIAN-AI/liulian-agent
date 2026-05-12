import json

SUGGESTIONS_SYSTEM = """Generate 3-5 follow-up questions the user might want to ask next, based on the conversation.

Rules:
- Each suggestion must be a complete, specific question (not vague like "Tell me more").
- Suggestions should be diverse: mix data lookups, comparisons, and analysis.
- If the conversation involved specific entities, reference them.
- Prefer continuity with conversation history and component context when available.
- Keep each suggestion under 15 words.

Respond with JSON only: {"suggestions": ["<question>", ...]}"""


def build_suggestions_messages(
    query: str, result_summary: str, entities: list[str], history_summary: str = "",
) -> list[dict]:
    user = (
        f"User query: {query}\n"
        f"Answer given: {result_summary}\n"
        f"Entities discussed: {json.dumps(entities)}"
    )
    if history_summary:
        user += f"\nConversation history summary: {history_summary}"
    return [{"role": "system", "content": SUGGESTIONS_SYSTEM}, {"role": "user", "content": user}]
