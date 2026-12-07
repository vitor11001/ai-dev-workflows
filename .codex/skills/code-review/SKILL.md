---
name: code-review
description: Use quando o usuário pedir review, revisão técnica ou validação antes de merge de Pull Request, branch, diff, commit ou arquivos alterados; também em segunda revisão após ajustes e investigação de bugs, regressões, domínio, segurança, autorização, OpenAPI, testes, performance, paginação ou N+1.
---

# Technical PR Review

## Princípio central

Revisar risco real, não aparência. Um achado só entra no relatório quando liga uma
invariante violada a um caminho de execução, impacto concreto, atribuição ao diff e
correção compatível com a arquitetura. Bug preexistente relevante encontrado no contexto
necessário não vira achado da branch, mas também não é descartado.

## Fluxo obrigatório

1. Ler todas as instruções aplicáveis ao repositório e à área alterada.
2. Determinar branch, base real, merge-base, commits exclusivos, worktree e escopo. Em
   repositório Git, executar `scripts/review_context.sh <base>` desta skill, resolvendo o
   caminho a partir do diretório deste `SKILL.md`, quando a base for conhecida. Buscar a
   base no remoto antes (`git fetch`) e ler a defasagem, a simulação de merge e os PRs
   abertos nos mesmos arquivos que o script imprime: gate verde em branch atrasada vale
   para a base antiga, não para o resultado do merge.
3. Ler a issue que o PR resolve: texto original (`<pasta da task>/*-issue-original.md`,
   quando existir; o caminho vem de `tasks.py dir <ID>` da `investigate`, ver "Onde fica"
   nela, e review avulsa não precisa configurar o diretório), corpo do PR ou issue vinculada. Extrair os critérios de aceite, as
   restrições escritas na letra ("passar pelo caminho X", "não montar o texto à mão") e os
   exemplos concretos de valor ruim. Conferir cada um contra o diff final; exemplo citado
   pela issue vira entrada das sondas e testes.
4. Ler primeiro o diff; depois, apenas o contexto necessário: callers, models,
   serializers, views, controllers, jobs, signals, rotas, schema, cliente gerado, testes e
   decisões relacionadas.
5. Se o diff criar ou alterar helper, tradutor, formatador, validador ou regra
   reaproveitável, ou tratar exceção devolvendo valor tolerante, ler
   [references/sibling-implementations.md](references/sibling-implementations.md) e
   executar as implementações irmãs com a mesma entrada ruim.
6. Para cada suspeita, comparar com o baseline do escopo abaixo; em review de branch,
   usar `git show <merge-base>:<arquivo>`, não a ponta atual da base. Classificar a
   atribuição conforme [references/finding-quality.md](references/finding-quality.md).
7. Derivar invariantes e superfícies de risco a partir do diff. Não usar checklist como
   licença para inventar problemas.
