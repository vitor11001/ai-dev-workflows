# ai-dev-workflows

Workflows, agentes, skills e scripts auxiliares pessoais para usar com Codex, Claude Code e outras ferramentas de IA para desenvolvimento.

## Estrutura

O repositório mantém dois conjuntos paralelos de skills com o mesmo conteúdo, adaptados para cada ferramenta:

- `.codex/`: skills e instruções para o **Codex** da OpenAI.
- `.claude/`: skills e instruções para o **Claude Code** da Anthropic.

### `.codex/`

- `.codex/AGENTS.md`: instruções globais para uso do Codex neste repositório.
- `.codex/skills/implement`: executa tarefas de programação ponta a ponta com mapeamento, implementação, testes e validação; ferramentas de cada linguagem em `references/languages/` (Python hoje).
- `.codex/skills/pr`: gera título e descrição de Pull Request com base no diff da branch. O título segue Conventional Commits com o ID da issue no fim (`feat: descrição [PROJ-123]`); ignora templates de PR.
- `.codex/skills/tests`: cria, refatora e audita testes com o processo comum a qualquer linguagem; referências por linguagem (Python com `pytest`) e por framework (Django com DRF, FastAPI com SQLModel async).
- `.codex/skills/code-review`: revisa branch, diff ou PR com foco em bugs, regressões, segurança, contratos e testes, conferindo o perfil de padrão do projeto, e entrega achados com veredito.
- `.codex/skills/commit`: gera mensagens de commit com base no diff e no estilo dos commits recentes; só commita quando pedido.
- `.codex/skills/brain`: registra no journal do dia e nas notas do second-brain, a partir de qualquer pasta, seguindo o `AGENTS.md` de lá, e consulta o que já foi resolvido antes; depois de escrever, faz commit e push no second-brain.
- `.codex/skills/onboarding`: mapeia e resume um projeto rapidamente.
- `.codex/skills/standards`: define, consulta e audita o padrão de código, com uma base por linguagem e um perfil por arquitetura (`django-drf`, `fastapi-sqlmodel`, `tauri-nextjs`, `tauri-vite`). Também é a fonte única da linguagem do projeto. A implementação, o plano, os testes e a review leem o perfil (ver "Padrão de código").
- `.codex/skills/task`: ponto de entrada do fluxo; lê o sumário da task, mostra a etapa atual e roda a próxima skill.
- `.codex/skills/investigate`: investiga uma demanda (bug, hotfix, feature, melhoria ou débito) e registra o estado atual do código e o sumário na pasta da task.
- `.codex/skills/issue`: redige a issue da task a partir da investigação e publica no Plane quando confirmado (pelo MCP do Plane).
- `.codex/skills/planning`: planeja a implementação da task: mapa de impacto, testes e andamento, com uma branch e um PR por task.
- `.codex/skills/ui`: revisa a interface usando a tela de verdade, com 12 perguntas sobre comportamento, estados, teclado, contraste e tamanho mínimo. Só relata, com prova; gosto visual fica fora.

### `.claude/`

- `.claude/CLAUDE.md`: instruções globais para uso do Claude Code neste repositório.
- `.claude/skills/*`: mesmas skills da pasta `.codex/`, adaptadas para o Claude Code (mesma estrutura `SKILL.md` com frontmatter).
- `.claude/skills/delegate`: exclusiva do Claude. Delega trabalho pesado ao Codex CLI (`codex exec`) em background, com o Codex usando as mesmas skills (`implement`, `tests`, `standards`) e devolvendo um relatório JSON (`report-schema.json`); o Claude confere escopo e testes e revisa. Também pede ao Codex uma segunda opinião de review.
- `.claude/permissions.json`: regras de `permissions.allow` que as skills precisam (ex.: `Bash(codex exec:*)`), aplicadas no `~/.claude/settings.json` pelo instalador.

## Requisitos

