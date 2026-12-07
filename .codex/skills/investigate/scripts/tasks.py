#!/usr/bin/env python3
"""Resolve onde ficam as pastas de task: <TASKS_DIR>/<repositório>/<ID>/.

O diretório geral é salvo em ~/.config/ai-dev-workflows/tasks.env (ou no caminho de
TASKS_CONFIG). O nome do repositório vem do repositório principal, então todas as
worktrees dele usam a mesma pasta.

Uso:
    tasks.py dir            imprime a pasta das tasks deste repositório
    tasks.py dir <ID>       imprime a pasta da task
    tasks.py set <pasta>    cria o diretório geral e salva a escolha

`dir` não cria nada. Saídas: 0 ok, 1 erro, 3 diretório ainda não configurado.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

DEFAULT_CONFIG_PATH = "~/.config/ai-dev-workflows/tasks.env"
CONFIG_KEY = "TASKS_DIR"
TASK_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
EXIT_NOT_CONFIGURED = 3


class TasksError(Exception):
    """Falha com mensagem pronta para o usuário."""


def config_path() -> Path:
    return Path(os.environ.get("TASKS_CONFIG", DEFAULT_CONFIG_PATH)).expanduser()


def load_tasks_dir() -> Path | None:
    """Devolve o diretório geral salvo, ou None quando ainda não foi configurado."""
    path = config_path()
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.partition("=")
        value = value.strip().strip("'\"")
        if separator and key.strip() == CONFIG_KEY and value:
            tasks_dir = Path(value).expanduser()
            if not tasks_dir.is_absolute():
                raise TasksError(f"{CONFIG_KEY} em {path} precisa ser um caminho absoluto.")
            return tasks_dir
    return None


def git_path(flag: str) -> Path:
    result = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", flag],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise TasksError("Execute dentro do repositório em que a task será resolvida.")
    return Path(result.stdout.rstrip("\n"))


def legacy_folders(common_dir: Path, task_id: str | None) -> list[Path]:
    """Pastas de task que ainda estão no tmp/ da worktree atual ou do checkout principal."""
    roots = [git_path("--show-toplevel")]
    if common_dir.name == ".git" and common_dir.parent not in roots:
        roots.append(common_dir.parent)
    folders = [root / "tmp" / kind / (task_id or "") for root in roots for kind in ("tasks", "plans")]
    return [folder for folder in folders if folder.is_dir()]


def show_dir(task_id: str | None) -> int:
    if task_id and not TASK_ID_PATTERN.match(task_id):
        raise TasksError(f"Identificador de task inválido: {task_id}")
    common_dir = git_path("--git-common-dir")
    tasks_dir = load_tasks_dir()

    for folder in legacy_folders(common_dir, task_id):
        print(f"Pasta antiga encontrada: {folder}", file=sys.stderr)

    if tasks_dir is None:
        print(
            "Diretório das tasks não configurado. Pergunte ao usuário onde guardá-las e "
            "salve com: tasks.py set <pasta>",
            file=sys.stderr,
        )
        return EXIT_NOT_CONFIGURED

    # Bare e submódulo não têm `.git` como último componente: o próprio nome identifica.
    repo_name = common_dir.parent.name if common_dir.name == ".git" else common_dir.name.removesuffix(".git")
    print(tasks_dir / repo_name / (task_id or ""))
    return 0


def save_dir(value: str) -> int:
    # O valor vai em uma linha do arquivo; vazio viraria a pasta atual sem querer.
    if not value.strip() or "\n" in value:
        raise TasksError("Informe uma pasta válida.")
    tasks_dir = Path(value.strip()).expanduser()
    if not tasks_dir.is_absolute():
        raise TasksError(f"Use um caminho absoluto ou com ~: {value}")
    tasks_dir.mkdir(parents=True, exist_ok=True)

    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"{CONFIG_KEY}={tasks_dir}\n", encoding="utf-8")
    print(f"Diretório das tasks: {tasks_dir} (salvo em {path})")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Resolve a pasta das tasks.")
    commands = parser.add_subparsers(dest="command", required=True)
    dir_parser = commands.add_parser("dir", help="imprime a pasta das tasks ou de uma task")
    dir_parser.add_argument("task_id", nargs="?", metavar="ID")
    set_parser = commands.add_parser("set", help="salva o diretório geral das tasks")
    set_parser.add_argument("path", metavar="pasta")
    args = parser.parse_args()

    try:
        return show_dir(args.task_id) if args.command == "dir" else save_dir(args.path)
    except (TasksError, OSError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
