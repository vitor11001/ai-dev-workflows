#!/usr/bin/env python3
"""Resolve onde ficam as pastas de task: $SECOND_BRAIN_DIR/tasks/<repositório>/<ID>/.

SECOND_BRAIN_DIR é a variável de ambiente com o caminho do second-brain, definida pelo
install.sh dele. O nome do repositório vem do repositório principal, então todas as
worktrees dele usam a mesma pasta.

Uso:
    tasks.py dir            imprime a pasta das tasks deste repositório
    tasks.py dir <ID>       imprime a pasta da task

`dir` não cria nada. Saídas: 0 ok, 1 erro, 3 SECOND_BRAIN_DIR não definida.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ENV_KEY = "SECOND_BRAIN_DIR"
TASKS_SUBDIR = "tasks"
TASK_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
EXIT_NOT_CONFIGURED = 3
NOT_CONFIGURED_MESSAGE = (
    f"{ENV_KEY} não está definida. Rode o install.sh do second-brain e abra um terminal "
    "e uma sessão novos do agente."
)


class TasksError(Exception):
    """Falha com mensagem pronta para o usuário."""


def load_tasks_dir() -> Path | None:
    """Devolve a pasta das tasks no second-brain, ou None quando a variável não existe."""
    value = os.environ.get(ENV_KEY, "").strip()
    if not value:
        return None
    second_brain = Path(value).expanduser()
    if not second_brain.is_absolute():
        raise TasksError(f"{ENV_KEY} precisa ser um caminho absoluto: {value}")
    if not second_brain.is_dir():
        raise TasksError(f"{ENV_KEY} aponta para uma pasta que não existe: {second_brain}")
    return second_brain / TASKS_SUBDIR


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
        print(NOT_CONFIGURED_MESSAGE, file=sys.stderr)
        return EXIT_NOT_CONFIGURED

    # Bare e submódulo não têm `.git` como último componente: o próprio nome identifica.
    repo_name = common_dir.parent.name if common_dir.name == ".git" else common_dir.name.removesuffix(".git")
    print(tasks_dir / repo_name / (task_id or ""))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Resolve a pasta das tasks.")
    commands = parser.add_subparsers(dest="command", required=True)
    dir_parser = commands.add_parser("dir", help="imprime a pasta das tasks ou de uma task")
    dir_parser.add_argument("task_id", nargs="?", metavar="ID")
    args = parser.parse_args()

    try:
        return show_dir(args.task_id)
    except (TasksError, OSError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
