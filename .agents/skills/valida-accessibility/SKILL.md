---
name: valida-accessibility
description: "Avaliar e melhorar acessibilidade e usabilidade das telas do Valida+, com WCAG 2.2 AA e evidências SUS, quando explicitamente solicitada."
---

# Acessibilidade e usabilidade do Valida+

## Responsabilidade e uso

Use por invocação explícita (`$valida-accessibility`) para analisar ou corrigir uma interface no escopo solicitado. Cuide de critérios de acessibilidade, compreensão e prevenção de erro operacional; estratégia geral de testes e regras de estoque têm responsabilidades distintas. Não redesenhe o produto nem invoque outras Skills implicitamente.

## Contexto sob demanda

- Leia [AGENTS.md](../../../AGENTS.md), §§1/5/10/12, e [PRD.md](../../../PRD.md), RF afetado, RNF-04/05, §§8.3/10.1 e DP relacionadas.
- Para argumentos de usabilidade, leia [docs/SUS.md](../../../docs/SUS.md), §§4–7, mantendo fonte, recomendação e decisão separadas.
- Localize o [template](../../../valida_mais/templates) da jornada e o trecho correspondente em [app.js](../../../valida_mais/static/app.js) e [style_2.css](../../../valida_mais/static/style_2.css). Use os padrões existentes; Bootstrap não está confirmado no carregamento dos templates.
- Antes de auditoria automatizada, revise [check_contrast.cjs](../../../tests/check_contrast.cjs), [preview_pages.py](../../../tests/preview_pages.py) e [README.md](../../../README.md), §8.
- Consulte os critérios aplicáveis na [WCAG 2.2 do W3C](https://www.w3.org/TR/WCAG22/), incluindo definições e exceções; o roteiro abaixo é um recorte, não certificação completa.

## Base existente e limites das evidências

Nome, número do lote, validade e saldo já aparecem em [confirmacao_baixa.html](../../../valida_mais/templates/confirmacao_baixa.html). A dúvida sobre localizar a validade foi registrada uma vez em uma das duas avaliações reais; não comprova ausência do campo ou recorrência. O SUS mede percepção, não conformidade WCAG ou sucesso em tarefas. Valores, relatos e limitações ficam centralizados em SUS.md; exclua registros simulados.

Existem modais de produto e de adicionar lote com semântica de diálogo e lógica de foco no JS; inspecione ambos sem presumir gestão completa de teclado. A auditoria usa limiar uniforme de texto, fixtures, fontes externas bloqueadas, apenas o modal de cadastro e transbordamento móvel somente na página pública. Não exercita explicitamente teclado; gradientes e fotografias limitam o contraste calculado. Apontamentos históricos não são violações confirmadas ou resultados atuais.

## Procedimento

1. Delimite página, estado e jornada; associe requisito aprovado e observação verificável. Preserve identidade visual e linguagem simples para comerciantes com pouca familiaridade tecnológica. Desconto por produto, obrigatoriedade de lote e demais decisões não mudam por recomendação SUS.
2. Percorra por teclado entrada, busca, filtros, detalhes e baixa pertinentes: ordem de Tab/Shift+Tab, ativação, foco visível e não totalmente encoberto, ausência de armadilhas e retorno ao acionador. Nos dois modais, confira abertura, foco inicial, navegação contida enquanto abertos e fechamento por Escape; diferencie padrão de interação de critério normativo (2.1.1/2.1.2, 2.4.3/2.4.7/2.4.11).
3. Confira idioma, títulos, landmarks, tabelas, nomes/papéis/estados acessíveis e labels persistentes. Mensagens de erro devem identificar o campo e ajudar a corrigir; sucesso/erro dinâmico precisa ser perceptível por tecnologia assistiva. Cor não deve ser a única indicação de urgência (1.3.1, 1.4.1, 3.3.1/3.3.2, 4.1.2/4.1.3).
4. Meça contraste no fundo efetivamente renderizado e nos estados relevantes: texto comum 4,5:1, texto grande 3:1 (1.4.3), componentes/indicadores abrangidos 3:1 (1.4.11), respeitando definições e exceções. Confirme gradientes, imagens e foco; não ajuste cores só para silenciar o script.
5. Verifique texto ampliado a 200%, refluxo a 320 CSS px de largura e celular/desktop sem perda de conteúdo ou ações, observando exceções de conteúdo bidimensional. Confira alvos de ponteiro de 24 × 24 CSS px ou exceção aplicável (1.4.4/1.4.10, 2.5.8). Não trate o teste público em 390/680 px como cobertura das telas privadas.
6. Na baixa, verifique se produto, lote, validade, saldo, quantidade e motivo são localizáveis e compreensíveis antes da confirmação. Confira estados vazio, carregando, erro e saldo zero. No cadastro/entrada, diferencie sucesso de gravação de falha posterior de recarga para prevenir repetição indevida.
7. Para login/recuperação, preserve colagem e uso de gerenciadores de senha e avalie autenticação acessível (3.3.8); nunca habilite envio real para testar. Complemente verificações automáticas com teclado e inspeção da árvore acessível/leitor de tela quando disponível; registre condições e o que não foi verificado.
8. Execute auditoria existente apenas se pertinente e autorizada, com dependências já disponíveis. Para nova avaliação com pessoas, siga o protocolo proposto em PRD §10.1/SUS §7 após validação do responsável; registre versão, dispositivo, tarefas e ajuda. Não imponha metas SUS ou taxa de conclusão ainda propostas como critérios aprovados.

## Conclusão

Entregue por problema: tela/estado, reprodução, critério ou evidência SUS, impacto, ajuste e verificação. Separe violação confirmada, indício automatizado e hipótese de usabilidade. Declare escopo avaliado, limitações e pendências; somente os critérios efetivamente verificados podem ser aprovados. Não alegue conformidade WCAG 2.2 AA de toda a aplicação por este roteiro, screenshots ou ausência de alertas no script.
