from __future__ import annotations

from llm.config import load_config


def test_load_config_supports_fallback_models_and_gemini_api_key(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-secret")
    monkeypatch.setenv("AGENT_INTERNAL_KEY", "internal-secret")

    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
agent:
  max_tool_calls: 10
  max_query_rows: 200
  timeout_seconds: 120

llm:
  provider: "gemini"
  model: "gemini-2.5-pro"
  fallback_models:
    - "gemini-2.5-flash"
    - "gemini-2.5-flash-lite"
  base_url: "https://generativelanguage.googleapis.com/v1beta"
  api_key: "${GEMINI_API_KEY}"
  temperature: 0.0
  max_tokens: 2048
  timeout_seconds: 60

spring_boot:
  base_url: "http://localhost:8080"
  internal_api_key: "${AGENT_INTERNAL_KEY}"
""".strip(),
        encoding="utf-8",
    )

    config = load_config(config_file)

    assert config.llm.provider == "gemini"
    assert config.llm.model == "gemini-2.5-pro"
    assert config.llm.fallback_models == ["gemini-2.5-flash", "gemini-2.5-flash-lite"]
    assert config.llm.api_key == "gemini-secret"
    assert config.spring_boot.internal_api_key == "internal-secret"


def test_load_config_reads_keys_from_dotenv_file(tmp_path, monkeypatch):
    monkeypatch.delenv("ZHIPUAI_API_KEY", raising=False)
    monkeypatch.delenv("AGENT_INTERNAL_KEY", raising=False)

    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
agent:
  max_tool_calls: 10
  max_query_rows: 200
  timeout_seconds: 120

llm:
  provider: "glm"
  model: "glm-4.7-flashx"
  fallback_models:
    - "glm-4.7-flash"
  base_url: "https://open.bigmodel.cn/api/paas/v4"
  api_key: "${ZHIPUAI_API_KEY}"
  temperature: 0.0
  max_tokens: 2048
  timeout_seconds: 60

spring_boot:
  base_url: "http://localhost:8080"
  internal_api_key: "${AGENT_INTERNAL_KEY}"
""".strip(),
        encoding="utf-8",
    )
    (tmp_path / ".env").write_text(
        "ZHIPUAI_API_KEY=dotenv-zhipu\nAGENT_INTERNAL_KEY=dotenv-internal\n",
        encoding="utf-8",
    )

    config = load_config(config_file)

    assert config.llm.api_key == "dotenv-zhipu"
    assert config.spring_boot.internal_api_key == "dotenv-internal"


def test_load_config_supports_glm_alias_key(monkeypatch, tmp_path):
    monkeypatch.delenv("ZHIPUAI_API_KEY", raising=False)
    monkeypatch.setenv("GLM_API_KEY", "glm-alias-secret")
    monkeypatch.setenv("AGENT_INTERNAL_KEY", "internal-secret")

    config_file = tmp_path / "config.yaml"
    config_file.write_text(
        """
agent:
  max_tool_calls: 10
  max_query_rows: 200
  timeout_seconds: 120

llm:
  provider: "glm"
  model: "glm-4.7-flashx"
  fallback_models:
    - "glm-4.7-flash"
  base_url: "https://open.bigmodel.cn/api/paas/v4"
  api_key: "${ZHIPUAI_API_KEY}"
  temperature: 0.0
  max_tokens: 2048
  timeout_seconds: 60

spring_boot:
  base_url: "http://localhost:8080"
  internal_api_key: "${AGENT_INTERNAL_KEY}"
""".strip(),
        encoding="utf-8",
    )

    config = load_config(config_file)
    assert config.llm.api_key == "glm-alias-secret"
