import os
from pathlib import Path
from unittest.mock import patch

from telemetry.session_logger import SessionLogger


def test_from_env_defaults_to_logs_sessions_directory():
    with patch.dict(os.environ, {}, clear=True):
        logger = SessionLogger.from_env()

    assert logger._directory == Path("logs/sessions")


def test_from_env_uses_legacy_path_parent_when_dir_is_unset():
    with patch.dict(
        os.environ,
        {"AGENT_SESSION_LOG_PATH": "logs/legacy/agent-session-events.jsonl"},
        clear=True,
    ):
        logger = SessionLogger.from_env()

    assert logger._directory == Path("logs/legacy")


def test_from_env_prefers_dir_over_legacy_path():
    with patch.dict(
        os.environ,
        {
            "AGENT_SESSION_LOG_DIR": "logs/custom-sessions",
            "AGENT_SESSION_LOG_PATH": "logs/legacy/agent-session-events.jsonl",
        },
        clear=True,
    ):
        logger = SessionLogger.from_env()

    assert logger._directory == Path("logs/custom-sessions")
