---
name: ui
description: revisa a interface de um app usando a tela de verdade, com foco em comportamento, e não em gosto visual. procura perda de trabalho, ação sem volta, mensagem que contradiz o estado, tarefa repetida lenta, estados vazios e de erro, foco e teclado, contraste e conteúdo cortado, e só relata o que tem prova. use quando o usuário pedir para revisar, testar ou avaliar uma tela, a interface, a usabilidade, a experiência ou a acessibilidade, ou perguntar se uma tela está boa ou confusa, mesmo sem dizer "UI" ou "UX". não use para revisar código sem efeito na tela (code-review), corrigir o que foi achado (implement) nem criar identidade visual.
---

# Revisão de Interface

## Objetivo

Descobrir se a pessoa consegue usar a tela **sem perder trabalho, sem ser enganada e sem ficar presa**. Cor, fonte e estilo são decisão do projeto e ficam fora.

O código diz o que cada ação faz de verdade; a tela diz o que a pessoa vê e entende. Os piores problemas moram na diferença entre os dois, então toda revisão usa as duas leituras.

Esta skill só relata. Quem corrige é a `implement`, com os achados que o usuário aprovar.

## Fluxo

1. **Ler as regras do projeto:** instruções locais, decisões registradas e plataforma (pela skill `standards`, "Perfil do projeto"). Ler [behavior.md](references/behavior.md) e [accessibility.md](references/accessibility.md); em app Tauri, também [desktop-tauri.md](references/platforms/desktop-tauri.md).
2. **Montar o inventário** no código, antes de abrir a tela (ver "Inventário").
3. **Abrir a tela** com dados fictícios (ver "Ambiente").
4. **Usar a tela** em quatro passadas:
   - a tarefa principal do começo ao fim, com o mouse;
   - a mesma tarefa só com o teclado;
   - no menor tamanho de janela que o app aceita;
   - tentando dar errado: valor inválido, sair no meio, clicar duas vezes, resposta lenta, vazio e erro.
5. **Conferir as 12 perguntas.** Cada uma termina em `achado`, `sem problema`, `não se aplica` ou `não verificado`, com a prova.
6. **Olhar além das perguntas.** Voltar às telas sem a lista e anotar o que atrapalhou e não coube em nenhuma das 12. Elas são o mínimo a conferir, não o limite do que relatar.
7. **Filtrar** pelo gate de qualidade, ordenar e entregar.

## Inventário

Uma linha por ação que muda, descarta ou grava algo, em todas as telas do escopo:

| Ação | O que muda ou se perde | Como a pessoa volta atrás | O que a tela avisa antes | Para onde vai o foco |
|---|---|---|---|---|
| "Enviar pedido" | o pedido sai do rascunho | nenhum comando cancela pedido enviado | nada | página de confirmação |

- Preencher "Como a pessoa volta atrás" procurando no código o comando que reverte, inclusive no backend ou no núcleo, e não só na tela. Sem comando, escrever "não volta".
- "Não volta" ou "se perde" com "nada" na coluna do aviso é candidato a achado: provar na tela.
- O inventário é rascunho de trabalho; no relatório entram só as linhas que viraram achado.

## As 12 perguntas

| # | Pergunta | Referência |
|---|---|---|
| 1 | Alguma ação joga fora trabalho sem confirmar nem permitir desfazer? | behavior |
| 2 | O que não dá para mudar depois é avisado antes? | behavior |
| 3 | Mensagem, botão e estado real concordam? | behavior |
| 4 | O que foi digitado sobrevive a erro, troca de item e saída da tela? | behavior |
| 5 | A tarefa repetida termina sem voltas? | behavior |
| 6 | Ao concluir, ou ao encontrar uma tela vazia, há caminho para o próximo passo? | behavior |
| 7 | Vazio, carregando, erro, parcial e sucesso existem e dizem o que fazer? | behavior |
| 8 | Clique duplo ou resposta lenta duplica ou troca o resultado? | behavior |
| 9 | Dá para fazer tudo pelo teclado, com foco visível? | accessibility |
| 10 | Quando o elemento focado some, o foco vai para um lugar útil? | accessibility |
| 11 | O contraste passa em texto e nas bordas necessárias para reconhecer um campo? | accessibility |
| 12 | No menor tamanho aceito, algo corta ou fica inalcançável? | desktop-tauri |

