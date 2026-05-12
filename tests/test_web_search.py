from tools.web_search import web_search, _configured_chain


async def test_web_search_rejects_empty_query():
    result = await web_search({"query": "   "})
    assert result["provider_used"] is None
    assert result["results"] == []
    assert result["error"] == "query is required"


def test_configured_chain_defaults(monkeypatch):
    monkeypatch.delenv("AGENT_WEB_SEARCH_CHAIN", raising=False)
    assert _configured_chain() == ["wikipedia", "duckduckgo", "playwright"]


def test_configured_chain_honors_env(monkeypatch):
    monkeypatch.setenv("AGENT_WEB_SEARCH_CHAIN", "duckduckgo , wikipedia")
    assert _configured_chain() == ["duckduckgo", "wikipedia"]


def test_configured_chain_drops_unknown(monkeypatch):
    monkeypatch.setenv("AGENT_WEB_SEARCH_CHAIN", "bing,wikipedia")
    assert _configured_chain() == ["wikipedia"]


def test_configured_chain_falls_back_when_all_unknown(monkeypatch):
    monkeypatch.setenv("AGENT_WEB_SEARCH_CHAIN", "bing,google")
    assert _configured_chain() == ["wikipedia", "duckduckgo", "playwright"]


async def test_web_search_override_chain_via_input(monkeypatch):
    """A caller can override the chain per-call (admin/top-tier use case)."""
    from tools import web_search as mod

    calls: list[str] = []

    async def fake_wiki(query, limit):
        calls.append("wikipedia")
        return [{"title": "x", "url": "https://en.wikipedia.org/wiki/X", "snippet": "s"}]

    async def fake_ddg(query, limit):
        calls.append("duckduckgo")
        return []

    monkeypatch.setitem(mod._PROVIDER_FNS, "wikipedia", fake_wiki)
    monkeypatch.setitem(mod._PROVIDER_FNS, "duckduckgo", fake_ddg)

    result = await web_search({"query": "test", "chain": ["duckduckgo", "wikipedia"], "limit": 1})
    assert calls == ["duckduckgo", "wikipedia"]
    assert result["provider_used"] == "wikipedia"
    assert result["reliability_tier"] == "reference"
    assert result["sources"][0]["provider"] == "wikipedia"


async def test_web_search_all_providers_empty(monkeypatch):
    from tools import web_search as mod

    async def empty(query, limit):
        return []

    monkeypatch.setitem(mod._PROVIDER_FNS, "wikipedia", empty)
    monkeypatch.setitem(mod._PROVIDER_FNS, "duckduckgo", empty)
    monkeypatch.setitem(mod._PROVIDER_FNS, "playwright", empty)

    result = await web_search({"query": "nonsense xyzzy plugh"})
    assert result["provider_used"] is None
    assert result["results"] == []
    assert "could not find" in result["caveat"].lower()
