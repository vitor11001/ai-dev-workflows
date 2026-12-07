---
name: investigate
description: investiga uma demanda no código antes de decidir o que fazer com ela — bug, hotfix, feature nova, melhoria ou débito técnico — e registra o estado atual, o mapa do código e as hipóteses na pasta da task. use quando o usuário pedir para investigar, entender, analisar ou levantar o contexto de um problema, de uma funcionalidade nova ou de uma issue existente do Plane. é a base da issue (redigir a issue) e da planning (planejar a implementação); não redige issue nem planeja solução.
---

# Investigação de Demanda

## Objetivo

Registrar o que a demanda é e como o código está hoje, com evidência, antes de qualquer decisão de issue ou de implementação. A investigação responde "o que existe e onde"; a `issue` responde "o que pedir" e a `planning` responde "como fazer".

## Quando usar

- "investiga esse bug" / "por que isso acontece?"
- "quero implementar X; o que já existe?"
- "analisa a issue PROJ-123 antes de começarmos"
- Chamada pela `issue` ou pela `planning` quando a pasta da task ainda não tem investigação.

Não use para corrigir: corrigir é da `implement`, que começa desta investigação quando ela existe.

## Fluxo

1. Resolver o identificador e a pasta da task (ver "Pasta da task"). Se a pasta já existir, ler o `0-sumario.md` e os arquivos dela antes de qualquer coisa e continuar de onde parou.
2. Registrar a linha de início no sumário (ver "Sumário").
3. Classificar o tipo da demanda (ver "Tipos"). Na dúvida entre dois tipos, perguntar.
4. Se a demanda for uma issue que já existe no Plane, copiá-la para a pasta (ver "Issue existente").
5. Registrar a base analisada: branch e commit (`git log --oneline -1 origin/<base>`).
6. Investigar com o roteiro do tipo e montar o mapa do código atual.
7. Separar fatos (com `arquivo:linha`) de hipóteses. Perguntar ao usuário só o que bloqueia a investigação (ex.: como reproduzir, qual ambiente) e que o código não responde.
8. Gravar `N-investigacao.md`, atualizar o cabeçalho e registrar a linha de conclusão no sumário.

## Pasta da task

Toda task mora em `<diretório das tasks>/<repositório>/<identificador>/`, fora do repositório, para que todas as worktrees usem a mesma pasta. Esta skill é dona destas regras; as demais skills seguem o mesmo contrato e chamam essa pasta de `<pasta da task>`.

### Onde fica

Descobrir o caminho sempre pelo script desta skill, resolvido a partir do diretório deste `SKILL.md` e executado dentro do repositório em que a task será resolvida; nunca montar o caminho à mão:

```bash
python3 -I scripts/tasks.py dir          # pasta das tasks deste repositório
python3 -I scripts/tasks.py dir <ID>     # pasta da task
python3 -I scripts/tasks.py set <pasta>  # salva o diretório geral das tasks
```

- `dir` só informa o caminho; quem cria a pasta é a skill que vai gravar nela.
- **Saída 3 (não configurado):** perguntar "Em qual diretório quer guardar as tasks?", sugerindo `~/Documentos/tasks`, e salvar a resposta com `set`. A escolha fica em `~/.config/ai-dev-workflows/tasks.env` e vale para todos os repositórios, no Claude e no Codex; não perguntar de novo. Nunca escolher o diretório sem a resposta do usuário.
- **Trocar o diretório:** quando o usuário pedir, rodar `set` com o novo e propor mover as tasks que já existem.
- **`Pasta antiga encontrada`:** ver "Pasta antiga em `tmp/`".

### Identificador

