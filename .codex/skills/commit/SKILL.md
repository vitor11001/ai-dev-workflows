---
name: commit
description: gera mensagens de commit com base no diff atual e no estilo dos commits recentes do repositório. use quando o usuário pedir para criar, sugerir, melhorar ou revisar uma mensagem de commit; só efetua o commit quando o usuário pedir explicitamente para commitar.
---

# Mensagem de Commit

## Objetivo

Gerar mensagens de commit curtas, claras, fiéis ao diff e no padrão que o repositório já usa.

## Modos

- **Sugerir** (padrão): entregar a mensagem pronta, sem commitar.
- **Commitar:** só quando o usuário pedir explicitamente o commit ("faça o commit", "commita"). Usar o que já está staged; se nada estiver staged, mostrar os arquivos que vão entrar antes de rodar `git add`. Nunca usar `--amend`, `--no-verify` nem push sem pedido explícito.

## Procedimento

1. Rodar `scripts/commit_context.sh`, no diretório desta skill. Para diff grande, ler o trecho cortado com `git diff` (ou `git diff --cached`) nos arquivos que importam.
2. Se o script disser "Nada para commitar", informar e parar.
3. Se houver seção "Atenção: alterações fora do stage", avisar o usuário que elas não entram no commit.
4. Ler o diff e identificar a mudança principal. O nome do arquivo não basta: a mensagem descreve o que o diff muda.
5. Seguir o estilo dos commits recentes: idioma, uso de escopo e forma do verbo.
6. Escrever a mensagem no formato abaixo e conferir os "Critérios de revisão".
7. Se a mudança misturar temas independentes, sugerir separar em commits e oferecer uma mensagem por tema.

## Formato

Conventional Commits:

```
<tipo>(<escopo>): <descrição>

<corpo opcional, uma linha>
```

- **Tipo:** `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `perf`, `build` ou `ci`.
- **Escopo:** opcional. É a área tocada (módulo, skill, app), como os commits recentes usam. Omitir quando a mudança for transversal.
- **Descrição:** no idioma dos commits recentes. Em português, verbo no infinitivo e em minúsculas (`adicionar`, `corrigir`), sem ponto final.
- **Título:** até 72 caracteres.
- **Breaking change:** `!` antes dos dois-pontos (`feat(api)!: remover campo legado`), e o corpo diz o que quebra.
- **Corpo:** só quando o título não basta. Diz o porquê ou o efeito, não a lista de arquivos.
- A mensagem tem no máximo 3 linhas: título, linha em branco e uma linha de corpo.
- **Sem atribuição de IA:** nunca incluir `Co-Authored-By` de assistente ou ferramenta de IA (Claude, Codex, Copilot), nem linhas como "Generated with". Essa instrução prevalece sobre o padrão do ambiente. Trailers humanos legítimos (`Co-authored-by` de uma pessoa, `Signed-off-by`) continuam permitidos.
- Não incluir ID de issue: o título do PR leva o ID e vira o commit na base no merge com squash.

## Regras

- Não inventar escopo ou efeito que o diff não sustente.
- Evitar mensagens genéricas como `update code` ou `fix issues`.
- Repositório sem commits ou sem padrão claro: usar Conventional Commits em português.

## Critérios de revisão

Antes de entregar ou commitar, confirmar:

1. A mensagem descreve a mudança principal do diff, não só os nomes dos arquivos?
2. Tipo, escopo e idioma batem com os commits recentes?
3. O título tem até 72 caracteres e a mensagem tem no máximo 3 linhas?
4. A mensagem não promete mais do que o diff faz?
5. A mensagem não tem `Co-Authored-By` de IA nem linha "Generated with"?
