---
name: task
description: ponto de entrada do fluxo de uma task. lê o 0-sumario.md em tmp/tasks/<ID>/, mostra em que etapa a task está e roda a próxima skill (investigate, plane-issue, implementation-plan, python-implementation-workflow, code-review ou pr-description) depois da confirmação do usuário. use quando o usuário chamar /task, perguntar qual é o próximo passo, onde parou ou como continuar uma task, ou não souber qual skill usar para uma demanda.
---

# Task

## Objetivo

Tirar do usuário a decisão de qual skill usar. O `0-sumario.md` da task guarda o estado. Esta skill lê esse estado, diz qual é a próxima etapa e por quê, e roda a skill certa depois da confirmação.

## Fluxo

1. **Identificar a task**, nesta ordem:
   - pelo argumento (`PROJ-123` ou `LOCAL-<slug>`);
   - pela branch atual, no formato da seção "Branch" da `investigate`: `feat/proj-123-...` → `PROJ-123`, `fix/local-<slug>-...` → `LOCAL-<slug>`;
   - senão, listar `ls tmp/tasks/` com o Status de cada sumário e perguntar qual é.
   - Demanda nova descrita em texto, sem pasta: a etapa é "sem pasta".
2. **Ler o estado:** o cabeçalho do `0-sumario.md` (Tipo, Status, Plane) e as últimas linhas da tabela.
3. **Conferir o estado real** quando ele pode ter mudado fora das skills:
   - a branch da task existe e tem commits além da base;
   - há PR aberto ou mergeado: `gh pr view <branch> --json state,url,reviewDecision`, quando o `gh` estiver disponível;
   - o plano tem perguntas pendentes que bloqueiam a implementação.
   Se o real divergir do sumário, mostrar a divergência e usar o estado real.
4. **Escolher a próxima etapa** pela tabela "Etapas".
5. **Mostrar e confirmar:** Status atual, próxima etapa e motivo, e perguntar "Sigo com `<skill>`?".
6. Com a confirmação, carregar a skill e seguir as instruções dela. A skill executada registra a própria linha no sumário.

Se o usuário pedir outra etapa, avisar o que fica pulado (ex.: implementar sem plano) e seguir a escolha dele. A única exceção é abrir PR sem issue no Plane: nesse caso, a etapa volta para `plane-issue`.

## Etapas

| Status no sumário | Próximo passo | Por quê |
|---|---|---|
| sem pasta | `investigate` | levantar o que existe hoje antes de decidir o que fazer |
| `investigando` | `investigate` | continuar a investigação de onde parou |
| `investigada` | `plane-issue` | redigir a issue, obrigatória antes do PR. Se a issue já existe no Plane (`Plane: existente`), seguir para `implementation-plan` |
| `issue redigida` | `plane-issue` | publicar no Plane. O plano pode vir antes, se o usuário quiser, mas o PR fica bloqueado até a publicação |
| `publicada` | `implementation-plan` | decidir como fazer |
| `planejada` | `python-implementation-workflow` | implementar o plano. Se o plano tiver perguntas pendentes que bloqueiam, voltar para `implementation-plan` |
| `em implementação` | `python-implementation-workflow` | continuar a implementação ou os ajustes pedidos pela review |
| `implementada` | `simplify` (só no Claude Code), depois `code-review` | simplificar o código alterado antes da primeira review (ver "Etapa simplify"); com a simplificação já registrada no sumário, ou fora do Claude Code, seguir direto para `code-review` |
| `revisada` | `pr-description` | gerar título e descrição do PR. Task ainda `LOCAL-<slug>`: voltar para `plane-issue` |
| `em review` | conforme o PR | comentários novos → `python-implementation-workflow` para os ajustes; PR mergeado → marcar `concluída` |
| `concluída` ou `descartada` | nenhum | informar o estado e parar |

## Etapa simplify

A `simplify` é uma skill do Claude Code: revisa o código alterado para reuso, simplificação e eficiência e aplica os ajustes. Ela não procura bugs; isso continua com a `code-review`.

- Roda uma vez por task, depois da implementação e antes da primeira `code-review`, para que a review veja o código final. Ajustes pedidos pela review não passam por ela de novo.
- Ela não escreve no sumário. Depois dela, rodar os testes focados dos módulos tocados e registrar a linha `simplify aplicada; testes focados <resultado>` com a data de `date '+%Y-%m-%d %H:%M %Z'`. O Status continua `implementada`.
- Teste quebrado depois dela: a etapa volta para `python-implementation-workflow`.
- No Codex não existe equivalente: `implementada` segue direto para `code-review`.

Ao marcar `concluída`, atualizar o cabeçalho e registrar a linha `PR mergeado (<link>)` no sumário, com a data de `date '+%Y-%m-%d %H:%M %Z'`.

## Linha de próximo passo

Toda skill do fluxo termina a resposta com uma linha, escolhida por esta tabela a partir do Status que ela deixou no sumário:

```md
**Próximo passo:** `/<skill> <ID>` — <motivo em uma frase>.
```

Sem pasta da task (ex.: review avulsa), a linha é omitida.

## Resposta

| Item | Detalhe |
|---|---|
| Task | `<ID>` — <título do sumário>, tipo `<tipo>` |
| Status | `<status>` (última linha: <o que foi feito por último>) |
| Estado real | branch, PR ou divergência com o sumário, quando conferido |
| Próximo passo | `<skill>` — <motivo> |

Depois da tabela, perguntar "Sigo com `<skill>`?".
