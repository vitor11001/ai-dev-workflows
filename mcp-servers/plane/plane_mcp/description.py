"""Leitura do arquivo Markdown que vira o corpo da issue."""

from pathlib import Path

from plane_mcp.config import PlaneError

MAX_BYTES = 1024 * 1024


def read_description(description_file: str) -> str:
    """Lê o Markdown; recusa o que não for um `.md` absoluto, não vazio e de até 1 MB."""
    path = Path(description_file)
    if not path.is_absolute():
        raise PlaneError(f"description_file deve ser um caminho absoluto: {description_file}.")
    # Resolve links antes de olhar a extensão, para um link .md não publicar outro arquivo.
    path = path.resolve()
    if path.suffix.lower() != ".md":
        raise PlaneError(f"description_file deve ser um arquivo .md: {path}.")
    if not path.is_file():
        raise PlaneError(f"Arquivo não encontrado: {path}.")
    if path.stat().st_size > MAX_BYTES:
        raise PlaneError(f"Arquivo maior que 1 MB: {path}.")
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise PlaneError(f"Não foi possível ler {path} como texto UTF-8: {exc}.") from None
    if not content.strip():
        raise PlaneError(f"Arquivo vazio: {path}.")
    return content
