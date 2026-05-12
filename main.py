from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

from agent.catalog_cache import CatalogCache
from agent.conversation_cache import ConversationMemory
from agent.provider_registry import ProviderRegistry, build_provider_registry
from llm.config import AppConfig, load_config
from datasource.client import DataSourceClient
from routers.chat import router as chat_router
from routers.settings import router as settings_router

_provider: Any = None
_ds_client: DataSourceClient | None = None
_demo_matcher: Any = None
_provider_registry: ProviderRegistry | None = None
_presentation_key: str | None = None
_app_config: AppConfig | None = None
_conversation_memory: ConversationMemory | None = None
_catalog_cache: CatalogCache | None = None
_default_cors_origins = ["http://localhost:3000", "http://localhost:8080"]


def _get_cors_allowed_origins() -> list[str]:
    raw_origins = os.getenv("AGENT_CORS_ALLOWED_ORIGINS")
    if not raw_origins:
        return _default_cors_origins

    origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
    return origins or _default_cors_origins


def _load_demo_matcher() -> Any:
    from agent.demo_scenarios import DemoScenarioMatcher

    fixtures_dir = Path(__file__).parent / "fixtures"
    scenarios_path = fixtures_dir / "demo_scenarios.json"
    bank_data_path = fixtures_dir / "demo_bank_data.json"

    if not scenarios_path.exists():
        return None

    return DemoScenarioMatcher.from_file(
        scenarios_path,
        bank_data_path=bank_data_path if bank_data_path.exists() else None,
    )


def get_provider() -> Any:
    if _provider_registry is not None:
        return _provider_registry.get_active_provider()
    return _provider


def get_ds_client() -> DataSourceClient:
    return _ds_client


def get_provider_registry() -> ProviderRegistry | None:
    return _provider_registry


def get_presentation_key() -> str | None:
    return _presentation_key


def get_app_config() -> AppConfig | None:
    return _app_config


def get_conversation_memory() -> ConversationMemory | None:
    return _conversation_memory


def get_catalog_cache() -> CatalogCache | None:
    return _catalog_cache


def get_demo_matcher() -> Any:
    global _demo_matcher
    if _demo_matcher is None:
        _demo_matcher = _load_demo_matcher()
    return _demo_matcher


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _provider, _ds_client, _demo_matcher, _provider_registry, _presentation_key
    global _app_config, _conversation_memory, _catalog_cache
    config = load_config()
    _app_config = config

    _provider_registry = build_provider_registry(config)
    _provider = _provider_registry.get_active_provider()
    _presentation_key = os.getenv(config.presentation.passkey_env)

    _ds_client = DataSourceClient(
        base_url=config.spring_boot.base_url,
        api_key=config.spring_boot.internal_api_key,
    )

    _demo_matcher = _load_demo_matcher()

    ttl_raw = os.getenv("AGENT_CONVERSATION_CACHE_TTL_SECONDS", "600")
    try:
        ttl_seconds = max(1.0, float(ttl_raw))
    except ValueError:
        ttl_seconds = 600.0
    _conversation_memory = ConversationMemory(ttl_seconds=ttl_seconds)

    if os.getenv("AGENT_CATALOG_CACHE_DISABLED", "").strip().lower() not in {"1", "true", "yes"}:
        _catalog_cache = CatalogCache()
        try:
            await _catalog_cache.refresh(_ds_client)
        except Exception:
            pass

    yield

    if _ds_client is not None:
        await _ds_client.close()
    _provider = None
    _ds_client = None
    _demo_matcher = None
    _provider_registry = None
    _presentation_key = None
    _app_config = None
    _conversation_memory = None
    _catalog_cache = None


def _swagger_enabled() -> bool:
    raw = os.getenv("AGENT_ENABLE_SWAGGER", "true").strip().lower()
    return raw in {"1", "true", "yes", "on"}


_docs_url = "/docs" if _swagger_enabled() else None
_redoc_url = "/redoc" if _swagger_enabled() else None
_openapi_url = "/openapi.json" if _swagger_enabled() else None

app = FastAPI(
    title="Neobanker Agent",
    version="0.1.0",
    description=(
        "Neobanker Agent API — chat, settings, audit logs.\n\n"
        "Tier-aware: pass `X-User-Tier: retail|enterprise` to differentiate response style."
    ),
    lifespan=lifespan,
    docs_url=_docs_url,
    redoc_url=_redoc_url,
    openapi_url=_openapi_url,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_get_cors_allowed_origins(),
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(chat_router)
app.include_router(settings_router)


@app.get(
    "/health",
    summary="Health check",
    description="Returns service status, version, active LLM provider, and data source mode.",
    tags=["system"],
)
async def health():
    provider = get_provider()
    ds_client = get_ds_client()
    data_source_mode = (
        ds_client.mode
        if ds_client is not None
        else os.getenv("AGENT_DATA_SOURCE_MODE", "csv").strip().lower() or "csv"
    )
    return {
        "status": "ok",
        "version": app.version,
        "llm_provider": type(provider).__name__ if provider else "none",
        "data_source_mode": data_source_mode,
    }


@app.get(
    "/",
    response_class=HTMLResponse,
    summary="Welcome page",
    description="HTML landing page confirming the agent server is reachable.",
    tags=["system"],
)
async def welcome():
    return HTMLResponse(
        f"""
                <html>
                    <head>
                        <meta charset="utf-8" />
                        <title>Neobanker Agent</title>
                    </head>
                    <body style="font-family:system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial; padding:2rem;">
                        <h1>Neobanker Agent</h1>
                        <p>Welcome — the agent HTTP server is running.</p>
                        <p>Version: {app.version}</p>
                        <p>Try the health endpoint: <a href="/health">/health</a></p>
                    </body>
                </html>
                """
    )
