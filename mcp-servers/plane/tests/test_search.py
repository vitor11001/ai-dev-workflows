"""Busca local de issues."""

import pytest

from plane_mcp.client import PlaneClient
from plane_mcp.config import PlaneError
from plane_mcp.resolver import Resolver
from plane_mcp.search import IssueIndex


@pytest.fixture
def index(client: PlaneClient, resolver: Resolver, clock) -> IssueIndex:
    """Índice ligado ao servidor falso."""
    return IssueIndex(client, resolver, clock)


def search(index: IssueIndex, **filters: object) -> list[str]:
    """Busca com os filtros dados e devolve só os identificadores."""
    defaults = {"text": None, "project": None, "state": None, "assignee": None, "limit": 20}
    rows, _ = index.search(**{**defaults, **filters})
    return [row.issue_id for row in rows]


def test_text_matches_title_and_body(plane, index: IssueIndex) -> None:
    """Exige todas as palavras, em título ou corpo, sem diferenciar acento e maiúscula."""
    plane.add_issue(1, "Erro de AUTENTICAÇÃO")
    plane.add_issue(2, "Tela de acesso", description_html="<p>erro na autenti<strong>cação</strong></p>")
    plane.add_issue(3, "Erro de rede", description_html='<p class="autenticacao">x</p>')
    assert search(index, text="autenticacao erro") == ["PROJ-2", "PROJ-1"]


def test_filters_combine(plane, index: IssueIndex) -> None:
    """Status e responsável se somam ao projeto."""
    plane.add_issue(1, "a", state="st-done", assignees=["us-ana"])
    plane.add_issue(2, "b", state="st-done")
    plane.add_issue(3, "c", assignees=["us-ana"])
    assert search(index, project="PROJ", state="concluído", assignee="ana") == ["PROJ-1"]


def test_limit_keeps_total_and_names(plane, index: IssueIndex) -> None:
    """O total conta além do limite; a linha traz nomes, não IDs."""
    for number in (1, 2, 3):
        plane.add_issue(number, f"i{number}", assignees=["us-ana", "us-saiu"])
    rows, total = index.search(None, "proj", None, None, 1)
    assert total == 3
    assert (rows[0].issue_id, rows[0].name, rows[0].state, rows[0].assignees) == (
        "PROJ-3", "i3", "A fazer", ["ana", "desconhecido"],
    )


def test_cache_refresh_and_invalidate(plane, index: IssueIndex, clock) -> None:
    """O índice vale 5 minutos; refresh e invalidate forçam nova leitura."""
    plane.add_issue(1, "a")
    assert search(index, project="PROJ") == ["PROJ-1"]
    plane.add_issue(2, "b")
    assert search(index, project="PROJ") == ["PROJ-1"]
    assert search(index, project="PROJ", refresh=True) == ["PROJ-2", "PROJ-1"]
    plane.add_issue(3, "c")
    index.invalidate("proj-uuid")
    assert len(search(index, project="PROJ")) == 3
    plane.add_issue(4, "d")
    clock.now = 301
    assert len(search(index, project="PROJ")) == 4


def test_requires_text_or_project(index: IssueIndex) -> None:
    """Busca sem recorte é recusada."""
    with pytest.raises(PlaneError, match="text.*project"):
        search(index, state="A fazer")


def test_all_projects_merge_by_date(plane, index: IssueIndex, second_project: dict) -> None:
    """Sem projeto, procura em todos e ordena pela atualização."""
    plane.add_issue(1, "login antigo", updated_at="2026-01-01")
    plane.add_issue(7, "login novo", project="outro-uuid", state="st-qa", updated_at="2026-02-01")
    assert search(index, text="login") == ["OUTRO-7", "PROJ-1"]


def test_state_from_one_project_does_not_break(plane, index: IssueIndex, second_project: dict) -> None:
    """Status que só um projeto tem filtra nele; inexistente em todos dá erro."""
    plane.add_issue(1, "login")
    plane.add_issue(7, "login", project="outro-uuid", state="st-qa")
    assert search(index, text="login", state="em qa") == ["OUTRO-7"]
    with pytest.raises(PlaneError, match="Status 'xyz'"):
        search(index, text="login", state="xyz")


def test_html_entities_are_searchable(plane, index: IssueIndex) -> None:
    """Entidades HTML e fim de bloco não escondem nem colam palavras."""
    plane.add_issue(1, "x", description_html="<p>P&amp;D</p><p>fim</p>")
    assert search(index, text="p&d fim") == ["PROJ-1"]
    assert search(index, text="dfim") == []


def test_cycle_filters_by_name_or_url_id(plane, index: IssueIndex, cycle: dict) -> None:
    """O cycle vale pelo nome ou pelo ID da URL dele e se soma aos outros filtros."""
    plane.add_issue(1, "a", assignees=["us-ana"])
    plane.add_issue(2, "b", assignees=["us-bia"])
    plane.add_issue(3, "c", assignees=["us-ana"])
    plane.data.cycle_items[cycle["id"]] = ["proj-uuid-wi-1", "proj-uuid-wi-2"]
    assert search(index, cycle="nov30-dez13") == ["PROJ-2", "PROJ-1"]
    assert search(index, project="PROJ", cycle=cycle["id"], assignee="ana") == ["PROJ-1"]


def test_unknown_cycle_lists_options(index: IssueIndex, cycle: dict) -> None:
    """Cycle inexistente dá erro com os nomes válidos."""
    with pytest.raises(PlaneError, match="Cycle 'dez' não encontrado. Opções: Nov30-Dez13"):
        search(index, project="PROJ", cycle="dez")
