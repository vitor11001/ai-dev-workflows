"""Tradução de nomes legíveis (projeto, status, label, membro) para os IDs do Plane."""

import time
import unicodedata
from collections.abc import Callable

from plane_mcp.client import PlaneClient
from plane_mcp.config import PlaneError


class NameNotFoundError(PlaneError):
    """O nome informado não existe no projeto."""


class Resolver:
    """Consulta os cadastros do Plane com cache e resolve nomes exatos, sem aproximar."""

    _TTL_SECONDS = 600

    def __init__(self, client: PlaneClient, clock: Callable[[], float] = time.monotonic) -> None:
        self._client = client
        self._clock = clock
        self._cache: dict[str, tuple[float, list[dict]]] = {}

    def projects(self) -> list[dict]:
        """Projetos do workspace."""
        return self._cached("projects/")

    def states(self, project_id: str) -> list[dict]:
        """Status do projeto."""
        return self._cached(f"projects/{project_id}/states/")

    def labels(self, project_id: str) -> list[dict]:
        """Labels do projeto."""
        return self._cached(f"projects/{project_id}/labels/")

    def members(self, project_id: str) -> list[dict]:
        """Membros do projeto."""
        return self._cached(f"projects/{project_id}/members/")

    def cycles(self, project_id: str) -> list[dict]:
        """Cycles do projeto."""
        return self._cached(f"projects/{project_id}/cycles/")

    def project(self, identifier: str) -> dict:
        """Projeto pelo identificador (ex.: `PROJ`)."""
        return self._find("Projeto", "projects/", identifier, lambda p: [p["identifier"]], lambda p: p["identifier"])

    def state_id(self, project_id: str, name: str) -> str:
        """ID do status pelo nome."""
        path = f"projects/{project_id}/states/"
        return self._find("Status", path, name, lambda s: [s["name"]], lambda s: s["name"])["id"]

    def cycle(self, project_id: str, name: str) -> dict:
        """Cycle pelo nome ou pelo ID que aparece na URL dele."""
        path = f"projects/{project_id}/cycles/"
        return self._find("Cycle", path, name, lambda c: [c["name"], c["id"]], lambda c: c["name"])

    def label_ids(self, project_id: str, names: list[str]) -> list[str]:
        """IDs das labels pelos nomes."""
        path = f"projects/{project_id}/labels/"
        return [self._find("Label", path, name, lambda x: [x["name"]], lambda x: x["name"])["id"] for name in names]

    def member_ids(self, project_id: str, names: list[str]) -> list[str]:
        """IDs dos membros por nome de exibição, nome completo ou e-mail."""
        path = f"projects/{project_id}/members/"
        return [self._find("Membro", path, name, self._member_keys, self.member_label)["id"] for name in names]

    def refresh(self) -> None:
        """Descarta todo o cache."""
        self._cache.clear()

    @staticmethod
    def member_label(member: dict) -> str:
        """Nome do membro para exibição, sem e-mail."""
        full_name = Resolver._full_name(member)
        display = member.get("display_name") or full_name
        return f"{display} ({full_name})" if full_name and full_name != display else display

    @staticmethod
    def normalize(text: str) -> str:
        """Texto sem acentos e sem diferença de maiúsculas, para comparação."""
        decomposed = unicodedata.normalize("NFKD", text)
        return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold().strip()

    @staticmethod
    def _full_name(member: dict) -> str:
        return f"{member.get('first_name') or ''} {member.get('last_name') or ''}".strip()

    @staticmethod
    def _member_keys(member: dict) -> list[str]:
        return [member.get("display_name") or "", Resolver._full_name(member), member.get("email") or ""]

    def _cached(self, path: str) -> list[dict]:
        expires, items = self._cache.get(path, (0.0, []))
        if path in self._cache and self._clock() < expires:
            return items
        items = self._client.list_all(path)
        self._cache[path] = (self._clock() + self._TTL_SECONDS, items)
        return items

    def _find(
        self, kind: str, path: str, name: str, keys: Callable[[dict], list[str]], label: Callable[[dict], str]
    ) -> dict:
        wanted = self.normalize(name)
        if not wanted:
            raise PlaneError(f"{kind} vazio. Informe um nome.")

        def matches() -> list[dict]:
            return [item for item in self._cached(path) if wanted in map(self.normalize, keys(item))]

        found = matches()
        if not found:
            self._cache.pop(path, None)
            found = matches()
        if not found:
            options = ", ".join(label(item) for item in self._cached(path))
            raise NameNotFoundError(f"{kind} '{name}' não encontrado. Opções: {options}.")
        if len(found) > 1:
            options = ", ".join(label(item) for item in found)
            raise PlaneError(f"{kind} '{name}' é ambíguo. Use o nome completo ou o e-mail. Opções: {options}.")
        return found[0]
