---
name: delegate
description: delega trabalho pesado para o Codex CLI (codex exec) e revisa o resultado, para economizar tokens do Claude. use quando o usuário pedir para delegar, mandar para o codex, usar o codex, economizar tokens, ou quando houver implementação com escopo claro, testes a escrever, refatoração mecânica, varredura grande de código ou correção de testes falhando. o Claude planeja e revisa; o Codex executa com as mesmas skills (implement, tests, standards). também serve para pedir ao Codex uma segunda opinião de review.
---

# Delegar para o Codex

## Princípio

O Claude é o tech lead: entende a demanda, decide o desenho, escreve o briefing e revisa.
O Codex é o executor: lê muito código, implementa, roda testes, itera.
O ganho só existe se o Claude **não reler** o que o Codex leu nem acompanhar a execução.
Todo o fluxo abaixo existe para manter o contexto do Claude pequeno.

O Codex tem as mesmas skills deste repositório instaladas (`implement`, `tests`, `standards`).
O briefing manda usá-las, em vez de repetir à mão o padrão do projeto.

## Quando delegar

Delegar:
- implementação com escopo e critério de aceite claros (ex.: plano da `planning`);
- escrever ou ampliar testes; fazer a suíte passar;
- refatoração mecânica, renomeações, migrações repetitivas, boilerplate;
- varredura ampla em modo leitura ("onde X é usado", "mapeie o fluxo de Y"), pedindo resposta resumida.

Não delegar (fazer direto):
- edição pequena (poucas linhas): o briefing custa mais que a mudança;
- decisão de desenho ainda aberta ou requisito ambíguo: resolver com o usuário primeiro;
- mudança sensível (auth, permissões, dados de produção, segredos) sem revisão linha a linha.

## Na task

Delegar é uma forma de executar a etapa `implement` da task; quem cuida da task continua sendo o Claude:

- antes de rodar, criar a branch da task (seção "Branch" da `investigate`) e registrar no sumário a linha de início com Status `em implementação`;
- depois da revisão, registrar a linha de conclusão com Status `implementada`, apontando para `codex/`;
- a partir daí, a `task` segue normalmente para `simplify` e `code-review`.

## Fluxo

### 1. Preparar

- Anotar o estado: `git status --short` e `git rev-parse HEAD`, na raiz do repositório.
- Com alterações do usuário não commitadas, rodar o Codex com `--worktree` (cópia separada), para o diff dele não se misturar com o do usuário. Avisar o usuário que o resultado fica no worktree.
- Descobrir a linguagem e o perfil do projeto pela `standards`, para citá-los no briefing.
- Criar a pasta de trabalho: `<pasta da task>/codex/` quando houver ID de task (caminho de
  `tasks.py dir <ID>`, ver "Onde fica" da `investigate`); senão
  `tmp/<AAAAMMDD-HHMM>-codex-<slug>/` ("Trabalho avulso" da `investigate`). Se usar `tmp/`, garantir que está ignorado pelo git.

### 2. Escrever o briefing (`brief.md`)

O Codex não vê esta conversa e roda sem interação. O briefing precisa ser autocontido e curto:

```markdown
# Objetivo
<o que deve existir ao final, em 1-3 frases>

# Como trabalhar
- Use $implement para implementar e $tests para os testes, com o ciclo TDD.
- Linguagem: <python>. Perfil de padrão: <django-drf> (skill $standards).
- Plano: <caminho absoluto de N-plano-implementacao.md>, quando existir (fica fora do repositório; só leitura); siga a ordem de "Testes necessários".
- Não crie branch, não escreva no `0-sumario.md` nem no plano, não commite, não faça push.
- Não pergunte nada: você roda sem interação. Dúvida que bloqueia vai em `pending` e você para.

# Contexto
- Pontos de entrada: <caminhos>
- Decisões já tomadas: <o que não deve ser rediscutido>

# Arquivos que podem mudar
- <caminho ou pasta>
- <caminho do teste>

# Restrições
- Fora da lista acima, não altere nada; se precisar, explique em `pending`.
- Sem dependências novas.

# Critérios de aceite
- <comportamento verificável 1>
- Testes: <comando exato> passando.
```

