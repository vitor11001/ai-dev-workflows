# Base: Python

Vale para todo projeto Python, qualquer que seja o perfil de arquitetura. O perfil prevalece quando tratar do mesmo assunto.

## Idioma

- **sempre:** código, nomes de variáveis, funções, métodos, classes, módulos e arquivos em inglês.
- **sempre:** docstrings e comentários em português brasileiro; testes têm docstring clara em português brasileiro.

## Tipagem

- **preferido:** tipagem robusta e moderna em funções e métodos novos ou alterados; não introduzir função ou método sem tipagem.
- **preferido:** evitar `Any`, tipos vagos e tipos legados como `Dict` e `List` quando houver alternativa moderna e específica (`dict[str, int]`, `Sequence[Order]`).

## Imports

- **sempre:** todos os imports no topo do arquivo, depois do docstring de módulo quando houver.
- **sempre:** nunca importar dentro de função, método ou classe, salvo importação circular confirmada. Antes de usar import local, mover o import para o topo e conferir se o ciclo é real; se for, deixar um comentário curto explicando o ciclo.

## Arquivos e classes

- **preferido:** no máximo uma classe por arquivo, salvo arquivo só com classes de tipo (`TypedDict`, `dataclass` usada como estrutura de dados, `Enum`, exceções). O perfil pode abrir outras exceções.
- **preferido:** em arquivo com classe, nada de variável global nem função solta. Constante usada por uma classe só vira atributo privado de classe (`_FORBIDDEN = frozenset(...)`). Variável de módulo só em arquivo puramente funcional, sem classes, ou como constante pública usada por vários módulos.
- **preferido:** arquivo abaixo de 500 linhas; acima disso, dividir por responsabilidade.

## Funções e legibilidade

- **preferido:** uma coisa por função e uma responsabilidade por módulo.
- **preferido:** funções entre 4 e 20 linhas, quando isso preservar a clareza.
- **preferido:** no máximo 2 níveis de indentação; preferir retorno antecipado a `if` aninhado.
- **preferido:** nomes específicos e fáceis de pesquisar. Evitar `data`, `handler`, `Manager` e outros genéricos, salvo convenção clara do framework ou do projeto; antes de usar um nome comum, conferir com `rg` se ele já aparece em muitos contextos.
- **preferido:** recursos modernos da linguagem, sem padrões legados sem necessidade.
- **preferido:** mensagem de exceção com o valor inválido e o formato esperado, quando isso ajudar o diagnóstico.

## Reuso

- **sempre:** não duplicar regra de negócio: a mesma decisão em dois lugares com resultados que podem divergir.
- **preferido:** extrair lógica compartilhada para função, classe ou módulo só quando houver reuso real; abstração nova só com duplicação real, complexidade recorrente ou padrão equivalente no projeto.

## Documentação

- **preferido:** docstring em classes, funções e métodos públicos, complexos ou de domínio criados ou alterados, explicando intenção, contrato, entradas, saídas, efeitos colaterais ou exceções relevantes.
- **preferido:** método simples, privado ou autoexplicativo segue o padrão local, sem docstring redundante. Docstring não repete o código linha a linha.
- **preferido:** se o projeto documenta de outro jeito, seguir o padrão local e preservar a intenção.

## Testes

Padrão de testes: skill `python-tests` e as referências por framework dela.
