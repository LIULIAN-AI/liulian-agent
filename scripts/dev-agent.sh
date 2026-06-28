#!/usr/bin/env bash
# dev-agent.sh — boot liulian-agent in dev on an NTFS / fuseblk working copy.
#
# Same NTFS-dead-venv pathology as dev-api.sh / W0-01: on this fuseblk mount the committed
# `.venv/bin/python` is a dead Windows reparse junction ("unsupported reparse tag 0xa000000c"),
# so `uvicorn` can't start. This recreates a working venv on an OFF-MOUNT ext4 store and serves.
#
# The agent runs OFFLINE by default (liulian-web uses it in demo mode); the LLM provider SDKs
# (openai / anthropic / google-generativeai) are optional extras — install one into $VENV to go
# live, e.g.  uv pip install --python "$VENV/bin/python" openai
#
# Idempotent: if the off-mount venv already imports the app, it skips straight to serving.
#
# Usage:
#   bash scripts/dev-agent.sh                 # serve on :8001 (the web's default agent URL)
#   PORT=8088 bash scripts/dev-agent.sh       # custom port
#   LIULIAN_AGENT_VENV=/path bash scripts/dev-agent.sh   # custom off-mount venv location
set -euo pipefail

HERE="$(cd "$(dirname "$0")/.." && pwd)"                       # repo root (scripts/..)
VENV="${LIULIAN_AGENT_VENV:-$HOME/.cache/liulian-agent/venv}"  # off the NTFS mount by default
PORT="${PORT:-8001}"                                           # liulian-web NEXT_PUBLIC_AGENT_URL -> :8001
PY="$VENV/bin/python"

command -v uv >/dev/null 2>&1 || { echo "[dev-agent] need 'uv' on PATH (https://docs.astral.sh/uv/)"; exit 1; }

if ! PYTHONPATH="$HERE" "$PY" -c "import main" >/dev/null 2>&1; then
  echo "[dev-agent] (re)building venv at $VENV  (the repo .venv is NTFS-dead on this mount)"
  uv venv --python 3.12 "$VENV"
  # The app's own deps only — LLM provider SDKs are optional extras (see the header note).
  uv pip install --python "$PY" \
    fastapi uvicorn httpx pyyaml pydantic jsonschema duckduckgo-search playwright
fi

echo "[dev-agent] serving main:app on http://127.0.0.1:$PORT  (offline / demo mode; Ctrl-C to stop)"
exec env PYTHONPATH="$HERE" "$VENV/bin/uvicorn" main:app --host 127.0.0.1 --port "$PORT" "$@"
