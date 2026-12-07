"""Ferramentas de escrita."""

from pathlib import Path

import pytest

from failures import ToolFailure


@pytest.fixture
def body_file(tmp_path: Path) -> str:
    """Corpo de issue com dois checkboxes."""
    path = tmp_path / "issue.md"
    path.write_text("## Contexto\n\n**oi**\n\n- [ ] a\n- [ ] b\n", encoding="utf-8")
    return str(path)


def writes(plane) -> list[dict]:
    """Requisições de escrita recebidas."""
    return plane.requests("POST") + plane.requests("PATCH")


def test_create_issue(plane, call, body_file: str) -> None:
    """Resolve os nomes, envia o HTML e confere a checklist."""
    text = call("create_issue", project="proj", name="Título", description_file=body_file, state="a fazer",
                assignees=["Ana Souza"], priority="high", labels=["bug"])
    assert text == ("Criada: PROJ-1\nLink: https://plane.exemplo.com/ws-teste/browse/PROJ-1/\n"
                    "Checklist: 2 checkboxes conferidos")
    body = writes(plane)[0]["body"]
    assert "<strong>oi</strong>" in body.pop("description_html")
    assert body == {"name": "Título", "state": "st-todo", "assignees": ["us-ana"], "priority": "high",
                    "labels": ["lb-bug"]}


def test_create_sends_only_given_fields(plane, call, body_file: str) -> None:
    """Campo omitido fica com o padrão do Plane."""
    call("create_issue", project="PROJ", name="x", description_file=body_file)
    assert set(writes(plane)[0]["body"]) == {"name", "description_html"}


@pytest.mark.parametrize("failure", [{"status": 500}, {"status": 200, "body": {"description_html": "<p>x</p>"}}])
def test_create_reports_id_when_check_fails(plane, call, body_file: str, failure: dict) -> None:
    """Issue criada com conferência falha devolve o ID e o aviso, para não ser criada de novo."""
    plane.data.failures = [{"path": "work-items/wi-1/", **failure}]
    text = call("create_issue", project="PROJ", name="x", description_file=body_file)
    assert "Criada: PROJ-1" in text and "Checklist: não conferid" in text


@pytest.mark.parametrize(("name", "content", "message"), [
    ("a.txt", "x", r"\.md"), ("a.md", None, "não encontrado"), ("a.md", "x" * (1024 * 1024 + 1), "1 MB"),
    ("a.md", "", "vazio"),
])
def test_invalid_file_writes_nothing(plane, call, tmp_path: Path, name: str, content: str | None, message: str) -> None:
    """Arquivo inválido é recusado antes de qualquer escrita."""
    path = tmp_path / name
    if content is not None:
        path.write_text(content, encoding="utf-8")
    with pytest.raises(ToolFailure, match=message):
        call("create_issue", project="PROJ", name="x", description_file=str(path))
    assert writes(plane) == []


def test_relative_path_and_disguised_link_are_refused(plane, call, tmp_path: Path) -> None:
    """Caminho relativo e link .md para outro tipo de arquivo são recusados."""
    (tmp_path / "segredo.key").write_text("x", encoding="utf-8")
    (tmp_path / "link.md").symlink_to(tmp_path / "segredo.key")
    with pytest.raises(ToolFailure, match="absoluto"):
        call("create_issue", project="PROJ", name="x", description_file="issue.md")
    with pytest.raises(ToolFailure, match=r"\.md"):
        call("create_issue", project="PROJ", name="x", description_file=str(tmp_path / "link.md"))
    assert writes(plane) == []


@pytest.mark.parametrize("fields", [{"state": "xyz"}, {"labels": ["xyz"]}, {"assignees": ["xyz"]},
                                    {"priority": "altíssima"}, {"name": " "}])
def test_invalid_field_writes_nothing(plane, call, body_file: str, fields: dict) -> None:
    """Nome ou prioridade inválidos falham antes de escrever, ao criar e ao editar."""
    plane.add_issue(1, "t")
    with pytest.raises(ToolFailure):
        call("create_issue", **{"project": "PROJ", "name": "x", "description_file": body_file, **fields})
    with pytest.raises(ToolFailure):
        call("update_issue", issue_id="PROJ-1", **fields)
    assert writes(plane) == []


def test_update_sends_only_given_fields(plane, call) -> None:
    """Edita só o informado; lista vazia limpa."""
    plane.add_issue(1, "t", labels=["lb-bug"])
    text = call("update_issue", issue_id="proj-1", state="Concluído", labels=[])
    assert writes(plane)[0]["body"] == {"state": "st-done", "labels": []}
    assert text == ("Atualizada: PROJ-1\nLink: https://plane.exemplo.com/ws-teste/browse/PROJ-1/\n"
                    "Campos: state, labels")


def test_update_without_fields(plane, call) -> None:
    """Edição sem campos é recusada."""
    plane.add_issue(1, "t")
    with pytest.raises(ToolFailure, match="ao menos um campo"):
        call("update_issue", issue_id="PROJ-1")


def test_unsupported_body_is_not_overwritten(plane, call, body_file: str) -> None:
    """Corpo com imagem só é trocado com autorização explícita."""
    plane.add_issue(1, "t", description_html='<p>a</p><img src="x">')
    with pytest.raises(ToolFailure, match="imagem"):
        call("update_issue", issue_id="PROJ-1", description_file=body_file)
    assert writes(plane) == []
    text = call("update_issue", issue_id="PROJ-1", description_file=body_file, replace_unsupported=True)
    assert "2 checkboxes conferidos" in text


def test_state_change_ignores_unsupported_body(plane, call) -> None:
    """Mudar o status não depende do corpo."""
    plane.add_issue(1, "t", description_html='<img src="x">')
    assert "Campos: state" in call("update_issue", issue_id="PROJ-1", state="Concluído")


def test_add_comment(plane, call) -> None:
    """Comentário em Markdown vai como HTML; vazio é recusado."""
    plane.add_issue(1, "t")
    assert "Comentário adicionado: PROJ-1" in call("add_comment", issue_id="PROJ-1", text="**oi**")
    assert writes(plane)[0]["body"] == {"comment_html": "<p><strong>oi</strong></p>"}
    with pytest.raises(ToolFailure, match="vazio"):
        call("add_comment", issue_id="PROJ-1", text="  ")


def test_write_renews_search(plane, call, body_file: str) -> None:
    """A busca depois da escrita já vê a mudança, mesmo se o resultado for desconhecido."""
    plane.add_issue(9, "antiga")
    call("search_issues", project="PROJ")
    call("create_issue", project="PROJ", name="nova", description_file=body_file)
    assert "nova" in call("search_issues", project="PROJ")
    plane.data.failures = [{"method": "POST", "status": 502}]
    with pytest.raises(ToolFailure, match="antes de repetir"):
        call("create_issue", project="PROJ", name="x", description_file=body_file)
    plane.add_issue(10, "gravada apesar do erro")
    assert "gravada apesar do erro" in call("search_issues", project="PROJ")
