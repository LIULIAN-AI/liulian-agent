import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class ProviderSpec:
    name: str
    models: list[str]
    base_url: str | None = None
    api_key: str | None = None
    timeout_seconds: int | None = None
    extra: dict[str, str] = field(default_factory=dict)


@dataclass
class LLMConfig:
    provider: str
    model: str
    fallback_models: list[str]
    base_url: str
    api_key: str | None
    temperature: float
    max_tokens: int
    timeout_seconds: int
    chains: dict[str, list[ProviderSpec]] = field(default_factory=dict)
    default_region: str = ""


@dataclass
class AgentConfig:
    max_tool_calls: int
    max_query_rows: int
    timeout_seconds: int


@dataclass
class SpringBootConfig:
    base_url: str
    internal_api_key: str


@dataclass
class PresentationConfig:
    passkey_env: str = "NEOBANKER_PRESENTATION_KEY"


@dataclass
class AppConfig:
    agent: AgentConfig
    llm: LLMConfig
    spring_boot: SpringBootConfig
    presentation: PresentationConfig


_ENV_ALIAS_FALLBACKS: dict[str, tuple[str, ...]] = {
    "ZHIPUAI_API_KEY": ("GLM_API_KEY",),
    "GEMINI_API_KEY": ("GOOGLE_API_KEY",),
}


def _load_dotenv_values(dotenv_path: Path) -> dict[str, str]:
    if not dotenv_path.exists():
        return {}

    values: dict[str, str] = {}
    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, raw_value = line.split("=", 1)
        key = key.strip()
        if not key:
            continue
        value = raw_value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[key] = value
    return values


def _resolve_env_vars(value: str | None, env_lookup: dict[str, str]) -> str | None:
    if value is None:
        return None
    if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
        env_var = value[2:-1]
        resolved = env_lookup.get(env_var, "")
        if resolved:
            return resolved
        for alias in _ENV_ALIAS_FALLBACKS.get(env_var, ()):
            alias_value = env_lookup.get(alias, "")
            if alias_value:
                return alias_value
        return ""
    return value


def _parse_chains(
    raw: object,
    env_lookup: dict[str, str],
) -> dict[str, list[ProviderSpec]]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError("llm.chains must be a mapping of region -> provider list")

    chains: dict[str, list[ProviderSpec]] = {}
    for region_raw, provider_list in raw.items():
        region = str(region_raw).strip().upper()
        if not region:
            raise ValueError("llm.chains region key cannot be empty")
        if not isinstance(provider_list, list) or not provider_list:
            raise ValueError(f"llm.chains[{region}] must be a non-empty list of provider entries")
        specs: list[ProviderSpec] = []
        for entry in provider_list:
            if not isinstance(entry, dict):
                raise ValueError(
                    f"llm.chains[{region}] entries must be mappings with at least 'name' and 'models'"
                )
            name = str(entry.get("name", "")).strip().lower()
            if not name:
                raise ValueError(f"llm.chains[{region}] entry missing 'name'")
            models_raw = entry.get("models", [])
            if not isinstance(models_raw, list) or not models_raw:
                raise ValueError(f"llm.chains[{region}][{name}].models must be a non-empty list")
            models = [str(m).strip() for m in models_raw if str(m).strip()]
            if not models:
                raise ValueError(
                    f"llm.chains[{region}][{name}].models produced no valid model names"
                )
            base_url_raw = entry.get("base_url")
            base_url = (
                _resolve_env_vars(base_url_raw, env_lookup)
                if isinstance(base_url_raw, str)
                else None
            )
            api_key_raw = entry.get("api_key")
            api_key = (
                _resolve_env_vars(api_key_raw, env_lookup) if isinstance(api_key_raw, str) else None
            )
            timeout_raw = entry.get("timeout_seconds")
            timeout_seconds = int(timeout_raw) if isinstance(timeout_raw, (int, float)) else None
            extra_raw = entry.get("extra", {})
            if extra_raw and not isinstance(extra_raw, dict):
                raise ValueError(
                    f"llm.chains[{region}][{name}].extra must be a mapping if provided"
                )
            extra = {
                str(k): str(_resolve_env_vars(v, env_lookup) if isinstance(v, str) else v)
                for k, v in (extra_raw or {}).items()
            }
            specs.append(
                ProviderSpec(
                    name=name,
                    models=models,
                    base_url=base_url or None,
                    api_key=api_key or None,
                    timeout_seconds=timeout_seconds,
                    extra=extra,
                )
            )
        chains[region] = specs
    return chains


def load_config(config_path: str | Path | None = None) -> AppConfig:
    if config_path is None:
        config_path = Path(__file__).parent.parent / "config.yaml"
    config_path = Path(config_path)
    env_lookup = _load_dotenv_values(config_path.parent / ".env")
    env_lookup.update(os.environ)

    with open(config_path) as f:
        raw = yaml.safe_load(f)

    llm_raw = raw["llm"]
    fallback_models = llm_raw.get("fallback_models", [])
    if not isinstance(fallback_models, list):
        raise ValueError("llm.fallback_models must be a list of model names")
    chains = _parse_chains(llm_raw.get("chains"), env_lookup)
    default_region = str(llm_raw.get("default_region", "")).strip().upper()
    presentation_raw = raw.get("presentation", {})
    return AppConfig(
        agent=AgentConfig(
            max_tool_calls=raw["agent"]["max_tool_calls"],
            max_query_rows=raw["agent"]["max_query_rows"],
            timeout_seconds=raw["agent"]["timeout_seconds"],
        ),
        llm=LLMConfig(
            provider=llm_raw["provider"],
            model=llm_raw["model"],
            fallback_models=[str(model) for model in fallback_models if str(model).strip()],
            base_url=llm_raw["base_url"],
            api_key=_resolve_env_vars(llm_raw.get("api_key"), env_lookup),
            temperature=llm_raw["temperature"],
            max_tokens=llm_raw["max_tokens"],
            timeout_seconds=llm_raw["timeout_seconds"],
            chains=chains,
            default_region=default_region,
        ),
        spring_boot=SpringBootConfig(
            base_url=raw["spring_boot"]["base_url"],
            internal_api_key=_resolve_env_vars(raw["spring_boot"]["internal_api_key"], env_lookup),
        ),
        presentation=PresentationConfig(
            passkey_env=presentation_raw.get("passkey_env") or "NEOBANKER_PRESENTATION_KEY",
        ),
    )
