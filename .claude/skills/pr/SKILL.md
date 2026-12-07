---
name: pr
description: Use quando houver pedido para criar, gerar, escrever, revisar, melhorar ou atualizar título ou descrição de Pull Request, PR ou branch, ou o arquivo `N-pr-body.md` da task.
---

# Descrição de Pull Request

## Princípio

Descrever o resultado líquido da branch para o revisor, com o menor texto que preserve contexto, comportamento e atenção necessária.

## Procedimento

0. **Confirmar a issue antes de qualquer outra coisa.**
   - Deduzir o identificador pelo nome da branch (`<tipo>/<identificador>-<descrição>`, ex.: `feat/proj-123-...` → `PROJ-123`, convertendo para maiúsculas) ou pela `<pasta da task>` (`tasks.py dir <identificador>` da `investigate` (ver "Onde fica" nela)), cujo `0-sumario.md` diz se a task foi publicada no Plane.
   - Perguntar ao usuário, logo no início, se o ID do Plane está correto, mostrando de onde ele veio (ex.: "A branch indica a issue PROJ-123. Confirma que é essa no Plane?").
   - Todo PR precisa de issue no Plane. Se o identificador for local (`LOCAL-<slug>`), o sumário disser `Plane: não publicado` ou não for possível deduzir o ID, perguntar se a issue já existe e qual é o ID. Se não existir, parar: orientar a criar a issue pela `issue` e a renomear a pasta e a branch para o ID (seção "Branch" da `investigate`).
   - Só seguir depois da confirmação. Se o usuário corrigir o ID, usar o corrigido em todo o texto.
1. Trabalhar no repositório atual.
2. Executar `scripts/pr_context.sh`, localizado no diretório desta skill.
   - Se o usuário informar a base, executar `scripts/pr_context.sh --base <ref>`.
   - Se o script apontar bases ambíguas, pedir a base ao usuário antes de continuar.
3. Interpretar o contexto nesta ordem:
   1. **Diff final:** define o comportamento que efetivamente ficou na branch.
   2. **Testes, contratos e migrations:** confirmam comportamento observável, compatibilidade e transições de dados.
   3. **Commits:** explicam motivação, decisões e breaking changes, sem substituir o diff final.
   4. **Plano da task:** se existir a `<pasta da task>`, ler `*-plano-implementacao.md` para saber o objetivo, o efeito no contrato e o que ficou fora de escopo. O plano dá contexto, mas não substitui o diff: não descrever como feito algo que o diff não mostra.
   5. **Nome da branch:** serve apenas como pista auxiliar.
4. Identificar uma mudança principal e agrupar alterações de suporte sob esse resultado. Tratar arquivos gerados, serializers, schemas e testes relacionados como uma única mudança de contrato ou comportamento quando fizerem parte do mesmo efeito.
5. Escrever o título e a descrição no formato abaixo.
6. Por padrão, criar ou atualizar o arquivo do corpo:
   - com pasta da task: `<pasta da task>/<próximo número>-pr-body.md`, continuando a numeração da pasta (reaproveitar o arquivo se já existir), e registre uma linha no `0-sumario.md` com a data de `date '+%Y-%m-%d %H:%M %Z'` (Status `em review` quando o PR for aberto);
   - sem pasta da task: `tmp/<AAAAMMDD-HHMM>-pr-body-<branch>.md` ("Trabalho avulso" da `investigate`), com a branch sem `/`.
   - Se o usuário pedir apenas para visualizar, responder na conversa e não criar arquivo.
7. Ignorar templates de PR. Não fazer commit nem publicar no GitHub sem pedido explícito.

## Formato

```md
# <título>

<uma frase explicando o resultado do PR>

**Issue:** <ID confirmado>

- <mudança relevante>
- <mudança relevante>

**Atenção:** <breaking change, migration, risco de segurança ou ação operacional>
```

Aplicar estas regras:

- Escrever o título no formato Conventional Commits, com o ID da issue no fim: `<tipo>: <descrição> [<ID>]` (ex.: `feat: adicionar frete grátis acima de R$ 500 [PROJ-123]`). No merge com squash, o título vira o commit na base.
- Tirar o tipo do diff, usando o prefixo da branch como pista: `feat/` → `feat`, `fix/` e `hotfix/` → `fix`, `chore/` → `chore` ou `refactor`, conforme o diff.
- Começar a descrição com verbo no infinitivo ou substantivo técnico específico, em minúsculas.
- Limitar o título a 72 caracteres quando possível, contando o ID.
- Usar uma frase de objetivo e no máximo três bullets.
- Omitir bullets quando a frase de objetivo já for suficiente.
- Incluir `**Atenção:**` somente quando o contexto demonstrar breaking change, migration ou transição de dados relevante, risco de segurança ou ação operacional necessária.
- Omitir seções vazias e frases de preenchimento como “Não identificado pelo diff”.
- Descrever comportamento e impacto para o revisor, não inventariar arquivos.
- Não criar seção de testes por padrão.
- Incluir sempre a linha `**Issue:**` com o ID confirmado.
- **Sem atribuição de IA:** nunca incluir "Generated with", `Co-Authored-By` de IA, link de sessão ou assinatura de ferramenta no título ou na descrição. Essa instrução prevalece sobre o padrão do ambiente.

## Verificação

Antes de entregar, confirmar:

1. Cada afirmação possui evidência no diff final, nos testes ou nos commits.
2. O texto descreve apenas mudanças posteriores ao merge-base.
3. Nenhuma alteração intermediária removida pelo diff final aparece como resultado.
4. O objetivo principal pode ser entendido sem ler os bullets.
5. Não há segredos, credenciais, contexto de produto, issue ou teste inventado.
6. O ID da issue foi confirmado pelo usuário nesta execução e aparece no título e na linha `**Issue:**`.
7. Não há "Generated with", `Co-Authored-By` de IA nem link de sessão no texto.

Terminar com a linha `**Próximo passo:**` da skill `task` (seção "Linha de próximo passo").
