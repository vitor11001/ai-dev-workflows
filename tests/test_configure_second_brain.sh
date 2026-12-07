#!/usr/bin/env bash
set -euo pipefail

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
script="$repo_dir/scripts/configure-second-brain.sh"
work_dir="$(cd "$(mktemp -d)" && pwd -P)"
trap 'rm -rf "$work_dir"' EXIT
export HOME="$work_dir/home"
mkdir -p "$HOME"
unset SECOND_BRAIN_DIR

fail() {
  printf '%s\n' "$1" >&2
  exit 1
}

exit_code() {
  local code=0
  "$@" >"$work_dir/out" 2>"$work_dir/err" || code=$?
  printf '%s' "$code"
}

settings="$HOME/.claude/settings.json"
config="$HOME/.codex/config.toml"
legacy="$work_dir/dev-tasks"
second_brain="$work_dir/meu second-brain"
mkdir -p "$second_brain" "$legacy"

# Sem variável: --check e os alvos saem com 3 e explicam o que fazer, sem tocar em nada.
for args in --check claude codex; do
  [[ "$(exit_code "$script" $args)" == 3 ]] || fail "$args sem SECOND_BRAIN_DIR deveria sair com 3"
  grep -Fq 'install.sh' "$work_dir/err" || fail "$args não explicou como definir SECOND_BRAIN_DIR"
done
[[ ! -e "$HOME/.claude" && ! -e "$HOME/.codex" ]] || fail "alterou configuração sem SECOND_BRAIN_DIR"

# install.sh para antes de instalar qualquer coisa; flag desconhecida é recusada.
[[ "$(exit_code "$repo_dir/install.sh" --symlink-claude)" == 1 ]] || fail "install.sh seguiu sem SECOND_BRAIN_DIR"
grep -Fq 'skip-second-brain' "$work_dir/err" || fail "install.sh não ofereceu --skip-second-brain"
[[ ! -e "$HOME/.claude" ]] || fail "install.sh instalou algo sem SECOND_BRAIN_DIR"
[[ "$(exit_code "$repo_dir/install.sh" --skip-second-brain --nada)" == 1 ]] || fail "install.sh aceitou flag inválida"
[[ "$(exit_code "$repo_dir/install.sh" --copy-all --symlink-all)" == 1 ]] || fail "install.sh aceitou dois modos"

# Caminho relativo ou inexistente é erro.
for value in 'relativo' "$work_dir/nao-existe"; do
  [[ "$(SECOND_BRAIN_DIR="$value" exit_code "$script" --check)" == 1 ]] || fail "aceitou SECOND_BRAIN_DIR=$value"
done

# Alvo inválido.
[[ "$(SECOND_BRAIN_DIR="$second_brain" exit_code "$script" outro)" == 1 ]] || fail "aceitou alvo inválido"

export SECOND_BRAIN_DIR="$second_brain"

# --check ok; avisa do tasks.env antigo, sem apagá-lo.
[[ "$(exit_code "$script" --check)" == 0 ]] || fail "--check falhou com SECOND_BRAIN_DIR válida"
mkdir -p "$HOME/.config/ai-dev-workflows"
printf 'TASKS_DIR=%s\n' "$legacy" >"$HOME/.config/ai-dev-workflows/tasks.env"
"$script" --check 2>"$work_dir/err" >/dev/null
grep -Fq 'tasks.env' "$work_dir/err" || fail "--check não avisou do tasks.env"
[[ -f "$HOME/.config/ai-dev-workflows/tasks.env" ]] || fail "--check apagou o tasks.env"

# --- Claude ---

# settings.json inexistente: criado com o diretório.
"$script" claude >"$work_dir/out"
python3 -I -c 'import json,sys; assert json.load(open(sys.argv[1]))["permissions"]["additionalDirectories"] == [sys.argv[2]]' \
  "$settings" "$second_brain" || fail "settings.json novo sem o second-brain"
grep -Fq 'second-brain liberado' "$work_dir/out" || fail "mudança no Claude não foi reportada"

# Reexecução: nada muda e nada é impresso.
[[ -z "$("$script" claude 2>&1)" ]] || fail "reexecução no Claude imprimiu sem mudança"

