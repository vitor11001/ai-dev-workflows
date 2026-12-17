# Perfil Tauri com React e Vite

> Linguagem: Rust (núcleo e desktop) e TypeScript (frontend) · Testes no nível de arquitetura · Situação: estrutura definida (derivado de `tauri-nextjs`)

## Sinais

- Dependência `tauri` no manifesto Cargo do desktop e arquivo `tauri.conf.json`.
- `vite` e `react` nas dependências do frontend, com `vite.config.*`, e TypeScript com `tsconfig.json`. Sem `next` nas dependências.
- Em um projeto novo, esses sinais podem existir antes da separação em `crates/` e `apps/`.

## Fluxo de uma chamada

```text
Tela React → função tipada em src/api/ → comando Tauri → caso de uso → domínio
                                                          ↓
                                                     portas (traits)
                                                          ↑
                                              adaptadores de infraestrutura
```

## Estrutura

```text
produto/
├── Cargo.toml                      # Workspace Rust
├── Cargo.lock
├── package.json                    # Comandos do monorepo
├── crates/
│   └── app-core/
│       ├── Cargo.toml
│       ├── migrations/            # Migrations SQL versionadas (sqlx)
│       ├── .sqlx/                 # Metadados das queries para build offline
│       └── src/
│           ├── lib.rs              # API pública do núcleo
│           ├── domain/            # Entidades e regras de negócio
│           ├── use_cases/         # Orquestração das operações
│           ├── ports/             # Traits para dependências externas
│           └── infra/             # Adaptadores Rust, como SQLite e HTTP
└── apps/
    ├── frontend/
    │   ├── package.json
    │   ├── vite.config.ts
    │   ├── index.html
    │   └── src/
    │       ├── main.tsx           # Entrada do React
    │       ├── api/               # Funções tipadas que a interface chama
    │       ├── routes/            # Telas, uma por rota
    │       ├── features/
    │       │   └── <assunto>/     # Componentes e hooks de um assunto
    │       └── components/
    │           └── ui/            # Componentes genéricos, sem regra de assunto
    └── desktop-tauri/
        ├── Cargo.toml
        ├── build.rs
        ├── tauri.conf.json
        ├── capabilities/          # Permissões conforme os recursos usados
        └── src/
            ├── main.rs            # Entrada do executável desktop
            ├── lib.rs             # Inicialização e montagem das dependências
            ├── commands/          # Tradução de IPC para chamadas ao núcleo
            └── events.rs          # Emissão de eventos quando necessária
```

- **sempre:** declare o núcleo e o desktop como membros do workspace Cargo. Registre a dependência do desktop no núcleo pelo manifesto do desktop.
- **preferido:** use `<produto>-core` como nome da crate. Crie os módulos da árvore conforme os primeiros casos de uso passarem a utilizá-los.
- **preferido:** quando houver outro ponto de entrada, mantenha-o em `apps/`, como `apps/cli/` ou `apps/web-server/`, e faça-o depender do mesmo núcleo.

## Núcleo Rust

- **sempre:** mantenha a crate do núcleo independente do Tauri, inclusive nas dependências transitivas e nos tipos da sua API pública. O núcleo compila e roda seus testes sem iniciar o desktop ou o frontend.
- **sempre:** mantenha entidades e invariantes em `domain/`. Em `use_cases/`, coordene as operações usando o domínio e as portas necessárias.
- **sempre:** declare em `ports/` os contratos que os casos de uso precisam para acessar dependências externas. Coloque as implementações que podem ser usadas por diferentes interfaces em `infra/`. Os casos de uso dependem dos contratos e o ponto de entrada fornece as implementações.

### Persistência

- **sempre:** acesse o SQLite com `sqlx` dentro de `infra/` do núcleo, implementando as portas de repositório. Nunca use `tauri-plugin-sql` nem exponha SQL ao frontend.
- **sempre:** mantenha as migrations como arquivos `.sql` versionados em `crates/<produto>-core/migrations/`, aplicadas com `sqlx::migrate!` na inicialização. Migration publicada não é editada: a correção vai em uma nova.
- **preferido:** escreva as queries com as macros checadas na compilação (`query!`, `query_as!`) e versione o `.sqlx/` gerado por `cargo sqlx prepare`, para o build funcionar sem banco.

