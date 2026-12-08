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
  codex) SCOPE_ARGS=() ;;  # no bash 3.2 do macOS, lista vazia exige ${SCOPE_ARGS[@]+...} com set -u
  *)
    echo "Uso: install-plane-mcp.sh <claude|codex>" >&2
    exit 1
    ;;
esac

if ! command -v "$TARGET" >/dev/null; then
  echo "Comando $TARGET não encontrado; MCP do Plane não registrado nele." >&2
  exit 0
fi

# Mesmo mínimo do requires-python em mcp-servers/plane/pyproject.toml.
python_is_supported() {
  "$1" -c 'import sys; sys.exit(sys.version_info < (3, 12))' 2>/dev/null
}

# Recria o ambiente quando ausente, quebrado (ex.: versão do Python desinstalada) ou antigo.
if ! python_is_supported "$VENV_DIR/bin/python"; then
  if ! python_is_supported python3; then
    echo "O MCP do Plane precisa do Python 3.12 ou superior; encontrado: $(python3 --version 2>&1 || true)." >&2
    echo "Com o mise: mise use -g python@3.13 (o mise precisa estar ativado no shell)." >&2
    exit 1
  fi
  python3 -m venv --clear "$VENV_DIR"
fi
"$VENV_DIR/bin/python" -m pip install --quiet --disable-pip-version-check -e "$SERVER_DIR"

"$TARGET" mcp remove ${SCOPE_ARGS[@]+"${SCOPE_ARGS[@]}"} plane >/dev/null 2>&1 || true
"$TARGET" mcp add ${SCOPE_ARGS[@]+"${SCOPE_ARGS[@]}"} plane -- "$VENV_DIR/bin/python" -m plane_mcp

echo "MCP do Plane registrado no $TARGET."
