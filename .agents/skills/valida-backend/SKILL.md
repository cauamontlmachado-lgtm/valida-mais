---
name: valida-backend
description: "Manter rotas Flask, contratos de API, validação e regras de negócio do Valida+ quando esta Skill for explicitamente solicitada."
---

# Backend do Valida+

## Responsabilidade e uso

Use por invocação explícita (`$valida-backend`) para implementar ou investigar comportamento do servidor. Cuide do contrato HTTP e da coordenação das regras; alterações estruturais e desenho de concorrência pertencem ao escopo de database. Não transforme uma correção pontual em reorganização arquitetural.

## Contexto sob demanda

- Comece por [AGENTS.md](../../../AGENTS.md), limites aplicáveis, e [PRD.md](../../../PRD.md), RF/RN/RNF e decisões pendentes relacionados à tarefa.
- Consulte [README.md](../../../README.md), §§4–7, para execução e comportamento atual.
- Leia apenas as rotas e auxiliares afetados em [app.py](../../../valida_mais/valida_mais/app.py); confira o consumidor em [app.js](../../../valida_mais/static/app.js) ou no [template correspondente](../../../valida_mais/templates).
- Para persistência, consulte [db.py](../../../valida_mais/valida_mais/db.py); para regressões, os cenários pertinentes de [test_mvp.py](../../../tests/test_mvp.py). Consulte [SUS.md](../../../docs/SUS.md) quando houver impacto na jornada ou no feedback.

## Base existente e evolução

O servidor é uma instância Flask em `app.py`, com templates Jinja fora do diretório desse módulo. Rotas, validações, regras e SQL estão concentrados nesse arquivo; não há camada de serviços/repositórios nem Blueprints identificados. `run.py` inicia Waitress localmente. `db.py` centraliza conexões psycopg2 e transações.

As entradas usam `POST /api/produtos` e `POST /api/produtos/<id>/lotes`, com respostas diferentes (`id` e `lote_id`). `GET /api/produtos`/`/api/lotes` retorna lotes com dados de produto, não um catálogo independente. Preserve os consumidores ao alterar esses contratos.

Perfis de funcionários, vendas, descontos, notificações persistentes e rejeição de novas entradas vencidas são evoluções, com estados e dependências no PRD §§5–8. APIs de alteração/exclusão de lotes existem, mas não comprovam perfis ou auditoria de RF-13. Extração de serviços é proposta possível mediante necessidade demonstrada, não arquitetura atual ou requisito automático.

## Procedimento

1. Identifique o requisito, o comportamento observado e a menor mudança autorizada. Separe divergências de implementação das decisões DP ainda abertas; não decida produto por inferência.
2. Trace entrada → validação → regra → transação → resposta → consumidor. Preserve `security()`, `login_required`, CSRF, sessão e propriedade obtida de `g.user`; nunca aceite estabelecimento ou responsável fornecido pelo cliente como autoridade.
3. Reutilize `text()`, `integer()`, `today_local()` e validações compatíveis com o fluxo. Confira JSON objeto, campos ausentes/tipos, limites, inteiros positivos, códigos como texto e custo `Decimal` finito, não negativo e com precisão aceita. O frontend não substitui validação no backend.
4. Compare as duas entradas: cadastro geral bloqueia códigos legados duplicados; entrada por ID não repete essa checagem (DP-05). Validade passada ainda é aceita; implementar RF-14 exige escopo autorizado e adaptação das fixtures, sem apagar lotes que venceram posteriormente.
5. Preserve atomicidade de cadastro e de saldo/histórico da baixa, motivo vencimento somente após a validade e proteções de exclusão. Não mude idempotência unilateralmente: a baixa procura chave por lote sem comparar conteúdo, enquanto o esquema a torna globalmente única (DP-12).
6. Mantenha erros HTTP e mensagens consumidos pela interface: APIs usam `erro` e eventualmente `campo`; autenticação retorna 401, validação 400, ausência/propriedade 404, conflito 409 e falha psycopg2 503 conforme a rota. Páginas usam redirecionamento, flash ou template de erro. Investigue exceções específicas; não masque falhas nem exponha SQL, tokens ou credenciais.
7. Verifique os cenários afetados e a ausência de gravação parcial. Preserve o bloqueio técnico de `send_reset()` mesmo com SMTP configurado. Relate evidências e lacunas sem alegar execução de testes não realizados.

## Conclusão

Conclua quando contrato e consumidores estiverem coerentes, regras e proteções preservadas, critérios aplicáveis verificados e limitações registradas. Informe arquivos, comportamento anterior/resultante, validação e pendências. A Skill não autoriza mudar banco, autenticação, credenciais, isolamento, decisões do PRD ou publicar alterações; aplique os limites do AGENTS.md e da tarefa.