# settings.json existente: chaves, diretórios e o caminho antigo são preservados; o antigo é
# avisado; há backup.
cat >"$settings" <<JSON
{
  "model": "opus",
  "permissions": {"allow": ["Bash(ls:*)"], "additionalDirectories": ["/outro", "$legacy"]}
}
JSON
"$script" claude >"$work_dir/out" 2>"$work_dir/err"
python3 -I - "$settings" "$second_brain" "$legacy" <<'PY' || fail "merge do settings.json incorreto"
import json, sys
settings = json.load(open(sys.argv[1]))
assert settings["model"] == "opus"
assert settings["permissions"]["allow"] == ["Bash(ls:*)"]
assert settings["permissions"]["additionalDirectories"] == ["/outro", sys.argv[3], sys.argv[2]]
PY
grep -Fq "$legacy" "$work_dir/err" || fail "caminho antigo não foi avisado no Claude"
compgen -G "$settings.bak.*" >/dev/null || fail "backup do settings.json não foi criado"

# Caminho igual com barra final conta como presente.
printf '{"permissions": {"additionalDirectories": ["%s/"]}}\n' "$second_brain" >"$settings"
[[ -z "$("$script" claude 2>&1)" ]] || fail "barra final virou caminho novo"

# --- Codex ---

# config.toml inexistente: seção criada.
"$script" codex >"$work_dir/out"
python3 -I -c 'import sys,tomllib; assert tomllib.load(open(sys.argv[1],"rb"))["sandbox_workspace_write"]["writable_roots"] == [sys.argv[2]]' \
  "$config" "$second_brain" || fail "config.toml novo sem o second-brain"
grep -Fq 'second-brain liberado' "$work_dir/out" || fail "mudança no Codex não foi reportada"
[[ -z "$("$script" codex 2>&1)" ]] || fail "reexecução no Codex imprimiu sem mudança"

check_codex() {
  python3 -I - "$config" "$second_brain" "$@" <<'PY' || fail "config.toml incorreto: $(cat "$config")"
import sys, tomllib
config = tomllib.load(open(sys.argv[1], "rb"))
expected_roots = sys.argv[3:] + [sys.argv[2]]
assert config["model"] == "gpt", config
assert config["mcp_servers"]["plane"]["command"] == "/x/python", config
assert config["sandbox_workspace_write"]["writable_roots"] == expected_roots, config
PY
}

# Seção sem a chave: a chave entra na seção, o resto e os comentários ficam.
cat >"$config" <<'TOML'
model = "gpt"

[sandbox_workspace_write]
# comentário do usuário
network_access = true

[mcp_servers.plane]
command = "/x/python"
TOML
"$script" codex >/dev/null
check_codex
grep -Fq '# comentário do usuário' "$config" || fail "comentário perdido"
python3 -I -c 'import sys,tomllib; assert tomllib.load(open(sys.argv[1],"rb"))["sandbox_workspace_write"]["network_access"] is True' "$config" \
  || fail "network_access perdido"

# Lista em várias linhas com vírgula final e caminho antigo: acrescenta, avisa e preserva.
cat >"$config" <<TOML
model = "gpt"

[sandbox_workspace_write]
writable_roots = [
  "/outro", # comentário
  "$legacy",
]

[mcp_servers.plane]
command = "/x/python"
TOML
"$script" codex >/dev/null 2>"$work_dir/err"
check_codex /outro "$legacy"
grep -Fq "$legacy" "$work_dir/err" || fail "caminho antigo não foi avisado no Codex"
compgen -G "$config.bak.*" >/dev/null || fail "backup do config.toml não foi criado"

# Lista vazia numa linha.
printf 'model = "gpt"\n[mcp_servers.plane]\ncommand = "/x/python"\n[sandbox_workspace_write]\nwritable_roots = []\n' >"$config"
"$script" codex >/dev/null
check_codex

# config.toml inválido: erro, arquivo intacto.
printf 'isto não é toml = = \n' >"$config"
cp "$config" "$work_dir/invalid.toml"
[[ "$(exit_code "$script" codex)" == 1 ]] || fail "aceitou config.toml inválido"
cmp -s "$config" "$work_dir/invalid.toml" || fail "config.toml inválido foi alterado"

printf 'configure-second-brain ok\n'
