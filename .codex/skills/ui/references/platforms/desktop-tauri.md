# Desktop com Tauri

Pergunta 12, mais os limites de testar um app Tauri fora dele.

## 12. Tamanho mínimo da janela

- Ler `minWidth` e `minHeight` em `tauri.conf.json`. Sem mínimo declarado, isso já é um ponto a relatar se a tela quebrar em tamanho pequeno.
- Emular exatamente esse tamanho e percorrer **todas** as telas, com os painéis laterais abertos e o conteúdo mais largo (valor negativo, nome longo e sem espaços).
- Medir, em cada área com rolagem própria, e não só na página: `scrollWidth > clientWidth` indica corte horizontal.

```js
[...document.querySelectorAll('*')]
  .filter(e => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflowX !== 'visible')
  .map(e => [e.tagName, e.className, e.clientWidth, e.scrollWidth])
```

- Conferir com captura de tela: valor, unidade e botão principal aparecem inteiros sem rolar para o lado?
- Barra de rolagem do macOS fica oculta, então conteúdo cortado não dá pista de que continua.

## Como abrir a tela

O WebKit do macOS não aceita automação por CDP. Usar a página do frontend num Chromium, com o `invoke` do Tauri simulado e dados fictícios, em pasta fora do repositório.

- A simulação respeita os tipos dos comandos e permite erro, lentidão, vazio e resultado divergente.
- Dizer no relatório: "testado em Chromium com respostas simuladas".
- Deixar em "Não verificado", para conferir no app real: campo de data, menu do seletor, fontes, foco por Tab em botões e links (depende da preferência do macOS), arrastar arquivo, diálogos nativos e fechar a janela.

## Fechar a janela

Fechar a janela e sair do app são saídas como as outras da pergunta 1. Procurar no código `onCloseRequested` ou `CloseRequested`; sem tratamento, e com alteração só na memória, o trabalho se perde.
