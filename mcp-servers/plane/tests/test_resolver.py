"""Tradução de nomes legíveis para os IDs do Plane."""

import pytest

from plane_mcp.config import PlaneError
from plane_mcp.resolver import Resolver


def test_names_ignore_case_and_accents(resolver: Resolver) -> None:
    """Projeto, status e label são achados sem diferenciar maiúsculas e acentos."""
    assert resolver.project("proj")["id"] == "proj-uuid"
    assert resolver.state_id("proj-uuid", "concluido") == "st-done"
    assert resolver.label_ids("proj-uuid", ["bug", "api"]) == ["lb-bug", "lb-api"]


@pytest.mark.parametrize("name", ["ana", "Ana Souza", "ANA@exemplo.com"])
def test_member_by_any_name(resolver: Resolver, name: str) -> None:
    """Membro é achado por nome de exibição, nome completo ou e-mail."""
    assert resolver.member_ids("proj-uuid", [name]) == ["us-ana"]


def test_ambiguous_name_lists_options(plane, resolver: Resolver) -> None:
    """Dois membros com o mesmo nome geram erro com formas de distinguir."""
    plane.data.members["proj-uuid"].append(
        {"id": "us-ana2", "display_name": "ana", "first_name": "Ana", "last_name": "Melo", "email": "am@exemplo.com"}
    )
    with pytest.raises(PlaneError, match="ambíguo.*Ana Souza.*Ana Melo"):
        resolver.member_ids("proj-uuid", ["ana"])
    assert resolver.member_ids("proj-uuid", ["Ana Melo"]) == ["us-ana2"]


def test_partial_name_is_not_guessed(resolver: Resolver) -> None:
    """Nome parcial não é aproximado; o erro traz as opções."""
    with pytest.raises(PlaneError, match="Status 'conc'.*A fazer.*Concluído"):
        resolver.state_id("proj-uuid", "conc")


def test_missing_name_refreshes_once(plane, resolver: Resolver) -> None:
    """Status criado depois do cache é achado na atualização."""
    resolver.state_id("proj-uuid", "A fazer")
    plane.data.states["proj-uuid"].append({"id": "st-new", "name": "Novo", "group": "started"})
    assert resolver.state_id("proj-uuid", "Novo") == "st-new"
    assert len(plane.requests()) == 2


def test_cache_expires(plane, resolver: Resolver, clock) -> None:
    """O cache vale 10 minutos; refresh o descarta."""
    resolver.states("proj-uuid")
    clock.now = 599
    resolver.states("proj-uuid")
    assert len(plane.requests()) == 1
    clock.now = 601
    resolver.states("proj-uuid")
    assert len(plane.requests()) == 2
    resolver.refresh()
    resolver.states("proj-uuid")
    assert len(plane.requests()) == 3
