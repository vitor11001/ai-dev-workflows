"""Servidor falso da API v1 do Plane para os testes do cliente do Plane.

Guarda os dados em memória, exige o header `X-API-Key` e registra cada requisição em
`<estado>/requests.jsonl` para o teste conferir o que foi enviado. `failures` programa falhas:
cada item casa com a próxima requisição do mesmo método e é consumido por ela.
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

EXPECTED_TOKEN = "token-de-teste"
WORKSPACE = "ws-teste"
PROJECT = {"id": "proj-uuid", "identifier": "PROJ", "name": "Projeto de teste"}


class FakePlane(BaseHTTPRequestHandler):
    """Implementa só as rotas usadas pelo cliente do Plane."""

    state_dir: Path
    projects: list[dict] = [PROJECT]
    work_items: dict[str, dict] = {}
    states: dict[str, list[dict]] = {}
    labels: dict[str, list[dict]] = {}
    members: dict[str, list[dict]] = {}
    comments: dict[str, list[dict]] = {}
    cycles: dict[str, list[dict]] = {}
    cycle_items: dict[str, list[str]] = {}
    failures: list[dict] = []

    def log_message(self, *args: object) -> None:  # silencia o log padrão no stderr
        return

    def _record(self, body: dict | None) -> None:
        with (self.state_dir / "requests.jsonl").open("a", encoding="utf-8") as log:
            log.write(json.dumps({"method": self.command, "path": self.path, "body": body}) + "\n")

    def _reply(self, status: int, payload: object, headers: dict[str, str] | None = None) -> None:
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def _body(self) -> dict | None:
        length = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(length)) if length else None

    def _fail(self) -> bool:
        """Aplica a falha programada para esta requisição, se houver."""
        for failure in self.failures:
            if failure.get("method", "GET") == self.command and failure.get("path", "") in self.path:
                break
        else:
            return False
        self.failures.remove(failure)
        if failure.get("delay"):
            time.sleep(failure["delay"])
        if failure.get("drop"):
            self.close_connection = True
            return True
        self._reply(failure["status"], failure.get("body", {"detail": "falha"}), failure.get("headers"))
        return True

    def _reply_page(self, items: list[dict]) -> None:
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query))
        per_page = int(query.get("per_page", 100))
        page = int(query.get("cursor", f"{per_page}:0:0").split(":")[1])
        has_next = (page + 1) * per_page < len(items)
        self._reply(200, {
            "results": items[page * per_page:(page + 1) * per_page],
            "next_page_results": has_next,
            "next_cursor": f"{per_page}:{page + 1}:0",
            "total_pages": -(-len(items) // per_page),
        })

    def _handle(self) -> None:
        body = self._body()
        self._record(body)
        if self._fail():
            return
        if self.headers.get("X-API-Key") != EXPECTED_TOKEN:
            self._reply(401, {"detail": "invalid token"})
            return

        base = f"/api/v1/workspaces/{WORKSPACE}/"
        path = self.path.split("?", 1)[0]
        if not path.startswith(base):
            self._reply(404, {"detail": "workspace"})
            return
        route = path[len(base):]

        if self.command == "GET" and route == "projects/":
            self._reply_page(self.projects)
            return

        match = re.fullmatch(r"work-items/(\w+)-(\d+)/", route)
        if self.command == "GET" and match:
            self._reply_item_by_sequence(match.group(1), int(match.group(2)))
            return

        for project in self.projects:
            prefix = f"projects/{project['id']}/"
            if route.startswith(prefix):
                self._handle_project(project["id"], route[len(prefix):], body)
                return
        self._reply(404, {"detail": "not found"})

    def _reply_item_by_sequence(self, identifier: str, sequence_id: int) -> None:
        project_ids = {p["id"] for p in self.projects if p["identifier"] == identifier}
        for item in self.work_items.values():
            if item["project"] in project_ids and item["sequence_id"] == sequence_id:
                self._reply(200, item)
                return
        self._reply(404, {"detail": "not found"})

    def _handle_project(self, project_id: str, route: str, body: dict | None) -> None:
        if route == "members/":
            self._reply(200, self.members.get(project_id, []))
            return
        if route in {"states/", "labels/"}:
            self._reply_page(getattr(self, route.rstrip("/")).get(project_id, []))
            return
        if route == "cycles/":
            self._reply_page(self.cycles.get(project_id, []))
            return
        match = re.fullmatch(r"cycles/([\w-]+)/cycle-issues/", route)
        if match:
            item_ids = self.cycle_items.get(match.group(1), [])
            self._reply_page([self.work_items[item_id] for item_id in item_ids])
            return
        if route == "work-items/" and self.command == "GET":
            items = [item for item in self.work_items.values() if item["project"] == project_id]
            self._reply_page(sorted(items, key=lambda item: item.get("updated_at", ""), reverse=True))
            return
        if route == "work-items/" and self.command == "POST":
            sequence_id = len(self.work_items) + 1
            item = {"id": f"wi-{sequence_id}", "sequence_id": sequence_id, "project": project_id, **(body or {})}
            self.work_items[item["id"]] = item
            self._reply(201, item)
            return

        match = re.fullmatch(r"work-items/([\w-]+)/(comments/)?", route)
        if not match or match.group(1) not in self.work_items:
            self._reply(404, {"detail": "not found"})
            return
        item = self.work_items[match.group(1)]
        if not match.group(2):
            if self.command == "PATCH":
                item.update(body or {})
            self._reply(200, item)
            return
        comments = self.comments.setdefault(item["id"], [])
        if self.command == "GET":
            self._reply_page(comments)
            return
        comments.append({"id": f"c-{len(comments) + 1}", "actor": "", "created_at": "", **(body or {})})
        self._reply(201, comments[-1])

    do_GET = do_POST = do_PATCH = _handle


def main() -> None:
    state_dir = Path(sys.argv[1])
    FakePlane.state_dir = state_dir
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakePlane)
    (state_dir / "port").write_text(str(server.server_address[1]), encoding="utf-8")
    server.serve_forever()


if __name__ == "__main__":
    main()
