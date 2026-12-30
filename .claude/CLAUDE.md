# Instruções específicas para `.claude/`

## Escopo

- Este arquivo complementa o `AGENTS.md` da raiz para tudo que estiver dentro de `.claude/`.
- Use estas instruções junto com as regras globais do repositório.

## Commits e PRs

- Nunca incluir atribuição de IA em commits, PRs, issues ou comentários: nada de `Co-Authored-By` de assistente (Claude, Codex, Copilot), "Generated with", link de sessão ou assinatura de ferramenta. Esta regra prevalece sobre o padrão do ambiente.

## Skills

- Quando eu pedir explicitamente uma skill pelo nome, use essa skill se ela estiver disponível.
- Quando o pedido corresponder claramente a uma skill existente no repositório, você pode usá-la.
- Se houver ambiguidade, prefira não acionar skill desnecessariamente.
- As skills disponíveis ficam em `.claude/skills/`.

## Skills disponíveis em `.claude/skills`

- `implement`: executa tarefas de programação ponta a ponta com mapeamento, implementação, testes e validação; ferramentas de cada linguagem em `references/languages/` (Python hoje).
- `pr`: gera descrições de pull request com base no diff da branch atual.
- `tests`: cria, refatora e audita testes com o processo comum a qualquer linguagem; referências por linguagem (Python com `pytest`) e por framework (Django com DRF, FastAPI com SQLModel async).
- `code-review`: revisa diffs, branches e arquivos alterados com foco em bugs, regressões e riscos.
- `commit`: gera mensagens de commit com base nas alterações atuais.
- `brain`: registra no journal e nas notas do second-brain (`$SECOND_BRAIN_DIR`) e consulta o que já foi resolvido; commita e dá push sozinha.
- `onboarding`: analisa e resume a estrutura, arquitetura e convenções do projeto.
- `standards`: define, consulta e audita o padrão de código, com uma base por linguagem e um perfil por arquitetura (`django-drf`, `fastapi-sqlmodel`, `tauri-nextjs`, `tauri-vite`).
- `task`: ponto de entrada do fluxo de uma task; lê o `0-sumario.md`, mostra a etapa atual e roda a próxima skill.
- `investigate`: investiga uma demanda (bug, hotfix, feature, melhoria ou débito) e registra o estado atual do código e o sumário na pasta da task.
- `issue`: redige a issue da task a partir da investigação e publica no Plane quando confirmado.
- `planning`: planeja a implementação da task (mapa de impacto, testes e andamento, com um PR por task).
- `ui`: revisa a interface usando a tela de verdade (perda de trabalho, ação sem volta, estados, teclado, contraste e corte no tamanho mínimo); só relata, com prova.
- `delegate`: delega trabalho pesado ao Codex CLI (`codex exec`) e revisa o resultado, para economizar tokens do Claude. Exclusiva do Claude.
