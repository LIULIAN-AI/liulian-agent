"""Unified reliability envelope for every agent response.

Exports a single 5-tier enum and a ``synthesize_reliability`` helper that
collapses a conversation's tool-call history plus any inline source URLs into
a ``{tier, sources, provider_used}`` dict the UI can render as a badge +
tooltip.

Tiers (strongest to weakest):
  - ``verified``     — human-verified rows, HKMA filings, official regulator data
  - ``official``     — bank-published sources (annual reports, press releases)
  - ``reference``    — curated reference works (Wikipedia, major news wires)
  - ``web``          — general web-scrape results
  - ``ai_generated`` — LLM output or ai-generated dataset rows with no external citation
"""

from __future__ import annotations

from typing import Any

TIER_VERIFIED = "verified"
TIER_OFFICIAL = "official"
TIER_REFERENCE = "reference"
TIER_WEB = "web"
TIER_AI = "ai_generated"

TIER_ORDER = [TIER_VERIFIED, TIER_OFFICIAL, TIER_REFERENCE, TIER_WEB, TIER_AI]
_TIER_RANK = {t: i for i, t in enumerate(TIER_ORDER)}

AI_GENERATED_TABLES = {"cross_border_attributes"}

DOMAIN_TIERS: dict[str, str] = {
    "hkma.gov.hk": TIER_VERIFIED,
    "sec.gov": TIER_VERIFIED,
    "sfc.hk": TIER_VERIFIED,
    "bis.org": TIER_VERIFIED,
    "reuters.com": TIER_REFERENCE,
    "bloomberg.com": TIER_REFERENCE,
    "ft.com": TIER_REFERENCE,
    "wsj.com": TIER_REFERENCE,
    "en.wikipedia.org": TIER_REFERENCE,
    "wikipedia.org": TIER_REFERENCE,
}


def weakest(tiers: list[str]) -> str:
    """Return the weakest (highest-rank) tier in a list. Empty -> ai_generated."""
    if not tiers:
        return TIER_AI
    return max(tiers, key=lambda t: _TIER_RANK.get(t, len(TIER_ORDER)))


def _host(url: str) -> str:
    from urllib.parse import urlparse

    try:
        return (urlparse(url).hostname or "").lower().lstrip("www.")
    except Exception:
        return ""


def _tier_for_url(url: str) -> str:
    host = _host(url)
    if not host:
        return TIER_WEB
    for domain, tier in DOMAIN_TIERS.items():
        if host == domain or host.endswith("." + domain):
            return tier
    return TIER_WEB


def _table_tier(table: str) -> str:
    if not table:
        return TIER_AI
    return TIER_AI if table in AI_GENERATED_TABLES else TIER_OFFICIAL


def synthesize_reliability(
    tool_calls: list[Any],
    *,
    context_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the reliability envelope for a completed response from its tool history.

    ``context_data`` is the frontend-injected snapshot (if any). When an answer
    is produced purely from that snapshot (i.e. no tool calls), we mark the
    reply as ``verified`` — the injected payload is a curated view of our
    internal database surfaced in the product UI.
    """
    tiers: list[str] = []
    sources: list[dict[str, str]] = []
    provider_used: str | None = None

    for tc in tool_calls:
        tool = getattr(tc, "tool", None) or (tc.get("tool") if isinstance(tc, dict) else None)
        tc_input = (
            getattr(tc, "input", None) or (tc.get("input") if isinstance(tc, dict) else {}) or {}
        )
        tc_output = (
            getattr(tc, "output", None) or (tc.get("output") if isinstance(tc, dict) else {}) or {}
        )

        if tool == "db_reader" and tc_input.get("action") == "query":
            table = tc_input.get("table", "")
            tier = _table_tier(table)
            tiers.append(tier)
            sources.append(
                {
                    "title": f"Internal database — {table}" if table else "Internal database",
                    "url": "",
                    "provider": "database",
                    "tier": tier,
                }
            )
        elif tool == "bank_matcher":
            tiers.append(TIER_AI)
            sources.append(
                {
                    "title": "bank_matcher (ai-ranked suggestions)",
                    "url": "",
                    "provider": "bank_matcher",
                    "tier": TIER_AI,
                }
            )
        elif tool == "calculator":
            continue
        elif tool == "web_search":
            tier = tc_output.get("reliability_tier") or TIER_WEB
            provider_used = tc_output.get("provider_used") or provider_used
            for s in tc_output.get("sources", []) or []:
                url = s.get("url", "")
                url_tier = _tier_for_url(url) if url else tier
                effective_tier = (
                    url_tier if _TIER_RANK.get(url_tier, 99) < _TIER_RANK.get(tier, 99) else tier
                )
                tiers.append(effective_tier)
                sources.append(
                    {
                        "title": s.get("title", ""),
                        "url": url,
                        "provider": s.get("provider") or tc_output.get("provider_used") or "",
                        "tier": effective_tier,
                    }
                )

    if not tiers:
        if context_data:
            component = str(context_data.get("component") or "frontend card")
            bank = (
                context_data.get("bankName")
                or context_data.get("bank_name")
                or context_data.get("entity")
                or ""
            )
            title = f"Frontend context — {component}"
            if bank:
                title = f"{title} ({bank})"
            tiers = [TIER_VERIFIED]
            sources.append(
                {
                    "title": title,
                    "url": "",
                    "provider": "frontend_context",
                    "tier": TIER_VERIFIED,
                }
            )
        else:
            tiers = [TIER_AI]
    return {
        "tier": weakest(tiers),
        "sources": sources,
        "provider_used": provider_used,
    }
