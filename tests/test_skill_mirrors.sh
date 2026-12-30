#!/usr/bin/env bash
set -euo pipefail

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
codex_skills="$repo_dir/.codex/skills"
claude_skills="$repo_dir/.claude/skills"

# As skills são mantidas duplicadas em .codex/ e .claude/. Compara as duas árvores inteiras,
# exceto `agents/`, que guarda metadados exclusivos do Codex (`openai.yaml`), e as skills
# exclusivas do Claude (`delegate` orquestra o Codex; não faz sentido do lado dele) e o
# `__pycache__` que o Python gera ao rodar os scripts das skills.
# Uma skill ou arquivo presente de um lado só também é falha.
if ! diff -r --exclude=agents --exclude=delegate --exclude=__pycache__ "$codex_skills" "$claude_skills"; then
  printf 'skills divergentes entre .codex/skills e .claude/skills\n' >&2
  exit 1
fi

# Política de execução de testes e ciclo TDD precisam estar nas skills que escrevem ou
# reorganizam testes; sem ela, uma skill volta a pedir permissão para o RED e a outra não.
for skill_name in implement tests; do
  grep -Fq 'Rode sem perguntar os testes focados' "$codex_skills/$skill_name/SKILL.md"
  if grep -Fq 'Pergunte antes de executar `pytest`' "$codex_skills/$skill_name/SKILL.md"; then
    printf 'regra antiga de execução em %s\n' "$skill_name" >&2
    exit 1
  fi
done
grep -Fq '## Ciclo TDD' "$codex_skills/implement/SKILL.md"
grep -Fq '| Comando | Resultado |' "$codex_skills/implement/SKILL.md"
grep -Fq 'Ciclos TDD:' "$codex_skills/planning/SKILL.md"

# O plano precisa levantar o impacto antes do desenho e revisar a si mesmo antes da entrega.
for section in '## Mapa de impacto' '## Premissas não verificadas' '## Revisão do plano' '## Profundidade por tipo'; do
  grep -Fq "$section" "$codex_skills/planning/SKILL.md"
done

# brain acha o second-brain pela variável, segue as regras do AGENTS.md de lá (sem repeti-las)
# e commita só os arquivos que escreveu, sem push forçado.
brain="$codex_skills/brain/SKILL.md"
for text in 'SECOND_BRAIN_DIR' '$SECOND_BRAIN_DIR/AGENTS.md' 'pull --ff-only' 'git -C "$SECOND_BRAIN_DIR" add --' '## Resposta final'; do
  grep -Fq "$text" "$brain" || { printf 'brain sem: %s\n' "$text" >&2; exit 1; }
done
if grep -Fq -- '--force' "$brain" || grep -Fq 'add -A' "$brain"; then
  printf 'brain com push forçado ou add de tudo\n' >&2
  exit 1
fi

# A task escolhe a próxima etapa pelo Status; toda skill do fluxo termina apontando para ela.
for section in '## Etapas' '## Linha de próximo passo'; do
  grep -Fq "$section" "$codex_skills/task/SKILL.md"
done
for status in implementada revisada; do
  grep -Fq "| \`$status\` |" "$codex_skills/task/SKILL.md"
  grep -Fq "\`$status\`" "$codex_skills/investigate/SKILL.md"
done
for skill_name in investigate issue planning implement code-review pr; do
  if ! grep -Fq '**Próximo passo:**' "$codex_skills/$skill_name/SKILL.md"; then
    printf '%s não termina com a linha de próximo passo\n' "$skill_name" >&2
    exit 1
  fi
done