8. Para cada invariante relevante alterada, montar a matriz `promessa -> caminho
   produtivo -> precondição discriminante -> fronteira observável -> teste`. Se a mudança
   tocar comportamento testável, cobertura, queries, ordenação, guardas ou contrato, ler
   [references/test-adequacy.md](references/test-adequacy.md). Nome do teste, cobertura
   global e suíte verde não provam que o risco foi exercitado. Toda afirmação causal do
   tipo "sem X, acontece Y" — em docstring, comentário, commit ou spec — é hipótese, e é
   alvo de mutação mesmo sem suspeita prévia de defeito. Afirmação composta ("A e B
   retornam o padrão") vira uma mutação por parte: o mutante da hipótese que o revisor
   escolheu não prova as outras.
9. Se houver escrita, transação, lock, job concorrente ou estado lido antes de gravar, ler
   [references/concurrency-transactions.md](references/concurrency-transactions.md) e montar
   ao menos uma interleaving adversarial.
10. Se houver API, evento, schema, CLI ou artefato gerado, ler
   [references/api-contract-rollout.md](references/api-contract-rollout.md).
11. Validar autorização, tenant, inputs externos, efeitos parciais, queries, paginação,
   compatibilidade e consumidores. Usar [references/review-surfaces.md](references/review-surfaces.md)
   para as superfícies tocadas pelo diff.
12. Se o contexto necessário revelar bug preexistente concreto que não foi agravado pelo
   diff, classificá-lo conforme [references/finding-quality.md](references/finding-quality.md)
   sem ampliar a busca para uma auditoria do repositório.
13. Antes de inferir uma resposta externa a partir de comportamento interno, rastrear o
   caminho completo até a fronteira: middleware, handlers globais, mapeadores de exceção,
   transação, serializer, retry e adapter aplicáveis. Quando a correção depender de como
   uma biblioteca de terceiros lança, converte, encadeia ou repete exceções, ler o código
   da versão instalada ou rodar uma sonda com o objeto real da biblioteca. Fake escrito
   pelo autor só prova a suposição do autor (ver "Fakes de biblioteca" em
   [references/test-adequacy.md](references/test-adequacy.md)).
14. Rodar os menores testes e gates capazes de provar ou refutar os riscos na mesma
   fronteira em que o impacto foi alegado. Não corrigir o código durante o review, salvo
   pedido explícito.
15. Aplicar o gate de qualidade de achado abaixo; omitir preferência cosmética sem risco.
    Em PR cujo objetivo declarado é reorganizar código (extrair, dividir, mover,
    agrupar), nome e coesão das unidades criadas são a entrega, não cosmética: seguir
    "Reorganização de código" em [references/review-surfaces.md](references/review-surfaces.md).
16. Gravar a revisão entregue ao usuário. Com pasta da task, em
    `<pasta da task>/<próximo número>-code-review.md`, e registre uma linha no
    `0-sumario.md` com a data de `date '+%Y-%m-%d %H:%M %Z'`; sem pasta, em
    `tmp/<AAAAMMDD-HHMM>-code-review-<slug>.md` na raiz revisada ("Trabalho avulso" da
    `investigate`). Com pasta, atualizar o
    Status: `revisada` com veredito Aprovável ou Aprovável com ajustes menores,
    `em implementação` quando pedir ajustes ou bloquear; Inconclusivo mantém o Status.

## Escopo e referências da revisão

Fixar o escopo antes de interpretar os achados:

- **Branch/PR:** diff do merge-base até o HEAD revisado. Usar o merge-base para atribuir
  introdução ou agravamento; a ponta atual da branch de destino serve para integração.
- **Commit:** comparar o commit pedido com seu pai. Para merge commit, explicitar o pai
  escolhido; perguntar se a escolha for ambígua. Não substituir o commit pedido por HEAD.
- **Alterações locais:** separar staged (`git diff --cached`), unstaged (`git diff`) e
  arquivos novos (`git ls-files --others --exclude-standard`). Ler o conteúdo dos novos
  arquivos relevantes. Para o resultado local combinado dos rastreados, usar
  `git diff HEAD`; o baseline é HEAD. Em review só de staged, ler a versão do índice;
  em review só de unstaged, comparar a versão de trabalho com o índice.
- **Arquivos selecionados:** restringir os diffs e o contexto ao recorte solicitado,
  declarando se a versão é commitada, staged ou a presente no diretório de trabalho.

O helper recebe a base de integração como argumento opcional e também mostra mudanças
locais. Esses dados são contextos separados: mudanças locais não pertencem automaticamente
ao PR. Sem base informada, ainda é possível revisar alterações locais.
Registrar os SHAs de atribuição e integração e a versão efetivamente testada. Testar o
worktree sujo não prova o comportamento do HEAD isolado; preservar as alterações do usuário
e reproduzir a versão escolhida em ambiente isolado quando necessário.

## Gate de qualidade do achado

Todo achado deve declarar:

- **Arquivo/trecho** com linha ou símbolo pesquisável.
- **Problema** e invariante violada.
- **Impacto** observável.
- **Evidência de fronteira:** reprodução na interface afetada ou prova causal que inclua
  todos os interceptadores entre o trecho interno e o efeito alegado.
- **Cenário de risco** reproduzível ou sequência causal completa.
- **Atribuição:** introduzido; preexistente agravado; preexistente fora do escopo; ou
  dívida deliberada da cadeia.
- **Confiança:** confirmado, demonstrado ou ponto de atenção.
- **Sugestão de correção** objetiva.

Teste interno confirma apenas o comportamento interno observado. Não usar exceção de
controller para afirmar status HTTP, nem falha de função para afirmar resultado de job,
CLI ou evento, sem validar a fronteira correspondente. Se faltar evidência para afirmar o
defeito, investigar mais. Se ainda faltar, rebaixar para ponto de atenção ou omitir. Não
transformar gate vermelho em achado sem entender a causa e o plano de integração.

Problema preexistente fora do escopo nunca entra em `Achados`. Registrá-lo em `Riscos
preexistentes observados` somente quando estiver confirmado ou demonstrado, tiver impacto
material e surgir dos arquivos e fluxos que precisaram ser lidos para revisar o diff.
Hipótese, estilo e dívida de manutenção comum continuam omitidos.

## Testes derivados da mudança

| Mudança | Verificação mínima |
|---|---|
| Escrita persistente | sucesso, recusa, rollback, idempotência e concorrência relevante |
| Permissão/tenant | anônimo, papel inferior, papel permitido e recurso alheio |
| Endpoint/serializer | payload válido, inválido, ausente, status e response body |
| OpenAPI/gerado | implementação, schema versionado, geração e consumidor |
| Query/listagem | escopo, paginação, ordenação e contagem de queries |
| Signal/job/task | retry, duplicidade, efeito parcial e execução concorrente |

Teste faltante só é achado quando deixa risco relevante sem prova. Caso contrário,
registrar como lacuna menor ou não listar.

Em `Testes faltantes`, declarar a promessa sem prova, a fronteira que precisa ser
exercitada e o cenário discriminante esperado. Quando houver sonda de mutação, registrar
se o teste matou ou deixou sobreviver a alteração causal; erro de sintaxe, import ou setup
não conta como detecção.

## Severidade e veredito

- **Crítica:** vazamento, corrupção/perda de dados, indisponibilidade provável ou
  regressão grave central → **Bloquear aprovação**.
- **Alta:** bug funcional importante, quebra de tenant/autorização/cliente, escrita
  inconsistente ou risco sério → no mínimo **Requer ajustes antes de aprovar**.
- **Média:** comportamento incorreto comum, teste crítico ausente, performance plausível
  ou contrato incompleto → normalmente **Requer ajustes antes de aprovar**.
- **Baixa:** convenção explícita, manutenção ou cobertura menor → **Aprovável com ajustes
  menores** quando forem os únicos achados.
- Sem achado relevante e com evidência suficiente sobre as partes críticas → **Aprovável**.
- Parte crítica sem evidência suficiente para concluir → **Inconclusivo**: identificar
  a limitação, o impacto na análise e a verificação necessária para concluir.

Se já houver defeito comprovado que exija bloqueio ou ajustes, manter esse veredito e
registrar as limitações adicionais. A ausência de execução de testes, isoladamente, não
torna o review inconclusivo quando a prova causal é suficiente.

Sobreposição de arquivos com outro PR é sinal para investigar, não prova de conflito:
comparar trechos, contratos e dependências. Não exigir rebase nem alterar o veredito
somente por sobreposição ou atraso. Conflito simulado com a base atual exige atualização
da branch (rebase ou merge conforme a política do projeto) e nova validação antes do
merge. Incompatibilidade demonstrada recebe severidade conforme seu impacto.
Simulação textual limpa não prova compatibilidade funcional. Registrar riscos de
integração separadamente de bugs atribuídos ao diff.

Não elevar severidade por gosto. Explicar frequência, alcance, detectabilidade e
reversibilidade quando influenciarem a classificação. Risco preexistente observado não
altera o veredito da branch; deixar explícito que precisa de issue ou correção separada.

## Formato da resposta

1. `### Resumo executivo`
2. `### Achados` — ordenar por severidade; dizer explicitamente quando não houver.
3. `### Riscos preexistentes observados` — incluir só quando houver bug material e
   comprovado; declarar que não pertence ao diff e não altera o veredito.
4. `### Testes faltantes`
5. `### OpenAPI e contrato de API`
6. `### Segurança e autorização`
7. `### Banco, transações e performance`
8. `### Regressões possíveis`
9. `### Itens sem problema encontrado`
10. `### Validações executadas` — incluir a defasagem da base e o resultado da simulação
    de merge.
11. `### Veredito` — escolher exatamente uma opção definida acima.
12. Com pasta da task, a linha `**Próximo passo:**` da skill `task` (seção "Linha de
    próximo passo").

Começar pelos achados quando o usuário pedir apenas “review”. Em segunda revisão,
revalidar o estado atual e registrar quais achados anteriores foram corrigidos, permanecem
ou deixaram de se aplicar.

Depois de duas ou mais rodadas sobre deltas da mesma branch, fazer uma revisão final do PR
inteiro (merge-base até HEAD) antes de abrir o PR ou aprovar o merge, sem reaproveitar as
conclusões das rodadas anteriores. Ver "Revisão final do PR inteiro" em
[references/finding-quality.md](references/finding-quality.md).

## Erros comuns

- Revisar apenas linhas adicionadas e ignorar callers ou writers concorrentes.
- Reportar bug da base como se tivesse sido introduzido pelo PR.
- Omitir bug preexistente material já comprovado só porque ele não pertence ao diff.
- Expandir a revisão da branch para procurar problemas não relacionados no repositório.
- Bloquear stacked PR por dívida explicitamente destinada a uma branch posterior sem
  avaliar merge e rollout independentes.
- Chamar hipótese de “bug” sem sequência causal ou estado final observável.
- Inferir efeito externo de uma exceção interna sem ler handlers e testar a fronteira.
- Confundir cobertura alta com cobertura do risco alterado.
- Listar estilo e duplicação antes de domínio, segurança, contrato e escrita.
- Aceitar helper novo sem procurar as implementações irmãs da mesma regra, ou tratar a
  divergência entre elas como estilo.
- Aceitar fallback que devolve o próprio valor que a issue manda eliminar, ou que executa
  sem deixar rastro.
- Revisar o diff sem conferir a letra da issue e os exemplos concretos que ela cita.
- Confiar em gate verde rodado contra uma base que já andou.
- Mutar só a hipótese de risco que o revisor escolheu e dar por provada a afirmação
  inteira do teste ou da docstring.
- Aceitar fake de biblioteca como prova de como a biblioteca real se comporta.
- Tratar nome e coesão como cosmética num PR cujo objetivo é reorganizar código.
- Revisar só os deltas de cada rodada e nunca o resultado final contra a base.
- Confirmar só as hipóteses do próprio plano em vez de procurar o que ele não previu.
