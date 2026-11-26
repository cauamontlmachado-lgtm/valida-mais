---
name: valida-database
description: "Analisar persistência PostgreSQL, transações, concorrência e integridade do estoque do Valida+ quando esta Skill for explicitamente solicitada."
---

# Persistência do Valida+

## Responsabilidade e uso

Use por invocação explícita (`$valida-database`) para consultas, integridade, transações, bloqueios ou planejamento de migrações. O foco é a consistência persistida; contratos HTTP e experiência de uso ficam fora desta responsabilidade. A invocação não autoriza alterações estruturais ou execução de migrações.

## Contexto sob demanda

- Leia [AGENTS.md](../../../AGENTS.md), §§4–6/8/12, antes de qualquer operação de banco; [README.md](../../../README.md), §§2/5/6, orienta ambiente e estrutura.
- Para conexão e ciclo transacional, leia [db.py](../../../valida_mais/valida_mais/db.py); para uma operação, somente o SQL e a transação pertinentes em [app.py](../../../valida_mais/valida_mais/app.py).
- Para estrutura, consulte [schema.sql](../../../valida_mais/valida_mais/schema.sql) como referência, sem executá-lo. Para inspeção autorizada, confira antes [manage.py](../../../valida_mais/valida_mais/manage.py).
- Para evolução ou invariantes, consulte [PRD.md](../../../PRD.md), §§7/8/12, especialmente DP-02/05/12; para comportamento testado, os cenários relevantes de [test_mvp.py](../../../tests/test_mvp.py).

## Base existente e lacunas

O acesso atual utiliza psycopg2 por `get_connection()`/`get_cursor()` de `db.py`. O contexto com `commit=True` confirma ao sair normalmente, reverte exceções e sempre fecha a conexão. Um retorno HTTP de erro dentro do contexto não provoca rollback por si só: confira se alguma escrita o antecedeu.

O esquema descreve estabelecimentos, usuários, produtos, lotes, baixas e redefinições de senha. Lote referencia produto; o estabelecimento é alcançado por esse vínculo. Não há tabelas identificadas para vendas, descontos ou auditoria de alterações de validade. O arquivo inclui DDL e ajustes de dados legados; não é uma migração versionada pronta para aplicação automática. `manage.py init` está desativado.

`UNIQUE (estabelecimento_id, nome, codigo_barras)` e o índice de identidade não garantem código único por estabelecimento independentemente do nome. A chave de baixa é globalmente única no esquema, mas a API consulta por lote sem comparar conteúdo (DP-12). Confirme restrições instaladas antes de afirmar que a estrutura real coincide com o arquivo.

## Procedimento

1. Delimite análise, consulta ou mudança autorizada. Para acesso, use exclusivamente `db.py`, que valida configuração e identidade; divergência encerra operações dependentes. Não abra conexões alternativas nem leia/exiba segredos. Os limites exatos do ambiente permanecem no AGENTS.md.
2. Mapeie tabelas, FKs, nulabilidade, índices e filtros de estabelecimento envolvidos. Parametrize valores com `%s`; identificadores dinâmicos, se necessários, exigem composição segura e lista permitida, nunca interpolação de entrada do usuário.
3. Preserve na mesma transação os pares inseparáveis: estabelecimento/usuário, produto/lote e histórico/saldo de baixa. Faça validações dependentes de saldo sob o bloqueio pertinente e confira rollback em falhas intermediárias.
4. Preserve os bloqueios existentes: estabelecimento no cadastro geral, produto na entrada por ID e `FOR UPDATE OF l` na baixa/exclusão. Examine operações concorrentes que não compartilham o mesmo bloqueio, ordem de aquisição e possíveis deadlocks. Não altere isolamento ou introduza retries automáticos para ocultar erro.
5. Verifique `0 ≤ quantidade_atual ≤ quantidade_inicial`, quantidades positivas, custos válidos e histórico preservado. No MVP, confronte saldo inicial menos baixas com saldo atual nos registros autorizados; divergência é achado a investigar, não licença para reconciliar dados automaticamente. Considere o fuso São Paulo nas comparações de validade.
6. Investigue reenvios idênticos/divergentes, chave reutilizada em outro lote e operações simultâneas sem inventar a política DP-12. Uma conexão com savepoints não comprova concorrência: a validação correspondente requer conexões independentes, sempre obtidas via `db.py`, e estratégia segura de fixtures/limpeza previamente definida.
7. Para consultas lentas, examine cardinalidade, joins, índices e plano de leitura; não use `EXPLAIN ANALYZE` em escrita sem avaliar seus efeitos. Diferencie contagens de produtos, lotes e unidades e preserve a fórmula vigente de risco até decisão DP-03/04.
8. Se a tarefa solicitar migração, prepare impacto, compatibilidade do legado, pré-condições, locks, validação e reversão; criar ou executar migração/DDL exige autorização explícita conforme AGENTS.md. Não execute `schema.sql`, bootstrap ou saneamento de duplicatas por iniciativa própria.

## Conclusão

Entregue consultas ou proposta revisáveis, invariantes verificadas, efeito transacional/concorrente e evidências com seus limites. Distingua esquema de referência, estrutura inspecionada e melhoria proposta. Sem banco disponível, conclua apenas a análise estática e registre a validação pendente; não altere credenciais, privilégios, isolamento ou dados para desbloqueá-la.