# O padrão de código mora na standards: base por linguagem e perfil por arquitetura.
standards="$codex_skills/standards"
[[ -f "$standards/references/languages/python.md" ]] || { printf 'base python ausente\n' >&2; exit 1; }
for profile in "$standards"/references/architectures/*.md; do
  [[ "$(basename "$profile")" == _template.md ]] && continue
  for section in '> Linguagem:' '## Sinais' '## Estrutura' '## Testes por camada' '## Perguntas pendentes'; do
    if ! grep -Fq "$section" "$profile"; then
      printf 'perfil %s sem %s\n' "$(basename "$profile")" "$section" >&2
      exit 1
    fi
  done
  grep -Fq "\`$(basename "$profile" .md)\`" "$standards/SKILL.md" || { printf 'perfil %s fora da tabela\n' "$(basename "$profile")" >&2; exit 1; }
done
# As regras de código não são mais copiadas na skill de implementação: ela aponta para a standards.
grep -Fq '## Padrão de código' "$codex_skills/implement/SKILL.md"
if grep -Fq '### Heurísticas' "$codex_skills/implement/SKILL.md"; then
  printf 'regras de código duplicadas na implement\n' >&2
  exit 1
fi
for skill_file in implement/SKILL.md planning/SKILL.md code-review/references/review-surfaces.md; do
  grep -Fq 'standards' "$codex_skills/$skill_file" || { printf '%s não consulta a standards\n' "$skill_file" >&2; exit 1; }
done

# Cada linguagem tem referência nas três skills, com o mesmo nome, e aparece na tabela da standards.
for skill_name in standards implement tests; do
  for language_file in "$codex_skills/$skill_name"/references/languages/*.md; do
    language="$(basename "$language_file")"
    for other in standards implement tests; do
      if [[ ! -f "$codex_skills/$other/references/languages/$language" ]]; then
        printf 'linguagem %s sem referência na skill %s\n' "${language%.md}" "$other" >&2
        exit 1
      fi
    done
    grep -Fq "| \`${language%.md}\` |" "$codex_skills/standards/SKILL.md" || { printf 'linguagem %s fora da tabela da standards\n' "${language%.md}" >&2; exit 1; }
  done
done

# A delegate (só no Claude) roda o Codex com relatório estruturado e reabre a sessão com escrita:
# o `codex exec resume` não aceita `-s` e, sem o override, volta em modo só leitura.
delegate="$claude_skills/delegate"
python3 -m json.tool "$delegate/report-schema.json" >/dev/null
grep -Fq -- '--output-schema' "$delegate/SKILL.md"
grep -Fq "codex exec resume \"\$TID\" -c sandbox_mode=" "$delegate/SKILL.md" || { printf 'resume da delegate sem sandbox de escrita\n' >&2; exit 1; }
grep -Fq 'Use $implement' "$delegate/SKILL.md"

# Commits e PRs nunca levam atribuição de IA: a regra está nas skills e nas instruções globais.
grep -Fq 'Sem atribuição de IA' "$codex_skills/commit/SKILL.md"
grep -Fq 'Sem atribuição de IA' "$codex_skills/pr/SKILL.md"
grep -Fq 'Nunca incluir atribuição de IA' "$repo_dir/.claude/CLAUDE.md"
grep -Fq 'Nunca incluir atribuição de IA' "$repo_dir/.codex/AGENTS.md"
if grep -rn 'Trailers exigidos pelo ambiente' "$codex_skills" "$claude_skills"; then
  printf 'regra antiga que aceita Co-Authored-By de IA\n' >&2
  exit 1
fi

# A investigate é dona da pasta da task, do sumário e dos tipos de demanda.
for section in '## Pasta da task' '## Sumário' '## Tipos' '### Mapa do código atual' '## Issue existente' '## Investigação desatualizada'; do
  grep -Fq "$section" "$codex_skills/investigate/SKILL.md"
done

# Toda skill que toca a pasta da task registra a execução no sumário com a data do comando,
# e nenhuma volta a usar a pasta antiga como destino.
for skill_name in investigate issue planning implement pr code-review; do
  grep -Fq '0-sumario.md' "$codex_skills/$skill_name/SKILL.md"
  grep -Fq "date '+%Y-%m-%d %H:%M %Z'" "$codex_skills/$skill_name/SKILL.md"
done
for skill_name in issue planning implement; do
  grep -Fq 'registre uma linha no `0-sumario.md`' "$codex_skills/$skill_name/SKILL.md"
done
if grep -rn 'task-planner\|write-issue\|/tmp/NNN\|2-plano-implementacao.md` para' "$codex_skills" "$claude_skills"; then
  printf 'referência a skill ou caminho antigo\n' >&2
  exit 1
fi

# A pasta da task vem do script da investigate, igual em todas as worktrees; `tmp/tasks` só
# aparece nas regras de pasta antiga.
for skill_name in investigate issue planning implement task pr code-review; do
  grep -Fq 'tasks.py dir' "$codex_skills/$skill_name/SKILL.md" || { printf '%s não usa o script da pasta da task\n' "$skill_name" >&2; exit 1; }
done
grep -Fq 'tasks.py dir' "$delegate/SKILL.md"
if grep -rn --include='*.md' --include='*.yaml' 'tmp/tasks' "$codex_skills" "$claude_skills" | grep -v 'antiga\|Antes, as tasks'; then
  printf 'tmp/tasks usado como destino\n' >&2
  exit 1
fi

# A ui revisa pelo uso da tela: só relata, exige prova, nunca usa dados reais e declara o que
# não verificou. As 12 perguntas ficam no SKILL.md e cada referência citada precisa existir.
ui="$codex_skills/ui"
for text in 'Esta skill só relata' '**Dados reais nunca.**' '## Gate de qualidade' '## Inventário' '**Não verificado:**' 'tasks.py dir' '0-sumario.md'; do
  grep -Fq "$text" "$ui/SKILL.md" || { printf 'ui sem: %s\n' "$text" >&2; exit 1; }
done
for number in {1..12}; do
  grep -Fq "| $number | " "$ui/SKILL.md" || { printf 'ui sem a pergunta %s\n' "$number" >&2; exit 1; }
  grep -rFq "## $number. " "$ui/references" || { printf 'ui sem referência da pergunta %s\n' "$number" >&2; exit 1; }
done
for reference_name in behavior.md accessibility.md platforms/desktop-tauri.md; do
  [[ -f "$ui/references/$reference_name" ]] || { printf 'ui sem a referência %s\n' "$reference_name" >&2; exit 1; }
  grep -Fq "references/$reference_name" "$ui/SKILL.md"
done

# issue pergunta antes de publicar e as skills usam o MCP do Plane, o único cliente do repositório.
grep -Fq 'Publico no Plane?' "$codex_skills/issue/SKILL.md"
grep -Fq '`create_issue`' "$codex_skills/issue/SKILL.md" || { printf 'issue não publica pelo MCP\n' >&2; exit 1; }
grep -Fq '`get_issue`' "$codex_skills/investigate/SKILL.md" || { printf 'investigate não lê pelo MCP\n' >&2; exit 1; }
if grep -rnI 'plane\.py' "$codex_skills" "$claude_skills"; then
  printf 'referência ao script antigo do Plane\n' >&2
  exit 1
fi

# tests carrega a referência da linguagem e, por ela, só a do framework detectado: os links
# precisam existir, e a regra de sinalizar estilo legado não pode sumir.
python_tests="$codex_skills/tests"
for reference_name in scenarios-by-target.md legacy-suite-redesign.md test-matrix-template.md; do
  [[ -f "$python_tests/references/$reference_name" ]]
  grep -Fq "references/$reference_name" "$python_tests/SKILL.md"
done
for reference_name in django-drf.md fastapi-sqlmodel.md; do
  [[ -f "$python_tests/references/frameworks/$reference_name" ]]
  grep -Fq "../frameworks/$reference_name" "$python_tests/references/languages/python.md"
done
grep -Fq '## Estilo legado' "$python_tests/references/languages/python.md"
grep -Fq '### Estilo legado' "$python_tests/SKILL.md"
grep -Fq '## Resposta final' "$python_tests/SKILL.md"
grep -Fq '| Arquivo de teste | Camada | Comportamento | Resultado |' "$python_tests/SKILL.md"
# Regras do redesenho da suíte: modalidade pela fronteira, fixtures só no conftest e defeito de
# produção achado em etapa de testes tratado sem correção não autorizada nem skip/xfail.
for section in '### Modalidade' '### Asserções que medem a regra' '### Redesenho de suíte legada' '### Defeito de produção encontrado em etapa de testes'; do
  grep -Fq "$section" "$python_tests/SKILL.md"
done
grep -Fq 'Começar pela API não torna o teste E2E' "$python_tests/SKILL.md"
grep -Fq 'Toda `@pytest.fixture` fica no `conftest.py`' "$python_tests/references/languages/python.md"
grep -Fq '## Destino dos cenários legados' "$python_tests/references/test-matrix-template.md"

# O repositório é público: exemplos usam identificadores fictícios (`PROJ-123`), nunca IDs
# de issues reais do Plane.
if grep -rn 'MONV4' "$codex_skills" "$claude_skills"; then
  printf 'identificador de issue real nos exemplos das skills\n' >&2
  exit 1
fi

printf 'skill mirrors are in sync\n'
