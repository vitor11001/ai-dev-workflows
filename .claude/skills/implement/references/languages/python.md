# Implementação em Python

Ferramentas e comandos para implementar em projetos Python. O processo fica no `SKILL.md`; o padrão de código, na skill `standards`. Use sempre o que o projeto já configura (`Makefile`, `pyproject.toml`, `tox.ini`, `noxfile.py`) antes dos comandos genéricos abaixo.

## Testes

- Teste focado, sem perguntar: `pytest <arquivo>` ou `pytest <arquivo> -k <nome>`.
- Padrão de testes: skill `tests`, referência `languages/python.md`.
- Na evidência do ciclo TDD, não colar a saída do `pytest`: uma linha por comportamento.

## Validações amplas

Perguntar antes de rodar:

- suíte completa (`pytest`);
- `make ci`, quando o projeto tiver;
- lint e formatação do projeto inteiro (`ruff check .`, `ruff format --check .`, ou o que o projeto usar);
- typecheck (`mypy`, `pyright`).

Ajuste exigido pelo `make ci` ou pelo formatador fora do escopo (ex.: arquivo que veio sem formatação da base) vai na mesma branch, em commit próprio.

## Migrations e configuração

Validar com o comando próprio do framework, fora do ciclo TDD:

| Framework | Comando |
|---|---|
| Django | `python manage.py makemigrations --check --dry-run` |
| Alembic (FastAPI, SQLModel) | `alembic check`, ou gerar a revisão e revisar o arquivo |

## Mudanças triviais

Alterações restritas a arquivos `__init__.py` (reexport, `__all__`) podem ser feitas direto quando a intenção estiver clara.

## Dependências

Dependência nova entra pelo gerenciador que o projeto usa (`uv`, `poetry`, `pip-tools`, `requirements*.txt`), com o lockfile atualizado no mesmo commit.
