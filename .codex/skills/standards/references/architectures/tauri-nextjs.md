# Perfil Tauri com Next.js

> Linguagem: Rust (núcleo e desktop) e TypeScript (frontend) · Testes no nível de arquitetura · Situação: estrutura definida

## Sinais

- Dependência `tauri` no manifesto Cargo do desktop e arquivo `tauri.conf.json`.
- Next.js nas dependências do frontend, com `next.config.*`, e TypeScript com `tsconfig.json`.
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
│       └── src/
│           ├── lib.rs              # API pública do núcleo
│           ├── domain/            # Entidades e regras de negócio
│           ├── use_cases/         # Orquestração das operações
│           ├── ports/             # Traits para dependências externas
│           └── infra/             # Adaptadores Rust, como SQLite e HTTP
└── apps/
    ├── frontend/
    │   ├── package.json
    │   ├── next.config.ts
    │   └── src/
    │       ├── app/               # Rotas e telas Next.js
    │       └── api/               # Funções tipadas que a interface chama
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

## Desktop e frontend

- **sempre:** concentre os tipos do Tauri, a inicialização da janela, as permissões e a tradução de IPC no desktop. Os comandos recebem a entrada da interface, delegam ao núcleo e convertem o resultado ou erro para o formato da interface.
- **preferido:** concentre as chamadas de transporte em `apps/frontend/src/api/`, com funções tipadas por operação. Telas e componentes chamam essas funções. Implemente outro transporte quando surgir um consumidor ou cenário concreto.
- **preferido:** devolva o resultado no próprio comando quando a atualização for iniciada pela interface. Use `events.rs` com `AppHandle::emit` quando houver uma atualização que precise ser entregue de forma independente da resposta de um comando. Se o caso de uso precisar publicar o evento, defina a porta no núcleo.
- **sempre:** configure o Next.js para exportação estática e faça o Tauri consumir `../frontend/out` a partir de `apps/desktop-tauri/tauri.conf.json`. Ao separar as pastas, valide os caminhos da CLI e o diretório de execução dos hooks de desenvolvimento e build a partir dos comandos do repositório.

## Testes por camada

| Camada | O que o teste prova | Modalidade |
|---|---|---|
| Núcleo | Invariantes e resultados dos casos de uso. Use fakes nas portas quando houver dependências externas. | Unitário |
| Infraestrutura | A implementação cumpre o contrato da porta com o ambiente correspondente. | Integração |
| Desktop e frontend | A operação iniciada na interface chega ao núcleo e o resultado aparece na tela. | Integração ou ponta a ponta |

Valide a independência do núcleo com `cargo test -p <nome-da-crate-core>` a partir da raiz, usando o nome registrado no manifesto. Na montagem inicial, valide também que o build desktop incorpora a exportação estática do frontend.

## Perguntas pendentes

- Convenções gerais de Rust e TypeScript e ferramentas de teste específicas de cada linguagem ficam para as bases correspondentes.
