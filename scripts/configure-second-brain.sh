#!/usr/bin/env bash
set -euo pipefail

# Libera o second-brain ($SECOND_BRAIN_DIR), onde as skills guardam as tasks, no Claude Code
# e no Codex, que só acessam fora do projeto os diretórios autorizados:
#   claude  permissions.additionalDirectories em ~/.claude/settings.json
#   codex   sandbox_workspace_write.writable_roots em ~/.codex/config.toml
# Só adiciona: outras chaves, comentários e caminhos são preservados, há backup antes de
# alterar e só imprime quando houve mudança. O diretório antigo do tasks.env (TASKS_DIR) é
# avisado, nunca removido.
#
# Uso: configure-second-brain.sh --check | claude | codex
#   --check  só confere SECOND_BRAIN_DIR (e avisa se o tasks.env antigo ainda existe)
# Saídas: 0 ok, 1 erro, 3 SECOND_BRAIN_DIR não definida.

if [[ $# -ne 1 ]]; then
  echo "Uso: configure-second-brain.sh --check | claude | codex" >&2
  exit 1
fi

exec python3 -I - "$1" <<'PY'
import copy
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

ENV_KEY = "SECOND_BRAIN_DIR"
EXIT_NOT_SET = 3
HOME = Path(os.path.expanduser("~"))
LEGACY_CONFIG = HOME / ".config" / "ai-dev-workflows" / "tasks.env"
NOT_SET_MESSAGE = f"""{ENV_KEY} não está definida.
As skills guardam as tasks em ${ENV_KEY}/tasks/<repositório>/<ID>/. Para definir:
  1. Clone o repositório do second-brain e rode o install.sh dele.
  2. Abra um terminal novo e rode este instalador de novo.
Para instalar sem o second-brain: ./install.sh --skip-second-brain"""


class ConfigError(Exception):
    """Falha com mensagem pronta para o usuário."""


def normalized(path: str) -> str:
    return os.path.normpath(os.path.expanduser(path))


def second_brain_dir() -> str:
    value = os.environ.get(ENV_KEY, "").strip()
    if not value:
        print(NOT_SET_MESSAGE, file=sys.stderr)
        sys.exit(EXIT_NOT_SET)
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise ConfigError(f"{ENV_KEY} precisa ser um caminho absoluto: {value}")
    if not path.is_dir():
        raise ConfigError(f"{ENV_KEY} aponta para uma pasta que não existe: {path}")
    return os.path.normpath(path)


def legacy_tasks_dir() -> str | None:
    """TASKS_DIR do tasks.env, usado antes do second-brain."""
    if not LEGACY_CONFIG.is_file():
        return None
    for line in LEGACY_CONFIG.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.partition("=")
        value = value.strip().strip("'\"")
        if separator and key.strip() == "TASKS_DIR" and value:
            return normalized(value)
    return None


def warn_legacy(target: str, file: Path, entries: list[str], second_brain: str) -> None:
    legacy = legacy_tasks_dir()
    if legacy and legacy != second_brain and legacy in {normalized(entry) for entry in entries}:
        print(
            f"[{target}] o diretório antigo das tasks continua liberado em {file}: {legacy}. "
            "Remova-o à mão quando não precisar mais.",
            file=sys.stderr,
        )


def backup(file: Path) -> None:
    if file.exists():
        shutil.copy2(file, f"{file}.bak.{time.strftime('%Y%m%d-%H%M%S')}")


def write_atomic(file: Path, text: str) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    tmp = file.with_name(file.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, file)


def check(second_brain: str) -> None:
    if LEGACY_CONFIG.exists():
        print(
            f"{LEGACY_CONFIG} não é mais usado: as tasks agora ficam em {second_brain}/tasks/. "
            "Mova as tasks antigas, se houver, e apague o arquivo quando quiser.",
            file=sys.stderr,
        )


def configure_claude(second_brain: str) -> None:
    file = HOME / ".claude" / "settings.json"
    try:
        settings = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    except json.JSONDecodeError as error:
        raise ConfigError(f"{file} não é um JSON válido: {error}")
    directories = settings.setdefault("permissions", {}).setdefault("additionalDirectories", [])
    if not isinstance(directories, list):
        raise ConfigError(f"permissions.additionalDirectories em {file} não é uma lista")
    if second_brain in {normalized(entry) for entry in directories}:
        return

    backup(file)
    directories.append(second_brain)
    write_atomic(file, json.dumps(settings, indent=2, ensure_ascii=False) + "\n")
    print(f"[claude] second-brain liberado em {file}: {second_brain}", flush=True)
    warn_legacy("claude", file, directories, second_brain)


SECTION_HEADER = re.compile(r"^\s*\[\s*sandbox_workspace_write\s*\]\s*(#.*)?$")
ANY_HEADER = re.compile(r"^\s*\[")
ROOTS_KEY = re.compile(r"^\s*writable_roots\s*=")


def closing_bracket(text: str, start: int) -> int:
    """Posição do `]` que fecha o array aberto em text[start], ignorando strings e comentários."""
    depth, index, quote = 0, start, None
    while index < len(text):
        char = text[index]
        if quote:
            if char == "\\" and quote == '"':
                index += 1
            elif char == quote:
                quote = None
        elif char in "\"'":
            quote = char
        elif char == "#":
            newline = text.find("\n", index)
            index = len(text) if newline == -1 else newline
            continue
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    raise ConfigError("array writable_roots sem fechamento")


def add_writable_root(text: str, root: str) -> str:
    literal = json.dumps(root, ensure_ascii=False)
    lines = text.splitlines(keepends=True)
    header = next((i for i, line in enumerate(lines) if SECTION_HEADER.match(line)), None)

    if header is None:
        separator = "" if not text or text.endswith("\n") else "\n"
        blank = "\n" if text.strip() else ""
        return f"{text}{separator}{blank}[sandbox_workspace_write]\nwritable_roots = [{literal}]\n"

    end = next((i for i in range(header + 1, len(lines)) if ANY_HEADER.match(lines[i])), len(lines))
    key = next((i for i in range(header + 1, end) if ROOTS_KEY.match(lines[i])), None)

    if key is None:
        lines.insert(header + 1, f"writable_roots = [{literal}]\n")
        return "".join(lines)

    offset = sum(len(line) for line in lines[:key])
    opening = text.index("[", text.index("=", offset))
    closing = closing_bracket(text, opening)

    # Insere logo depois do último item, antes de espaços, comentários e da quebra de linha.
    before = text[opening + 1:closing]
    content_end = opening + 1
    for match in re.finditer(r"\"(?:\\.|[^\"\\])*\"|'[^']*'|,", before):
        content_end = opening + 1 + match.end()
    previous = text[opening + 1:content_end].strip()
    if not previous:
        insertion = literal
    elif previous.endswith(","):
        insertion = f" {literal},"
    else:
        insertion = f", {literal}"
    return text[:content_end] + insertion + text[content_end:]


def configure_codex(second_brain: str) -> None:
    try:
        import tomllib
    except ImportError:
        raise ConfigError("configurar o Codex exige Python 3.11 ou superior (tomllib)")

    file = HOME / ".codex" / "config.toml"
    text = file.read_text(encoding="utf-8") if file.exists() else ""
    try:
        config = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{file} não é um TOML válido: {error}")

    roots = config.get("sandbox_workspace_write", {}).get("writable_roots", [])
    if not isinstance(roots, list):
        raise ConfigError(f"sandbox_workspace_write.writable_roots em {file} não é uma lista")
    if second_brain in {normalized(entry) for entry in roots}:
        return

    new_text = add_writable_root(text, second_brain)
    expected = copy.deepcopy(config)
    expected.setdefault("sandbox_workspace_write", {}).setdefault("writable_roots", []).append(second_brain)
    try:
        valid = tomllib.loads(new_text) == expected
    except tomllib.TOMLDecodeError:
        valid = False
    if not valid:
        raise ConfigError(
            f"não foi possível editar {file} com segurança. Adicione à mão em "
            f"[sandbox_workspace_write]: writable_roots = [{json.dumps(second_brain)}]"
        )

    backup(file)
    write_atomic(file, new_text)
    print(f"[codex] second-brain liberado em {file}: {second_brain}", flush=True)
    warn_legacy("codex", file, roots, second_brain)


def main() -> int:
    mode = sys.argv[1]
    actions = {"--check": check, "claude": configure_claude, "codex": configure_codex}
    if mode not in actions:
        print("Uso: configure-second-brain.sh --check | claude | codex", file=sys.stderr)
        return 1
    try:
        actions[mode](second_brain_dir())
    except (ConfigError, OSError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1
    return 0


sys.exit(main())
PY
