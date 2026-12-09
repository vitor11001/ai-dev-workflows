"""Fixtures comuns: servidor falso do Plane, configuração e cliente."""

import asyncio
import importlib.util
import json
import threading
from collections.abc import Callable, Iterator
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import ModuleType

import pytest
from mcp import Client

from plane_mcp.client import PlaneClient
from plane_mcp.config import load_config
from plane_mcp.resolver import Resolver
from plane_mcp.server import build_server

from failures import ToolFailure

FAKE_SERVER_PATH = Path(__file__).resolve().parents[3] / "tests/fixtures/plane_fake_server.py"


def _load_fake_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("plane_fake_server", FAKE_SERVER_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeServer:
    """Servidor falso em execução, com os dados acessíveis ao teste."""

    def __init__(self, state_dir: Path) -> None:
        module = _load_fake_module()
        self.data = module.FakePlane
        self.data.state_dir = state_dir
        self.data.projects = [dict(module.PROJECT)]
        self._log = state_dir / "requests.jsonl"
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), self.data)
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"
        threading.Thread(target=self._server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()

    def requests(self, method: str | None = None) -> list[dict]:
        if not self._log.exists():
            return []
        entries = [json.loads(line) for line in self._log.read_text(encoding="utf-8").splitlines()]
        return [entry for entry in entries if method in (None, entry["method"])]

    def add_issue(self, number: int, name: str, project: str = "proj-uuid", **fields: object) -> dict:
        item = {
            "id": f"{project}-wi-{number}", "sequence_id": number, "project": project, "name": name,
            "description_html": "<p></p>", "state": "st-todo", "assignees": [], "labels": [],
            "priority": "none", "updated_at": f"2026-01-01T00:00:{number:04d}", **fields,
        }
        self.data.work_items[item["id"]] = item
        return item

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


@pytest.fixture
def plane(tmp_path: Path) -> Iterator[FakeServer]:
    """Plane falso com um projeto, dois status, duas labels e dois membros."""
    state_dir = tmp_path / "fake"
    state_dir.mkdir()
    server = FakeServer(state_dir)
    server.data.states["proj-uuid"] = [
        {"id": "st-todo", "name": "A fazer", "group": "unstarted"},
        {"id": "st-done", "name": "Concluído", "group": "completed"},
    ]
    server.data.labels["proj-uuid"] = [{"id": "lb-bug", "name": "Bug"}, {"id": "lb-api", "name": "API"}]
    server.data.members["proj-uuid"] = [
        {"id": "us-ana", "display_name": "ana", "first_name": "Ana", "last_name": "Souza", "email": "ana@exemplo.com"},
        {"id": "us-bia", "display_name": "bia", "first_name": "Bia", "last_name": "Lima", "email": "bia@exemplo.com"},
    ]
    yield server
    server.close()


@pytest.fixture
def config_file(plane: FakeServer, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Configuração que aponta para o servidor falso, ativa em PLANE_CONFIG."""
    token = tmp_path / "token"
    token.write_text("token-de-teste\n", encoding="utf-8")
    path = tmp_path / "plane.env"
    path.write_text(
        f"PLANE_WORKSPACE=ws-teste\nPLANE_API_TOKEN_FILE={token}\n"
        f"PLANE_API_URL={plane.url}\nPLANE_APP_URL=https://plane.exemplo.com\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("PLANE_CONFIG", str(path))
    return path


@pytest.fixture
def client(config_file: Path) -> PlaneClient:
    """Cliente ligado ao servidor falso."""
    return PlaneClient(load_config(), timeout=2)


class FakeClock:
    """Relógio controlado pelo teste."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock() -> FakeClock:
    """Relógio falso para testar a validade dos caches."""
    return FakeClock()


@pytest.fixture
def resolver(client: PlaneClient, clock: FakeClock) -> Resolver:
    """Resolver ligado ao servidor falso."""
    return Resolver(client, clock)


@pytest.fixture
def second_project(plane: FakeServer) -> dict:
    """Segundo projeto, com um status que o primeiro não tem."""
    project = {"id": "outro-uuid", "identifier": "OUTRO", "name": "Outro projeto"}
    plane.data.projects.append(project)
    plane.data.states["outro-uuid"] = [{"id": "st-qa", "name": "Em QA", "group": "started"}]
    return project


@pytest.fixture
def cycle(plane: FakeServer) -> dict:
    """Cycle do projeto, com o ID no formato da URL do Plane."""
    item = {"id": "210c861c-cycle", "name": "Nov30-Dez13", "total_issues": 3, "completed_issues": 1}
    plane.data.cycles["proj-uuid"] = [item]
    return item


@pytest.fixture
def call(config_file: Path) -> Callable[..., str]:
    """Chama uma ferramenta pelo protocolo MCP e devolve o texto; erro vira ToolFailure."""
    server = build_server()

    async def run(name: str, arguments: dict) -> str:
        async with Client(server) as session:
            result = await session.call_tool(name, arguments)
        text = "\n".join(block.text for block in result.content)
        if result.is_error:
            raise ToolFailure(text)
        return text

    return lambda tool, /, **arguments: asyncio.run(run(tool, arguments))
