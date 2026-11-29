# Perfil: fastapi-sqlmodel

> Linguagem: Python (herda [../languages/python.md](../languages/python.md)) · Testes: `tests/references/frameworks/fastapi-sqlmodel.md` · Situação: rascunho, montado por analogia com o `django-drf` (ver "Perguntas pendentes")

## Sinais

- `fastapi` e `sqlmodel` nas dependências (`pyproject.toml`, `requirements*.txt`).
- Uma instância `FastAPI(...)` no ponto de entrada (`main.py`, `app/main.py`).

## Fluxo de uma requisição

```
router ─► schema (Pydantic) valida a entrada ─► controller ─► models (regra) / services
   ◄──────── response_model formata a saída ◄──── output do controller ◄─┘
```

O router é a borda HTTP; o controller é o caso de uso; o model guarda a regra de negócio. É o mesmo desenho do `django-drf`, com o Pydantic do próprio FastAPI no lugar do serializer.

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
    routers/         # um APIRouter por recurso
      order.py
    services/        # só nos casos de "Services"
  main.py
migrations/          # Alembic
```

- **preferido:** uma classe por arquivo em `models/`, `controllers/` e `services/`. Os `schemas/` podem ter vários por arquivo, como os serializers do `django-drf`.
- **preferido:** arquivo abaixo de 500 linhas, em qualquer camada.

## Routers

- **preferido:** funções de rota pequenas: recebem o schema de entrada já validado, resolvem sessão e usuário por `Depends`, chamam o controller e devolvem o output com `response_model`.
- **preferido:** sem regra de negócio e sem consulta direta à sessão na rota.

## Schemas

- **preferido:** schemas de entrada e saída como `BaseModel` (ou `SQLModel` sem `table=True`), separados dos models de tabela.
- **preferido:** só validação de formato; sem regra de negócio.

## Controllers

- **preferido:** um controller por caso de uso, numa classe própria, com entrada e saída em `BaseModel`.
- **preferido:** recebe a `AsyncSession` (e o que mais precisar) no construtor ou como argumento; não conhece `Request` nem `Response`.
- **preferido:** orquestra: busca os models, chama os métodos de regra, controla o `commit` e chama services.

```python
class CreateOrderController:
    """Cria o pedido e reserva o estoque dos itens."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def execute(self, data: CreateOrderInput) -> OrderOutput:
        customer = await self._session.get(Customer, data.customer_id)
        order = Order.create_for(customer, data.items)
        self._session.add(order)
        await self._session.commit()
        return OrderOutput.model_validate(order, from_attributes=True)
```

## Models

- **preferido:** a regra de negócio fica nos models SQLModel: invariantes, transições de estado e cálculos são métodos do model.
- **sempre:** em sessão async, carregar as relações explicitamente (`selectinload`, `joinedload`). Lazy load implícito falha com `MissingGreenlet`.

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
| Router | contrato HTTP: status, payload, permissão, validação do schema | integração pelo `httpx.AsyncClient` |
| Service | adaptador ou código compartilhado, com o serviço externo trocado por fake | unitário |

- **preferido:** regra de negócio provada no teste do model, não só pelo endpoint. O router testa o contrato HTTP, sem repetir todos os casos da regra.

## Perguntas pendentes

1. **Todo o perfil:** foi montado por analogia com o `django-drf` e precisa da sua confirmação, bloco por bloco, no modo definir.
2. **Repositórios:** consultas reutilizáveis ficam em métodos de classe do model (como os managers do Django) ou numa camada `repositories/`? Recomendação: métodos de classe do model, para manter o paralelo com o `django-drf`.
3. **Controller:** sessão no construtor (exemplo acima) ou por argumento do `execute`? Recomendação: construtor, injetado por uma dependência do FastAPI.
4. **Erros de domínio:** exceções no domínio e um exception handler global que as traduz para HTTP? Recomendação: sim, pelo mesmo motivo do `django-drf`.
