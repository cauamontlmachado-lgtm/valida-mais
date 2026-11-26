---
name: valida-code-review
description: "Revisar mudanças do Valida+ quanto a defeitos, segurança, manutenção e risco de regressão quando esta Skill for explicitamente solicitada."
---

# Revisão do Valida+

## Responsabilidade e uso

Use por invocação explícita (`$valida-code-review`) para avaliar um diff ou um recorte de código. Produza achados acionáveis e riscos sustentados por evidências. A revisão é somente leitura por padrão; corrigir, redesenhar persistência ou executar uma campanha de testes requer o escopo correspondente. Não ative outras Skills implicitamente.

## Contexto sob demanda

- Leia [AGENTS.md](../../../AGENTS.md), sobretudo §§3–9/13, e os requisitos/decisões pertinentes de [PRD.md](../../../PRD.md). [README.md](../../../README.md), §§5–8, ajuda a distinguir estado atual e evolução.
- Examine `git status` e o diff disponível sem staging, commit ou descarte; na ausência de diff, delimite os arquivos revisados. Leia contexto e consumidores, não apenas linhas alteradas.
- Para servidor e persistência, confira trechos relevantes de [app.py](../../../valida_mais/valida_mais/app.py), [db.py](../../../valida_mais/valida_mais/db.py) e [schema.sql](../../../valida_mais/valida_mais/schema.sql).
- Para interface, confira [app.js](../../../valida_mais/static/app.js), [templates](../../../valida_mais/templates) e [style_2.css](../../../valida_mais/static/style_2.css). Consulte [SUS.md](../../../docs/SUS.md) apenas se o argumento envolver usabilidade.
- Para evidências e lacunas, leia os casos pertinentes de [test_mvp.py](../../../tests/test_mvp.py) ou [check_contrast.cjs](../../../tests/check_contrast.cjs).

## Base existente e melhorias propostas

O MVP concentra rotas, regras e SQL em `app.py`; usa acesso centralizado em `db.py` e Jinja/JS no frontend. A concentração e a duplicação entre entradas são contexto para manutenção, não justificativa automática para Blueprints, ORM ou refatoração ampla. Extrações devem reduzir um problema demonstrado e preservar contratos.

Evoluções planejadas não são regressões introduzidas pelo diff. Perfis e trilha de RF-13, vendas/descontos e RF-14 dependem do PRD. DP-05 e DP-12 documentam lacunas legadas de duplicidade e idempotência; identifique se a mudança as introduz, agrava ou apenas as mantém.

## Procedimento

1. Defina comportamento pretendido, superfície afetada e critérios de aceitação. Separe defeitos novos, problemas preexistentes relevantes e sugestões opcionais; não use preferência de estilo como bloqueio.
2. Priorize riscos concretos: acesso entre estabelecimentos, perda/corrupção de estoque, saldo/histórico não atômicos, dupla baixa, remoção de bloqueios ou proteção de exclusão. Confira filtros de propriedade também em chamadas diretas e caminhos de erro.
3. Examine segurança no trecho alterado: autenticação, CSRF em mutações, SQL parametrizado, escape Jinja/`escapeHTML` no conteúdo inserido em `innerHTML`, uso de `textContent`, tokens e mensagens de erro. Não imprima segredos nem abra `.env` para ilustrar um achado. Preserve o bloqueio de SMTP em `send_reset()` e as validações de identidade de `db.py`.
4. Procure regressões de contrato entre rotas e JS: `id` versus `lote_id`, `erro`/`campo`, status HTTP, código de barras como texto e datas de São Paulo. Examine gravação bem-sucedida seguida de falha de recarga para evitar mensagens que induzam nova entrada.
5. Avalie complexidade e duplicação com consequência: validações divergentes entre entradas, responsabilidade misturada, exceções amplas que ocultem falhas e consultas repetidas com impacto demonstrado. Não exija camadas, abstrações ou otimizações sem benefício no recorte.
6. Confira testes do caminho feliz, erro e acesso indevido afetados. Ausência de teste vira achado quando deixar um risco específico sem verificação; não afirme concorrência coberta pela suíte de uma conexão nem conformidade WCAG pelo script de contraste. Execute verificações apenas se autorizadas e após revisar seus efeitos.
7. Para cada achado, registre prioridade proporcional ao impacto, arquivo/linha, gatilho reproduzível, consequência e correção sugerida. Diferencie evidência de hipótese e evite duplicar o mesmo defeito em várias categorias. Se necessário, indique análise especializada sem transferir trabalho ou invocar Skills automaticamente.

## Conclusão

Apresente primeiro os achados ordenados por gravidade e depois dúvidas, verificações realizadas e riscos residuais. Sem achados, diga isso e delimite a cobertura; não trate a ausência de achados como garantia. Uma revisão concluída pode conter bloqueadores: a conclusão descreve a análise entregue, não aprovação automática da mudança. Preserve arquivos do usuário e não faça correções, staging, commit ou push sem solicitação correspondente.
