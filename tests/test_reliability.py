from agent.reliability import (
    TIER_AI,
    TIER_OFFICIAL,
    TIER_REFERENCE,
    TIER_VERIFIED,
    TIER_WEB,
    synthesize_reliability,
    weakest,
)
from agent.state import ToolCallRecord


def _tc(tool, inp, out):
    return ToolCallRecord(tool=tool, input=inp, output=out, duration_ms=0, timestamp="t")


def test_weakest_returns_ai_for_empty():
    assert weakest([]) == TIER_AI


def test_weakest_picks_highest_rank():
    assert weakest([TIER_VERIFIED, TIER_WEB, TIER_REFERENCE]) == TIER_WEB
    assert weakest([TIER_VERIFIED, TIER_OFFICIAL]) == TIER_OFFICIAL


def test_synthesize_empty_is_ai_generated():
    r = synthesize_reliability([])
    assert r["tier"] == TIER_AI
    assert r["sources"] == []
    assert r["provider_used"] is None


def test_synthesize_db_query_on_curated_table_is_official():
    tc = _tc("db_reader", {"action": "query", "table": "500financials+4market"}, {})
    r = synthesize_reliability([tc])
    assert r["tier"] == TIER_OFFICIAL
    assert r["sources"][0]["provider"] == "database"


def test_synthesize_db_query_on_ai_table_is_ai_generated():
    tc = _tc("db_reader", {"action": "query", "table": "cross_border_attributes"}, {})
    r = synthesize_reliability([tc])
    assert r["tier"] == TIER_AI


def test_synthesize_bank_matcher_is_ai_generated():
    tc = _tc("bank_matcher", {}, {"matches": []})
    r = synthesize_reliability([tc])
    assert r["tier"] == TIER_AI


def test_synthesize_web_search_wikipedia_is_reference():
    tc = _tc(
        "web_search",
        {"query": "x"},
        {
            "provider_used": "wikipedia",
            "reliability_tier": "reference",
            "sources": [
                {
                    "title": "ZA Bank",
                    "url": "https://en.wikipedia.org/wiki/ZA_Bank",
                    "provider": "wikipedia",
                },
            ],
        },
    )
    r = synthesize_reliability([tc])
    assert r["tier"] == TIER_REFERENCE
    assert r["provider_used"] == "wikipedia"
    assert r["sources"][0]["url"].startswith("https://en.wikipedia.org")


def test_synthesize_web_search_hkma_url_promotes_to_verified():
    tc = _tc(
        "web_search",
        {"query": "x"},
        {
            "provider_used": "duckduckgo",
            "reliability_tier": "web",
            "sources": [
                {
                    "title": "HKMA press release",
                    "url": "https://www.hkma.gov.hk/eng/foo",
                    "provider": "duckduckgo",
                },
            ],
        },
    )
    r = synthesize_reliability([tc])
    assert r["sources"][0]["tier"] == TIER_VERIFIED
    assert r["tier"] == TIER_VERIFIED


def test_synthesize_empty_with_context_is_verified():
    """No tool calls + injected frontend context -> verified snapshot of internal DB."""
    ctx = {"component": "establishment", "bankName": "ZA Bank", "founder": "ZA Group"}
    r = synthesize_reliability([], context_data=ctx)
    assert r["tier"] == TIER_VERIFIED
    assert len(r["sources"]) == 1
    src = r["sources"][0]
    assert src["tier"] == TIER_VERIFIED
    assert src["provider"] == "frontend_context"
    assert "establishment" in src["title"]
    assert "ZA Bank" in src["title"]


def test_synthesize_tool_calls_with_context_ignore_context_source():
    """When tool calls exist, context is not added as a separate source."""
    tc = _tc("db_reader", {"action": "query", "table": "management"}, {})
    r = synthesize_reliability([tc], context_data={"component": "card"})
    assert r["tier"] == TIER_OFFICIAL
    assert all(s["provider"] != "frontend_context" for s in r["sources"])


def test_synthesize_mixed_tool_calls_takes_weakest():
    """Curated DB + web_search (web tier) -> overall tier is web (weakest)."""
    db = _tc("db_reader", {"action": "query", "table": "500financials+4market"}, {})
    web = _tc(
        "web_search",
        {"query": "x"},
        {
            "provider_used": "duckduckgo",
            "reliability_tier": "web",
            "sources": [
                {
                    "title": "Blog",
                    "url": "https://randomblog.example/post",
                    "provider": "duckduckgo",
                }
            ],
        },
    )
    r = synthesize_reliability([db, web])
    assert r["tier"] == TIER_WEB
