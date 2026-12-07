"""Chamadas HTTP autenticadas à API v1 do Plane."""

import http.client
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Self

from plane_mcp.config import PlaneConfig, PlaneError, load_config


class _RefuseRedirects(urllib.request.HTTPRedirectHandler):
    """Impede que o header com o token siga para outro endereço."""

    def redirect_request(self, *args: object, **kwargs: object) -> None:
        return None


class PlaneClient:
    """Cliente da API: leituras repetem uma vez em falha de rede; escritas nunca repetem."""

    _PER_PAGE = 100
    _MAX_PARALLEL_PAGES = 4
    _UNKNOWN_RESULT = " A alteração pode ter sido gravada: confira no Plane antes de repetir."
    _STATUS_MESSAGES = {
        401: "Plane recusou o token (HTTP 401). Confira o arquivo do token.",
        403: "Sem permissão no Plane para esta operação (HTTP 403).",
        404: "Item não encontrado no Plane (HTTP 404).",
    }

    def __init__(self, config: PlaneConfig, timeout: float = 30.0) -> None:
        self._config = config
        self._timeout = timeout
        self._opener = urllib.request.build_opener(_RefuseRedirects)

    @classmethod
    def from_config(cls, timeout: float = 30.0) -> Self:
        """Cria o cliente a partir do arquivo de configuração."""
        return cls(load_config(), timeout)

    def request(self, method: str, path: str, payload: dict[str, object] | None = None) -> Any:
        """Executa a chamada e devolve o JSON da resposta; toda falha vira `PlaneError`."""
        is_read = method == "GET"
        for is_last_attempt in (False, True) if is_read else (True,):
            try:
                body = self._send(method, path, payload)
                return json.loads(body) if body else {}
            except urllib.error.HTTPError as exc:
                raise self._http_error(exc, is_read) from None
            except ValueError:
                suffix = "" if is_read else self._UNKNOWN_RESULT
                raise PlaneError(f"O Plane devolveu uma resposta que não é JSON.{suffix}") from None
            except (OSError, http.client.HTTPException) as exc:
                if is_last_attempt:
                    suffix = "" if is_read else self._UNKNOWN_RESULT
                    raise PlaneError(f"Não foi possível acessar o Plane: {self._mask(str(exc))}.{suffix}") from None
        raise AssertionError("inalcançável")

    def list_all(self, path: str, params: dict[str, str] | None = None) -> list[dict]:
        """Lista todos os itens; busca as páginas seguintes em paralelo, mantendo a ordem."""
        first = self._page(path, params, None)
        if isinstance(first, list):
            return first
        pages = [first]
        cursors = [f"{self._PER_PAGE}:{number}:0" for number in range(1, first.get("total_pages") or 1)]
        with ThreadPoolExecutor(self._MAX_PARALLEL_PAGES) as pool:
            pages.extend(pool.map(lambda cursor: self._page(path, params, cursor), cursors))
        while pages[-1].get("next_page_results"):
            pages.append(self._page(path, params, pages[-1]["next_cursor"]))
        # Uma issue alterada durante a leitura pode mudar de página e aparecer duas vezes.
        return list({item["id"]: item for page in pages for item in page.get("results", [])}.values())

    def browse_link(self, issue_id: str) -> str:
        """Monta o link da issue na interface web."""
        return f"{self._config.app_url}/{self._config.workspace}/browse/{issue_id}/"

    def _page(self, path: str, params: dict[str, str] | None, cursor: str | None) -> Any:
        query = {"per_page": str(self._PER_PAGE), **(params or {}), **({"cursor": cursor} if cursor else {})}
        return self.request("GET", f"{path}?{urllib.parse.urlencode(query)}")

    def _send(self, method: str, path: str, payload: dict[str, object] | None) -> str:
        url = f"{self._config.api_url}/api/v1/workspaces/{self._config.workspace}/{path.lstrip('/')}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {
            "X-API-Key": self._config.token, "Content-Type": "application/json", "Accept": "application/json",
        }
        request = urllib.request.Request(url, data=data, method=method, headers=headers)
        with self._opener.open(request, timeout=self._timeout) as response:
            return response.read().decode("utf-8")

    def _http_error(self, exc: urllib.error.HTTPError, is_read: bool) -> PlaneError:
        with exc:
            if exc.code in self._STATUS_MESSAGES:
                return PlaneError(self._STATUS_MESSAGES[exc.code])
            if exc.code == 429:
                reset = exc.headers.get("X-RateLimit-Reset", "desconhecido")
                return PlaneError(f"Limite de requisições do Plane atingido; reset em {reset} (epoch UTC).")
            if 300 <= exc.code < 400:
                return PlaneError("O Plane respondeu com redirecionamento, recusado para proteger o token. "
                                  "Confira PLANE_API_URL.")
            detail = self._mask(exc.read().decode("utf-8", errors="replace"))[:500]
        suffix = self._UNKNOWN_RESULT if exc.code >= 500 and not is_read else ""
        return PlaneError(f"O Plane respondeu HTTP {exc.code}: {detail}.{suffix}")

    def _mask(self, text: str) -> str:
        return text.replace(self._config.token, "***")


def parse_issue_id(issue_id: str) -> tuple[str, int]:
    """Valida `PROJ-123` e devolve (identificador do projeto, número)."""
    match = re.fullmatch(r"([A-Za-z0-9]+)-(\d+)", issue_id.strip())
    if not match:
        raise PlaneError(f"Identificador inválido: {issue_id}. Esperado <PROJETO>-<número>, ex.: PROJ-123.")
    return match.group(1).upper(), int(match.group(2))
