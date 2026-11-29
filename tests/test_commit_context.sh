#!/usr/bin/env bash
set -euo pipefail

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
script_path="${1:-$repo_dir/.codex/skills/commit-message/scripts/commit_context.sh}"
fixture_root="$(mktemp -d "${TMPDIR:-/tmp}/commit-context-test.XXXXXX")"
trap 'rm -rf -- "$fixture_root"' EXIT

fail() {
  printf '%s\n' "$1" >&2
  exit 1
}

# Usar somente repositório descartável e identidade local.
export GIT_CONFIG_NOSYSTEM=1
export GIT_CONFIG_GLOBAL=/dev/null
cd "$fixture_root"
git init -q -b main
git config user.name 'Commit Context Test'
git config user.email 'commit-context@example.invalid'
git config commit.gpgsign false

# Repositório sem commits e sem arquivos: nada para commitar.
context="$(bash "$script_path")"
grep -Fq 'Nada para commitar' <<<"$context" || fail 'repositório vazio não avisou que não há nada para commitar'

printf 'original\n' > staged.txt
printf 'original\n' > unstaged.txt
git add .
git commit -qm 'feat(base): criar arquivos iniciais'

# Sem alterações depois do commit: nada para commitar.
context="$(bash "$script_path")"
grep -Fq 'Nada para commitar' <<<"$context" || fail 'worktree limpo não avisou que não há nada para commitar'

# Nada staged: o diff de modificados e o conteúdo de arquivos novos aparecem.
printf 'linha-modificada\n' > unstaged.txt
printf 'conteudo-novo\n' > 'novo arquivo.txt'
context="$(bash "$script_path")"
grep -Fq 'feat(base): criar arquivos iniciais' <<<"$context" || fail 'commits recentes ausentes'
grep -Fq '+linha-modificada' <<<"$context" || fail 'diff não staged ausente'
grep -Fq '+conteudo-novo' <<<"$context" || fail 'conteúdo do arquivo não rastreado ausente'

# Com algo staged: só o staged é analisado, e o resto vira aviso.
printf 'linha-staged\n' > staged.txt
git add staged.txt
before_status="$(git status --porcelain)"
context="$(bash "$script_path")"
diff_section="$(sed -n '/^## Diff staged$/,/^## Atenção/p' <<<"$context")"
grep -Fq '+linha-staged' <<<"$diff_section" || fail 'diff staged ausente'
if grep -Fq '+linha-modificada' <<<"$diff_section"; then
  fail 'diff staged incluiu alteração não staged'
fi
warning="$(sed -n '/^## Atenção/,$p' <<<"$context")"
grep -Fq 'unstaged.txt' <<<"$warning" || fail 'aviso não listou o arquivo não staged'
grep -Fq 'novo arquivo.txt' <<<"$warning" || fail 'aviso não listou o arquivo não rastreado'
[[ "$(git status --porcelain)" == "$before_status" ]] || fail 'o script alterou o índice ou o worktree'

# Diff maior que o limite é cortado com aviso.
seq 1 50 > staged.txt
git add staged.txt
context="$(bash "$script_path" --max-lines 10)"
grep -Fq 'diff cortado' <<<"$context" || fail 'diff grande não foi cortado'
if grep -Fqx '+50' <<<"$context"; then
  fail 'diff cortado ainda mostra o fim'
fi

printf 'commit_context ok\n'
