# Perfil: django-drf

> Linguagem: Python (herda [../languages/python.md](../languages/python.md)) · Testes: `tests/references/frameworks/django-drf.md` · Situação: em definição (ver "Perguntas pendentes")

## Sinais

- `manage.py` na raiz e `django` nas dependências (`pyproject.toml`, `requirements*.txt`).
- `rest_framework` em `INSTALLED_APPS`.

## Fluxo de uma requisição

```
view (DRF) ─► serializer valida a entrada ─► input BaseModel ─► controller ─► models (regra) / services
     ◄──────── serializer formata a saída ◄──────── output do controller ◄─┘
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
  urls.py
  admin.py
  migrations/
```

- **preferido:** uma classe por arquivo em `models/`, `controllers/`, `views/` e `services/`. A exceção são os `serializers/`, que podem ter vários por arquivo.
- **preferido:** arquivo abaixo de 500 linhas, em qualquer camada.

## Views

- **preferido:** views do DRF (`APIView`, `GenericAPIView` ou `ViewSet`), pequenas.
- **preferido:** a view só faz o trabalho da borda HTTP: autenticação e permissão (pelas classes do DRF), validação da entrada pelo serializer, conversão para o input do controller, chamada do controller e montagem da resposta.
- **preferido:** sem regra de negócio e sem consulta ao ORM além do necessário para permissão ou para localizar o recurso.

## Serializers

- **preferido:** serializers do DRF, pequenos, só com validação de formato (tipo, obrigatoriedade, tamanho) e formatação da saída.
- **preferido:** sem regra de negócio. A gravação passa pelo controller, não por `serializer.save()` com lógica em `create`/`update` (ver pergunta 4).

## Controllers

- **preferido:** um controller por caso de uso, numa classe própria.
- **preferido:** entrada e saída do controller em `pydantic.BaseModel`.
- **preferido:** o controller orquestra: busca os models, chama os métodos de regra deles, abre a transação (`transaction.atomic`) quando o caso de uso grava mais de uma coisa e chama services quando precisar.
- **preferido:** o controller não conhece HTTP: não recebe `Request`, não devolve `Response` e não usa serializer.

```python
class CreateOrderInput(BaseModel):
    """Dados para criar um pedido."""

    customer_id: int
    items: list[OrderItemInput]


class CreateOrderController:
    """Cria o pedido e reserva o estoque dos itens."""

    def execute(self, data: CreateOrderInput) -> OrderOutput:
        with transaction.atomic():
            customer = Customer.objects.get(pk=data.customer_id)
            order = Order.create_for(customer, data.items)
        return OrderOutput.model_validate(order, from_attributes=True)
```

O nome do método (`execute`), o formato da saída e a tradução de erros ainda estão em aberto (perguntas 1 a 3).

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

1. **Interface do controller:** método `execute(data)` e nome `<Verbo><Recurso>Controller`? Recomendação: sim, um método público só, para todo controller ter a mesma forma.
2. **Saída do controller:** sempre um `BaseModel`, ou pode devolver o próprio model para o serializer formatar? Recomendação: `BaseModel`, para o controller não vazar o ORM para a view.
3. **Erros de domínio:** onde ficam as exceções (`<app>/exceptions.py`) e quem as traduz para HTTP (a view, ou um exception handler global do DRF)? Recomendação: exceções no app e um handler global, para as views não repetirem `try/except`.
4. **`ModelSerializer`:** pode ser usado para a saída? E para a entrada, sem `save()`? Recomendação: sim nos dois, desde que a gravação vá pelo controller.
5. **Conversão serializer → input:** na view, com `CreateOrderInput(**serializer.validated_data)`? Recomendação: sim, na view, que é a borda.