### Erros

- **sempre:** cada caso de uso do núcleo devolve um `enum` de erro próprio, com `thiserror`. Não use `anyhow` nem `String` como tipo de erro na API pública do núcleo.
- **sempre:** o comando converte o erro do núcleo em `ErroApp { code, message }`, serializável e com `specta::Type`. O `code` é um enum fechado, para o frontend tratar cada caso com tipo checado.
- **sempre:** erros de infraestrutura (banco, IO, serviços externos) chegam à interface como código `Interno` com mensagem genérica; o detalhe vai para o log, nunca para a tela.

## Desktop e frontend

- **sempre:** concentre os tipos do Tauri, a inicialização da janela, as permissões e a tradução de IPC no desktop. Os comandos recebem a entrada da interface, delegam ao núcleo e convertem o resultado ou erro para o formato da interface.
- **preferido:** concentre as chamadas de transporte em `apps/frontend/src/api/`, com funções tipadas por operação. Telas e componentes chamam essas funções. Implemente outro transporte quando surgir um consumidor ou cenário concreto.
- **sempre:** gere os tipos e as funções dos comandos com `tauri-specta` (`#[specta::specta]` em cada comando) em um arquivo dentro de `apps/frontend/src/api/`; nunca escreva à mão o tipo de um comando, argumento ou erro que vem do Rust. Só `src/api/` importa o arquivo gerado.
- **preferido:** enquanto o `tauri-specta` não tiver versão estável para o Tauri 2, trave a versão exata no manifesto (`=2.0.0-rc.X`) e atualize de forma deliberada.
- **preferido:** organize `apps/frontend/src/` por papel: telas em `routes/`, uma por rota; componentes e hooks de um assunto em `features/<assunto>/`; componentes genéricos, sem regra de assunto, em `components/ui/`.
- **preferido:** use o TanStack Router com rotas por arquivos em `routes/`, geradas pelo plugin do Vite. Declare os filtros que ficam na URL com `validateSearch` e leia com `Route.useSearch()`, sem ler a query string na mão.
- **preferido:** busque e altere dados do núcleo com TanStack Query em volta das funções de `src/api/`, com os hooks (`useQuery`, `useMutation`) em `features/<assunto>/`. Depois de uma alteração, invalide as chaves afetadas em vez de atualizar estado à mão. Estado só da interface fica em `useState` local, e filtros ficam na URL.
- **preferido:** devolva o resultado no próprio comando quando a atualização for iniciada pela interface. Use `events.rs` com `AppHandle::emit` quando houver uma atualização que precise ser entregue de forma independente da resposta de um comando. Se o caso de uso precisar publicar o evento, defina a porta no núcleo.
- **sempre:** faça o Vite gerar o build em `apps/frontend/dist` e o Tauri consumir `../frontend/dist` (`build.frontendDist`) e o servidor do Vite em desenvolvimento (`build.devUrl`) a partir de `apps/desktop-tauri/tauri.conf.json`. Ao separar as pastas, valide os caminhos da CLI e o diretório de execução de `beforeDevCommand` e `beforeBuildCommand` a partir dos comandos do repositório.

## Testes por camada

| Camada | O que o teste prova | Modalidade |
|---|---|---|
| Núcleo | Invariantes e resultados dos casos de uso. Use fakes nas portas quando houver dependências externas. | Unitário |
| Infraestrutura | A implementação cumpre o contrato da porta com o ambiente correspondente. | Integração |
| Desktop e frontend | A operação iniciada na interface chega ao núcleo e o resultado aparece na tela. | Integração ou ponta a ponta |

Valide a independência do núcleo com `cargo test -p <nome-da-crate-core>` a partir da raiz, usando o nome registrado no manifesto. Na montagem inicial, valide também que o build desktop incorpora o `dist` do frontend.

## Perguntas pendentes

- Convenções gerais de Rust e TypeScript e ferramentas de teste específicas de cada linguagem ficam para as bases correspondentes.
