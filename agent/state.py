from dataclasses import dataclass, field
from typing import Any


@dataclass
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def accumulate(self, prompt: int, completion: int) -> None:
        self.prompt_tokens += prompt
        self.completion_tokens += completion


@dataclass
class ToolCallRecord:
    tool: str
    input: dict[str, Any]
    output: dict[str, Any]
    duration_ms: int
    timestamp: str


@dataclass
class AgentState:
    conversation_id: str
    user_query: str
    context: dict[str, Any] | None
    messages: list[dict[str, str]]
    tool_calls: list[ToolCallRecord] = field(default_factory=list)
    plan: list[str] | None = None
    result: str | None = None
    suggestions: list[str] = field(default_factory=list)
    status: str = "running"
    error: str | None = None
    intent_result: dict[str, Any] | None = None
    token_usage: TokenUsage = field(default_factory=TokenUsage)
    # Per-request override for the planner's web-search policy. Set from
    # the X-Online-Mode header. Recognised values: "ask" | "fallback" |
    # "always". When None, the planner falls back to AGENT_WEB_SEARCH_MODE
    # env var (legacy behaviour).
    online_mode: str | None = None
