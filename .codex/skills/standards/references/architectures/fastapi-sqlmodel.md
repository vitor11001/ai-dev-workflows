# Perfil: fastapi-sqlmodel

> Linguagem: Python (herda [../languages/python.md](../languages/python.md)) · Testes: `tests/references/frameworks/fastapi-sqlmodel.md` · Situação: definido

## Sinais

- `fastapi` e `sqlmodel` nas dependências (`pyproject.toml`, `requirements*.txt`).
- Uma instância `FastAPI(...)` no ponto de entrada (`main.py`, `app/main.py`).

## Fluxo de uma requisição

```
router ─► schema (Pydantic) valida a entrada ─► controller ─► models (regra) / repositories (consultas) / services
   ◄──────── response_model formata a saída ◄──── output do controller ◄─┘
```

O router é a borda HTTP; o controller é o caso de uso; o model guarda a regra de negócio. É o desenho do `django-drf`, com o Pydantic do próprio FastAPI no lugar do serializer. A diferença decidida é a saída do controller: aqui ela é um `BaseModel`, não o model de tabela.

## Estrutura

Por domínio:

```
app/
  core/              # settings (pydantic-settings), engine, sessão, dependências comuns
  orders/
    models/          # um model SQLModel (table=True) por arquivo
      order.py
    schemas/         # schemas de entrada e saída; vários por arquivo, agrupados por recurso
      order.py
    controllers/     # um controller por arquivo
      create_order.py
    repositories/    # um repository por model, com as consultas reutilizáveis
      order.py
    routers/         # um APIRouter por recurso
      order.py
    services/        # só nos casos de "Services"
    exceptions.py    # exceções de domínio (várias por arquivo)
  main.py
migrations/          # Alembic
```

- **preferido:** uma classe por arquivo em `models/`, `controllers/`, `repositories/` e `services/`. Os `schemas/` e o `exceptions.py` podem ter várias classes por arquivo.
- **preferido:** arquivo abaixo de 500 linhas, em qualquer camada.

## Routers

- **preferido:** funções de rota pequenas: recebem o schema de entrada já validado, resolvem sessão e usuário por `Depends`, chamam o controller e devolvem o output com `response_model`.
- **preferido:** sem regra de negócio e sem consulta direta à sessão na rota.
- **preferido:** a rota captura as exceções de domínio do controller com `try/except` e levanta `HTTPException` com o status adequado; não há exception handler global para elas (mesma regra do `django-drf`).

```python
@router.post("/orders", response_model=OrderOutput, status_code=status.HTTP_201_CREATED)
async def create_order(data: CreateOrderInput, session: SessionDep) -> OrderOutput:
    """Cria um pedido para o cliente informado."""
    try:
        return await CreateOrderController(session).execute(data)
    except OutOfStockError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
```

## Schemas

- **preferido:** schemas de entrada e saída como `BaseModel` (ou `SQLModel` sem `table=True`), separados dos models de tabela.
- **preferido:** só validação de formato; sem regra de negócio.

## Controllers

- **preferido:** um controller por caso de uso, numa classe própria, com entrada e saída em `BaseModel` (decidido): o `execute` devolve um schema de saída (ex.: `OrderOutput`), nunca o model SQLModel de tabela, e o router o usa como `response_model`.
- **preferido:** a rota cria o controller passando a sessão (`CreateOrderController(session)`), e o controller monta no construtor os repositories de que precisa. Não conhece `Request` nem `Response`.
- **preferido:** controller com muitas dependências externas (gateway, cache, fila) pode, como exceção, ser entregue pronto à rota por `Depends`, para os testes trocarem essas dependências por fakes.
- **preferido:** orquestra: busca os models pelos repositories, chama os métodos de regra, controla o `commit` e chama services.
- **preferido:** erro de domínio vira exceção declarada em `<domínio>/exceptions.py` (ex.: `OutOfStockError`), lançada pelo model ou pelo controller e tratada na rota.

```python
class CreateOrderController:
    """Cria o pedido e reserva o estoque dos itens."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._customers = CustomerRepository(session)
        self._orders = OrderRepository(session)

    async def execute(self, data: CreateOrderInput) -> OrderOutput:
        customer = await self._customers.get_by_id(data.customer_id)
        order = Order.create_for(customer, data.items)
        await self._orders.add(order)
        await self._session.commit()
        return OrderOutput.model_validate(order, from_attributes=True)
```

## Models

- **preferido:** a regra de negócio fica nos models SQLModel: invariantes, transições de estado e cálculos são métodos do model.
- **sempre:** em sessão async, não depender de lazy load: ele falha com `MissingGreenlet`. As relações são carregadas na consulta do repository.

## Repositories

- **preferido:** as consultas ao banco ficam em repositories, um por model (`OrderRepository` em `repositories/order.py`), não no model nem no controller.
- **preferido:** o repository recebe a `AsyncSession`, tem métodos async com nomes do domínio (`get_by_id`, `list_open_for_customer`) e devolve models de tabela.
- **preferido:** o repository não faz `commit` nem tem regra de negócio; quem controla a transação é o controller.
- **sempre:** o carregamento das relações (`selectinload`, `joinedload`) fica explícito na consulta do repository.

## Services

- **preferido:** mesmos critérios do `django-drf`: código chamado por muitos controllers, ou interface com outra biblioteca ou serviço externo.

## Assíncrono

- **sempre:** I/O (banco, HTTP, fila) com APIs async; nada bloqueante dentro de rota ou controller async.

## Testes por camada

Referência de framework: `tests/references/frameworks/fastapi-sqlmodel.md`. Cada comportamento é testado na camada onde o perfil o coloca, para que o ciclo TDD já nasça no lugar certo:

| Camada | O que o teste prova | Modalidade |
|---|---|---|
| Model | regra de negócio: invariantes, transições, cálculos | unitário, ou integração com a sessão isolada quando depender do banco |
| Controller | orquestração do caso de uso: entrada `BaseModel`, gravação, transação, chamada de service | integração com a sessão isolada |
| Repository | consultas: filtros, ordenação, relações carregadas e número de queries | integração com a sessão isolada |
| Router | contrato HTTP: status, payload, permissão, validação do schema | integração pelo `httpx.AsyncClient` |
| Service | adaptador ou código compartilhado, com o serviço externo trocado por fake | unitário |

- **preferido:** regra de negócio provada no teste do model, não só pelo endpoint. O router testa o contrato HTTP, sem repetir todos os casos da regra.

## Perguntas pendentes

Nenhuma. Decisões novas entram pelo modo definir da `standards`.