Fora do Tauri, a 12 usa o menor tamanho declarado pelo projeto; na web sem tamanho declarado, 320 px de largura.

## Ambiente

- **Dados reais nunca.** Se o app aberto pode ter dados do usuário, não ler nem capturar a tela: usar banco de teste, dados de exemplo ou respostas simuladas fora do repositório.
- Tela já no ar com dados fictícios: usar. Senão, subir pelo comando do projeto e encerrar no fim só o que foi iniciado aqui.
- Defeito do simulador não é defeito do app: na dúvida, conferir no código qual dos dois causou.
- **Sem conseguir abrir a tela**, dizer isso no topo do relatório, marcar as perguntas que dependem de uso como `não verificado` e nunca chamar a tela de aprovada.

## Gate de qualidade

Um achado entra no relatório quando responde às quatro perguntas: o que a pessoa fazia, o que deu errado para ela, qual é a prova e o que muda na tela.

- **Prova** é `usado` (fiz os passos e vi), `medido` (número obtido) ou `lido` (caminho completo no código). Comportamento que dava para usar não fica só em `lido`.
- Uma causa com vários sintomas é um achado só. Dois problemas independentes não se juntam na mesma linha: cada um tem a sua correção.
- Decisão registrada no projeto não é achado. Se ela impedir o uso ou ferir a acessibilidade, apontar o conflito e perguntar.

Não vira achado:

- gosto: cor, fonte, raio, sombra, "está genérico";
- falta de animação ou diferença de milissegundos;
- regra de site em app de desktop (SEO, menu inferior, alvo de 44 px sem toque);
- funcionalidade nova, que vai em "Sugestões", fora da contagem;
- suspeita sem prova, que vai em "Não verificado";
- bug sem efeito na tela, arquitetura e estilo de código, que são da `code-review` e da `standards`.

## Prioridade

| Prioridade | Quando |
|---|---|
| **Corrigir primeiro** | perde trabalho, engana, impede a tarefa ou esconde informação necessária |
| **Vale corrigir** | atrapalha, mas a pessoa consegue seguir |
| **Polimento** | acabamento; no máximo cinco itens |

Na dúvida entre duas, considerar frequência e se dá para voltar atrás.

## Resposta

Começar por uma frase com a conclusão e como a tela foi testada. Depois:

| # | Prioridade | O que acontece com a pessoa | Prova | Correção | Onde |
|---|---|---|---|---|---|
| 1 | corrigir primeiro | perde o cadastro ao clicar em "Voltar" | **usado:** preenchi três campos, cliquei, o formulário abriu vazio | confirmar quando houver campo preenchido | `CustomerForm.tsx:43` |

- **As 12 perguntas:** uma linha por pergunta com o resultado e a prova curta, para ficar claro o que foi conferido.
- **Sugestões:** só quando houver.
- **Não verificado:** o que faltou, por quê e como conferir. Sempre presente.

Gravar o relatório em `<pasta da task>/<próximo número>-revisao-ui.md`, com o caminho de `tasks.py dir <ID>` da `investigate` (ver "Onde fica" nela), e registrar uma linha no `0-sumario.md` com a data de `date '+%Y-%m-%d %H:%M %Z'`, sem mudar o Status. Sem pasta da task, em `tmp/<AAAAMMDD-HHMM>-ui-<slug>.md` ("Trabalho avulso" da `investigate`). Se o pedido indicar outro destino, seguir o pedido.

Com pasta da task, terminar com a linha `**Próximo passo:**` da skill `task` (seção "Linha de próximo passo").

## Erros comuns

- Ler o código e concluir sem usar a tela, ou usar a tela sem saber o que o código permite reverter.
- Parar no caminho feliz e no tamanho grande de janela.
- Testar só a tela inicial e esquecer o que acontece depois de concluir.
- Chamar de problema uma escolha registrada pelo projeto.
- Encher a lista para parecer completa. Tela boa pode ter poucos achados.
