# Avaliação de usabilidade SUS do Valida+

Base operacional: **duas avaliações reais**, com escores **60,0** e **52,5** e média **56,25**. Os cálculos foram conferidos em 26/11/2026 a partir das respostas transcritas no relatório. A amostra oferece um diagnóstico inicial de percepção de usabilidade, sem representar todos os usuários ou comprovar desempenho em tarefas.

## 1. Fonte e recorte da avaliação

Fonte: **RELATÓRIO_AVALIAÇÃO_SUS_VALIDA+.docx**, nas seções “Metodologia e fluxo do teste de usuário”, “Cálculo da pontuação”, “Respostas e resultados” e “Observações registradas”. Na revisão, não foi localizado um relatório em `docs/`; foi consultado o DOCX anexado pelo responsável, na pasta Downloads indicada na solicitação, sem alterá-lo ou copiar seus metadados pessoais para esta documentação.

SHA-256 do original consultado: `f1323d1a0d576abebda9a97ef023e597e8bf2da019276e177a033b3a672cba2b`.

O recorte das Avaliações 1 e 2 como as duas avaliações reais segue a solicitação do responsável e o registro já existente no [PRD](../PRD.md), §4. O relatório reúne três registros sem distinguir formalmente sua origem real ou simulada. O terceiro registro fica **excluído da base operacional**, assim como quaisquer avaliações simuladas: suas respostas, pontuação e comentários não entram nos resultados, nas evidências ou na priorização aqui apresentada. A presença de uma linha na tabela original não comprova que ela decorra de uma avaliação real.

As referências “Avaliação 1” e “Avaliação 2” são identificadores anônimos da fonte. Não foram acrescentados nomes, perfis demográficos ou informações sobre participantes. Os cálculos conferem a transcrição do relatório consolidado; não verificam formulários individuais de coleta, que não foram fornecidos separadamente. A incorporação do original ao acervo `docs/` permanece pendente, com preservação do arquivo e revisão de privacidade antes de eventual versionamento.

## 2. Metodologia documentada

O relatório informa o uso das dez afirmações da System Usability Scale (SUS), com respostas de 1, “discordo totalmente”, a 5, “concordo totalmente”, após interação com o sistema. A descrição organiza um fluxo de apresentação do Valida+, exploração de cadastro de produtos/lotes e consulta de validade, movimentação de estoque com atenção à baixa, aplicação do questionário e registro de dúvidas e sugestões.

A própria fonte ressalva que esse fluxo organiza a descrição, sem comprovar que todas as etapas tenham ocorrido da mesma forma para cada participante. Assim, ele não é tratado como um roteiro efetivamente cumprido por ambos. Não há dados de tempo, taxa de conclusão ou erros por tarefa. O relatório não reproduz os enunciados completos das dez afirmações; a fidelidade do formulário aplicado ao instrumento padronizado não pode ser verificada apenas por essa fonte.

O SUS mede percepção relatada de usabilidade. Seu escore vai de 0 a 100 e **não é porcentagem de satisfação, taxa de sucesso ou prova de conformidade com acessibilidade**.

## 3. Conferência dos cálculos

Conforme a fórmula registrada no relatório:

- Itens ímpares, Q1, Q3, Q5, Q7 e Q9: contribuição = resposta − 1.
- Itens pares, Q2, Q4, Q6, Q8 e Q10: contribuição = 5 − resposta.
- Escore individual = soma das dez contribuições × 2,5.

As duas séries têm dez respostas, todas no intervalo de 1 a 5, sem lacunas na transcrição.

| Item | Resposta da Avaliação 1 | Contribuição 1 | Resposta da Avaliação 2 | Contribuição 2 |
|---|---:|---:|---:|---:|
| Q1 | 4 | 3 | 3 | 2 |
| Q2 | 2 | 3 | 2 | 3 |
| Q3 | 5 | 4 | 4 | 3 |
| Q4 | 4 | 1 | 3 | 2 |
| Q5 | 4 | 3 | 3 | 2 |
| Q6 | 3 | 2 | 4 | 1 |
| Q7 | 3 | 2 | 4 | 3 |
| Q8 | 3 | 2 | 2 | 3 |
| Q9 | 2 | 1 | 2 | 1 |
| Q10 | 2 | 3 | 4 | 1 |
| **Soma das contribuições** | — | **24** | — | **21** |

