#!/usr/bin/env bash
set -euo pipefail

# Cria o ambiente Python do MCP do Plane e registra o servidor no Claude ou no Codex, no
# escopo do usuário. Baixa pacotes: é chamado pelo install.sh, nunca pelos git hooks.

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SERVER_DIR="$REPO_DIR/mcp-servers/plane"
VENV_DIR="$SERVER_DIR/.venv"
TARGET="${1:-}"

case "$TARGET" in
  claude) SCOPE_ARGS=(-s user) ;;
  codex) SCOPE_ARGS=() ;;
  *)
    echo "Uso: install-plane-mcp.sh <claude|codex>" >&2
    exit 1
    ;;
esac

if ! command -v "$TARGET" >/dev/null; then
  echo "Comando $TARGET não encontrado; MCP do Plane não registrado nele." >&2
  exit 0
fi

# Recria o ambiente quando ausente ou quebrado (ex.: versão do Python desinstalada).
if ! "$VENV_DIR/bin/python" -c '' 2>/dev/null; then
  python3 -m venv --clear "$VENV_DIR"
fi
"$VENV_DIR/bin/python" -m pip install --quiet --disable-pip-version-check -e "$SERVER_DIR"

"$TARGET" mcp remove "${SCOPE_ARGS[@]}" plane >/dev/null 2>&1 || true
"$TARGET" mcp add "${SCOPE_ARGS[@]}" plane -- "$VENV_DIR/bin/python" -m plane_mcp

echo "MCP do Plane registrado no $TARGET."
