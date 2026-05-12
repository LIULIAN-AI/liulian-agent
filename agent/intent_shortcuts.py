"""Regex-based shortcuts for trivial intents (greetings, thanks, capabilities).

Short-circuits the agent loop before any LLM call. Only match conservative,
unambiguous inputs — anything questionable should fall through to the full
intent classifier.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ShortcutResult:
    reply: str
    suggestions: list[str] = field(default_factory=list)
    kind: str = "generic"


_DEFAULT_SUGGESTIONS: tuple[str, ...] = (
    "Compare two banks on market cap.",
    "Who is the CEO of this bank?",
    "What are this bank's main products?",
)


_GREETING_PATTERN = re.compile(
    r"^(?:hi|hello|hey|yo|hiya|howdy|你好|您好|嗨|哈喽|哈啰|早上好|早安|"
    r"下午好|晚上好|晚安|在吗|在不在|在么)[\s!?。.，,]*$",
    flags=re.IGNORECASE,
)

_GREETING_WITH_TAIL_PATTERN = re.compile(
    r"^(?:hi|hello|hey)\b[\s,!]*(?:there|agent|bot|friend|everyone|all)?[\s!?。.，,]*$",
    flags=re.IGNORECASE,
)

_THANKS_PATTERN = re.compile(
    r"^(?:thanks|thank you|thx|ty|cheers|谢谢|谢了|多谢|感谢|辛苦了)[\s!?。.，,]*$",
    flags=re.IGNORECASE,
)

_CAPABILITIES_PATTERN = re.compile(
    r"^(?:what can you do|what do you do|help|how can you help|你能做什么|"
    r"你会做什么|你可以做什么|帮助|介绍一下你自己|你是谁|who are you)[\s!?。.，,]*$",
    flags=re.IGNORECASE,
)


def detect_shortcut_intent(query: str) -> ShortcutResult | None:
    """Return a canned response for trivial queries, or None to fall through."""
    if not query:
        return None
    normalized = query.strip()
    if not normalized:
        return None

    if _GREETING_PATTERN.match(normalized) or _GREETING_WITH_TAIL_PATTERN.match(normalized):
        return ShortcutResult(
            reply=(
                "你好！我是 Neobanker 助手，可以帮你查询银行资料、产品、财务数据、"
                "管理层信息与近期新闻。直接问我即可。"
            ),
            suggestions=list(_DEFAULT_SUGGESTIONS),
            kind="greeting",
        )

    if _THANKS_PATTERN.match(normalized):
        return ShortcutResult(
            reply="不客气！如果还想了解其他银行或指标，随时问我。",
            suggestions=list(_DEFAULT_SUGGESTIONS),
            kind="thanks",
        )

    if _CAPABILITIES_PATTERN.match(normalized):
        return ShortcutResult(
            reply=(
                "我可以帮你做这些：\n"
                "- 查询银行基础资料、产品、股东、管理层\n"
                "- 对比不同银行的财务指标（收入、资产、存款等）\n"
                "- 解读最新行业新闻\n"
                "直接提问即可，比如：Compare ZA Bank and Mox on revenue."
            ),
            suggestions=list(_DEFAULT_SUGGESTIONS),
            kind="capabilities",
        )

    return None
