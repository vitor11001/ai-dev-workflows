# Perfil: django-drf

> Linguagem: Python (herda [../languages/python.md](../languages/python.md)) · Testes: `tests/references/frameworks/django-drf.md` · Situação: definido

## Sinais

- `manage.py` na raiz e `django` nas dependências (`pyproject.toml`, `requirements*.txt`).
- `rest_framework` em `INSTALLED_APPS`.

## Fluxo de uma requisição

```
view (DRF) ─► serializer valida a entrada ─► input BaseModel ─► controller ─► models (regra) / services
     ◄──────── serializer formata a saída ◄──────── model devolvido pelo controller ◄─┘
```

A view é a borda HTTP; o controller é o caso de uso; o model guarda a regra de negócio.

## Estrutura

Por app Django:

```
orders/
  models/            # um model por arquivo; __init__.py reexporta
    order.py
  controllers/       # um controller por arquivo
    create_order.py
  serializers/       # vários serializers por arquivo, agrupados por recurso
    order.py
  views/             # uma view por arquivo
    order_create.py
  services/          # só nos casos de "Services"
  exceptions.py      # exceções de domínio do app (vários por arquivo)
  urls.py
  admin.py
  migrations/
```

- **preferido:** uma classe por arquivo em `models/`, `controllers/`, `views/` e `services/`. As exceções são os `serializers/` e o `exceptions.py`, que podem ter várias classes por arquivo.
- **preferido:** arquivo abaixo de 500 linhas, em qualquer camada.

## Views

- **preferido:** views do DRF (`APIView`, `GenericAPIView` ou `ViewSet`), pequenas.
- **preferido:** a view só faz o trabalho da borda HTTP: autenticação e permissão (pelas classes do DRF), validação da entrada pelo serializer, conversão para o input do controller, chamada do controller e montagem da resposta.
- **preferido:** sem regra de negócio e sem consulta ao ORM além do necessário para permissão ou para localizar o recurso.
- **preferido:** a conversão do serializer para o input do controller acontece na view: `CreateOrderInput(**serializer.validated_data)`.
- **preferido:** a view captura as exceções de domínio do controller com `try/except` e monta a `Response` com o status adequado; não há exception handler global para elas.

```python
class OrderCreateView(APIView):
    """Cria um pedido para o cliente informado."""

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            order = CreateOrderController().execute(CreateOrderInput(**serializer.validated_data))
        except OutOfStockError as error:
            return Response({"detail": str(error)}, status=status.HTTP_409_CONFLICT)
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)
```

## Serializers

- **preferido:** serializers do DRF, pequenos, só com validação de formato (tipo, obrigatoriedade, tamanho) e formatação da saída.
- **preferido:** criar serializer tanto para a entrada quanto para a saída de cada endpoint; `ModelSerializer` pode e deve ser usado.
- **preferido:** sem regra de negócio no serializer: ela fica nos models. A gravação passa pelo controller, nunca por `serializer.save()` com lógica em `create`/`update`.

## Controllers

- **preferido:** um controller por caso de uso, numa classe própria, chamada `<Verbo><Recurso>Controller` (ex.: `CreateOrderController`), com um único método público `execute(data)`.
- **preferido:** a entrada do controller é um `pydantic.BaseModel`; a saída é o próprio model do Django (ou a lista ou queryset dele), que o serializer de saída formata.
- **preferido:** o controller orquestra: busca os models, chama os métodos de regra deles, abre a transação (`transaction.atomic`) quando o caso de uso grava mais de uma coisa e chama services quando precisar.
- **preferido:** o controller não conhece HTTP: não recebe `Request`, não devolve `Response` e não usa serializer.
- **preferido:** erro de domínio vira exceção do app, declarada em `<app>/exceptions.py` (ex.: `OutOfStockError`), lançada pelo model ou pelo controller e tratada na view.

```python
class CreateOrderInput(BaseModel):
    """Dados para criar um pedido."""

    customer_id: int
    items: list[OrderItemInput]


class CreateOrderController:
    """Cria o pedido e reserva o estoque dos itens."""

    def execute(self, data: CreateOrderInput) -> Order:
        with transaction.atomic():
            customer = Customer.objects.get(pk=data.customer_id)
            return Order.create_for(customer, data.items)
```


## Models

- **preferido:** a regra de negócio fica nos models: invariantes, transições de estado e cálculos do domínio são métodos do model.
- **preferido:** consultas reutilizáveis ficam em managers ou querysets do próprio model.

## Services

- **preferido:** criar um service só em dois casos:
  1. código chamado por muitos controllers;
  2. interface com outra biblioteca ou serviço externo (adaptador para gateway de pagamento, storage, API de terceiro).
- **preferido:** lógica usada por um controller só fica no controller ou no model, não num service.

## Testes por camada

Referência de framework: `tests/references/frameworks/django-drf.md`. Cada comportamento é testado na camada onde o perfil o coloca, para que o ciclo TDD já nasça no lugar certo:

| Camada | O que o teste prova | Modalidade |
|---|---|---|
| Model | regra de negócio: invariantes, transições, cálculos | unitário, ou integração com `db` quando depender do ORM |
| Controller | orquestração do caso de uso: entrada `BaseModel`, gravação, transação, chamada de service | integração com `db` |
| View | contrato HTTP: status, payload, permissão, validação do serializer | integração pelo `APIClient` |
| Service | adaptador ou código compartilhado, com o serviço externo trocado por fake | unitário |

- **preferido:** regra de negócio provada no teste do model, não só pelo endpoint. A view testa o contrato HTTP, sem repetir todos os casos da regra.

## Perguntas pendentes

Nenhuma. Decisões novas entram pelo modo definir da `standards`.
