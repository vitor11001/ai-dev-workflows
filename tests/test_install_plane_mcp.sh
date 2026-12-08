#!/usr/bin/env bash
set -euo pipefail

# Instala a partir de uma cópia do repositório, com HOME temporário e python3, claude e codex
# falsos: nada é baixado nem registrado na máquina.
source_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
work_dir="$(mktemp -d)"
trap 'rm -rf "$work_dir"' EXIT

repo="$work_dir/repo"
fake_home="$work_dir/home"
bin="$work_dir/bin"
log="$work_dir/calls.log"
real_python="$(python3 -I -c 'import sys; print(sys.executable)')"  # o shim do mise não funciona com HOME falso
mkdir -p "$repo/mcp-servers/plane" "$fake_home" "$bin"
cp -a "$source_dir/install.sh" "$source_dir/scripts" "$source_dir/.claude" "$source_dir/.codex" \
  "$source_dir/.githooks" "$repo/"

fail() {
  printf '%s\n' "$1" >&2
  exit 1
}

# python3 falso: só intercepta a criação do ambiente e a checagem de versão; o python do ambiente registra o pip.
cat > "$bin/python3" <<SH
#!/usr/bin/env bash
if [[ "\$1 \$2" == "-m venv" ]]; then
  target="\${@: -1}"
  mkdir -p "\$target/bin"
  printf '#!/usr/bin/env bash\n[[ "\$1" == -c ]] && exit 0\necho "pip \$*" >> "$log"\nexit "\${PIP_EXIT:-0}"\n' > "\$target/bin/python"
  chmod +x "\$target/bin/python"
  exit 0
fi
if [[ "\$1" == -c ]]; then [[ -z "\${OLD_PYTHON:-}" ]]; exit; fi
exec "$real_python" "\$@"
SH
for cli in claude codex; do
  printf '#!/usr/bin/env bash\necho "%s $*" >> "%s"\n[[ "$2" != remove ]]\n' "$cli" "$log" > "$bin/$cli"
done
chmod +x "$bin"/*

install() {
  local status=0
  HOME="$fake_home" PATH="$bin:/usr/bin:/bin" "$repo/$1" "${@:2}" >"$work_dir/output" 2>&1 || status=$?
  cat "$work_dir/output"
  if [[ $status -ne 0 ]]; then
    printf '%s falhou:\n%s\n' "$1" "$(cat "$work_dir/output")" >&2
  fi
  return "$status"
}

# Agente do usuário não é tocado em nenhuma instalação.
mkdir -p "$fake_home/.claude/agents"
echo meu > "$fake_home/.claude/agents/meu.md"

# Registro no escopo do usuário, apontando para o ambiente do repositório. Reinstalar remove
# o registro anterior antes de criar, para sobrar um só.
venv_python="$repo/mcp-servers/plane/.venv/bin/python"
for attempt in 1 2; do
  : > "$log"
  install scripts/install-plane-mcp.sh claude >/dev/null
  expected="pip -m pip install --quiet --disable-pip-version-check -e $repo/mcp-servers/plane
claude mcp remove -s user plane
claude mcp add -s user plane -- $venv_python -m plane_mcp"
  [[ "$(cat "$log")" == "$expected" ]] || fail "registro no Claude incorreto (execução $attempt): $(cat "$log")"
done
: > "$log"
install scripts/install-plane-mcp.sh codex >/dev/null
grep -Fqx "codex mcp add plane -- $venv_python -m plane_mcp" "$log" || fail "registro no Codex incorreto"

# Ambiente de um Python antigo é recriado; sem Python 3.12+, avisa e não registra.
printf '#!/usr/bin/env bash\nexit 1\n' > "$venv_python"
: > "$log"
if OLD_PYTHON=1 install scripts/install-plane-mcp.sh claude >/dev/null 2>&1; then
  fail "Python antigo foi aceito"
fi
grep -Fq 'Python 3.12 ou superior' "$work_dir/output" || fail "Python antigo não foi avisado"
[[ ! -s "$log" ]] || fail "instalou ou registrou com Python antigo: $(cat "$log")"
install scripts/install-plane-mcp.sh claude >/dev/null
grep -Fq 'claude mcp add' "$log" || fail "ambiente antigo não foi recriado"

# install.sh instala o MCP e o subagente, por link e por cópia.
: > "$log"
install install.sh --symlink-all >/dev/null
grep -Fq 'claude mcp add' "$log" && grep -Fq 'codex mcp add' "$log" || fail "install.sh não registrou o MCP"
agent="$fake_home/.claude/agents/plane.md"
[[ -L "$agent" ]] || fail "subagente não foi linkado"
install install.sh --copy-claude >/dev/null
[[ -f "$agent" && ! -L "$agent" ]] || fail "subagente não foi copiado"
[[ "$(cat "$fake_home/.claude/agents/meu.md")" == meu ]] || fail "agente do usuário foi alterado"

# Link de subagente que saiu do repositório é removido.
ln -s "$repo/.claude/agents/removido.md" "$fake_home/.claude/agents/removido.md"
install scripts/install-symlink.sh claude --quiet >/dev/null
[[ ! -L "$fake_home/.claude/agents/removido.md" ]] || fail "link quebrado de subagente ficou"

# Os git hooks nunca instalam pacotes nem mexem no registro.
: > "$log"
install scripts/sync-skill-links.sh >/dev/null
[[ ! -s "$log" ]] || fail "o hook chamou o instalador do MCP: $(cat "$log")"

# Falha do pip: aparece na saída, não registra o MCP e não impede as skills.
: > "$log"
rm -rf "$fake_home/.claude/skills"
output="$(PIP_EXIT=1 install install.sh --symlink-claude)" || fail "falha do pip derrubou a instalação"
grep -Fq 'MCP do Plane não foi instalado' <<<"$output" || fail "falha do pip não apareceu"
grep -Fq 'mcp add' "$log" && fail "registrou o MCP sem dependências"
[[ -L "$fake_home/.claude/skills/issue" ]] || fail "falha do pip impediu as skills"

# CLI ausente só avisa.
rm "$bin/codex"
output="$(install scripts/install-plane-mcp.sh codex)" || fail "CLI ausente derrubou a instalação"
grep -Fq "codex não encontrado" <<<"$output" || fail "CLI ausente não foi avisada"

# Só leitura é liberada sem pergunta; o subagente não escreve.
grep -Eq 'mcp__plane__(create|update|add)|mcp__plane__?\*?"' "$source_dir/.claude/permissions.json" && fail "escrita liberada"
grep -Eq '^model: haiku$' "$source_dir/.claude/agents/plane.md" || fail "subagente fora do Haiku"
[[ "$(grep '^tools:' "$source_dir/.claude/agents/plane.md")" == \
  "tools: mcp__plane__plane_context, mcp__plane__search_issues, mcp__plane__get_issue" ]] || fail "ferramentas do subagente"

printf 'plane MCP install is valid\n'
