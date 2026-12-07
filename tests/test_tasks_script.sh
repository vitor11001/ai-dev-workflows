#!/usr/bin/env bash
set -euo pipefail

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
script="$repo_dir/.codex/skills/investigate/scripts/tasks.py"
work_dir="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "$work_dir"' EXIT
export TASKS_CONFIG="$work_dir/config/tasks.env"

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

# Sem configuração: saída própria, para a skill saber que precisa perguntar.
cd "$main"
code=0
tasks dir PROJ-123 >"$work_dir/out" 2>/dev/null || code=$?
[[ "$code" == 3 ]] || fail "sem configuração deveria sair com 3, saiu com $code"
[[ ! -s "$work_dir/out" ]] || fail "sem configuração não deveria imprimir pasta"

# Pasta inválida não é salva.
for value in 'relativa/tasks' '' ' '; do
  if tasks set "$value" >/dev/null 2>&1; then fail "aceitou a pasta '$value'"; fi
done
[[ ! -e "$TASKS_CONFIG" ]] || fail "pasta inválida foi salva"

# set cria e salva; espaço e # no caminho são preservados.
base="$work_dir/minhas tasks #1"
tasks set "$base" >/dev/null
[[ -d "$base" ]] || fail "set não criou o diretório"

# Checkout principal, subpasta e worktree resolvem a mesma pasta, sem criá-la.
expected="$base/meu-repo/PROJ-123"
mkdir -p "$main/src"
for folder in "$main" "$main/src" "$work_dir/outra-pasta"; do
  cd "$folder"
  [[ "$(tasks dir PROJ-123)" == "$expected" ]] || fail "pasta errada a partir de $folder"
done
[[ ! -e "$base/meu-repo" ]] || fail "dir não deveria criar pasta"
[[ "$(tasks dir)" == "$base/meu-repo" ]] || fail "pasta do repositório errada"

# Pasta antiga do checkout principal é avisada também a partir da worktree.
mkdir -p "$main/tmp/tasks/PROJ-123"
tasks dir PROJ-123 2>"$work_dir/err" >/dev/null
grep -Fq "Pasta antiga encontrada: $main/tmp/tasks/PROJ-123" "$work_dir/err" || fail "pasta antiga não avisada"

# Identificador não pode sair da pasta do repositório.
for value in '../fora' 'a/b' '..'; do
  if tasks dir "$value" >/dev/null 2>&1; then fail "aceitou o identificador $value"; fi
done

# ~ é expandido antes de salvar.
HOME="$work_dir/home" tasks set '~/tasks' >/dev/null
grep -Fxq "TASKS_DIR=$work_dir/home/tasks" "$TASKS_CONFIG" || fail "~ não foi expandido"

cd "$work_dir"
if GIT_CEILING_DIRECTORIES="$work_dir" tasks dir >/dev/null 2>&1; then fail "aceitou rodar fora de repositório"; fi

printf 'tasks script ok\n'