- Issue existente no Plane: o ID exatamente como no Plane (ex.: `PROJ-123`). Confirmar com o usuário quando o ID vier só inferido do nome da branch.
- Demanda sem issue no Plane: `LOCAL-<slug>`, com `slug` de 2 a 5 palavras em kebab-case descrevendo a demanda (ex.: `LOCAL-frete-gratis-acima-500`). Antes de criar, conferir na pasta das tasks do repositório (`tasks.py dir`) que o identificador não está em uso.
- `LOCAL-<slug>` é provisório: toda task precisa de issue no Plane antes de abrir o PR. A issue é criada pela `issue` ou informada pelo usuário.
- Quando a task local ganhar ID no Plane: renomear a pasta para o ID, registrar `Identificador anterior: LOCAL-<slug>` no cabeçalho do sumário e renomear a branch da task, se já existir (ver "Branch").

### Branch

Cada task vira **uma branch e um PR**. A branch segue a [Conventional Branch](https://conventionalbranch.org/): `<tipo>/<identificador>-<descrição>`, tudo em minúsculas, com palavras separadas por hífen (ex.: `feat/proj-123-freight-free-shipping-threshold`).

| Tipo da task | Prefixo |
|---|---|
| `feature`, `melhoria` | `feat/` |
| `bug` | `fix/` |
| `hotfix` | `hotfix/` |
| `débito` | `chore/` |

- O identificador vai em minúsculas: `PROJ-123` vira `proj-123`; `LOCAL-frete-gratis-acima-500` vira `local-frete-gratis-acima-500`. Quem lê a branch converte o ID do Plane de volta para maiúsculas.
- A descrição tem de 2 a 5 palavras em inglês, só com `a-z`, `0-9` e hífen, sem hífen repetido nem no começo ou fim.
- Task local que ganhou ID: renomear com `git branch -m <antiga> <nova>` (ex.: `feat/local-frete-gratis-acima-500` → `feat/proj-123-freight-free-shipping-threshold`). Se a branch antiga já estiver no remoto, publicar a nova com `git push -u origin <nova>` e só apagar a antiga do remoto com confirmação do usuário. Registrar a troca no sumário.
- Demanda grande demais para um PR se divide em issues separadas no Plane, cada uma com a sua pasta, branch e PR; nunca em vários PRs da mesma issue.

### Arquivos

Todo arquivo começa com número e hífen, na ordem de criação; o nome diz o papel. Ao criar arquivo novo, continuar a numeração; nunca renumerar. As skills encontram os arquivos **pelo nome**, nunca pelo número:

| Arquivo | Escrito por |
|---|---|
| `0-sumario.md` | todas as skills que tocam a pasta (sempre o primeiro) |
| `N-investigacao.md` | `investigate` |
| `N-issue-original.md` | `issue` (texto redigido) ou `investigate` (cópia da issue do Plane) |
| `N-plano-implementacao.md` | `planning` |
| `N-exemplo-<assunto>.md` | `planning`, para apoiar uma decisão |
| `N-code-review.md` | `code-review` (um arquivo por rodada de revisão) |
| `N-pr-body.md` | `pr` |
| `N-matriz-testes.md` | `tests`, quando monta a matriz de cenários |
| `codex/` | `delegate` (só no Claude): briefing, relatórios e eventos de cada delegação. É rascunho de trabalho, sem número; o resultado vai para o sumário |

### Trabalho avulso, sem pasta da task

Revisar o PR de outra pessoa, ou gerar texto fora do fluxo, não cria pasta da task nem sumário. O arquivo vai na raiz de `tmp/` do repositório, no padrão `tmp/<AAAAMMDD-HHMM>-<skill>-<slug>.md`, com a data de `date '+%Y%m%d-%H%M'` e o `slug` tirado da branch ou do assunto (ex.: `tmp/20261129-0330-pr-body-feat-proj-123.md`). A `delegate` usa uma pasta no mesmo padrão: `tmp/<AAAAMMDD-HHMM>-codex-<slug>/`.

### Pasta antiga em `tmp/`

Antes, as tasks moravam no `tmp/tasks/` (e, antes disso, no `tmp/plans/`) do repositório. O script avisa quando a task ainda tem pasta ali, na worktree atual ou no checkout principal.

- `<pasta da task>` ainda não existe: propor ao usuário mover a antiga para lá. Se ele recusar, continuar na antiga.
- As duas existem: usar a nova, avisar o usuário e não mover nem sobrescrever nada sem confirmação.

Ao mover uma pasta sem `0-sumario.md`, criá-lo com uma linha por arquivo existente, datada pelo `stat` do arquivo e marcada como `(data reconstruída)`. Pastas antigas usam `1-issue-original.md` e `2-plano-implementacao.md`, que continuam válidos pelo nome.

## Sumário

`0-sumario.md` é o histórico da task: um cabeçalho de estado e uma tabela append-only com uma linha por execução de skill.

```md
# PROJ-123 — Frete grátis acima de R$ 500

> Tipo: feature · Status: planejada · Plane: publicado (https://app.plane.so/<workspace>/browse/PROJ-123/) · Identificador anterior: LOCAL-frete-gratis-acima-500

| Data e hora | Skill | O que fez | Arquivo |
|---|---|---|---|
| 2026-10-18 14:02 -03 | investigate | investigação iniciada, base `develop` @ `a1b2c3d` | `1-investigacao.md` |
| 2026-10-18 14:40 -03 | issue | issue redigida e publicada como PROJ-123 | `2-issue-original.md` |
| 2026-10-18 15:10 -03 | planning | plano criado | `3-plano-implementacao.md` |
```

- A data vem de `date '+%Y-%m-%d %H:%M %Z'`, executado na hora; nunca estimada de memória.
- Uma linha por execução, em uma frase; o detalhe fica no arquivo da etapa. Linhas antigas nunca são editadas nem removidas.
- Cabeçalho, atualizado por quem mudar o estado:
  - **Tipo:** `bug`, `hotfix`, `feature`, `melhoria` ou `débito`.
  - **Status:** `investigando`, `investigada`, `issue redigida`, `publicada`, `planejada`, `em implementação`, `implementada`, `revisada`, `em review`, `concluída` ou `descartada`. A skill `task` usa o Status para escolher a próxima etapa.
  - **Plane:** `não publicado`, `publicado (<link>)` ou `existente (<link>)`.

## Tipos

| Tipo | Quando | Roteiro da investigação |
|---|---|---|
| `bug` | comportamento existente está errado | como reproduzir; onde o comportamento vive; causa raiz provável; impacto e quem é afetado; por que os testes atuais não pegaram |
| `hotfix` | bug em produção que precisa de correção urgente | o roteiro de `bug`, mais: urgência, mitigação imediata possível sem deploy e a menor correção segura |
| `feature` | comportamento que ainda não existe | o que já existe para reaproveitar; onde a funcionalidade se encaixa (pontos de extensão); padrões locais a seguir; dependências; restrições de permissão, contrato e dados; perguntas de produto em aberto |
| `melhoria` | comportamento existente funciona, mas deve mudar | comportamento atual e desejado; quem é afetado; o que muda de contrato (API, relatório, tela) e quem consome |
| `débito` | dívida técnica sem mudança de comportamento | onde está e quanto se espalhou; risco de manter; risco de mexer; testes que protegem a mudança |

## Investigação no código

Para todos os tipos:

- Ler as instruções locais (`AGENTS.md`, `CLAUDE.md`, `docs/`) da área envolvida.
- Buscar com `rg` pelos termos do conceito — nome do campo, rótulo, constante, mensagem de erro, rota —, não só pelo nome da função; a mesma regra costuma estar repetida em serializer, service, model e job.
- Ler inteiros os arquivos centrais da demanda; nos vizinhos (callers, testes, consumidores), só o trecho relevante.
- Levantar as restrições e permissões que já existem no fluxo, os testes que já cobrem parte dele e se a demanda já foi resolvida em parte em outro lugar.
- Não afirmar que endpoint, model, teste ou job existe sem ter encontrado.
- Não editar código: investigação é só leitura.

### Mapa do código atual

Toda investigação de tamanho médio ou maior (mais de um módulo, regra repetida, dado persistido ou contrato exposto) registra onde o conceito vive hoje:

```md
| Ponto | Onde | Papel |
|---|---|---|
| Regra de frete | `shipping/services/freight.py:42` | define |
| Regra de frete | `orders/serializers.py:88` | duplica |
| `calculate_freight` | `checkout/views.py:120`, `tasks/recalc.py:30` | chama |
| `Order.freight` | migration `0042` | persiste |
| `GET /orders/{id}` | `orders/views.py:55` | expõe |
```

- Papéis: `define`, `duplica`, `chama`, `testa`, `persiste`, `expõe` (API, schema, evento, relatório).
- Registrar implementações irmãs da mesma regra: elas são as candidatas a divergir.
- Incluir o que a mudança vai precisar respeitar: dados gravados, migrations aplicadas, consumidores da API, jobs agendados.
- O mapa descreve o estado atual; a coluna "Efeito da mudança" é acrescentada pela `planning`.

### Trabalho paralelo e falsos positivos

- Procurar trabalho ainda não integrado nos mesmos arquivos: `git log --oneline --all -- <arquivos>` e `git branch -a --contains <commit>`. Registrar por que importa (conflito provável, regra que o fluxo novo precisaria repetir).
- Registrar falsos positivos que uma busca por nome traria (mesmo nome de campo em outro domínio), para ninguém alterá-los por engano.

## Issue existente

Quando a demanda já for uma issue no Plane:

1. Copiar a issue para `N-issue-original.md`. Com a configuração do Plane disponível, usar o script da skill `issue` (`scripts/plane.py get <ID>`, resolvido a partir do diretório daquela skill); sem ela, pedir ao usuário para colar o texto.
2. Montar a tabela `Premissa da issue | Estado atual | Onde (arquivo:linha)` para cada afirmação da issue que dependa do código.
3. Concluir explicitamente: a issue continua válida, está parcialmente resolvida ou está obsoleta.
4. Registrar problemas encontrados que a issue não menciona, separando o que cabe nela do que vira outra task.

## Arquivo da investigação

```md
# <identificador> — Investigação

> Tipo: <tipo> · Base: `<branch>` @ `<commit>` · Data: <data>

## Demanda
<o que foi pedido, nas palavras do usuário ou da issue>

## Estado atual
<como o sistema se comporta hoje, com `arquivo:linha`>

## <seções do roteiro do tipo>

## Mapa do código atual

## Trabalho paralelo

## Fatos e hipóteses
| Afirmação | Fato ou hipótese | Evidência |
|---|---|---|

## Perguntas em aberto
```

Omitir seção vazia. Hipótese nunca aparece como fato: se não foi possível confirmar, diga como confirmar.

## Investigação desatualizada

Quando outra skill encontrar uma investigação existente, ela confere a defasagem antes de usá-la: `git diff --stat <commit-da-investigação> HEAD -- <arquivos do mapa>`. Se algum arquivo do mapa mudou, reler esses arquivos, atualizar a investigação e registrar a atualização no sumário.

## Resposta final

Entregue em tabelas Markdown, com uma frase de resumo antes:

| Item | Detalhe |
|---|---|
| Task | `<pasta da task>`, tipo `<tipo>` |
| Base | `<branch>` @ `<commit>` |
| Conclusão | causa provável, encaixe da feature ou validade da issue, em uma frase |
| Hipóteses abertas | o que não foi confirmado e como confirmar |

Depois, o mapa do código atual quando existir. Não cole a investigação inteira, salvo pedido. Terminar com a linha `**Próximo passo:**` da skill `task` (seção "Linha de próximo passo").

## Critérios de revisão

1. A pasta e o sumário seguem "Pasta da task" e "Sumário", com datas vindas do comando `date`?
2. O tipo foi classificado e o roteiro dele foi seguido?
3. Toda afirmação sobre o código tem `arquivo:linha`, e toda hipótese está marcada como hipótese?
4. O mapa cobre as ocorrências do conceito, inclusive as duplicadas, persistidas e expostas?
5. Nenhum código foi editado e nenhuma solução foi desenhada?
