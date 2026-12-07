#!/usr/bin/env bash
set -euo pipefail

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
script="$repo_dir/.codex/skills/investigate/scripts/tasks.py"
work_dir="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "$work_dir"' EXIT
unset SECOND_BRAIN_DIR

fail() {
  printf '%s\n' "$1" >&2
  exit 1
}

tasks() {
  python3 -I -B "$script" "$@"
}

main="$work_dir/meu-repo"
git init -q "$main"
git -C "$main" -c user.name=t -c user.email=t@example.com -c commit.gpgsign=false \
  -c core.hooksPath=/dev/null commit -q --allow-empty -m inicial
git -C "$main" -c core.hooksPath=/dev/null worktree add -q -b outra "$work_dir/outra-pasta"

# Sem SECOND_BRAIN_DIR: saída própria e instrução de rodar o instalador do second-brain.
cd "$main"
code=0
tasks dir PROJ-123 >"$work_dir/out" 2>"$work_dir/err" || code=$?
[[ "$code" == 3 ]] || fail "sem SECOND_BRAIN_DIR deveria sair com 3, saiu com $code"
[[ ! -s "$work_dir/out" ]] || fail "sem SECOND_BRAIN_DIR não deveria imprimir pasta"
grep -Fq 'install.sh do second-brain' "$work_dir/err" || fail "não explicou como definir SECOND_BRAIN_DIR"

# Vazia conta como não definida.
code=0
SECOND_BRAIN_DIR=' ' tasks dir >/dev/null 2>&1 || code=$?
[[ "$code" == 3 ]] || fail "SECOND_BRAIN_DIR vazia deveria sair com 3, saiu com $code"

# Caminho relativo ou inexistente é erro, sem criar nada.
for value in 'relativa/second-brain' "$work_dir/nao-existe"; do
  code=0
  SECOND_BRAIN_DIR="$value" tasks dir >/dev/null 2>&1 || code=$?
  [[ "$code" == 1 ]] || fail "aceitou SECOND_BRAIN_DIR=$value (saída $code)"
done
[[ ! -e "$work_dir/nao-existe" ]] || fail "criou o second-brain inexistente"

# O comando set, do tasks.env, não existe mais.
if SECOND_BRAIN_DIR="$work_dir" tasks set "$work_dir/x" >/dev/null 2>&1; then fail "set ainda existe"; fi

# Checkout principal, subpasta e worktree resolvem a mesma pasta em tasks/, sem criá-la;
# espaço e # no caminho são preservados.
export SECOND_BRAIN_DIR="$work_dir/meu second-brain #1"
mkdir -p "$SECOND_BRAIN_DIR"
expected="$SECOND_BRAIN_DIR/tasks/meu-repo/PROJ-123"
mkdir -p "$main/src"
for folder in "$main" "$main/src" "$work_dir/outra-pasta"; do
  cd "$folder"
  [[ "$(tasks dir PROJ-123)" == "$expected" ]] || fail "pasta errada a partir de $folder"
done
[[ ! -e "$SECOND_BRAIN_DIR/tasks" ]] || fail "dir não deveria criar pasta"
[[ "$(tasks dir)" == "$SECOND_BRAIN_DIR/tasks/meu-repo" ]] || fail "pasta do repositório errada"

# Pasta antiga do checkout principal é avisada também a partir da worktree.
mkdir -p "$main/tmp/tasks/PROJ-123"
tasks dir PROJ-123 2>"$work_dir/err" >/dev/null
grep -Fq "Pasta antiga encontrada: $main/tmp/tasks/PROJ-123" "$work_dir/err" || fail "pasta antiga não avisada"

# Identificador não pode sair da pasta do repositório.
for value in '../fora' 'a/b' '..'; do
  if tasks dir "$value" >/dev/null 2>&1; then fail "aceitou o identificador $value"; fi
done

# ~ é expandido.
mkdir -p "$work_dir/home/sb"
[[ "$(HOME="$work_dir/home" SECOND_BRAIN_DIR='~/sb' tasks dir 2>/dev/null)" == "$work_dir/home/sb/tasks/meu-repo" ]] \
  || fail "~ não foi expandido"

cd "$work_dir"
if GIT_CEILING_DIRECTORIES="$work_dir" tasks dir >/dev/null 2>&1; then fail "aceitou rodar fora de repositório"; fi

printf 'tasks script ok\n'
