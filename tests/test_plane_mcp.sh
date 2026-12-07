#!/usr/bin/env bash
set -euo pipefail

# Roda os testes do MCP do Plane no ambiente dele.
server_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../mcp-servers/plane" && pwd)"
venv_python="$server_dir/.venv/bin/python"

if ! "$venv_python" -c 'import mcp, pytest' 2>/dev/null; then
  printf 'ambiente de teste ausente. Rode:\n  python3 -m venv %s/.venv && %s -m pip install -e "%s[dev]"\n' \
    "$server_dir" "$venv_python" "$server_dir" >&2
  exit 1
fi

cd "$server_dir"
"$venv_python" -m pytest -q
