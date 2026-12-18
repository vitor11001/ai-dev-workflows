"""Operações do Plane oferecidas pelas ferramentas, com a resposta em texto curto."""

from dataclasses import dataclass
from typing import Any, Self

from plane_mcp.client import PlaneClient, parse_issue_id
from plane_mcp.config import PlaneError
from plane_mcp.content import count_task_items, html_to_markdown, markdown_to_html, unsupported_elements
from plane_mcp.description import read_description
from plane_mcp.resolver import Resolver
from plane_mcp.search import IssueIndex


@dataclass(frozen=True)
class IssueFields:
    """Campos de uma issue a gravar, com nomes legíveis; `None` deixa o campo como está."""

    name: str | None = None
    description_file: str | None = None
    state: str | None = None
    assignees: list[str] | None = None
    priority: str | None = None
    labels: list[str] | None = None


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
        """Projetos do workspace ou os cadastros e cycles de um projeto."""
        if refresh:
            self._resolver.refresh()
        if not project:
            return "\n".join(f"{item['identifier']}: {item['name']}" for item in self._resolver.projects())
        found = self._resolver.project(project)
        states = [f"{item['name']} ({item['group']})" for item in self._resolver.states(found["id"])]
        labels = [item["name"] for item in self._resolver.labels(found["id"])]
        members = [Resolver.member_label(item) for item in self._resolver.members(found["id"])]
        cycles = [self._cycle_label(item) for item in self._resolver.cycles(found["id"])]
        return (
            f"{found['identifier']}: {found['name']}\nStatus: {self._join(states)}\n"
            f"Labels: {self._join(labels)}\nMembros: {self._join(members)}\nCycles: {self._join(cycles)}"
        )

    def search(
        self, text: str | None, project: str | None, state: str | None, assignee: str | None,
        limit: int, refresh: bool, cycle: str | None = None,
    ) -> str:
        """Uma linha por issue: ID, título, status e responsáveis."""
        rows, total = self._index.search(text, project, state, assignee, limit, refresh, cycle)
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

    def create(self, project: str, fields: IssueFields) -> str:
        """Cria a issue e confere a checklist gravada."""
        found = self._resolver.project(project)
        path = f"projects/{found['id']}/work-items/"
        payload = self._payload(found["id"], fields)
        created = self._write("POST", path, payload, found["id"])
        issue_id = f"{found['identifier']}-{created['sequence_id']}"
        check = self._check_tasks(f"{path}{created['id']}/", payload)
        return f"Criada: {issue_id}\nLink: {self._client.browse_link(issue_id)}\nChecklist: {check}"

    def update(self, issue_id: str, fields: IssueFields, replace_unsupported: bool) -> str:
        """Grava só os campos informados; não troca corpo que perderia conteúdo sem autorização."""
        issue_id, issue = self._load(issue_id)
        payload = self._payload(issue["project"], fields)
        if not payload:
            raise PlaneError("Informe ao menos um campo para atualizar.")
        lost = unsupported_elements(issue.get("description_html") or "") if "description_html" in payload else []
        if lost and not replace_unsupported:
            raise PlaneError(
                f"Trocar o corpo de {issue_id} apagaria: {', '.join(lost)}. Nada foi alterado. "
                "Use replace_unsupported=true só se o usuário autorizar essa perda."
            )
        path = f"projects/{issue['project']}/work-items/{issue['id']}/"
        self._write("PATCH", path, payload, issue["project"])
        lines = [f"Atualizada: {issue_id}", f"Link: {self._client.browse_link(issue_id)}",
                 f"Campos: {', '.join(payload)}"]
        if "description_html" in payload:
            lines.append(f"Checklist: {self._check_tasks(path, payload)}")
        return "\n".join(lines)

    def comment(self, issue_id: str, text: str) -> str:
        """Adiciona um comentário escrito em Markdown."""
        if not text.strip():
            raise PlaneError("Comentário vazio.")
        issue_id, issue = self._load(issue_id)
        path = f"projects/{issue['project']}/work-items/{issue['id']}/comments/"
        self._write("POST", path, {"comment_html": markdown_to_html(text)}, issue["project"])
        return f"Comentário adicionado: {issue_id}\nLink: {self._client.browse_link(issue_id)}"

    def _payload(self, project_id: str, fields: IssueFields) -> dict[str, object]:
        """Valida e traduz os campos para o formato da API, antes de qualquer escrita."""
        payload: dict[str, object] = {}
        if fields.name is not None:
            payload["name"] = fields.name.strip()
            if not payload["name"]:
                raise PlaneError("O título da issue está vazio.")
        if fields.description_file is not None:
            payload["description_html"] = markdown_to_html(read_description(fields.description_file))
        if fields.state is not None:
            payload["state"] = self._resolver.state_id(project_id, fields.state)
        if fields.assignees is not None:
            payload["assignees"] = self._resolver.member_ids(project_id, fields.assignees)
        if fields.priority is not None:
            payload["priority"] = fields.priority
        if fields.labels is not None:
            payload["labels"] = self._resolver.label_ids(project_id, fields.labels)
        return payload

    def _write(self, method: str, path: str, payload: dict[str, object], project_id: str) -> Any:
        try:
            return self._client.request(method, path, payload)
        finally:
            # Também em erro: a escrita pode ter sido gravada sem resposta.
            self._index.invalidate(project_id)

    def _check_tasks(self, path: str, payload: dict[str, object]) -> str:
        """Confere os checkboxes gravados; falha vira aviso, porque a escrita já aconteceu."""
        expected = count_task_items(str(payload["description_html"]))
        try:
            stored = count_task_items(self._client.request("GET", path).get("description_html") or "")
        except PlaneError as exc:
            return f"não conferida ({exc})"
        if stored != expected:
            return f"não conferida: esperados {expected} checkboxes, gravados {stored}"
        return f"{stored} checkboxes conferidos"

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
    def _cycle_label(cycle: dict) -> str:
        """Nome e andamento do cycle.

        Sem datas: o campo `timezone` do cycle não acompanha o fuso em que as datas foram gravadas
        (no MONV4, cycles em "UTC" guardam a meia-noite de Brasília), e convertê-las erraria o dia.
        """
        return f"{cycle['name']} ({cycle.get('completed_issues') or 0} de {cycle.get('total_issues') or 0} concluídas)"

    @staticmethod
    def _join(names: list[str]) -> str:
        return ", ".join(names) or "nenhum"
