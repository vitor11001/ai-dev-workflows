---
name: brain
description: registra e consulta o second-brain do usuário ($SECOND_BRAIN_DIR) a partir de qualquer pasta. escreve no journal do dia, cria ou completa notas em notes/<assunto>/ e procura se algo já foi resolvido ou anotado antes; depois de escrever, faz commit e push no second-brain sozinha. use quando o usuário pedir para registrar, anotar ou salvar algo no journal, no diário ou no second brain ("registra no journal que...", "anota o que fiz hoje"), transformar algo em nota ("salva isso como nota"), ou perguntar se já resolveu ou anotou algo ("eu já resolvi isso antes?", "como configuro o rclone mesmo?").
---

# Brain

## Objetivo

Manter o second-brain do usuário: o journal (o que ele fez no dia) e as notas (o que ele vai precisar de novo, para não perguntar ou pesquisar outra vez), e consultá-los antes de pesquisar fora.

As regras de conteúdo (formato do journal, quando e como criar nota, modelos, idioma, segurança) ficam no `AGENTS.md` do second-brain. Esta skill não as repete: ela localiza o repositório, aplica aquelas regras e cuida do git.

## Modos

| Modo | Pedido típico | Escreve? |
|---|---|---|
| **Registrar** | "registra no journal que...", "anota o que fiz hoje" | sim, no journal do dia |
| **Nota** | "salva isso como nota", "transforma em nota", promover um item "virar nota?" do journal | sim, em `notes/<assunto>/` |
| **Consultar** | "eu já resolvi isso?", "como faço X mesmo?", "o que fiz na terça?" | não |

Um pedido pode combinar modos (ex.: registrar no journal e criar a nota do mesmo assunto).

## Preparar

Em todos os modos, antes de ler ou escrever:

1. Conferir `SECOND_BRAIN_DIR` com `printf '%s\n' "$SECOND_BRAIN_DIR"`.
   - Vazia: parar e avisar que é preciso rodar o `install.sh` do second-brain e abrir um terminal e uma sessão novos. Nunca escolher outra pasta nem gravar em outro lugar.
   - Pasta inexistente: parar e mostrar o caminho.
2. Ler `$SECOND_BRAIN_DIR/AGENTS.md` inteiro. Ele prevalece sobre esta skill em tudo que não for git.
3. Atualizar a cópia local: `git -C "$SECOND_BRAIN_DIR" pull --ff-only`.
   - Sem rede: avisar e seguir com a cópia local.
   - Branch divergente ou outro erro: parar e mostrar o erro; não resolver sozinho.
4. Anotar `git -C "$SECOND_BRAIN_DIR" status --porcelain`. Alterações que já existiam não são desta skill: nunca entram no commit dela; avisar o usuário que estão lá.

## Registrar

1. Definir o conteúdo:
   - O usuário disse o que registrar: usar as palavras dele, completando com o contexto da conversa (erro literal, comando que funcionou).
   - O usuário pediu "o que fiz hoje" ou equivalente: resumir o que foi feito na conversa, em itens curtos.
2. Escrever no journal do dia seguindo a seção "Journal" do `AGENTS.md`: criar a partir do modelo, só acrescentar, itens nas seções certas, `tags` atualizadas.
3. Para cada item de "Aprendizados / virar nota?", não criar a nota sem pedido: listar na resposta como sugestão.

## Nota

1. Procurar antes uma nota do mesmo assunto: `ls "$SECOND_BRAIN_DIR/notes"` e `rg -il "<termos>" "$SECOND_BRAIN_DIR/notes"`. Preferir completar a existente.
2. Escolher o assunto, o nome do arquivo e o modelo pela seção "Notes" do `AGENTS.md`.
3. Escrever a nota independente da conversa: quem ler daqui a meses precisa entender sem ela.
4. Ao promover um item do journal, manter o item no journal e acrescentar ao lado o caminho da nota (`→ notes/bash/awk.md`).

## Consultar

1. Procurar o termo, a ferramenta ou o trecho do erro:

   ```bash
   rg -i "<termo>" "$SECOND_BRAIN_DIR/notes" "$SECOND_BRAIN_DIR/journal"
   ```

   Se não houver resultado, tentar sinônimos e o nome da ferramenta. Pergunta sobre uma task (`PROJ-123`) também olha `$SECOND_BRAIN_DIR/tasks`.
2. Achou: responder a partir das notas, citando os arquivos. Se a nota parecer desatualizada ou errada, dizer isso e oferecer a correção.
3. Não achou: dizer que não há registro e só então responder pelo conhecimento geral ou pesquisar fora. Se a resposta for reaproveitável, sugerir salvá-la como nota.
4. Consultar não escreve nada e não commita.

## Segurança

Valem as regras de "Segurança" do `AGENTS.md`. Antes de gravar, reler o texto e retirar tokens, senhas, chaves, cookies e dados confidenciais da empresa, mesmo que o usuário os tenha colado na conversa; em configurações, usar `<REDACTED>`. Se não der para registrar algo sem o dado sensível, perguntar antes de gravar.

## Commit e push

Depois de escrever, o commit e o push são automáticos: o usuário trabalha em mais de um computador e o second-brain precisa estar sincronizado.

1. Adicionar só os arquivos que esta skill escreveu: `git -C "$SECOND_BRAIN_DIR" add -- <arquivos>`.
2. Commitar com uma mensagem curta, sem atribuição de IA:
   - journal: `docs(journal): registrar AAAA-MM-DD`
   - nota nova: `docs(notes): adicionar <assunto>/<arquivo>`
   - nota existente: `docs(notes): atualizar <assunto>/<arquivo>`
   - várias mudanças: uma linha de resumo, como `docs: registrar AAAA-MM-DD e adicionar notes/bash/awk.md`.
3. `git -C "$SECOND_BRAIN_DIR" push`.
   - Rejeitado por haver commits novos no remoto: `git -C "$SECOND_BRAIN_DIR" pull --rebase` e push de novo, uma vez.
   - Conflito ou outra falha: parar, deixar o commit local e informar o usuário. Nunca forçar o push.

## Resposta final

Uma frase de resumo e a tabela:

| Item | Detalhe |
|---|---|
| Arquivo | `journal/2026/2026-12-21.md`: 2 itens em "Feito", 1 em "Problemas e soluções" |
| Nota | `notes/bash/awk.md` (nova), ou sugestões de nota, uma por linha |
| Commit | `a1b2c3d docs(journal): registrar 2026-12-21`, enviado; ou o erro do push |
| Atenção | alterações anteriores fora do commit, falta de rede, dado sensível retirado |

No modo consultar, sem tabela: a resposta, com os arquivos citados.
