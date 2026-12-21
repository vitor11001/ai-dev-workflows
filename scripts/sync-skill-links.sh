#!/usr/bin/env bash
set -euo pipefail

# Chamado pelos git hooks de .githooks/. Reaplica a instalação por symlink, em modo
# silencioso, para cada ferramenta já instalada por symlink a partir deste repositório.
# Instalação por cópia (ou ausente) não é tocada. Também libera o second-brain na
# ferramenta; sem SECOND_BRAIN_DIR, só avisa: um hook nunca deve fazer o git falhar.

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

installed_by_symlink() {
  local target="$1"
  local skills_source="$REPO_DIR/.$target/skills/"
  local target_path

  for target_path in "$HOME/.$target/skills"/*; do
    if [[ -L "$target_path" && "$(readlink "$target_path")" == "$skills_source"* ]]; then
      return 0
    fi
  done

  return 1
}

second_brain_warned=false

configure_second_brain() {
  local target="$1"

  if "$REPO_DIR/scripts/configure-second-brain.sh" --check >/dev/null 2>&1; then
    "$REPO_DIR/scripts/configure-second-brain.sh" "$target" || true
  elif [[ "$second_brain_warned" == false ]]; then
    echo "[second-brain] SECOND_BRAIN_DIR ausente ou inválida; rode ./install.sh para ver como configurar." >&2
    second_brain_warned=true
  fi
}

for target in claude codex; do
  if installed_by_symlink "$target"; then
    "$REPO_DIR/scripts/install-symlink.sh" "$target" --quiet
    configure_second_brain "$target"
  fi
done
