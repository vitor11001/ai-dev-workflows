"""Ferramentas de leitura."""

import pytest

from failures import ToolFailure


def test_context_lists_projects(call) -> None:
    """Sem projeto, lista os projetos."""
    assert "PROJ: Projeto de teste" in call("plane_context")


def test_context_of_project(call) -> None:
    """Com projeto, traz status, labels e membros, sem e-mail."""
    text = call("plane_context", project="proj")
    for expected in ("A fazer", "Concluído", "Bug", "ana (Ana Souza)"):
        assert expected in text
    assert "@" not in text


def test_context_lists_cycles(call, cycle: dict) -> None:
    """Os cycles aparecem com o andamento."""
    assert "Cycles: Nov30-Dez13 (1 de 3 concluídas)" in call("plane_context", project="proj")


def test_search_by_cycle(plane, call, cycle: dict) -> None:
    """A ferramenta de busca aceita o cycle sem projeto."""
    plane.add_issue(1, "No cycle", assignees=["us-ana"])
    plane.add_issue(2, "Fora")
    plane.data.cycle_items[cycle["id"]] = ["proj-uuid-wi-1"]
    assert call("search_issues", cycle="Nov30-Dez13").splitlines() == [
        "Mostrando 1 de 1 issues.", "PROJ-1 | No cycle | A fazer | ana",
    ]


def test_context_refresh(plane, call) -> None:
    """Refresh descarta o cache."""
    call("plane_context")
    plane.data.projects.append({"id": "n", "identifier": "NOVO", "name": "Novo"})
    assert "NOVO" not in call("plane_context")
    assert "NOVO" in call("plane_context", refresh=True)


def test_search_output(plane, call) -> None:
    """Uma linha por issue e aviso quando há mais."""
    for number in range(1, 38):
        plane.add_issue(number, f"Título {number}", assignees=["us-ana"])
    lines = call("search_issues", project="PROJ").splitlines()
    assert lines[0] == "Mostrando 20 de 37 issues."
    assert lines[1] == "PROJ-37 | Título 37 | A fazer | ana"
    assert len(lines) == 21


def test_search_without_results(call) -> None:
    """Busca vazia diz que não achou."""
    assert call("search_issues", text="nada") == "Nenhuma issue encontrada."


@pytest.mark.parametrize("limit", [0, 51])
def test_search_limit_range(call, limit: int) -> None:
    """Limite fora de 1 a 50 é recusado."""
    with pytest.raises(ToolFailure, match="limit"):
        call("search_issues", project="PROJ", limit=limit)


def test_get_issue(plane, call) -> None:
    """Traz campos, link e corpo; comentários só quando pedidos."""
    item = plane.add_issue(5, "Título", description_html="<h2>Contexto</h2><p>a <strong>b</strong></p>",
                           assignees=["us-ana"], labels=["lb-bug"], priority="high")
    plane.data.comments[item["id"]] = [
        {"id": "c1", "actor": "us-bia", "created_at": "2026-02-03T10:00:00Z", "comment_html": "<p>olá</p>"}
    ]
    text = call("get_issue", issue_id="proj-5")
    for expected in ("# PROJ-5: Título", "Status: A fazer", "Prioridade: high", "Responsáveis: ana", "Labels: Bug",
                     "https://plane.exemplo.com/ws-teste/browse/PROJ-5/", "## Contexto\n\na **b**"):
        assert expected in text
    assert "olá" not in text
    assert "bia, 2026-02-03:\nolá" in call("get_issue", issue_id="PROJ-5", comments=True)


def test_get_issue_warns_unsupported(plane, call) -> None:
    """Avisa quando o corpo tem conteúdo que o Markdown não mostra."""
    plane.add_issue(5, "t", description_html='<p>a</p><img src="x">')
    assert "imagem" in call("get_issue", issue_id="PROJ-5")


@pytest.mark.parametrize(("issue_id", "message"), [("abc", "PROJ-123"), ("PROJ-999", "não encontrad")])
def test_get_issue_errors(call, issue_id: str, message: str) -> None:
    """Identificador inválido ou inexistente dá erro claro."""
    with pytest.raises(ToolFailure, match=message):
        call("get_issue", issue_id=issue_id)
