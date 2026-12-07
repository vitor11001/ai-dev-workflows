"""Operações do Plane oferecidas pelas ferramentas, com a resposta em texto curto."""

from typing import Self

from plane_mcp.client import PlaneClient, parse_issue_id
from plane_mcp.content import html_to_markdown, unsupported_elements
from plane_mcp.resolver import Resolver
from plane_mcp.search import IssueIndex


class PlaneService:
    """Reúne cliente, nomes e busca para atender às ferramentas."""

    def __init__(self, client: PlaneClient) -> None:
        self._client = client
        self._resolver = Resolver(client)
        self._index = IssueIndex(client, self._resolver)

    @classmethod
    def from_config(cls) -> Self:
        """Cria o serviço a partir do arquivo de configuração."""
        return cls(PlaneClient.from_config())

    def context(self, project: str | None, refresh: bool) -> str:
        """Projetos do workspace ou os cadastros de um projeto."""
        if refresh:
            self._resolver.refresh()
        if not project:
            return "\n".join(f"{item['identifier']}: {item['name']}" for item in self._resolver.projects())
        found = self._resolver.project(project)
        states = [f"{item['name']} ({item['group']})" for item in self._resolver.states(found["id"])]
        labels = [item["name"] for item in self._resolver.labels(found["id"])]
        members = [Resolver.member_label(item) for item in self._resolver.members(found["id"])]
        return (
            f"{found['identifier']}: {found['name']}\nStatus: {self._join(states)}\n"
            f"Labels: {self._join(labels)}\nMembros: {self._join(members)}"
        )

    def search(
        self, text: str | None, project: str | None, state: str | None, assignee: str | None,
        limit: int, refresh: bool,
    ) -> str:
        """Uma linha por issue: ID, título, status e responsáveis."""
        rows, total = self._index.search(text, project, state, assignee, limit, refresh)
        if not rows:
            return "Nenhuma issue encontrada."
        lines = [f"{row.issue_id} | {row.name} | {row.state} | {self._join(row.assignees)}" for row in rows]
        return "\n".join([f"Mostrando {len(rows)} de {total} issues.", *lines])

    def get(self, issue_id: str, comments: bool) -> str:
        """Campos, link e corpo da issue em Markdown, com comentários se pedidos."""
        issue_id, issue = self._load(issue_id)
        project_id = issue["project"]
        body = issue.get("description_html") or ""
        lost = unsupported_elements(body)
        parts = [
            f"# {issue_id}: {issue['name']}",
            f"Status: {self._names(self._resolver.states(project_id), [issue.get('state')])} · "
            f"Prioridade: {issue.get('priority') or 'none'} · "
            f"Responsáveis: {self._member_names(project_id, issue.get('assignees') or [])} · "
            f"Labels: {self._names(self._resolver.labels(project_id), issue.get('labels') or [])}\n"
            f"Link: {self._client.browse_link(issue_id)}",
            *([f"Conteúdo não exibido por completo: {', '.join(lost)}."] if lost else []),
            html_to_markdown(body).strip(),
        ]
        if comments:
            parts.append(self._comments(project_id, issue["id"]))
        return "\n\n".join(part for part in parts if part)

    def _load(self, issue_id: str) -> tuple[str, dict]:
        """Busca a issue e devolve o identificador normalizado junto."""
        project, number = parse_issue_id(issue_id)
        normalized = f"{project}-{number}"
        return normalized, self._client.request("GET", f"work-items/{normalized}/")

    def _comments(self, project_id: str, item_id: str) -> str:
        comments = self._client.list_all(f"projects/{project_id}/work-items/{item_id}/comments/")
        rendered = [
            f"{self._member_names(project_id, [comment.get('actor')])}, {(comment.get('created_at') or '')[:10]}:\n"
            f"{html_to_markdown(comment.get('comment_html') or '').strip()}"
            for comment in sorted(comments, key=lambda item: item.get("created_at") or "")
        ]
        return "\n\n".join(["## Comentários", *(rendered or ["Nenhum comentário."])])

    def _member_names(self, project_id: str, ids: list[str | None]) -> str:
        members = [{"id": item["id"], "name": item.get("display_name") or ""} for item in self._resolver.members(project_id)]
        return self._names(members, ids)

    def _names(self, items: list[dict], ids: list[str | None]) -> str:
        names = {item["id"]: item["name"] for item in items}
        return self._join([names.get(item_id, "desconhecido") for item_id in ids])

    @staticmethod
    def _join(names: list[str]) -> str:
        return ", ".join(names) or "nenhum"
