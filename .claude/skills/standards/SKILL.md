---
name: standards
description: define, consulta e audita o padrão de código dos projetos do usuário, com uma base por linguagem (Python hoje; Rust e Go previstos) e um perfil por arquitetura (Django com DRF, FastAPI com SQLModel e outros que forem criados). use quando o usuário pedir para definir ou ajustar o padrão de um tipo de projeto, criar um perfil de arquitetura novo, saber qual é o padrão de um projeto, ou avaliar quão longe um projeto está do padrão. também é consultada pela implement, pela tests e pela code-review para saber a linguagem do projeto e quais regras aplicar.
---

# Padrão de Projeto

## Objetivo

Manter em um lugar só o padrão de código do usuário. As regras ficam em duas camadas:

- **Base da linguagem** (`references/languages/<linguagem>.md`, ver "Linguagem do projeto"): o que vale para qualquer projeto daquela linguagem, como tipagem, imports, idioma e tamanho de funções.
- **Perfil de arquitetura** (`references/architectures/<perfil>.md`): o que muda de um estilo de projeto para outro, como camadas, pastas e onde mora a regra de negócio. Cada perfil declara as linguagens usadas e herda as bases disponíveis.

| Perfil | Linguagem | Arquivo |
|---|---|---|
| `django-drf` | Python | [references/architectures/django-drf.md](references/architectures/django-drf.md) |
| `fastapi-sqlmodel` | Python | [references/architectures/fastapi-sqlmodel.md](references/architectures/fastapi-sqlmodel.md) |
| `tauri-nextjs` | Rust e TypeScript | [references/architectures/tauri-nextjs.md](references/architectures/tauri-nextjs.md) |
| `tauri-vite` | Rust e TypeScript | [references/architectures/tauri-vite.md](references/architectures/tauri-vite.md) |

A skill `tests` define as convenções e ferramentas de teste. O perfil descreve o que verificar em cada camada e aponta para as referências disponíveis.

## Força das regras

Toda regra é marcada com uma das duas forças:

- **sempre:** vale em qualquer projeto, inclusive em código novo dentro de um projeto que segue outro padrão.
- **preferido:** durante uma task, cede ao padrão que o projeto já segue (consistência local vale mais). Na auditoria, a diferença aparece como achado.

Quando a base e o perfil tratarem do mesmo assunto, o perfil prevalece.

## Linguagem do projeto

Esta seção é a fonte única da linguagem para a `standards`, a `implement` e a `tests`. Cada linguagem tem uma referência em cada uma das três skills, com o mesmo nome de arquivo:

| Linguagem | Sinais | Referências |
|---|---|---|
| `python` | `pyproject.toml`, `requirements*.txt`, `setup.py`, `setup.cfg` | `standards`, `implement` e `tests`: `references/languages/python.md` |
| `rust` | `Cargo.toml` | sem referência ainda |
| `typescript` | `tsconfig.json` | sem referência ainda |
| `go` | `go.mod` | sem referência ainda |

1. Com perfil de arquitetura, use as linguagens que ele declara. Para uma task com recorte em uma camada, use a linguagem dessa camada.
2. Sem perfil, vale a linguagem dos sinais encontrados na raiz do repositório.
3. Repositório com mais de uma linguagem: vale a dos arquivos que a task vai tocar (o sinal mais próximo deles na árvore).
4. Linguagem sem referência: avisar o usuário, aplicar as regras gerais de cada skill e o perfil de arquitetura identificado, e oferecer o modo **definir** para criar as três referências. Nunca inventar as regras da linguagem.

Linguagem nova ganha as três referências (`standards`, `implement`, `tests`) de uma vez, e a linha da tabela troca "sem referência ainda" pelo arquivo.

## Perfil do projeto

Para descobrir o perfil de um projeto, nesta ordem:

1. Uma linha `Perfil de padrão: <perfil>` no `AGENTS.md` ou no `CLAUDE.md` do projeto.
2. Os "Sinais" de cada perfil, conferidos no repositório (dependências, arquivos de entrada, configuração). Com um perfil só batendo, usar esse e dizer ao usuário de onde veio.
3. Nenhum ou mais de um perfil batendo: perguntar. Se nenhum servir, oferecer o modo **definir** para criar um perfil novo.

## Modos

### Consultar

Usado pelas outras skills antes de escrever ou revisar código.

1. Descobrir o perfil (ver "Perfil do projeto").
2. Ler o perfil inteiro e as bases disponíveis das linguagens no escopo da task.
3. Aplicar as regras **sempre** em todo código novo ou alterado. Aplicar as regras **preferido** só onde o projeto não segue outro padrão claro; nesse caso, seguir o projeto.

### Definir

Quando o usuário quer criar ou ajustar um perfil ou a base.

1. Perguntar em blocos, um por vez: estrutura de pastas, camadas e responsabilidades, regra de negócio, nomes, erros e exceções, testes. Para cada bloco, propor uma recomendação com exemplo de código curto e esperar a resposta.
2. Perfil novo: partir de [references/architectures/_template.md](references/architectures/_template.md) e acrescentar a linha na tabela de perfis acima.
3. Escrever cada decisão como regra afirmativa, com a força (**sempre** ou **preferido**). O que ainda não foi decidido vai em "Perguntas pendentes" do perfil, nunca como regra.
4. Regra que vale para qualquer projeto da linguagem vai para a base, não para o perfil.
5. Mudança de regra que outra skill copia por extenso (raro: elas devem só apontar para cá) exige atualizar a cópia no mesmo commit.

### Auditar

Só leitura: compara um projeto com o padrão e não altera código.

1. Descobrir e ler o perfil inteiro e as bases disponíveis das linguagens auditadas.
2. Para cada regra, procurar evidência no código (`rg`, estrutura de pastas, contagem de linhas) e medir a extensão: quantos arquivos ou módulos seguem e quantos não seguem.
3. Separar **diferença** (o projeto não segue a regra, ou segue de forma inconsistente) de **escolha do projeto** (o projeto segue outro padrão de forma consistente). Escolha do projeto em regra **preferido** é registrada, mas não vira recomendação.
4. Para testes, rodar o modo auditar da `tests` no recorte combinado com o usuário, em vez de repetir a análise.
5. Entregar a tabela abaixo. Cada diferença que o usuário aprovar vira uma task de débito no fluxo normal (`investigate` → `issue` → um PR); a auditoria não abre task sozinha.

| # | Regra | Força | Onde | Extensão | Risco de manter | Custo de corrigir | Prioridade |
|---|---|---|---|---|---|---|---|
| 1 | controllers recebem `BaseModel` | preferido | `orders/`, `billing/` | 3 de 12 controllers | médio: validação espalhada pelas views | médio | alta |

Depois da tabela, listar as escolhas do projeto encontradas e as regras que não puderam ser avaliadas, com o motivo. Com pasta da task, gravar em `N-auditoria-padrao.md`; sem pasta, em `tmp/<AAAAMMDD-HHMM>-standards-<slug>.md` (ver "Trabalho avulso" da `investigate`).

## Regras

- Não inventar regra: o que o usuário não decidiu fica como pergunta pendente.
- Não aplicar regra **preferido** contra o padrão consistente do projeto durante uma task.
- Não usar a auditoria para justificar refatoração dentro de uma task de feature ou bug.
