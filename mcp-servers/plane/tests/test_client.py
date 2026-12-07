"""Chamadas HTTP: paginação, repetição, erros e proteção do token."""

import pytest

from plane_mcp.client import PlaneClient, parse_issue_id
from plane_mcp.config import PlaneError


def test_list_all_joins_pages_in_order(plane, client: PlaneClient) -> None:
    """As 250 issues vêm completas, na ordem e sem repetição."""
    for number in range(1, 251):
        plane.add_issue(number, f"Issue {number}")
    items = client.list_all("projects/proj-uuid/work-items/", {"order_by": "-updated_at"})
    assert [item["sequence_id"] for item in items] == list(range(250, 0, -1))
    assert len(plane.requests()) == 3


def test_list_all_accepts_plain_list(client: PlaneClient) -> None:
    """Membros vêm em lista pura, sem paginação."""
    assert [m["id"] for m in client.list_all("projects/proj-uuid/members/")] == ["us-ana", "us-bia"]


def test_get_retries_once_on_network_failure(plane, client: PlaneClient) -> None:
    """Leitura que cai é repetida uma vez e funciona."""
    plane.data.failures = [{"drop": True}]
    assert client.request("GET", "projects/")["results"]
    assert len(plane.requests()) == 2


def test_get_gives_up_after_second_failure(plane, client: PlaneClient) -> None:
    """Duas quedas seguidas viram erro."""
    plane.data.failures = [{"drop": True}, {"drop": True}]
    with pytest.raises(PlaneError, match="Não foi possível acessar"):
        client.request("GET", "projects/")
    assert len(plane.requests()) == 2


@pytest.mark.parametrize("failure", [{"drop": True}, {"delay": 0.6, "status": 201}, {"status": 502},
                                     {"status": 201, "body": b"<html>"}])
def test_write_never_retries_and_warns_unknown_result(plane, config_file, failure: dict) -> None:
    """Escrita sem resposta confiável não repete e avisa que pode ter sido gravada."""
    client = PlaneClient.from_config(timeout=0.3)
    plane.data.failures = [{"method": "POST", **failure}]
    with pytest.raises(PlaneError, match="confira no Plane antes de repetir"):
        client.request("POST", "projects/proj-uuid/work-items/", {"name": "x"})
    assert len(plane.requests("POST")) == 1


def test_redirect_is_refused(plane, client: PlaneClient) -> None:
    """O token não segue redirecionamento."""
    plane.data.failures = [{"status": 302, "headers": {"Location": f"{plane.url}/outro-host"}}]
    with pytest.raises(PlaneError, match="redirecion"):
        client.request("GET", "projects/")
    assert len(plane.requests()) == 1


@pytest.mark.parametrize(("status", "message"), [(401, "token"), (403, "permissão"), (404, "não encontrad"), (429, "Limite")])
def test_http_errors_are_clear_and_not_retried(plane, client: PlaneClient, status: int, message: str) -> None:
    """Erro HTTP vira mensagem clara, sem repetição e sem vazar o token."""
    plane.data.failures = [{"status": status, "body": {"detail": "recebi token-de-teste"}}]
    with pytest.raises(PlaneError, match=message) as error:
        client.request("GET", "projects/")
    assert "token-de-teste" not in str(error.value)
    assert len(plane.requests()) == 1


def test_error_detail_hides_token(plane, client: PlaneClient) -> None:
    """Detalhe devolvido pela API aparece com o token mascarado."""
    plane.data.failures = [{"status": 400, "body": {"detail": "campo x: token-de-teste"}}]
    with pytest.raises(PlaneError, match="campo x") as error:
        client.request("GET", "projects/")
    assert "token-de-teste" not in str(error.value)


def test_issue_id_and_link(client: PlaneClient) -> None:
    """Identificador é normalizado e o link usa o endereço da interface."""
    assert parse_issue_id(" proj-12 ") == ("PROJ", 12)
    assert client.browse_link("PROJ-12") == "https://plane.exemplo.com/ws-teste/browse/PROJ-12/"
    with pytest.raises(PlaneError, match="PROJ-123"):
        parse_issue_id("../projects")
