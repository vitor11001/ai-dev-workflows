"""Busca local de issues: a API do Plane ignora filtros e só procura no título."""

import html
import re
import time
from collections.abc import Callable
from dataclasses import dataclass

from plane_mcp.client import PlaneClient
from plane_mcp.config import PlaneError
from plane_mcp.resolver import NameNotFoundError, Resolver


@dataclass(frozen=True)
class IssueRow:
    """Linha do resultado da busca."""

    issue_id: str
    name: str
    state: str
    assignees: list[str]


@dataclass(frozen=True)
class _IndexedIssue:
    issue: dict
    searchable: str


class IssueIndex:
    """Guarda as issues de cada projeto por alguns minutos e filtra em memória."""

    _TTL_SECONDS = 300
    _PARAMS = {
        "order_by": "-updated_at",
        "fields": "id,name,sequence_id,state,assignees,description_html,updated_at",
    }
    _INLINE_TAG = re.compile(r"</?(?:strong|em|code|a|span|u|s)\b[^>]*>")
    _ANY_TAG = re.compile(r"<[^>]+>")

    def __init__(self, client: PlaneClient, resolver: Resolver, clock: Callable[[], float] = time.monotonic) -> None:
        self._client = client
        self._resolver = resolver
        self._clock = clock
        self._cache: dict[str, tuple[float, list[_IndexedIssue]]] = {}

    def search(
        self, text: str | None, project: str | None, state: str | None, assignee: str | None,
        limit: int, refresh: bool = False,
    ) -> tuple[list[IssueRow], int]:
        """Devolve até `limit` issues, da mais recente para a mais antiga, e o total encontrado."""
        words = Resolver.normalize(text or "").split()
        if not words and not project:
            raise PlaneError("Informe ao menos `text` ou `project` para buscar.")
        if refresh:
            self._cache.clear()

        found: list[tuple[dict, dict]] = []
        for target, state_id, member_id in self._targets(project, state, assignee):
            found.extend(
                (target, entry.issue) for entry in self._issues(target["id"])
                if self._matches(entry, words, state_id, member_id)
            )
        found.sort(key=lambda pair: pair[1].get("updated_at") or "", reverse=True)
        return [self._row(target, issue) for target, issue in found[:limit]], len(found)

    def invalidate(self, project_id: str) -> None:
        """Descarta as issues guardadas do projeto."""
        self._cache.pop(project_id, None)

    def _targets(
        self, project: str | None, state: str | None, assignee: str | None
    ) -> list[tuple[dict, str | None, str | None]]:
        """Projetos a varrer, com os filtros resolvidos; pula os que não têm o status ou o membro."""
        if project:
            return [self._resolve(self._resolver.project(project), state, assignee)]
        targets: list[tuple[dict, str | None, str | None]] = []
        error: NameNotFoundError | None = None
        for candidate in self._resolver.projects():
            try:
                targets.append(self._resolve(candidate, state, assignee))
            except NameNotFoundError as exc:
                error = exc
        if not targets and error:
            raise error
        return targets

    def _resolve(self, project: dict, state: str | None, assignee: str | None) -> tuple[dict, str | None, str | None]:
        state_id = self._resolver.state_id(project["id"], state) if state else None
        member_id = self._resolver.member_ids(project["id"], [assignee])[0] if assignee else None
        return project, state_id, member_id

    def _issues(self, project_id: str) -> list[_IndexedIssue]:
        expires, entries = self._cache.get(project_id, (0.0, []))
        if project_id in self._cache and self._clock() < expires:
            return entries
        issues = self._client.list_all(f"projects/{project_id}/work-items/", self._PARAMS)
        entries = [_IndexedIssue(issue, self._searchable(issue)) for issue in issues]
        self._cache[project_id] = (self._clock() + self._TTL_SECONDS, entries)
        return entries

    def _searchable(self, issue: dict) -> str:
        body = self._ANY_TAG.sub(" ", self._INLINE_TAG.sub("", issue.get("description_html") or ""))
        return Resolver.normalize(f"{issue['name']} {html.unescape(body)}")

    @staticmethod
    def _matches(entry: _IndexedIssue, words: list[str], state_id: str | None, member_id: str | None) -> bool:
        return (
            all(word in entry.searchable for word in words)
            and state_id in (None, entry.issue.get("state"))
            and (member_id is None or member_id in (entry.issue.get("assignees") or []))
        )

    def _row(self, project: dict, issue: dict) -> IssueRow:
        states = {item["id"]: item["name"] for item in self._resolver.states(project["id"])}
        members = {item["id"]: item.get("display_name") or "" for item in self._resolver.members(project["id"])}
        return IssueRow(
            issue_id=f"{project['identifier']}-{issue['sequence_id']}",
            name=issue["name"],
            state=states.get(issue.get("state"), "desconhecido"),
            assignees=[members.get(member_id, "desconhecido") for member_id in issue.get("assignees") or []],
        )