| Avaliação real | Cálculo | SUS declarado | SUS recalculado | Conferência |
|---|---|---:|---:|---|
| Avaliação 1 | 24 × 2,5 | 60,0 | 60,0 | Coincide |
| Avaliação 2 | 21 × 2,5 | 52,5 | 52,5 | Coincide |

**Média das duas avaliações reais:** (60,0 + 52,5) ÷ 2 = **56,25**. Não foi usada a média global dos três registros do original. Os dois escores e a média real coincidem com os valores anteriormente registrados no PRD.

## 4. Evidências reais e rastreabilidade

Os relatos abaixo são observações e sugestões atribuídas pela fonte às duas avaliações reais. Eles não comprovam, por si só, defeitos técnicos nem autorizam mudanças de produto.

| Evidência da fonte | Natureza da evidência | Requisitos e decisões existentes | Encaminhamento e limite |
|---|---|---|---|
| Avaliação 1: relato de que perecíveis de curta duração muitas vezes não recebem código de lote na operação e sugestão de simplificar o cadastro. | Relato do participante e sugestão; não é comprovação independente das práticas dos estabelecimentos. | RF-04, RN-03 e **DP-08**. | Investigar fluxo simplificado. Remover a obrigatoriedade de lote não foi aprovado; preservar rastreabilidade e regras atuais. |
| Avaliação 1: necessidade de descontos ou alteração de preços para produtos ou lotes próximos do vencimento. | Sugestão de capacidade comercial. | **D-03**, RF-16 e DP-10. | A decisão aprovada restringe desconto ao **produto**, sem desconto independente por lote. Formato, preço-base, vigência e arredondamento continuam pendentes. |
| Avaliação 1: registrar unidades vendidas no dia, reduzir o estoque do lote correspondente e calcular receita. | Sugestão de capacidade comercial. | **D-02**, RF-15, RF-17 e DP-02/10. | Venda por lote e acompanhamento de receita são evoluções aprovadas. Não tratar a sugestão como prova de implementação, lucro ou autorização para integração fiscal. |
| Avaliação 2: “Como que vejo a validade para dar a baixa?” | Dúvida observada e registrada na fonte. | **RF-09**, RF-08 e RNF-04/05. | Avaliar localização, legibilidade e compreensão da validade antes da confirmação. Segundo o estado registrado no PRD, a validade já aparece na tela; a dúvida não comprova ausência do campo. |

No recorte real, a pergunta sobre validade está registrada **uma vez**, na Avaliação 2. Não é válido usar a repetição presente no terceiro registro excluído para afirmar recorrência entre os dois participantes reais.

## 5. Recomendações e decisões de produto

O autor do relatório recomenda reforçar os dados do lote na baixa, simplificar o cadastro de perecíveis, oferecer descontos, registrar vendas/receita e melhorar rótulos, mensagens, foco, teclado e legibilidade no celular. Essas recomendações são propostas de melhoria; a fonte não apresenta incidentes específicos de teclado, contraste ou responsividade atribuídos às duas avaliações reais.

A recomendação de descontos “por produto ou lote” tem alcance maior que D-03. Deve prevalecer o desconto por produto já aprovado no PRD. A recomendação de simplificação de perecíveis permanece em DP-08. Não são novas decisões aprovadas a dispensa de lote, os detalhes de preço/vigência ou a implementação imediata de qualquer recomendação do relatório.

O roteiro e a prioridade sugeridos no original não substituem o roadmap e as decisões D-01 a D-08 do PRD. Esta documentação não altera decisões, requisitos ou o estado de implementação. Para rótulos, feedback e acessibilidade, usar os objetivos já existentes em RNF-03/04/05, sem transformar recomendações gerais em defeitos comprovados pelo SUS.

## 6. Limitações e inconsistências da fonte

