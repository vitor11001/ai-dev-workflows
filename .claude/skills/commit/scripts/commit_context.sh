#!/usr/bin/env bash
set -euo pipefail

# Coleta o contexto de uma mensagem de commit: o diff que vai entrar no commit, o que fica
# de fora e o estilo dos commits recentes. Só lê; nunca altera índice nem worktree.
# Uso: commit_context.sh [--max-lines <n>]

export GIT_PAGER=cat
MAX_LINES=400

while [[ $# -gt 0 ]]; do
  case "$1" in
    --max-lines)
      [[ "${2:-}" =~ ^[0-9]+$ ]] || { echo "Erro: --max-lines exige um número." >&2; exit 2; }
      MAX_LINES="$2"
      shift 2
      ;;
    *)
      echo "Uso: commit_context.sh [--max-lines <n>]" >&2
      exit 2
      ;;
  esac
done

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "Erro: este diretório não está dentro de um repositório Git." >&2
  exit 1
fi

# Imprime no máximo MAX_LINES linhas e avisa quantas foram cortadas.
print_limited() {
  local content total
  content="$(cat)"
  [[ -n "$content" ]] || return 0
  total="$(wc -l <<<"$content")"
  head -n "$MAX_LINES" <<<"$content"
  if (( total > MAX_LINES )); then
    echo "... [diff cortado: $((total - MAX_LINES)) de $total linhas omitidas; leia o resto com git diff]"
  fi
}

# Diff de arquivos não rastreados, como se fossem novos.
untracked_diff() {
  local file
  while IFS= read -r -d '' file; do
    git --no-pager diff --no-index -- /dev/null "$file" || true
  done < <(git ls-files -z --others --exclude-standard)
}

HAS_HEAD="true"
git rev-parse --verify -q HEAD >/dev/null || HAS_HEAD="false"

STAGED="false"
if [[ "$HAS_HEAD" == "true" ]]; then
  git diff --cached --quiet || STAGED="true"
else
  [[ -z "$(git ls-files --cached)" ]] || STAGED="true"
fi
UNSTAGED="false"
git diff --quiet || UNSTAGED="true"
UNTRACKED="$(git ls-files --others --exclude-standard)"

echo "# Contexto para mensagem de commit"
echo ""
echo "## Branch atual: $(git branch --show-current || true)"

if [[ "$STAGED" == "false" && "$UNSTAGED" == "false" && -z "$UNTRACKED" ]]; then
  echo ""
  echo "## Nada para commitar: sem alterações staged, não staged ou arquivos novos."
  exit 0
fi

echo ""
echo "## Commits recentes (estilo do repositório)"
if [[ "$HAS_HEAD" == "true" ]]; then
  git --no-pager log --no-merges -n 10 --format='%s'
else
  echo "(repositório sem commits)"
fi

if [[ "$STAGED" == "true" ]]; then
  echo ""
  echo "## Escopo analisado: alterações staged (o que entra no commit)"
  echo ""
  echo "## Arquivos staged"
  git --no-pager diff --cached --name-status
  echo ""
  echo "## Diff staged"
  git --no-pager diff --cached | print_limited

  if [[ "$UNSTAGED" == "true" || -n "$UNTRACKED" ]]; then
    echo ""
    echo "## Atenção: alterações fora do stage (NÃO entram no commit)"
    git --no-pager diff --name-status
    [[ -z "$UNTRACKED" ]] || sed 's/^/?\t/' <<<"$UNTRACKED"
  fi
else
  echo ""
  echo "## Escopo analisado: nada staged; alterações não staged e arquivos novos"
  echo ""
  echo "## Arquivos modificados"
  git --no-pager diff --name-status
  if [[ -n "$UNTRACKED" ]]; then
    echo ""
    echo "## Arquivos não rastreados"
    echo "$UNTRACKED"
  fi
  echo ""
  echo "## Diff"
  { git --no-pager diff; untracked_diff; } | print_limited
fi
