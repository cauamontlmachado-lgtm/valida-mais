---
name: valida-testing
description: "Planejar e executar testes unitários, integração, regressão e Playwright do Valida+ quando esta Skill for explicitamente solicitada."
---

# Testes do Valida+

## Responsabilidade e uso

Use por invocação explícita (`$valida-testing`) para definir cenários, criar testes pertinentes ou verificar uma entrega. Esta Skill cuida da estratégia, fixtures, execução e evidências. Os critérios especializados de acessibilidade e o desenho de persistência têm responsabilidades próprias; não invoque outras Skills implicitamente.

## Contexto sob demanda

- Comece por [AGENTS.md](../../../AGENTS.md), §§4–6/12, e pelos critérios do [PRD.md](../../../PRD.md), RF/RN/RNF afetados e §§8.3/14.
- Para execução, use [README.md](../../../README.md), §§4/7/8, e os ambientes existentes; não instale dependências ou baixe navegadores por iniciativa desta Skill.
- Para backend/banco, leia os testes pertinentes de [test_mvp.py](../../../tests/test_mvp.py), depois o trecho sob teste de [app.py](../../../valida_mais/valida_mais/app.py) e o acesso de [db.py](../../../valida_mais/valida_mais/db.py).
- Para navegador, revise [check_contrast.cjs](../../../tests/check_contrast.cjs), [preview_pages.py](../../../tests/preview_pages.py), [app.js](../../../valida_mais/static/app.js) e o template afetado. Para avaliação com usuários, leia [SUS.md](../../../docs/SUS.md), §7, e PRD §10.1 antes de propor uma rodada.

## Cobertura existente e proposta

`test_mvp.py` usa `unittest`, cliente Flask, uma conexão PostgreSQL e savepoints por acesso simulado; reverte registros ao final. Os 16 métodos atualmente identificados cobrem identidade, autenticação/CSRF, cadastro, produtos/lotes, códigos, validações, baixas, isolamento e recuperação, incluindo bloqueio real de SMTP sob configuração fictícia completa. Esse inventário não é uma execução atual nem prova cobertura integral das APIs.

Não há suíte unitária separada ou suíte Playwright funcional completa identificada. `check_contrast.cjs` usa Playwright/Edge e servidor de fixtures em memória, sem acesso ao banco; é auditoria visual parcial. Concorrência real, entrada por ID e caracterização completa de PUT/DELETE são lacunas a avaliar, não testes já entregues. Resultados datados nos documentos são históricos.

## Procedimento

1. Relacione requisito → cenário → resultado esperado → evidência. Separe caracterização do existente, regressão da mudança e aceitação futura. Uma evolução ausente não deve tornar um teste do MVP falsamente reprovado ou aprovado.
2. Escolha o menor nível útil: unidade para lógica isolável, integração Flask/PostgreSQL para HTTP e persistência, navegador para interação. Use `unittest`/mocks existentes sem criar camadas ou dependências apenas para testar.
3. Revise efeitos antes de executar. A integração acessa somente o banco autorizado via `db.py`; preserve autenticação, CSRF e transações. Não apague registros existentes para resolver colisões das fixtures fixas. Rollback não reverte avanço de sequências. Importar `app.py` pode criar `.session-secret` se ausente; considere isso em verificações que precisam ser somente leitura.
4. Cubra conforme o fluxo: campos ausentes/tipos errados, limites, zero/negativo/fracionário, custo NaN/infinito/precisão, código com zeros, ausência de código, conflito e duplicata legada, lote repetido, inexistente/inativo, outro estabelecimento, sessão e CSRF. Confira corpo/status e ausência de escrita parcial, não apenas resposta bem-sucedida.
5. Para estoque, confira baixa parcial/total, excesso, saldo zero com histórico, vencimento ontem/hoje/amanhã e repetição. Mesma chave com conteúdo divergente depende de DP-12. Testes simultâneos precisam de conexões independentes via `db.py` e plano seguro; não reutilize o único contexto com savepoints como prova de concorrência.
6. Controle a referência em `America/Sao_Paulo` sem mudar relógio do sistema. `create_lot()` hoje usa validade de ontem baseada em `date.today()`; ao implementar RF-14, crie em data válida e avance o tempo controlado. Cubra ambas as entradas e lotes vencidos após cadastro, sem enfraquecer a regra para conservar fixtures antigas.
7. Para PUT/DELETE, caracterize propriedade, CSRF, data inválida, ausência e bloqueio por movimentação. Perfis, confirmação em interface e auditoria de RF-13 exigem entrega própria; não os declare aceitos pelos testes da API atual. Recuperação usa simulação e teste do bloqueio, sem envio real.
8. Para Playwright, use a instalação existente e Edge. Distingua renderização com fixtures de jornada real com backend: o preview não valida autenticação, gravação ou isolamento. Na jornada pertinente, verifique entrada, busca, seleção do lote, baixa, histórico, falha de recarga e confirmação repetida; seletores por papel/nome ou identificadores estáveis e esperas por estado substituem pausas fixas.
9. Execute apenas os comandos pertinentes e revisados do AGENTS.md: `./venv/Scripts/python.exe tests/test_mvp.py` e/ou `node tests/check_contrast.cjs`, a partir da raiz. Se ambiente, dependência ou proteção impedir execução, registre o bloqueio sem instalar, contornar ou alterar testes para mascará-lo.

## Conclusão

Informe escopo, comando, ambiente, resultado, cenários cobertos e não executados. Correção funcional exige asserções observáveis de saldo, histórico, isolamento e feedback aplicáveis. Não use apenas auditoria visual para aprovar WCAG, savepoints para aprovar concorrência ou resultados antigos para aprovar a mudança atual. Decisões pendentes e dependências ausentes devem continuar explícitas.