O relatório não vai no briefing: o formato é imposto pelo `--output-schema` (passo 3).

### 3. Executar em background

Rodar com `run_in_background: true`, a partir da raiz do repositório, sempre redirecionando a saída para arquivo:

```bash
D=<pasta de trabalho>
S=<diretório desta skill>/report-schema.json
codex exec -C "$PWD" -s workspace-write --json --output-schema "$S" \
  -o "$D/report.json" - < "$D/brief.md" > "$D/events.jsonl" 2>&1
```

- Alterações do usuário não commitadas: acrescentar `--worktree`.
- Varredura ou análise sem edição: `-s read-only`, sem `--output-schema`, com `-o "$D/report.md"` e pedido de resposta resumida no briefing.
- **Não** fazer polling nem ler `events.jsonl` enquanto roda; esperar a notificação de término.

### 4. Revisar (barato primeiro, profundo só se precisar)

1. Ler `report.json`. `status` diferente de `done`, ou `tests` sem uma linha `final` passando, já vira feedback.
2. Conferir o escopo: `git diff --name-only` (mais os arquivos novos de `git status --short`) contra "Arquivos que podem mudar". Arquivo fora da lista vira item do feedback, salvo justificativa aceitável em `pending`.
3. Ler o diff só dos arquivos relevantes (`git diff -- <arquivo>`), nunca o repositório inteiro.
4. Rodar os testes do critério de aceite com o comando de teste focado da referência da linguagem (`implement/references/languages/<linguagem>.md`), com saída resumida.
5. Mudança grande ou sensível: aplicar a skill `code-review` sobre o diff.

Só abrir `events.jsonl` se `report.json` não existir ou o Codex tiver falhado, e mesmo assim com `tail`/`grep`, nunca inteiro.

### 5. Devolver ajustes (no máximo 2 rodadas)

Continuar a mesma sessão do Codex, a partir da raiz do repositório. O `resume` não aceita `-s` nem `-C`: a permissão de escrita vai por `-c`, porque sem ela o Codex pode voltar em modo só leitura.

```bash
TID=$(grep -o '"thread_id":"[^"]*"' "$D/events.jsonl" | head -1 | cut -d'"' -f4)
codex exec resume "$TID" -c sandbox_mode='"workspace-write"' --json \
  -o "$D/report-2.json" - < "$D/feedback-1.md" > "$D/events-2.jsonl" 2>&1
```

(Se o id não for encontrado e não houver outra sessão em paralelo: `codex exec resume --last`.)

O `feedback-N.md` lista problemas objetivos (arquivo, linha, o que está errado, o que é esperado) e termina pedindo a resposta no mesmo formato JSON do relatório anterior.
Após 2 rodadas sem convergir, ou se o ajuste restante for pequeno, o Claude corrige direto.

### 6. Fechar

Reportar ao usuário em poucas linhas: o que foi delegado, o que o Codex fez, o que o Claude revisou ou corrigiu, resultado dos testes e pendências. Com pasta da task, registrar a linha de conclusão no `0-sumario.md` (ver "Na task"), com a data de `date '+%Y-%m-%d %H:%M %Z'`: `delegação ao Codex: <o que foi feito>; testes <resultado>`. Não commitar sem pedido explícito.

## Segunda opinião

Revisão independente de uma branch pelo Codex, em paralelo à `code-review`:

```bash
codex exec review --base <branch-base> -o "$D/review.md" > "$D/review-events.log" 2>&1
```

- Alterações ainda não commitadas: `--uncommitted` no lugar de `--base`. Um commit só: `--commit <sha>`.
- Rodar em background e não reler o código por causa dela: confrontar os achados do `review.md` com os da `code-review`. Achado só do Codex é verificado no trecho apontado antes de entrar no relatório; achado que não se confirma é descartado com o motivo.
- Na task, é opcional na etapa de review; o veredito continua sendo o da `code-review`.
