# Testes em Python

Ferramenta, organização e convenções de testes para projetos Python. Os princípios, as modalidades e os modos ficam no `SKILL.md`; esta referência diz **como** aplicá-los em Python. O padrão já usado pelo projeto prevalece.

## Frameworks

Depois desta referência, leia **só** a do framework do alvo:

| Framework | Referência |
|---|---|
| Django com DRF | [../frameworks/django-drf.md](../frameworks/django-drf.md) |
| FastAPI com SQLModel async | [../frameworks/fastapi-sqlmodel.md](../frameworks/fastapi-sqlmodel.md) |
| Python sem framework | nenhuma |

## Ferramenta

- Use sempre `pytest`, com funções `test_...` em arquivos `test_<assunto>.py`; sem classes `Test*` (fakes nomeadas continuam sendo classes).
- Nomes semânticos, como `test_should_fail_when_age_is_under_18`; evite `test_success`, `test_error` e arquivos `*_coverage.py`.

## Organização

Sem padrão no projeto, espelhe o diretório do app (`src/`, `app/` ou a raiz da aplicação) dentro de uma pasta por modalidade:

- `tests/unit/`: funções puras, validações de domínio, serializers, utilitários e lógica sem I/O real.
- `tests/integration/`: persistência, requests HTTP locais, service + repository, cache, filas e integração entre módulos.
- `tests/e2e/`: jornadas completas pelas interfaces públicas.

Exemplo: `app/billing/services/invoice_generator.py` → `tests/unit/billing/services/test_invoice_generator.py` e `tests/integration/billing/services/test_invoice_generator.py`. Projetos com testes dentro de cada app costumam usar `unit_tests/`, `integration_tests/` e `e2e_tests/`, com as pastas de contexto também sufixadas (`models_tests/user_tests/test_receivers.py` para `models/user/receivers.py`); siga a variante que o projeto escolheu.

- Toda `@pytest.fixture` fica no `conftest.py` da pasta, nunca dentro de `test_*.py`, no menor contexto compartilhado que a usa. Fixture que só vale para um arquivo entra no `conftest.py` sem `autouse` e é ativada no arquivo por `pytest.mark.usefixtures` (ou recebida como argumento).
- Evite `conftest.py` global grande.
- Módulo auxiliar dentro das pastas de teste (fake, cenário, sonda, constantes compartilhadas) começa com `_`, por exemplo `_clock_fake.py`. Ficam sem o prefixo só `test_*.py`, `conftest.py`, `__init__.py` e o módulo de factories que o projeto já usa. Se o projeto tiver convenção própria, ela prevalece.
- Use factories para objetos complexos, com imports explícitos (ex.: `from tests.factories.factory_user import UserFactory`). Antes de criar uma factory, procure uma existente para aquele model; crie nova só quando não houver.
- Simulação de fronteira: prefira `monkeypatch`, fakes nomeadas em módulos `_*.py` ou overrides de dependência a `MagicMock` acoplado à implementação.

## Estilo legado

O padrão é sempre `pytest`. É estilo legado, em qualquer modo, encontrar nos arquivos de teste do escopo `unittest.TestCase`, `django.test.TestCase`/`TransactionTestCase`/`SimpleTestCase`, `rest_framework.test.APITestCase`, `setUp`/`tearDown` ou `self.assert*`.

Equivalentes para a conversão: `setUp` → fixture, `self.assertEqual` → `assert`, `self.client` → fixture `api_client`, `TestCase` do Django → fixture `db`.

`unittest.mock` não é estilo de teste: pode continuar. Se o projeto tiver `pytest-mock`, sugira `mocker` ao tocar no arquivo, sem tratar como migração obrigatória.

## Casos tabulares

- Bordas da mesma regra viram um teste com `pytest.mark.parametrize` e `ids` legíveis (`pytest.param(..., id="below-limit")`).
- Matriz de permissão é um `parametrize` com o status esperado de cada papel; o como fica na referência do framework.

## Tempo, concorrência e aleatoriedade

- Use o que o projeto já usa. Sem padrão, congele o tempo com `time-machine` ou `freezegun`, ou injete um relógio fake.
- Biblioteca que confere o tempo pelo relógio real por dentro (ex.: `pyjwt` com `iat`/`exp`): o relógio fixo parte do segundo atual e só avança; um instante no passado ou no futuro faz o token ser recusado por outro motivo.
- Concorrência real usa conexões e threads reais, `threading.Event`/`Barrier` com timeout, e fecha conexões e libera threads em `finally`.
- Dados aleatórios (`faker`, sequências de factory): fixe o valor relevante para o assert ou use seed fixa.

## Execução

- Teste focado: `pytest <arquivo>` ou `pytest <arquivo> -k <nome>`.
- Validações amplas (perguntar antes): suíte completa, `make ci`, lint e typecheck do projeto inteiro.
- Sobras locais a remover quando fizer parte do trabalho: `__pycache__`, `.pytest_cache` de teste temporário.

## Exemplo

```python
def test_should_apply_discount_when_coupon_is_valid(db):
    """
    Deve aplicar o desconto no valor total quando um cupom válido for fornecido.
    """
    # Given
    user = UserFactory()
    order = OrderFactory(user=user, total=100)

    # When
    apply_coupon(order, code="PROMO10")

    # Then
    assert order.total == 90
```
