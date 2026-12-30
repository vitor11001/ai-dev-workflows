# Acessibilidade

Perguntas 9 a 11.

## 9. Teclado e foco visível

- **Provar:** fazer a tarefa principal só com Tab, Shift+Tab, Enter, Espaço, setas e Esc.
- Tudo que o mouse faz tem caminho pelo teclado. Detalhe que só aparece ao passar o mouse também precisa de outro caminho.
- O foco é visível em todo controle, a ordem segue a leitura e nada prende a pessoa.
- Contar as paradas de Tab até a ação principal quando houver lista grande no caminho.

## 10. Foco depois que o elemento some

- **Quando testar:** remover, desfazer, descartar, confirmar, salvar, fechar painel, concluir etapa e trocar de fase.
- **Medir:** focar o controle, acionar com Enter e ler `document.activeElement` depois que a tela atualizar. `body` quer dizer que a pessoa voltou ao início sem aviso.
- **Destino certo:** o controle que desfaz, o próximo item, a lista ou o título da nova etapa, nesta ordem de preferência.
- **Cuidado no teste:** use tecla de verdade ou `focus()` seguido de Enter. Clique por script não move o foco, e numa aba oculta `blur()` pode não disparar evento; nos dois casos, o resultado engana.
- Testar **cada** ação da lista, não só a primeira: costuma estar certo numa tela e errado em outra.

## 11. Contraste

Calcular com as cores aplicadas na tela (`getComputedStyle`), sobre o fundo real, e não de olho.

| O que | Mínimo |
|---|---|
| Texto normal | 4,5:1 |
| Texto grande (24 px, ou 18,66 px em negrito) | 3:1 |
| Borda ou fundo necessário para reconhecer campo ou controle | 3:1 |
| Ícone que informa e indicador de foco | 3:1 |

- **Campos são o esquecimento comum:** comparar a borda do campo com o fundo em volta. Se o fundo do campo já o destaca com 3:1, a borda não precisa.
- Isentos: controle desabilitado, linha decorativa e divisória de tabela.
- Cor nunca é o único sinal de erro, estado ou categoria.

Fonte: [WCAG 2.2](https://www.w3.org/TR/WCAG22/), critérios 1.4.3, 1.4.11, 2.1.1, 2.4.3 e 2.4.7.
