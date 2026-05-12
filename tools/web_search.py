"""Free, keyless web search with a configurable provider chain.

Providers, in descending reliability:
  - ``wikipedia``  — REST API, no key, ideal for biographical and institutional
    background (tier: ``reference``).
  - ``duckduckgo`` — Instant Answer + HTML scrape, no key (tier: ``web``).
  - ``playwright`` — optional headless browser scrape (placeholder; returns
    ``unavailable`` unless playwright is installed at runtime).

Chain order is driven by ``AGENT_WEB_SEARCH_CHAIN`` (comma-separated). The
first provider that returns non-empty results wins; downstream providers are
not called. Every response includes ``provider_used``, ``chain_attempted``,
``reliability_tier`` and a ``sources`` list with URLs — the UI surfaces which
tool / website was actually used.
"""

from __future__ import annotations

import html
import os
import re
from datetime import datetime, timezone
from typing import Any

import httpx

DEFAULT_CHAIN = ("wikipedia", "duckduckgo", "playwright")
PROVIDER_TIER: dict[str, str] = {
    "wikipedia": "reference",
    "duckduckgo": "web",
    "playwright": "web",
}
PROVIDER_LABEL: dict[str, str] = {
    "wikipedia": "Wikipedia",
    "duckduckgo": "DuckDuckGo",
    "playwright": "Playwright browser scrape",
}


def _configured_chain() -> list[str]:
    raw = os.getenv("AGENT_WEB_SEARCH_CHAIN", "")
    if not raw.strip():
        return list(DEFAULT_CHAIN)
    parts = [p.strip().lower() for p in raw.split(",") if p.strip()]
    return [p for p in parts if p in PROVIDER_TIER] or list(DEFAULT_CHAIN)


def _now_iso() -> str:
    return datetime.now(tz=timezone.utc).isoformat(timespec="seconds")


def _strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text or "")
    return html.unescape(text).strip()


async def _search_wikipedia(query: str, limit: int) -> list[dict[str, Any]]:
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srlimit": str(max(1, min(limit, 5))),
        "format": "json",
        "utf8": "1",
    }
    async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
        resp = await client.get(url, params=params, headers={"User-Agent": "neobanker-agent/1.0"})
        resp.raise_for_status()
        hits = resp.json().get("query", {}).get("search", []) or []
    results = []
    for hit in hits:
        title = hit.get("title") or ""
        page_url = f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
        results.append(
            {
                "title": title,
                "url": page_url,
                "snippet": _strip_html(hit.get("snippet", "")),
            }
        )
    return results


async def _search_duckduckgo(query: str, limit: int) -> list[dict[str, Any]]:
    async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
        ia = await client.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": "1", "skip_disambig": "1"},
            headers={"User-Agent": "neobanker-agent/1.0"},
        )
        results: list[dict[str, Any]] = []
        try:
            data = ia.json()
        except Exception:
            data = {}
        abstract = (data.get("AbstractText") or "").strip()
        abstract_url = data.get("AbstractURL") or ""
        if abstract and abstract_url:
            results.append(
                {
                    "title": data.get("Heading") or query,
                    "url": abstract_url,
                    "snippet": abstract,
                }
            )
        for topic in (data.get("RelatedTopics") or [])[: max(0, limit - len(results))]:
            if isinstance(topic, dict) and topic.get("FirstURL"):
                results.append(
                    {
                        "title": _strip_html(topic.get("Text", ""))[:120],
                        "url": topic["FirstURL"],
                        "snippet": _strip_html(topic.get("Text", "")),
                    }
                )
        if results:
            return results[:limit]

        html_resp = await client.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query},
            headers={"User-Agent": "Mozilla/5.0 (compatible; neobanker-agent/1.0)"},
        )
        html_resp.raise_for_status()
        page = html_resp.text
    pattern = re.compile(
        r'<a[^>]*class="result__a"[^>]*href="(?P<url>[^"]+)"[^>]*>(?P<title>[^<]+)</a>'
        r'(?:.*?<a[^>]*class="result__snippet"[^>]*>(?P<snippet>.*?)</a>)?',
        re.DOTALL,
    )
    for match in pattern.finditer(page):
        if len(results) >= limit:
            break
        raw_url = match.group("url") or ""
        real_url = raw_url
        m2 = re.search(r"uddg=([^&]+)", raw_url)
        if m2:
            from urllib.parse import unquote

            real_url = unquote(m2.group(1))
        results.append(
            {
                "title": _strip_html(match.group("title")),
                "url": real_url,
                "snippet": _strip_html(match.group("snippet") or ""),
            }
        )
    return results


async def _search_playwright(query: str, limit: int) -> list[dict[str, Any]]:
    try:
        from playwright.async_api import async_playwright  # type: ignore
    except ImportError:
        return []
    from urllib.parse import quote_plus

    url = f"https://duckduckgo.com/?q={quote_plus(query)}&t=h_"
    results: list[dict[str, Any]] = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        try:
            page = await browser.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=10000)
            anchors = await page.query_selector_all('a[data-testid="result-title-a"]')
            for a in anchors[:limit]:
                href = await a.get_attribute("href") or ""
                title = (await a.inner_text()) or ""
                if href:
                    results.append({"title": title.strip(), "url": href, "snippet": ""})
        finally:
            await browser.close()
    return results


_PROVIDER_FNS = {
    "wikipedia": _search_wikipedia,
    "duckduckgo": _search_duckduckgo,
    "playwright": _search_playwright,
}


async def web_search(input_data: dict[str, Any]) -> dict[str, Any]:
    """Execute a keyless web search using the configured provider chain.

    Input:
      - ``query`` (str, required)
      - ``limit`` (int, optional, default 3, max 5)
      - ``chain`` (list[str], optional) — overrides env chain for this call;
        useful for admin/top-tier users forcing a specific provider.
    """
    query = (input_data.get("query") or "").strip()
    if not query:
        return {
            "error": "query is required",
            "provider_used": None,
            "chain_attempted": [],
            "sources": [],
            "results": [],
            "reliability_tier": "web",
        }
    limit = int(input_data.get("limit") or 3)
    limit = max(1, min(limit, 5))
    chain_override = input_data.get("chain")
    chain = (
        [c.lower() for c in chain_override if c in PROVIDER_TIER]
        if isinstance(chain_override, list)
        else _configured_chain()
    )

    attempted: list[dict[str, Any]] = []
    for provider in chain:
        fn = _PROVIDER_FNS.get(provider)
        if fn is None:
            continue
        try:
            results = await fn(query, limit)
            attempted.append({"provider": provider, "ok": True, "count": len(results)})
            if results:
                sources = [
                    {
                        "title": r.get("title", ""),
                        "url": r.get("url", ""),
                        "provider": provider,
                    }
                    for r in results
                    if r.get("url")
                ]
                return {
                    "query": query,
                    "provider_used": provider,
                    "provider_label": PROVIDER_LABEL[provider],
                    "chain_attempted": attempted,
                    "reliability_tier": PROVIDER_TIER[provider],
                    "retrieved_at": _now_iso(),
                    "results": results,
                    "sources": sources,
                    "caveat": (
                        "Results are from public web sources and have not been "
                        "human-verified. Treat with caution."
                    ),
                }
        except Exception as exc:
            attempted.append({"provider": provider, "ok": False, "error": str(exc)[:200]})
            continue
    return {
        "query": query,
        "provider_used": None,
        "provider_label": None,
        "chain_attempted": attempted,
        "reliability_tier": "web",
        "retrieved_at": _now_iso(),
        "results": [],
        "sources": [],
        "caveat": "No web provider returned results. Tell the user you could not find an answer online.",
    }