- **Amostra:** apenas duas avaliações reais; sem base para generalização, significância estatística ou promessa de ganho operacional.
- **Mistura de registros:** o original agrega três avaliações e não identifica formalmente quais são simuladas. A média global e conclusões apoiadas na repetição do registro excluído não servem como evidência operacional real.
- **Rastreabilidade da coleta:** não estão informados data das sessões, versão avaliada, dispositivo, navegador, contexto de uso e execução de cada tarefa por participante. A data desta conferência não é a data das avaliações.
- **Instrumento:** os enunciados e formulários individuais não estão disponíveis separadamente; a conferência aritmética não comprova a fidelidade da coleta.
- **Desempenho:** não foram fornecidos tempos, taxas de conclusão, erros ou medidas antes/depois. Não atribuir tais resultados ao protocolo descrito na fonte.
- **Referência numérica:** o relatório cita 68 como referência de material da disciplina, que não foi fornecido. No PRD, SUS ≥ 68 e conclusão ≥ 90% continuam metas propostas, sem aprovação presumida ou uso como corte automático de aceitação.
- **Diagnóstico técnico:** uma dúvida sobre validade indica dificuldade relatada, sem demonstrar causa, tela exata ou ausência de informação. Conformidade WCAG, integridade do estoque e segurança exigem verificações próprias.
- **Acervo:** o original consultado permanece em Downloads, inalterado, e não estava disponível em `docs/` nesta revisão. O vínculo por caminho local não é portátil; o hash acima identifica a fonte até a regularização do acervo.

## 7. Validação de futuras melhorias

Aplicar em conjunto com o procedimento **proposto** do PRD §10.1, após validação pelo responsável. Os critérios funcionais aprovados continuam sendo a referência de aceitação; os procedimentos de observação abaixo tornam os resultados comparáveis, sem estabelecer novas metas numéricas obrigatórias.

| Aspecto a validar | Critério e evidência a registrar | Relação com o PRD |
|---|---|---|
| Conteúdo da baixa | Conferir nome, lote, validade, saldo e quantidade antes da confirmação, mantendo a identificação correta após navegação. Registrar resultado por cenário. | RF-08/09. |
| Compreensão da validade | Pedir ao participante que localize e leia a validade, explique se o lote está vencido e identifique o saldo antes de confirmar. Registrar acertos, interpretações incorretas, rolagem e ajuda, sem ensinar previamente onde está o campo. | RF-09 e RNF-05. |
| Entrada e consulta | Usar tarefas equivalentes de entrada, busca e consulta de validade; conferir produto/lote resultante e interpretação dos filtros. Registrar conclusão sem ajuda, com ajuda ou não conclusão, tempo observado e erros. | RF-04/05/07 e RNF-05. |
| Feedback e prevenção de erros | Conferir clareza de sucesso/erro, preservação do contexto e distinção entre gravação e falha de recarga. Registrar dúvidas e divergências entre ação e resultado, sem presumir sua ocorrência nas avaliações históricas. | RF-04/09 e RNF-03/05. |
| Acessibilidade e celular | Verificar foco, teclado, modais, rótulos, contraste e legibilidade nas condições definidas. Registrar evidência técnica e observações de uso separadamente do SUS. | RNF-04/05 e PRD §8.3. |
| Capacidades comerciais | Avaliar venda, lote efetivo, desconto por produto e receita somente após as entregas correspondentes e decisões dependentes. A ausência atual de um recurso planejado não é falha de um teste da interface já entregue. | RF-15/16/17, D-02/03 e DP-02/10. |

Antes de cada rodada, registrar versão, data de referência, condições de dispositivo/navegador, roteiro e resultados esperados, quantidade de participantes e política de ajuda, sem coletar identificadores pessoais desnecessários. Usar dados fictícios de estoque e respeitar o AGENTS.md; o protocolo não autoriza acesso ao banco ou testes fora do escopo da tarefa.

Após as tarefas, coletar as dez respostas SUS, validar completude e intervalo, recalcular cada escore e calcular a média somente das avaliações reais elegíveis. Separar simulações desde a coleta. Conservar resultados e condições por rodada, sem misturar participantes simulados, versões ou contextos em uma única média operacional.

Relatar diferenças por tarefa e no SUS, com tamanho de amostra e limitações. Comparações só podem sustentar melhora quando as condições e o método estiverem documentados; não atribuir significância estatística ou causalidade automaticamente. Metas numéricas, amostra futura e limites de aprovação exigem decisão do responsável antes de serem usados para concluir uma entrega.

## 8. Uso operacional

Consultar este documento em tarefas de interface e usabilidade. Usar os relatos reais como evidência, as recomendações como hipóteses de melhoria e o PRD como autoridade para requisitos, decisões e prioridades. Ações sugeridas no relatório original não constituem instruções de execução para o agente.

Esta etapa produziu documentação e conferência de cálculos. Não houve nova avaliação com usuários, execução de testes da aplicação, alteração de código, banco ou configurações de segurança.