- Claude Code e/ou Codex.
- Python 3.12 ou superior como `python3`, para o MCP do Plane. O `python3` que vem com o macOS pode ser mais antigo; sem a versão certa, as skills são instaladas, mas o MCP não.

Para instalar o Python com o [mise](https://mise.jdx.dev/):

```bash
echo 'eval "$(mise activate zsh)"' >> ~/.zshrc   # só se o mise ainda não estiver ativado
mise use -g python@3.13
exec zsh
python3 --version
```

## Instalação

Antes, defina `SECOND_BRAIN_DIR`, onde as skills guardam as tasks (ver "Diretório das tasks"). Sem ela, o instalador para antes de instalar qualquer coisa e explica o que fazer.

```bash
./install.sh
```

O instalador faz duas perguntas em sequência:

1. Qual ferramenta instalar: **Codex**, **Claude** ou **Ambos**.
2. Qual modo de instalação: **Cópia** (padrão) ou **Symlink**.

Também é possível executar diretamente com flags:

```bash
./install.sh --copy-codex
./install.sh --copy-claude
./install.sh --copy-all

./install.sh --symlink-codex
./install.sh --symlink-claude
./install.sh --symlink-all
```

Para instalar sem o second-brain, acrescente `--skip-second-brain` (ex.: `./install.sh --symlink-all --skip-second-brain`). As skills de task vão avisar que a pasta das tasks não está configurada.

### Destinos por ferramenta

| Ferramenta | Skills instaladas em       | Instruções globais          | Arquivo do usuário          |
|------------|----------------------------|-----------------------------|-----------------------------|
| Codex      | `~/.codex/skills/<skill>`  | `~/.codex/ai-dev-workflows/AGENTS.md` | `~/.codex/AGENTS.md`  |
| Claude     | `~/.claude/skills/<skill>` | `~/.claude/ai-dev-workflows/CLAUDE.md` | `~/.claude/CLAUDE.md` |

### Comportamento da instalação

Durante a instalação (em ambos os modos e para ambas as ferramentas):

- as skills existentes no diretório de destino são copiadas para um backup em `~/.<codex|claude>/skills-backup/<timestamp>/`, quando já houver versões anteriores;
- scripts `.sh` dentro das skills instaladas recebem permissão de execução automaticamente;
- o arquivo de instruções (`AGENTS.md` para Codex, `CLAUDE.md` para Claude) é instalado em `~/.<codex|claude>/ai-dev-workflows/`;
- o instalador preserva o conteúdo existente em `~/.<codex|claude>/<AGENTS|CLAUDE>.md` e adiciona apenas uma diretiva `@.../ai-dev-workflows/<AGENTS|CLAUDE>.md` quando ela ainda não existir;
- se o arquivo de usuário já existir e precisar ser alterado, um backup `*.bak.<timestamp>` é criado antes;
- no Claude, as regras de `.claude/permissions.json` são acrescentadas ao `permissions.allow` de `~/.claude/settings.json` (`scripts/merge-claude-permissions.sh`). O merge só adiciona: outras chaves e regras do usuário são preservadas, há backup `settings.json.bak.<timestamp>` antes de alterar, e regras retiradas do repositório precisam ser removidas à mão;
- o second-brain é liberado na ferramenta (`scripts/configure-second-brain.sh`): no Claude, em `permissions.additionalDirectories` do `~/.claude/settings.json`; no Codex, em `writable_roots` da seção `[sandbox_workspace_write]` do `~/.codex/config.toml`. Também só adiciona, com backup, preservando comentários e outras chaves; o diretório antigo do `tasks.env` é avisado e precisa ser removido à mão.

No modo **symlink**, as skills e o arquivo de instruções do projeto apontam para os arquivos deste repositório. Depois da primeira instalação, um `git pull` no repositório já atualiza o conteúdo usado pela ferramenta.

O modo symlink também remove links que apontam para uma skill deste repositório que deixou de existir, e ativa os git hooks de `.githooks/` (`git config core.hooksPath .githooks`, sem sobrescrever um valor já configurado). Os hooks reaplicam a instalação por symlink em modo silencioso:

| Hook | Quando |
|---|---|
| `post-merge` | depois de `git merge` ou `git pull` |
| `post-checkout` | na troca de branch (não no checkout de arquivo) |
| `post-rewrite` | depois de `git rebase` ou `git pull --rebase` |

Assim, uma skill nova ganha link, uma skill removida perde o link, uma permissão nova de `.claude/permissions.json` entra no `settings.json`, e as skills acompanham a branch atual. Os hooks só agem na ferramenta já instalada por symlink; instalação por cópia não é alterada. Só são impressas mudanças efetivas (`[claude] link criado: ...`). Os hooks também liberam o second-brain; sem `SECOND_BRAIN_DIR`, apenas avisam, sem fazer o git falhar.

Não há hook de commit: uma skill criada num commit só ganha link na próxima troca de branch, merge ou rebase. Para criar o link na hora, rode `./scripts/sync-skill-links.sh`.

### Skills renomeadas

Em novembro de 2026 as skills ganharam nomes curtos. Instalação por symlink se atualiza sozinha pelos hooks; instalação por cópia precisa rodar o `./install.sh` de novo e apagar as pastas antigas em `~/.<codex|claude>/skills/`.

| Nome antigo | Nome novo |
|---|---|
| `python-implementation-workflow` | `implement` |
| `implementation-plan` | `planning` |
| `python-tests` | `tests` |
| `project-standards` | `standards` |
| `pr-description` | `pr` |
| `commit-message` | `commit` |
| `plane-issue` | `issue` |
| `codex-delegate` | `delegate` |

## Uso

Depois da instalação, as skills ficam disponíveis no diretório de skills correspondente à ferramenta (`~/.codex/skills/` ou `~/.claude/skills/`).

As skills são acionadas pelo agente quando o pedido corresponder ao objetivo de cada uma. Também é possível invocá-las explicitamente pelo nome (`/implement` no Claude Code, `$implement` no Codex). Para o trabalho do dia a dia, comece por "Fluxo de uma task".

## Fluxo de uma task

Cada demanda (bug, hotfix, feature, melhoria ou débito) mora em `$SECOND_BRAIN_DIR/tasks/<repositório>/<ID>/` (ver "Diretório das tasks"), com `<ID>` igual ao ID do Plane ou `LOCAL-<slug>` enquanto não houver issue. Cada task vira uma branch (`feat/proj-123-<descrição>`, no padrão [Conventional Branch](https://conventionalbranch.org/)) e um PR:

```
investigate ─► issue ─► planning ─► implement ─► simplify ─► code-review ─► pr
```

- `0-sumario.md` registra tipo, status, situação no Plane e uma linha datada por skill executada.
- `investigate` é a base: `issue` e `planning` a executam antes quando a investigação ainda não existe.
- A issue no Plane é obrigatória antes do PR. `issue` sempre pergunta antes de publicar e, ao publicar, renomeia a pasta e a branch de `LOCAL-<slug>` para o ID.

### Qual skill usar

Na dúvida, use `/task <ID>` (ou só `/task` na branch da task). Ela lê o `0-sumario.md`, diz em que etapa a task está e roda a próxima skill depois da sua confirmação. Para ir direto a uma etapa:

| Quero... | Skill | Resultado |
|---|---|---|
| entender o problema ou o que já existe no código | `investigate` | `N-investigacao.md`: fatos, mapa do código e hipóteses, sem propor solução |
| escrever ou publicar a issue no Plane | `issue` | `N-issue-original.md` e a issue no Plane (o quê e por quê) |
| decidir **como** fazer | `planning` | `N-plano-implementacao.md`: desenho, testes e perguntas |
| escrever o código | `implement` | branch com a implementação e os testes |
| simplificar o código alterado (só no Claude Code) | `simplify` | ajustes de reuso, simplificação e eficiência aplicados, sem caça a bugs |
| revisar a branch antes do PR | `code-review` | `N-code-review.md` com achados e veredito |
| gerar título e descrição do PR | `pr` | `N-pr-body.md` |

Fora do fluxo da task:

| Quero... | Skill | Resultado |
|---|---|---|
| definir ou ajustar o padrão de um tipo de projeto | `standards` (modo definir) | perfil em `standards/references/architectures/` |
| saber quão longe um projeto está do padrão | `standards` (modo auditar) | tabela de diferenças; cada uma aprovada vira task de débito |
| saber se uma tela está boa de usar | `ui` | achados com prova, por prioridade; a `implement` corrige os aprovados |
| criar, refatorar ou auditar testes avulsos | `tests` | testes no padrão da linguagem e do framework |
| gerar a mensagem de commit (ou commitar, se pedir) | `commit` | mensagem no estilo dos commits recentes |
| registrar no journal, salvar uma nota ou ver se já resolvi algo | `brain` | journal ou nota no second-brain, já commitados e enviados |
| delegar trabalho mecânico ao Codex (só no Claude Code) | `delegate` | diff do Codex revisado pelo Claude |
| entender um projeto novo | `onboarding` | resumo de stack, estrutura, comandos e riscos |

Investigar levanta **o que existe**; planejar decide **o que fazer**; implementar **faz**. Cada skill termina com a linha `**Próximo passo:**`.

## Padrão de código

A skill `standards` guarda o padrão em duas camadas:

- **Base da linguagem** (`standards/references/languages/<linguagem>.md`): regras de qualquer projeto daquela linguagem (tipagem, imports, idioma, tamanho de funções).
- **Perfil de arquitetura** (`standards/references/architectures/<perfil>.md`): camadas, pastas, onde mora a regra de negócio e a camada de cada teste. Perfis disponíveis: `django-drf`, `fastapi-sqlmodel`, `tauri-nextjs` e `tauri-vite`.

Cada regra tem uma força: **sempre** vale em qualquer projeto; **preferido** cede ao padrão consistente que o projeto já segue durante uma task e aparece como diferença na auditoria. A `planning` desenha, a `implement` escreve (com o TDD já na camada certa), a `tests` testa e a `code-review` revisa contra o mesmo perfil.

### Perfil de um projeto

A skill descobre o perfil nesta ordem:

1. uma linha `Perfil de padrão: <perfil>` no `AGENTS.md` ou no `CLAUDE.md` do projeto;
2. os sinais do perfil (ex.: `manage.py` e `rest_framework` → `django-drf`);
3. pergunta, quando nenhum ou mais de um perfil bate.

### Acrescentar uma linguagem ou um perfil

- **Linguagem nova** (ex.: Rust, Go): criar `references/languages/<linguagem>.md` com o mesmo nome nas três skills (`standards` para o padrão de código, `implement` para ferramentas e comandos, `tests` para o padrão de testes) e trocar "sem referência ainda" na tabela "Linguagem do projeto" da `standards`. O teste do espelho falha se faltar uma das três.
- **Perfil novo** (ex.: `rust-axum`): partir de `standards/references/architectures/_template.md`, de preferência pelo modo definir da `standards`, e acrescentar a linha na tabela de perfis do `SKILL.md`.

### Diretório das tasks

As tasks ficam fora dos repositórios, no **second-brain**: um repositório git próprio (privado) com as tasks e outras anotações, apontado pela variável de ambiente `SECOND_BRAIN_DIR`. Assim todas as worktrees e computadores veem os mesmos arquivos, e nada se perde ao remover uma worktree:

```
$SECOND_BRAIN_DIR/
└── tasks/
    └── <repositório>/
        └── PROJ-123/
            └── 0-sumario.md
```

O nome do repositório é o da pasta do checkout principal: clones com o mesmo nome compartilham as tasks.

Para configurar em uma máquina:

1. Defina `SECOND_BRAIN_DIR` com o caminho absoluto do second-brain. O `install.sh` do second-brain faz isso no `~/.zshenv` (zsh) ou no `~/.bashrc` (bash). Sem ele, acrescente à mão:

   ```bash
   export SECOND_BRAIN_DIR="$HOME/caminho/para/second-brain"
   ```

2. Abra um terminal novo e rode o `./install.sh` deste repositório. Ele libera o second-brain no Claude Code e no Codex, que só acessam fora do projeto os diretórios autorizados.
3. Abra sessões novas do Claude e do Codex, pelo terminal (apps abertos pelo menu gráfico podem não enxergar a variável).

Para mudar o second-brain de lugar, rode de novo o `install.sh` dele e o deste repositório.

**Vindo do `tasks.env`:** as versões anteriores guardavam o diretório em `~/.config/ai-dev-workflows/tasks.env` (`TASKS_DIR`). Ele não é mais lido; o instalador avisa enquanto ele existir. Mova as tasks antigas para `$SECOND_BRAIN_DIR/tasks/`, apague o arquivo e remova o diretório antigo do `settings.json` e do `config.toml`.

### Configuração do Plane

Para publicar e buscar issues, crie `~/.config/ai-dev-workflows/plane.env` (com `chmod 600`):

```bash
PLANE_WORKSPACE=<slug-do-workspace>
PLANE_API_TOKEN_FILE=<caminho do arquivo com o token>
```

Em Plane hospedado pela empresa, acrescente `PLANE_API_URL` e `PLANE_APP_URL` com o endereço dele. O token é lido desse arquivo e enviado só no header da API.

### MCP do Plane

`mcp-servers/plane` é um servidor MCP local, usado pelas skills e disponível em qualquer repositório. O `install.sh` cria o ambiente Python dele e o registra no Claude e no Codex; depois, abra uma sessão nova. Se mover este repositório de pasta ou se as dependências mudarem, rode o `install.sh` de novo: os git hooks não instalam pacotes.

| Ferramenta | O que faz |
|---|---|
| `plane_context` | lista projetos e, de cada um, status, labels, membros e cycles (com andamento) |
| `search_issues` | busca por texto, projeto, status, responsável ou cycle (nome ou ID da URL); cache de 5 minutos |
| `get_issue` | lê uma issue em Markdown, com comentários se pedidos |
| `create_issue`, `update_issue`, `add_comment` | alteram o Plane, sempre com confirmação |

No Claude, as três de leitura são liberadas e o subagente `plane` (`.claude/agents/plane.md`, Haiku, só leitura) faz buscas e resumos de várias issues. Não há exclusão.

## Testes do repositório

```bash
for t in tests/*.sh; do bash "$t"; done
```

| Teste | O que confere |
|---|---|
| `test_skill_mirrors.sh` | `.claude/skills` e `.codex/skills` iguais (exceto `agents/` e a `delegate`), seções obrigatórias das skills, perfis completos, cada linguagem com referência nas três skills |
| `test_code_review_skill.sh` e `test_review_context.sh` | regras da `code-review` e o script de contexto dela |
| `test_commit_context.sh` | o script de contexto da `commit` (diff, stage, arquivos novos, corte de diff grande) |
| `test_plane_mcp.sh` | o MCP do Plane, contra um servidor falso (na primeira vez, mostra como instalar o `pytest`) |
| `test_install_plane_mcp.sh` | registro do MCP e instalação do subagente, sem rede |
| `test_install_symlink.sh` | instalação por symlink e sincronização pelos hooks |
| `test_tasks_script.sh` | o `tasks.py` da `investigate`: pasta da task a partir de `SECOND_BRAIN_DIR`, igual em todas as worktrees |
| `test_configure_second_brain.sh` | liberação do second-brain no `settings.json` e no `config.toml`, e a parada do `install.sh` sem a variável |

Os testes usam repositórios descartáveis e nunca acessam o remoto nem o Plane reais.
