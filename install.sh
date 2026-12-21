#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKIP_SECOND_BRAIN=false

chmod_repo_scripts() {
  while IFS= read -r script_file; do
    chmod +x "$script_file"
  done < <(find "$REPO_DIR" -path "$REPO_DIR/.git" -prune -o -type f -name '*.sh' -print)
}

# Falha aqui (ex.: sem rede) não desfaz a instalação das skills.
install_plane_mcp() {
  local target="$1"

  if ! "$REPO_DIR/scripts/install-plane-mcp.sh" "$target"; then
    echo "MCP do Plane não foi instalado no $target; corrija o erro acima e rode scripts/install-plane-mcp.sh $target." >&2
  fi
}

# Para antes de instalar qualquer coisa se SECOND_BRAIN_DIR, onde as skills guardam as
# tasks, não estiver definida; o script explica como definir.
require_second_brain() {
  if [[ "$SKIP_SECOND_BRAIN" == true ]]; then
    echo "Second-brain ignorado (--skip-second-brain): as skills não vão achar a pasta das tasks."
    echo
    return
  fi

  if ! "$REPO_DIR/scripts/configure-second-brain.sh" --check; then
    exit 1
  fi
  echo "Second-brain: $SECOND_BRAIN_DIR"
  echo
}

# Libera o second-brain na ferramenta. Falha aqui não desfaz a instalação das skills.
configure_second_brain() {
  local target="$1"

  if [[ "$SKIP_SECOND_BRAIN" == true ]]; then
    return
  fi

  if ! "$REPO_DIR/scripts/configure-second-brain.sh" "$target"; then
    echo "Second-brain não foi liberado no $target; corrija o erro acima e rode scripts/configure-second-brain.sh $target." >&2
  fi
}

run_copy() {
  local target="$1"
  "$REPO_DIR/scripts/install-copy.sh" "$target"
  configure_second_brain "$target"
  install_plane_mcp "$target"
}

# Ativa os hooks de .githooks/, que mantêm os symlinks em dia após pull, checkout e rebase.
# Não sobrescreve um core.hooksPath já configurado com outro valor.
enable_git_hooks() {
  local current_hooks_path

  if ! git -C "$REPO_DIR" rev-parse --git-dir >/dev/null 2>&1; then
    return
  fi

  current_hooks_path="$(git -C "$REPO_DIR" config --get core.hooksPath || true)"

  if [[ -z "$current_hooks_path" ]]; then
    git -C "$REPO_DIR" config core.hooksPath .githooks
    echo "Git hooks ativados: links de skills novas, removidas ou de outra branch sincronizam sozinhos."
  elif [[ "$current_hooks_path" != ".githooks" ]]; then
    echo "core.hooksPath ja aponta para $current_hooks_path; hooks de .githooks/ nao foram ativados." >&2
  fi
}

run_symlink() {
  local target="$1"
  "$REPO_DIR/scripts/install-symlink.sh" "$target"
  enable_git_hooks
  configure_second_brain "$target"
  install_plane_mcp "$target"
}

run_mode() {
  local mode="$1"
  local target="$2"

  case "$target" in
    codex)
      case "$mode" in
        copy) run_copy codex ;;
        symlink) run_symlink codex ;;
      esac
      ;;
    claude)
      case "$mode" in
        copy) run_copy claude ;;
        symlink) run_symlink claude ;;
      esac
      ;;
    all)
      case "$mode" in
        copy)
          run_copy codex
          echo
          run_copy claude
          ;;
        symlink)
          run_symlink codex
          echo
          run_symlink claude
          ;;
      esac
      ;;
  esac
}

invalid_flag() {
  echo "Flag invalida: $1" >&2
  echo "Use uma das flags:" >&2
  echo "  --copy-codex     --copy-claude     --copy-all" >&2
  echo "  --symlink-codex  --symlink-claude  --symlink-all" >&2
  echo "e, se quiser, --skip-second-brain" >&2
  exit 1
}

MODE=""
TARGET=""
for arg in "$@"; do
  case "$arg" in
    --skip-second-brain) SKIP_SECOND_BRAIN=true ;;
    --copy-codex | --copy-claude | --copy-all | --symlink-codex | --symlink-claude | --symlink-all)
      if [[ -n "$MODE" ]]; then
        echo "Use apenas uma flag de instalacao." >&2
        exit 1
      fi
      MODE="${arg#--}"
      TARGET="${MODE#*-}"
      MODE="${MODE%%-*}"
      ;;
    *) invalid_flag "$arg" ;;
  esac
done

chmod_repo_scripts
require_second_brain

if [[ -n "$MODE" ]]; then
  run_mode "$MODE" "$TARGET"
  exit 0
fi

echo "Escolha a ferramenta para instalar:"
echo "1) Codex"
echo "2) Claude"
echo "3) Ambos"
echo
read -r -p "Opcao [1-3]: " tool_option

case "$tool_option" in
  1) TARGET="codex" ;;
  2) TARGET="claude" ;;
  3) TARGET="all" ;;
  *)
    echo "Opcao invalida: $tool_option" >&2
    exit 1
    ;;
esac

echo
echo "Escolha o modo de instalacao:"
echo "1) Copia (copiar skills para o diretorio do usuario)"
echo "2) Symlink (apontar skills para este repositorio)"
echo
read -r -p "Opcao [1-2]: " mode_option

case "$mode_option" in
  1) MODE="copy" ;;
  2) MODE="symlink" ;;
  *)
    echo "Opcao invalida: $mode_option" >&2
    exit 1
    ;;
esac

run_mode "$MODE" "$TARGET"
