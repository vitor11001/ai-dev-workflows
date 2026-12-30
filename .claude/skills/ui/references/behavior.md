# Comportamento e estados

Perguntas 1 a 8. Para cada uma: o que procurar, como provar e o que não é problema.

## 1. Trabalho jogado fora

- **Procurar:** toda saída de uma tela com alteração pendente: "Voltar", "Cancelar", "Descartar", "Trocar", abrir outro item, navegar, recarregar e fechar a janela.
- **Provar:** alterar algo, acionar cada saída e voltar. O que foi feito continua lá?
- **Rascunho também é trabalho:** formulário de inclusão aberto e ainda não enviado passa pelo mesmo teste.
- **Testar o desfazer:** fazer duas remoções seguidas. As duas voltam, ou só a última?
- **Correção preferida:** desfazer, quando dá para voltar; confirmar, quando não dá. A confirmação diz o que se perde e o botão nomeia a ação ("Descartar alterações", não "OK").
- **Não é problema:** sair sem confirmação quando nada foi alterado, ou quando o rascunho é preservado. Confirmar tudo faz a pessoa clicar sem ler.

## 2. Ação sem volta

Vale também para ação que não apaga nada: enviar, publicar, fechar, gravar algo que nenhuma tela edita depois.

- **Procurar:** para cada gravação, o comando que edita, reabre ou exclui o resultado, no backend ou no núcleo. Depois, os contornos: refazer é aceito ou recusado?
- **Provar:** ler o que a tela mostra **antes** do clique. Ela conta o que fica definitivo, e com que pendências?
- **Atenção especial:** gravar com pendência permitida (item sem classificação, campo opcional vazio). Se depois não dá para completar, a pessoa precisa saber quantos ficam assim.
- **Correção:** avisar no lugar da decisão, com a consequência concreta. Criar edição ou exclusão é "Sugestão".

## 3. Mensagem, botão e estado

- **Procurar:** toda condição que trava ou libera um botão, e todo texto de estado. Os dois vêm da mesma regra?
- **Provar:** forçar cada bloqueio, um por vez, e ler a tela inteira. Botão travado sem motivo visível é achado; texto de "pronto" com botão travado, também.
- **Procurar também:** contador desatualizado, sucesso anunciado antes de terminar, erro antigo que continua depois de resolvido.

## 4. Texto digitado

- **Provar:** digitar um valor inválido e, sem corrigir, trocar de item, acionar outro controle, clicar de novo no mesmo item e sair da tela. O texto sobrevive, ou a tela diz que não foi aplicado?
- **Provar também:** provocar erro ao enviar. Os campos continuam preenchidos?
- Valor recusado diz o formato esperado, ao lado do campo.
- Texto descartado em silêncio é pior que erro: a pessoa acredita que foi salvo.

## 5. Tarefa repetida

- **Procurar:** a tarefa feita muitas vezes seguidas: classificar, aprovar, preencher uma lista.
- **Provar:** fazer três seguidas e contar cliques e teclas por item, com mouse e com teclado. O segundo item exige voltar ao começo?
- **Sinais:** o item resolvido some da lista filtrada e o painel continua nele; o próximo não abre; o foco volta para o topo; a posição da rolagem se perde.
- **Referência:** depois do primeiro item, o seguinte deveria pedir só a decisão.

## 6. Próximo passo

- **Provar:** terminar a tarefa principal e perguntar o que a pessoa quer fazer agora. A tela leva até lá?
- **Procurar:** aviso de sucesso sem ligação com o resultado; lista de itens que não abre o item; tela vazia que cita outra tela sem link; resumo sem caminho para o detalhe.
- Menu lateral conta como saída, mas não mostra **qual** item acabou de ser criado.

## 7. Estados

- **Listar no código** os cinco estados de cada tela que carrega dados: vazio, carregando, erro, parcial e sucesso. **Provocar** cada um.
- Vazio diz o que vai aparecer ali e como começar. Vazio por filtro é diferente de vazio de verdade.
- Erro diz o que houve e o que fazer, e deixa tentar de novo sem recomeçar.
- Trabalho em andamento visto de **outra** tela: iniciar algo demorado e percorrer as demais. Alguma nega que ele existe, ou deixa de avisar quando termina, falha ou pede algo?
- Espera longa mostra que algo está acontecendo e, se der, em que etapa está.

## 8. Clique duplo e resposta lenta

- **Provar:** atrasar a resposta e clicar duas vezes; trocar de item antes de a resposta chegar.
- **Provar também:** editar um campo e, sem sair dele, clicar direto no botão principal, com o mouse e uma vez só. Quando sair do campo já envia o valor, o botão pode travar no meio do clique e a ação se perde sem aviso.
- **Procurar:** gravação duplicada, resposta antiga sobrescrevendo a nova, controle ainda ativo durante o envio, resultado aplicado ao item errado.
- Se não der para atrasar, ler a proteção no código e marcar a prova como `lido`.
