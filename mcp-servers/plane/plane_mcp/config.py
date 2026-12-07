"""Configuração do Plane, lida de um arquivo `CHAVE=valor` fora do repositório."""

import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_CONFIG_PATH = "~/.config/ai-dev-workflows/plane.env"
CONFIG_TEMPLATE = """PLANE_WORKSPACE=<slug-do-workspace>
PLANE_API_TOKEN_FILE=<caminho do arquivo com o token>
PLANE_API_URL=<endereço do Plane>
PLANE_APP_URL=<endereço do Plane>"""


class PlaneError(Exception):
    """Falha de configuração ou de chamada à API, com mensagem pronta para o usuário."""


@dataclass(frozen=True)
class PlaneConfig:
    """Dados de acesso ao Plane; o token fica fora do `repr`."""

    workspace: str
    api_url: str
    app_url: str
    token: str = field(repr=False)


def load_config() -> PlaneConfig:
    """Lê a configuração de `PLANE_CONFIG` ou do caminho padrão e o token do arquivo indicado."""
    path = Path(os.environ.get("PLANE_CONFIG", DEFAULT_CONFIG_PATH)).expanduser()
    if not path.is_file():
        raise PlaneError(f"Configuração não encontrada em {path}. Crie o arquivo com chmod 600:\n{CONFIG_TEMPLATE}")

    values = _parse(path.read_text(encoding="utf-8"))
    missing = [key for key in ("PLANE_WORKSPACE", "PLANE_API_TOKEN_FILE") if not values.get(key)]
    if missing:
        raise PlaneError(f"Chaves ausentes em {path}: {', '.join(missing)}. Modelo:\n{CONFIG_TEMPLATE}")

    return PlaneConfig(
        workspace=values["PLANE_WORKSPACE"],
        api_url=values.get("PLANE_API_URL", "https://api.plane.so").rstrip("/"),
        app_url=values.get("PLANE_APP_URL", "https://app.plane.so").rstrip("/"),
        token=_read_token(Path(values["PLANE_API_TOKEN_FILE"]).expanduser()),
    )


def _parse(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip("'\"")
    return values


def _read_token(path: Path) -> str:
    if not path.is_file():
        raise PlaneError(f"Arquivo do token não encontrado: {path}.")
    token = path.read_text(encoding="utf-8").strip()
    if not token:
        raise PlaneError(f"Arquivo do token está vazio: {path}.")
    return token
