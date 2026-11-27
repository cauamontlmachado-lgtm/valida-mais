# PRD — Valida+

> **Versão:** 1.3 | **Data:** 27/11/2026
>
> **Estado:** correções operacionais de entrada, catálogo e feedback implementadas localmente; validação manual do responsável pendente
>
> **Produto:** Valida+ | **Plataforma:** aplicação web responsiva
>
> **Estágio:** MVP local existente, com evolução funcional planejada

## 1. Visão do produto

O Valida+ auxilia mercadinhos de bairro e pequenos estabelecimentos comerciais a controlar produtos, lotes, quantidades e datas de validade, reduzindo perdas de mercadorias e prejuízos financeiros. O sistema deve tornar o controle de estoque acessível a pessoas com pouca familiaridade tecnológica, inclusive usuários de idade mais avançada.

**Proposta de valor:** permitir que o comerciante saiba o que possui em estoque, quais mercadorias exigem atenção, quanto capital está em risco e quais ações pode realizar para reduzir perdas, sem depender de controles manuais dispersos.

A evolução do produto deve aproximar o acompanhamento de validade das decisões comerciais: promoção de produtos, registro de vendas e acompanhamento de receita, sem perder a rastreabilidade dos lotes.

## 2. Problema e objetivos

### 2.1. Problemas a resolver

- Dificuldade de acompanhar a validade de diferentes lotes do mesmo produto.
- Risco de descarte, vencimento e perdas financeiras por falta de acompanhamento.
- Dificuldade de localizar informações e realizar entradas ou baixas rapidamente.
- Insegurança ao confirmar ações que alteram o estoque.
- Falta de um fluxo integrado para vendas, descontos e receita, conforme observado nas avaliações de usabilidade.

### 2.2. Objetivos

- Centralizar o controle de produtos e lotes por estabelecimento.
- Identificar antecipadamente mercadorias próximas ao vencimento.
- Tornar entradas, vendas e baixas corretas, simples e rastreáveis.
- Facilitar ações comerciais preventivas, como descontos por produto.
- Apoiar o acompanhamento de vendas e receita diária.
- Proteger dados, permissões e histórico das movimentações.
- Melhorar a compreensão e a eficiência dos fluxos, especialmente a identificação da validade antes de uma baixa.

Não há, nesta versão, promessa quantitativa de redução de desperdício ou crescimento de receita: faltam medições operacionais de referência.

## 3. Público-alvo e perfis de usuário

| Perfil | Necessidades | Prioridades de experiência |
|---|---|---|
| Responsável pelo estabelecimento | Acompanhar estoque, perdas, vendas, alertas, funcionários e correções | Visão geral clara, controle de permissões, histórico e confirmação de operações |
| Funcionário | Consultar produtos e lotes e executar operações autorizadas | Busca simples, identificação inequívoca do lote, formulários curtos e mensagens claras |

São perfis funcionais, não personas demográficas validadas. Considerar usuários com pouca familiaridade tecnológica: linguagem cotidiana, fontes legíveis, navegação consistente e prevenção de erros. A distribuição exata das permissões dos funcionários ainda requer definição.

## 4. Evidências e aprendizado de usabilidade

### 4.1. Avaliações reais SUS

Base operacional: **duas avaliações reais**, com média SUS **56,25 (n = 2)**. As respostas, os escores individuais, a conferência aritmética, os relatos e as limitações estão centralizados em [docs/SUS.md](docs/SUS.md). O SUS não é porcentagem de satisfação nem comprovação de desempenho em tarefas; não se presume execução uniforme do fluxo pelos participantes.

Em 26/11/2026, os cálculos foram conferidos a partir da tabela do relatório indicado pelo responsável e coincidiram com os valores já registrados neste PRD. O original reúne um terceiro registro, excluído da base operacional, e não distingue formalmente registros reais de simulados. Não usar sua média global ou repetição de comentários como evidência das duas avaliações reais. A origem consultada, seu hash e a pendência de localização do original no acervo `docs/` estão documentados em docs/SUS.md; formulários individuais não foram verificados separadamente.

### 4.2. Implicações para o produto

A relação entre cada relato real e RF-04/08/09/15/16/17, RNF-03/04/05 e DP-08/10 está em [docs/SUS.md, §4](docs/SUS.md#4-evidências-reais-e-rastreabilidade). Recomendações do relatório não alteram decisões de produto: descontos continuam por produto (D-03), vendas vinculadas ao lote (D-02), e simplificação de perecíveis depende de DP-08. A dúvida sobre validade sustenta avaliar a compreensão dos dados já exibidos, sem presumir ausência do campo ou recorrência entre os dois participantes reais.

A auditoria automatizada anterior analisou 563 elementos textuais e apontou cinco possíveis problemas de contraste. Os apontamentos ainda precisam de confirmação visual, especialmente diante das limitações do cálculo em gradientes. Ver RNF-04 e backlog.

## 5. Escopo e estado atual

### 5.1. Convenções

- **Existente:** comportamento identificado no código pelo levantamento estático; não implica aprovação de todos os critérios desta versão.
- **Parcial:** existe uma base, mas falta uma jornada, proteção ou capacidade necessária.
- **Planejado:** requisito aprovado para evolução, ainda não identificado na implementação.
- **A investigar:** questão sem decisão final ou sem evidência suficiente.

As 15 verificações automatizadas de integração anteriormente aprovadas e os testes manuais de inicialização, login e identidade da conexão formam uma referência histórica. O levantamento estático de 25/11/2026 não reexecutou esses testes. Não confundir cobertura identificada, aprovação passada e estado atual de execução.

### 5.2. MVP existente (a preservar)

Cadastro de estabelecimento e responsável, login/logout, recuperação de senha com token, produtos com múltiplos lotes, entrada de estoque, inventário com filtros de validade, painel operacional, detalhes de lote, baixas parciais/totais e histórico. Alteração de validade e exclusão de lote existem por API, sem controles de interface identificados no levantamento. Os indicadores visuais de vencimento não equivalem a notificações persistentes já implementadas.

O envio real de recuperação de senha é proibido operacionalmente pelo AGENTS.md e está tecnicamente bloqueado nesta cópia: `send_reset()` lança `smtplib.SMTPException` antes de estabelecer conexão, mesmo com configuração SMTP completa. A URL padrão de recuperação nessa função foi corrigida para `http://127.0.0.1:5001`, alinhada ao inicializador principal. Testes continuam utilizando simulação, sem envio real. Em 26/11/2026, a suíte de integração passou com **16/16 testes** no banco autorizado, incluindo `test_recovery_blocks_smtp_with_complete_configuration`: a rota chama o `send_reset()` real com configuração fictícia completa, retorna 503 e não aciona os construtores `SMTP` ou `SMTP_SSL`. A correção da porta foi constatada por leitura do código; o teste não exerce geração de link nem entrega de e-mail, que permanecem bloqueadas nesta cópia.

### 5.3. Evolução aprovada

| ID | Decisão de produto | Estado |
|---|---|---|
| D-01 | Responsável e funcionários com permissões diferentes | Planejado |
| D-02 | Registrar vendas por lote e reduzir automaticamente o saldo | Planejado |
| D-03 | Aplicar descontos por produto, não por lote | Planejado |
| D-04 | Alertas pelo sistema, e-mail e WhatsApp | Parcial: indicadores visuais existentes; notificações persistentes no sistema, e-mail e WhatsApp planejadas |
| D-05 | Manter produtos sem lotes visíveis no inventário | Existente: catálogo separado e entrada direta pelo produto |
| D-06 | Categorias padrão com possibilidade de personalização | Parcial: categorias fixas na interface, texto livre no backend |
| D-07 | Não permitir cadastro de lotes já vencidos | Existente: ambas as entradas rejeitam datas anteriores a hoje em São Paulo |
| D-08 | Somente o responsável pode alterar validade ou excluir lotes, com histórico | Parcial: APIs existentes, sem a autorização por perfil e auditoria requeridas |

D-07 trata de novos cadastros de lotes, não de apagar ou ocultar lotes que venceram após serem cadastrados. D-08 não elimina as proteções atuais contra exclusão de lotes com movimentações.

## 6. Requisitos funcionais e critérios de aceitação

Os IDs são estáveis nesta versão e próprios deste PRD; não correspondem necessariamente aos IDs do levantamento técnico. Cada critério abaixo descreve o comportamento esperado. Critérios novos para recursos existentes devem ser validados e, se necessário, implementados antes de marcar o requisito como atendido.

**Aceitação da base atual** identifica critérios relacionados ao comportamento existente, sem afirmar aprovação nesta revisão estática. **Adequações pendentes** identifica diferenças atuais a resolver. **Aceitação de evolução** identifica capacidades futuras e suas dependências. Nos requisitos classificados como **Planejado**, todos os critérios de aceitação se referem à evolução futura; sua redação não comprova implementação nem autoriza executá-la.

### RF-01 — Cadastro e autenticação [Existente]

Permitir cadastro do estabelecimento e responsável, autenticação por e-mail e senha, encerramento da sessão e proteção das páginas privadas.

**Aceitação da base atual:** cadastro do estabelecimento e usuário é atômico; credenciais inválidas não permitem acesso; usuário inativo não é autenticado; logout encerra a sessão corrente; dados de outro estabelecimento não podem ser acessados.

### RF-02 — Recuperação de senha [Existente; envio condicionado ao ambiente]

Permitir recuperação de acesso por token protegido, de uso único e validade de uma hora, conforme comportamento atual.

**Aceitação da base atual:** token válido redefine a senha uma vez; token usado, inválido ou expirado é rejeitado; indisponibilidade do e-mail não é apresentada como envio bem-sucedido; testes não enviam e-mails reais. A política de revogação das outras sessões permanece em DP-09. O bloqueio técnico de SMTP validado e a URL padrão corrigida estão registrados em §5.2; a proibição operacional de envio permanece vigente.

### RF-03 — Cadastro e identificação de produtos [Existente]

Permitir cadastrar produtos por estabelecimento com nome, categoria e código de barras opcional.

**Aceitação da base atual:** zeros à esquerda são preservados; código preenchido é tratado dentro do estabelecimento; nome/categoria incompatíveis geram aviso de conflito; adicionar estoque não duplica produto; ausência de código é permitida; registros legados duplicados não são mesclados ou apagados automaticamente.

**Adequações pendentes:** verificar a consistência das duas rotas de entrada quanto a duplicidades legadas, conforme DP-05. O cadastro geral verifica duplicidade de código; a entrada por ID não repete essa verificação. Não considerar a uniformização entregue.

### RF-04 — Cadastro de lotes e entrada de estoque [Parcial]

Permitir cadastrar o primeiro lote e associar novos lotes ao produto existente.

**Aceitação da base atual:** lote pertence ao produto correto do estabelecimento; número de lote repetido para o mesmo produto é rejeitado; quantidade é inteira positiva; custo é válido e não negativo; saldo inicial corresponde à quantidade informada; dados históricos não são apagados.

**Adequações entregues em 27/11/2026:** ambas as rotas validam a data do novo lote contra `today_local()` antes de gravar, permitindo hoje e datas futuras. Os formulários também possuem data mínima. Nas duas entradas, confirmação da gravação e recarga são tratadas separadamente: a operação confirmada fecha e limpa o formulário e mantém mensagem persistente; falha posterior de consulta indica listagem desatualizada e orienta não repetir a entrada. As fixtures usam data válida e avanço controlado do relógio para testar vencimento posterior. A uniformização de duplicidades entre entradas permanece em DP-05.

### RF-05 — Inventário e busca [Existente; visibilidade sem lotes entregue]

Consultar produtos e respectivos lotes, inclusive produtos sem lotes (D-05).

**Aceitação da base atual:** buscar por nome e código de barras e, quando houver lote, por número; filtrar por categoria; adicionar novo lote diretamente a produto já exibido; indicadores não contam um produto mais de uma vez quando a métrica é de produtos distintos.

**Entrega em 27/11/2026:** `GET /api/catalogo` consulta produtos do estabelecimento, incluindo os sem lotes. Os contratos de `GET /api/produtos` e `/api/lotes` continuam retornando lotes. O Inventário combina os dados sem criar lotes fictícios: produto sem lote tem saldo zero agregado, validade não aplicável e botão de entrada quando ativo; lote zerado conserva número, validade e histórico, sem nova baixa. Busca e categoria abrangem ambos; filtros de validade só se aplicam a lotes; “Produtos sem lotes” e “Lotes com saldo zero” são recortes distintos. O indicador “Produtos cadastrados” conta IDs do catálogo, com ou sem lotes, sem duplicar por lote. A regra de produto inativo não foi alterada.

### RF-06 — Painel de estoque e prioridades [Existente]

Exibir resumo do estoque, lotes prioritários e valores em risco, com títulos coerentes com as métricas.

**Aceitação da base atual:** distinguir métricas de produtos, lotes e unidades; os indicadores refletem entradas e baixas após atualização dos dados; a fórmula de valor em risco é documentada e não é alterada sem decisão de produto (DP-04).

**Reorganização aprovada em 26/11/2026:** usar “Lotes vencidos” e preservar a contagem de lotes. O primeiro indicador passa temporariamente a “Produtos com lotes”, preservando produtos distintos presentes nos lotes retornados, inclusive zerados. A fórmula de valor em risco permanece de hoje a 15 dias, sem vencidos. O painel reúne banner e coroa lado a lado (aproximadamente 60/40), quatro indicadores abaixo, prioridades e baixas recentes em largura integral; em telas menores, os componentes se empilham. A coroa usa as quatro faixas exclusivas de RN-05 e somente saldo positivo. O histórico mostra as cinco baixas mais recentes do estabelecimento, por data e ID decrescentes, inclusive de lotes já zerados, com acesso ao histórico do lote.

**Atualização operacional em 27/11/2026:** o primeiro indicador passa a “Produtos cadastrados” e conta o catálogo completo do estabelecimento, com ou sem lotes. As fórmulas dos outros três indicadores e a composição visual do dashboard não foram alteradas.

**Aceitação de evolução:** após a entrega de RF-15, os indicadores também refletem as vendas registradas, após atualização dos dados. Essa integração não existe no MVP atual.

### RF-07 — Consulta de validades no inventário [Existente; reorganização aprovada]

Consultar e filtrar lotes conforme validade, saldo e prioridade, permitindo acesso a detalhes e à confirmação de baixa no próprio Inventário. A reorganização aprovada remove Validades da navegação principal; `/validade` e `/validade.html` continuam como redirecionamentos compatíveis. Busca por nome/código/lote, categoria, validade e saldo podem ser combinados, com contexto na URL. Os filtros de até 7/15/30 dias são cumulativos; o recorte 8–15 é exclusivo. Lotes zerados continuam consultáveis, sem ação de nova baixa. O valor por lote representa saldo × custo, e os indicadores gerais não são recalculados silenciosamente pelo recorte da busca.

**Aceitação da base atual:** lotes com saldo positivo entram nos indicadores de atenção; faixas de validade seguem RN-05; filtros e cartões exibem intervalos com linguagem clara; lotes zerados não geram alerta visual de perda de estoque; usuário consegue acessar a identificação e validade do lote. Avaliar a compreensão dos intervalos pelo procedimento proposto em §10.1, sem presumir aprovação de usabilidade.

### RF-08 — Detalhes e histórico do lote [Existente]

Exibir identificação do produto/lote, validade, quantidade, saldo e movimentações disponíveis.

**Aceitação da base atual:** somente registros do estabelecimento são retornados; histórico de baixas permanece consultável quando o saldo chega a zero.

**Aceitação de evolução:** novas vendas e alterações autorizadas tornam-se rastreáveis quando RF-15 e RF-13 forem entregues. O histórico atual de baixas não comprova a entrega dessas trilhas futuras.

### RF-09 — Baixas por perda [Parcial para o objetivo de usabilidade]

Registrar baixas parciais ou totais por vencimento, avaria, perda ou outro motivo previsto, preservando o histórico.

**Estado atual:** nome do produto, número do lote, validade, saldo e campo de quantidade aparecem na confirmação de baixa (`valida_mais/templates/confirmacao_baixa.html`). Em 26/11/2026, a apresentação passou a separar esses dados com rótulos e maior destaque, incluir a situação do vencimento nas faixas existentes e resumir a quantidade a retirar antes de confirmar. Inclui orientação dos campos, saldo zero, erro persistente e indicação de envio em andamento. O relato SUS fundamenta investigar a facilidade de localizar, ler e compreender esses dados; não comprova ausência dos campos na versão anterior.

**Aceitação da base atual:** preservar esses dados antes da confirmação; rejeitar quantidade superior ao saldo ou inválida; aceitar motivo vencimento somente após a validade; gravar saldo e histórico atomicamente; repetição da mesma operação não gera dupla baixa; informar resultado claramente e permitir consultar o histórico. O alcance das chaves e o tratamento de conteúdo divergente permanecem em DP-12.

**Avaliação de usabilidade pendente:** avaliar visibilidade, legibilidade e compreensão da validade, identificação do lote e saldo pelo procedimento proposto em §10.1. A presença dos campos não comprova eficácia na realização da tarefa.

**Verificação técnica desta melhoria (26/11/2026):** integração 17/17 aprovada no banco autorizado, incluindo datas nos limites das faixas, confirmação de saldo zero e isolamento da página; regressão Playwright/Edge com fixtures aprovada para teclado/foco, limites, resumo, erro, envio simultâneo, tentativa seguinte, redirecionamento e refluxo/texto ampliado. Capturas desktop e celular revisadas. A auditoria global analisou 573 textos: cinco apontamentos na página Sobre nós, nenhum nesta confirmação. Não houve nova avaliação com pessoas ou comprovação de aumento do SUS. Comandos, condições e limites estão no README §8.

**Aceitação de evolução:** quando RF-15 for entregue, vendas devem utilizar fluxo próprio, sem classificação como perdas.

### RF-10 — Alertas internos e externos [Parcial] — D-04

Alertar sobre mercadorias próximas ao vencimento por meio do sistema, e-mail e WhatsApp. O horizonte inicial é de 15 dias, coerente com o objetivo original e as faixas do MVP.

**Base atual:** indicadores visuais no painel e na central, avaliados por RF-06/07. Não equivalem a um mecanismo de notificações persistentes já implementado.

**Aceitação de evolução:** lotes com saldo positivo que entram na janela de atenção são elegíveis; alertas informam produto, lote, validade e prioridade; destinatários e canais são vinculados ao próprio estabelecimento; envio externo exige configuração válida e autorização do destinatário; falhas de envio são registradas sem informar sucesso indevido; reprocessamento não gera duplicatas do mesmo evento; não há envio real no ambiente do agente. Frequência, agrupamento, lembretes, tratamento de vencidos e provedor são DP-06. As dependências técnicas estão em §8.2.

### RF-11 — Funcionários e permissões [Planejado] — D-01

Permitir ao responsável cadastrar ou convidar funcionários e controlar suas permissões, com contas individuais vinculadas ao estabelecimento.

**Aceitação:** responsável e funcionário têm identidades e permissões distintas; acesso negado pelo backend quando o perfil não possui autorização, inclusive por chamada direta à API; funcionário não acessa outro estabelecimento; funcionário não altera validade nem exclui lote; movimentações relevantes registram o usuário responsável. A matriz exata de permissões e o fluxo de criação/desativação de contas são DP-01.

**Dependência:** definir a identificação do responsável entre os usuários existentes antes de atribuir perfis; o esquema atual não registra esse papel explicitamente. Ver §8.2 e DP-01, sem atribuição automática ou alteração de autenticação nesta revisão.

### RF-12 — Categorias personalizáveis [Planejado] — D-06

Oferecer categorias padrão e permitir personalização por estabelecimento.

**Aceitação:** categorias padrão ficam disponíveis; categorias personalizadas aparecem no cadastro e nos filtros do próprio estabelecimento; categoria inválida ou não autorizada é rejeitada; alterações não tornam produtos existentes invisíveis ou inválidos. Política de nomes, renomeação, inativação e permissão de gestão são DP-07.

### RF-13 — Correção de validade e exclusão de lotes [Parcial] — D-08

Oferecer interface de alteração de validade e exclusão restrita de lotes, disponível apenas ao responsável, com histórico auditável.

**Caracterização da base atual:** a API de alteração verifica propriedade do lote e validade sintática da data informada; a API de exclusão verifica propriedade e rejeita lote com histórico de baixa ou saldo alterado. Ainda não há perfis diferenciados, interface dessas ações nem a auditoria requerida. Testar essas proteções atuais não comprova a aceitação completa de RF-13.

**Aceitação de evolução:** backend rejeita funcionário mesmo que invoque a API diretamente; antes da operação, exibir lote afetado e pedir confirmação; alteração de validade registra valor anterior, novo valor, responsável e data/hora; exclusão preserva registro histórico independente do lote removido; lote com histórico de baixa ou saldo alterado não pode ser excluído, mantendo as restrições atuais; exclusão do último lote não oculta o produto (RF-05). Depende de RF-11, DP-01/02 e persistência de auditoria independente do lote, conforme §8.2.

**Aceitação após integração de vendas:** também preservar lotes com histórico de venda quando RF-15 for entregue. Tratamento de correções históricas e estornos é DP-02.

### RF-14 — Restringir entradas vencidas [Existente] — D-07

Impedir cadastro de lote cuja validade seja anterior à data corrente do sistema.

**Aceitação:** data de ontem é rejeitada no cadastro geral e na entrada por ID, inclusive por API; data de hoje é aceita como urgente, de acordo com RN-05; datas futuras válidas são aceitas; nenhum registro existente é excluído ou alterado por essa regra; informar o motivo da rejeição sem perder os dados válidos do formulário. A regra não define por si só se uma correção de validade histórica pode registrar data passada (DP-02).

**Validação em 27/11/2026:** as fixtures foram adaptadas para entrada válida e avanço controlado da data. A integração cobre ontem rejeitado sem gravação parcial, hoje/amanhã aceitos em ambas as rotas, consulta do estoque vencido posteriormente e baixa após a validade. Nenhum lote existente foi saneado ou alterado para implantar a regra.

### RF-15 — Registro de vendas por lote [Planejado] — D-02

Permitir registrar quantidade vendida de um produto vinculada ao lote efetivamente vendido, reduzindo automaticamente o saldo desse lote.

**Aceitação:** registrar produto, lote, quantidade, valor unitário efetivo, data/hora e usuário; rejeitar lote de outro estabelecimento, quantidade inválida ou superior ao saldo; persistir venda e redução do saldo na mesma transação; impedir duplicação por reenvio e estoque negativo em operações concorrentes; preservar histórico independente de perdas; venda parcial ou total atualiza o inventário; falha da operação não altera saldo nem receita. A política de vendas de lote vencido, estornos e vendas envolvendo vários lotes exige DP-02.

**Dependências:** definir preço/valor efetivo conforme DP-10, idempotência conforme DP-12 e compartilhamento da proteção de saldo com as baixas. A validação deve abranger venda contra venda e venda contra baixa em conexões independentes; ver §8.2/8.3. Vendas ainda não possuem implementação identificada no MVP.

### RF-16 — Descontos por produto [Planejado] — D-03

Permitir aplicar descontos ao produto, sem criar descontos independentes por lote. O vínculo de venda ao lote continua obrigatório.

**Aceitação:** desconto pertence a um produto do estabelecimento; a interface deixa claro que a promoção é do produto, não de um único lote; valor efetivo da venda considera o desconto aplicável e não é negativo; alterações futuras de preço ou desconto não modificam receita histórica; produto de outro estabelecimento não pode ser alterado. Preço-base, desconto percentual ou fixo, vigência, arredondamento e permissões são DP-10 e precisam ser definidos antes da implementação completa.

### RF-17 — Vendas diárias e receita [Planejado]

Permitir consultar quantidade vendida por dia, produto e lote, e a receita gerada pelas vendas registradas.

**Aceitação:** filtrar por data e identificar produto/lote; totalizar quantidades e valores efetivamente praticados; usar a referência de data do sistema (São Paulo); perdas não entram na receita; mudanças de preço posteriores não reescrevem valores históricos; apresentar ausência de vendas quando aplicável. Indicadores não devem ser chamados de lucro: custo, tributos, despesas, cancelamentos e política contábil exigem definição própria (DP-02 e DP-10).

## 7. Regras de negócio

| ID | Estado e dependência | Regra |
|---|---|---|
| RN-01 | Base atual | Usuários e dados operacionais são vinculados ao estabelecimento. Nenhum acesso cruzado é permitido. |
| RN-02 | Base atual; uniformização pendente em DP-05 | Código de barras opcional identifica um produto dentro do estabelecimento quando informado. Não criar duplicatas nem resolver duplicatas legadas destrutivamente. |
| RN-03 | Base atual no modelo; visibilidade de produto sem lote depende de RF-05 | Produto pode possuir zero, um ou vários lotes; número de lote é único por produto, conforme esquema documentado. |
| RN-04 | Base atual; extensão a vendas depende de RF-15 | Entradas e retiradas utilizam quantidades inteiras válidas; saldo nunca negativo ou superior ao saldo inicial do lote no modelo atual. Alterações futuras de modelo devem preservar a integridade. |
| RN-05 | Base atual dos indicadores visuais; notificações dependem de RF-10 | Fuso de referência: America/Sao_Paulo. Data anterior a hoje: Vencido; hoje a 7 dias: Urgente; 8 a 15 dias: Próximo; acima de 15 dias: No prazo. Lotes sem saldo não entram nos indicadores de atenção de estoque. |
| RN-06 | Existente em RF-14/D-07 | Ambas as entradas rejeitam validade anterior a hoje em São Paulo. Lotes que vencem depois da entrada continuam consultáveis e sujeitos à baixa. |
| RN-07 | Regra de baixa existente; fluxo de venda planejado em RF-15 | Baixa por vencimento é aceita somente após a data de validade. Vendas e perdas são movimentos distintos. |
| RN-08 | Base atual para baixas; vendas planejadas em RF-15; semântica de reenvio pendente em DP-12 | Vendas e baixas vinculam-se ao lote efetivo; atualização de saldo e registro do movimento são atômicos e resistentes a reenvios. Não considerar a parte de vendas implementada nem a concorrência real comprovada pela suíte atual. |
| RN-09 | Planejado em RF-15/16, com detalhes em DP-10 | Desconto é definido por produto; registrar valor efetivo na venda para preservar a receita histórica. |
| RN-10 | Planejado em RF-11/13; APIs e proteção contra exclusão de lote movimentado existentes | Apenas responsável pode alterar validade ou excluir lotes, com auditoria. Movimentações históricas não devem ser apagadas por essas ações. A autorização por perfil e a auditoria ainda não estão implementadas. |
| RN-11 | RF-05 existente; RF-12 planejado; categorias fixas da interface já existem | Categorias padrão podem coexistir com categorias próprias do estabelecimento; produtos sem lotes permanecem no inventário. O backend ainda aceita categoria em texto livre; a visibilidade de produtos sem lotes foi entregue em RF-05. |
| RN-12 | Base atual; mudança depende de DP-04 | O valor em risco atual soma saldo × custo dos lotes de hoje a 15 dias, sem vencidos. Preservar até decisão explícita sobre a métrica (DP-04). |

## 8. Requisitos não funcionais

| ID | Requisito | Verificação esperada |
|---|---|---|
| RNF-01 | Segurança de autenticação e sessão | Hash de senha, CSRF em operações de alteração, cookies protegidos e autorização no backend; testar acessos indevidos e perfis. |
| RNF-02 | Privacidade e isolamento | Consultas e operações restritas ao estabelecimento; coleta mínima necessária; nenhuma exposição de dados ou credenciais em logs, testes ou notificações. |
| RNF-03 | Integridade e confiabilidade | Transações, tratamento de erros, histórico e testes de reenvio e concorrência para movimentações. Não informar falha de gravação se apenas a atualização da interface falhar. |
| RNF-04 | Acessibilidade WCAG 2.2 AA como objetivo | Verificar contraste (4,5:1 para texto normal, 3:1 para texto grande, observadas exceções), foco visível, teclado, labels, mensagens acessíveis, estados não dependentes apenas de cor e modais. Teste automatizado isolado não comprova conformidade integral. |
| RNF-05 | Usabilidade e responsividade | Fluxos claros em celular e desktop; testar inventário, entrada, baixa, alertas e vendas; manter contexto de lote/validade e fornecer confirmação inequívoca. |
| RNF-06 | Desempenho | Medir carregamento e interação com volume representativo. Metas de tempo, volume e disponibilidade ainda não definidas (DP-11). |
| RNF-07 | Manutenibilidade e testabilidade | Alterações rastreáveis, testes automatizados associados a requisitos, documentação coerente e componentes reutilizáveis. |
| RNF-08 | Localização | Português brasileiro, moeda BRL e regras de data coerentes com o fuso do sistema. |
| RNF-09 | Segurança operacional | Antes de publicação externa, definir HTTPS, backups, restauração, gestão de segredos, privacidade e proteção contra abuso; publicação não faz parte desta entrega. |

### 8.1. Restrição do ambiente de desenvolvimento

O agente deve seguir o AGENTS.md e o README.md atualizados, operar somente na cópia e no banco autorizados e não contornar a validação de conexão. Testes de notificações devem utilizar simulações. Migrações, alterações estruturais, operações destrutivas e publicação exigem autorização conforme AGENTS.md. Esta restrição de desenvolvimento não é uma especificação de implantação pública do produto.

A confirmação do responsável, em 25/11/2026, sobre a substituição das credenciais anteriormente expostas é uma declaração, não uma verificação técnica independente nesta revisão. Ela não amplia permissões. A investigação de possíveis credenciais administrativas remanescentes continua pendente, dentro dos limites do AGENTS.md.

### 8.2. Dependências técnicas das evoluções

As dependências abaixo orientam propostas de implementação e validação; não prescrevem novas tabelas, tecnologias ou integrações já existentes nem autorizam alterações estruturais.

| Requisito | Dependência e risco a tratar antes da entrega |
|---|---|
| RF-10 | Definir mecanismo de disparo periódico, persistência de eventos e tentativas, controle de entregas e recuperação após falhas. Provedor de e-mail/WhatsApp, isoladamente, não resolve essas necessidades. Definir identidade do evento para reprocessamento sem duplicação, conforme DP-06; o código SMTP de recuperação não comprova a existência dessa infraestrutura. Testar todos os canais por simulação no ambiente do agente. |
| RF-11 | Definir como identificar o responsável entre os usuários existentes, pois o esquema atual não registra explicitamente esse papel. Planejar atribuição de perfis e compatibilidade com contas existentes, sem promover usuários automaticamente. Resolver DP-01 e submeter alterações de autenticação/autorização e de estrutura à autorização exigida pelo AGENTS.md. |
| RF-13 | Depende de RF-11/DP-01 e DP-02; a visibilidade após exclusão do último lote depende de RF-05. Projetar persistência da auditoria independente do lote removido, preservando histórico de baixas e, após RF-15, de vendas. Apresentar proposta estrutural e estratégia de validação antes de qualquer migração autorizada. |
| RF-15 | Definir armazenamento da venda e do valor efetivo, conforme DP-02/10, e idempotência conforme DP-12. Coordenar a redução de saldo com o bloqueio transacional já usado nas baixas, preservando os dois fluxos e o histórico. Planejar testes simultâneos de venda contra venda e venda contra baixa em conexões independentes. |

O desenho técnico necessário às fases 2–4 deve anteceder suas entregas. A avaliação genérica de arquitetura na fase 5 não adia essas dependências nem autoriza refatorações amplas.

### 8.3. Estratégia de validação a preparar

**RF-14 e datas:** o auxiliar `create_lot()` agora usa data válida e a suíte controla `today_local()`. Os testes de baixa avançam a referência de tempo, sem enfraquecer a regra: preparar entrada em data válida e avançar a referência de tempo para simular vencimento posterior, com relógio/data controlados nos testes. Usar America/Sao_Paulo como referência, evitando depender de `date.today()` do host. Cobrir ontem rejeitado, hoje aceito, amanhã aceito, as duas rotas de entrada e a preservação das baixas e do histórico de lotes que venceram depois da entrada. Não alterar relógio do sistema nem registros existentes para montar esses cenários.

**RF-13 por etapa:** na fase 1, caracterizar as APIs atuais: autenticação/CSRF, propriedade do lote, data inválida, registro inexistente e restrições de exclusão por movimentações. Esses testes não aprovam o requisito futuro nem a ausência atual de perfis/auditoria. Na fase 2, após RF-11 e as demais dependências, verificar todos os critérios de evolução de RF-13, incluindo chamadas diretas de funcionário, confirmação em interface, auditoria independente e visibilidade do produto. Revalidar proteção de lotes com vendas após RF-15.

**Idempotência e concorrência:** associar os cenários de RF-09/15 à decisão DP-12; exercitar reenvios idênticos e divergentes e operações simultâneas em conexões independentes, incluindo venda contra baixa. A suíte atual com savepoints em uma conexão não comprova esses cenários. Preparar estratégia segura e dados fictícios no banco autorizado antes de executar testes, conforme AGENTS.md.

**Contraste e WCAG 2.2:** `tests/check_contrast.cjs` usa limiar uniforme de 4,5:1; não distingue texto grande, cujo critério aplicável pode ser 3:1, observadas as exceções de RNF-04. Seu cálculo tem limitações em gradientes e não avalia fotografias de fundo como imagens. O script bloqueia fontes externas, abre apenas o modal de cadastro de produto e verifica transbordamento móvel somente na página pública; não exercita explicitamente navegação por teclado. Registrar apontamentos como indícios, confirmar contexto e critério aplicável e complementar a avaliação manual. Ausência de apontamentos não comprova conformidade WCAG 2.2 AA nem aceitação de RNF-04/05.

A estratégia original era documental. As execuções posteriores e suas condições estão registradas no README, incluindo as correções operacionais de 27/11/2026. Vincular cada cenário ao RF/RN/RNF correspondente e distinguir cobertura, resultado histórico e nova execução.

## 9. Fluxos principais

| Fluxo | Jornada esperada |
|---|---|
| Primeiro acesso (existente) | Sobre nós → criar conta → cadastro → painel |
| Entrada (existente, com evolução) | Inventário → produto novo ou existente → informar lote, quantidade, validade e custo → validar → confirmar → visualizar saldo |
| Acompanhar validade (existente) | Visão geral → Inventário filtrado → identificar produto, lote, validade e saldo → consultar detalhes ou registrar baixa |
| Baixa (melhoria de usabilidade) | Selecionar lote → conferir validade e saldo → quantidade, motivo e observação → confirmar → histórico |
| Venda (planejado) | Selecionar produto → selecionar lote efetivo → quantidade e valor efetivo → confirmar → atualizar saldo e consultar registro |
| Promoção (planejado) | Selecionar produto → definir desconto → revisar → confirmar → consultar desconto aplicável |
| Alertas (parcial) | Consultar indicadores visuais existentes ou, após RF-10, receber notificação persistente autorizada → identificar lote → decidir ação comercial ou operacional |
| Funcionários (planejado) | Responsável → gestão de usuários → criar/convidar funcionário → atribuir permissões → validar acesso |
| Correção (parcial) | Responsável → detalhes do lote → revisar alteração/exclusão permitida → confirmar → consultar histórico |

Os fluxos planejados são propostas de jornada, não especificações definitivas de telas ou endpoints.

## 10. Indicadores de sucesso

| Indicador | Método de medição | Referência/meta proposta |
|---|---|---|
| SUS | Reaplicar questionário de 10 itens com usuários reais após melhorias | Referência 56,25 (n=2); meta inicial proposta de pelo menos 68, a validar com amostra maior |
| Conclusão de tarefas | Proporção de participantes que concluem entrada, consulta de validade, baixa e venda sem intervenção | Proposta ≥ 90%; medir por fluxo antes de consolidar meta |
| Erros operacionais | Registrar escolhas incorretas de lote, erros de quantidade e confirmações duplicadas | Reduzir em relação à primeira medição; meta de zero saldo negativo e zero dupla retirada nos cenários testados |
| Perdas por vencimento | Somar quantidade e custo registrados em baixas por vencimento, comparando períodos equivalentes | Estabelecer linha de base antes de definir meta de redução |
| Uso de vendas | Quantidade e receita de vendas registradas por período | Medir após implantação; sem meta comercial presumida |
| Alertas | Eventos elegíveis, entregas bem-sucedidas e falhas por canal | Medir após configuração; metas de entrega e latência pendentes |
| Qualidade técnica | Testes de aceitação e regressão pertinentes; auditoria de acessibilidade | Todos os critérios aplicáveis aprovados; apontamentos de contraste investigados, sem alegar conformidade plena apenas pelo script |

Metas numéricas propostas nesta seção não foram aprovadas separadamente pelo responsável e não constituem resultados obtidos. Registrar tamanho da amostra, período e limitações ao comunicar resultados.

### 10.1. Procedimento proposto de avaliação de usabilidade

Proposta de protocolo para tornar a observação reproduzível; depende de validação pelo responsável antes da aplicação. Não cria novos limites obrigatórios de tempo, taxa de conclusão ou SUS e não substitui os critérios funcionais aprovados.

Usar os critérios e cuidados de comparação registrados em [docs/SUS.md, §7](docs/SUS.md#7-validação-de-futuras-melhorias), mantendo a separação entre evidências históricas, procedimentos propostos e aceitação dos requisitos já aprovados.

1. Registrar versão da aplicação, data, dispositivo, navegador, tamanho da tela, forma de interação e perfil de familiaridade tecnológica. Definir tarefas, quantidade/perfil dos participantes e forma de registro antes das sessões; usar contas e dados fictícios, sem envio externo real.
2. Usar roteiros equivalentes por fluxo: localizar produto/lote e interpretar a faixa de validade (RF-05/07); cadastrar entrada (RF-04); identificar produto, lote, validade e saldo antes de escolher quantidade/motivo e confirmar baixa (RF-09). Avaliar vendas e notificações persistentes somente após as respectivas entregas.
3. Para RF-09, solicitar que o participante localize a validade, leia a data e explique se o lote está vencido, além de identificar o lote e o saldo antes da confirmação. Registrar acertos, omissões, erros de interpretação, necessidade de rolagem e solicitações de ajuda, sem ensinar previamente a localização do campo.
4. Definir os eventos de início e término de cada tarefa; registrar conclusão sem ajuda, conclusão com ajuda ou não conclusão, tempo observado, erros de lote/quantidade e intervenções do avaliador. Conferir o resultado esperado em cada cenário e registrar problemas de foco, teclado, legibilidade e feedback em celular e desktop.
5. Reaplicar o questionário SUS de 10 itens após as tarefas e calcular o escore com o mesmo método, registrando tamanho da amostra e limitações. Comparar observações apenas entre versões e condições identificadas; não presumir que o protocolo foi usado nas duas avaliações históricas.
6. Apresentar resultados por tarefa e por condição ao responsável. Os valores SUS ≥ 68 e conclusão ≥ 90% continuam propostas da seção 10, sem aprovação presumida. Eventuais limites de aceitação e dimensionamento da amostra devem ser registrados como decisão antes de utilizá-los para aprovar uma entrega.

## 11. Roadmap e backlog priorizado

Prioridade proposta (MoSCoW): **Must** = indispensável à fase; **Should** = importante; **Could** = desejável; **Won't** = fora do escopo atual. A ordem é recomendada por dependência e risco, sem prazos ou compromisso de entrega implícitos.

| Fase | Item | Prioridade proposta | Dependência/resultado |
|---|---|---|---|
| 1 — Consolidar MVP | Avaliar e melhorar visibilidade, legibilidade e compreensão da validade já exibida na baixa; contraste, teclado e modais | Must | RF-09, RNF-04/05; evidências SUS e protocolo proposto em §10.1 |
| 1 | Corrigir confirmação de entrada e investigar duplicidade entre rotas | Must | RF-03/04, DP-05 |
| 1 | Testar comportamento atual das APIs de entrada, alteração, exclusão e isolamento; investigar idempotência e concorrência | Must | RF-04/09/13, RNF-03, DP-12; caracterização em §8.3, sem aceitação completa de RF-13 |
| 1 | Exibir produtos sem lotes; bloquear entrada vencida | Must; entregue em 27/11/2026 | RF-05/14; catálogo e validação nas duas entradas, com fixtures de data controlada |
| 1 | Corrigir denominação e validar indicadores de painel | Should | RF-06/07, DP-03/04 |
| 2 — Governança | Implementar responsável/funcionários e permissões | Must | RF-11, DP-01; identificar responsável entre contas existentes e planejar compatibilidade conforme §8.2 |
| 2 | Correção e exclusão de lotes com autorização e histórico | Must | Aceitação completa de RF-13; RF-11, RF-05, DP-01/02 e persistência de auditoria independente conforme §8.2/8.3 |
| 2 | Categorias padrão e personalizadas | Should | RF-12, DP-07 |
| 2 | Investigar proteção contra tentativas repetidas de login e revogação de sessões | Should | RNF-01, DP-09; antes de uso público |
| 3 — Gestão comercial | Definir preço-base e desconto por produto | Must | RF-16, DP-10; coordenar com vendas |
| 3 | Registrar vendas e reduzir saldo por lote | Must | RF-15, RN-08, DP-02/10/12; concorrência entre vendas e baixas conforme §8.2/8.3 |
| 3 | Consultar vendas diárias, quantidades e receita | Must | RF-17; depende de RF-15 |
| 4 — Comunicação | Notificações persistentes no sistema e política de eventos, além dos indicadores existentes | Must | RF-10, DP-06; disparo periódico, persistência, reprocessamento e recuperação conforme §8.2 |
| 4 | Integração de e-mail e WhatsApp | Should | RF-10/DP-06; configuração, consentimento, provedor autorizado e controle de entregas conforme §8.2; simulação no agente |
| 5 — Evolução posterior | Avaliar perecíveis de curto prazo e fluxo simplificado | Could | DP-08; evidência SUS |
| 5 | Avaliar escala, paginação, manutenção de CSS e arquitetura | Could | Medições e necessidade demonstrada, sem refatoração automática |

Os oito requisitos de evolução aprovados continuam no escopo do produto mesmo quando escalonados como Should. A classificação não autoriza implementar tudo de uma vez.

## 12. Decisões pendentes

As decisões abaixo não invalidam este PRD. Devem ser resolvidas antes de implementar as partes dependentes. O agente não deve inventar respostas.

| ID | Decisão a validar |
|---|---|
| DP-01 | Matriz de permissões: quais funcionários podem cadastrar produtos, registrar entradas, baixas, vendas, alterar descontos/categorias e consultar receita; convite, desativação e recuperação de acesso. Definir como identificar o responsável entre os usuários existentes e atribuir perfis sem promoção automática. Somente responsável altera validade/exclui lotes: já decidido. |
| DP-02 | Política de correção de entradas, estornos de vendas/baixas, trilha histórica, venda de lote vencido, venda distribuída em múltiplos lotes e correção de data para o passado. Preservar histórico e saldo. |
| DP-03 | Resolvida para esta etapa em 26/11/2026: “Lotes vencidos”, mantendo a fórmula existente. Em 27/11/2026, o catálogo completo permite voltar a “Produtos cadastrados”, incluindo produtos sem lotes. |
| DP-04 | Definição mantida na reorganização aprovada: saldo × custo de hoje a 15 dias, sem vencidos. Qualquer mudança futura exige nova decisão. Distinguir custo em risco de perda realizada e receita. |
| DP-05 | Tratamento de duplicatas legadas na entrada por ID e eventual restrição única de código por estabelecimento, após revisão de registros e planejamento autorizado. |
| DP-06 | Frequência, horário, agrupamento, repetição, destinatários, consentimento, tratamento de lotes já vencidos e provedores de e-mail/WhatsApp. Horizonte inicial de 15 dias e três canais já definidos. |
| DP-07 | Nomes, limites, edição/inativação de categorias, tratamento de produtos associados e permissão de administração. |
| DP-08 | Perecíveis de prazo curto: manter lote obrigatório ou oferecer fluxo simplificado sem perder rastreabilidade? Decisão ainda não aprovada. |
| DP-09 | Revogação de sessões após redefinir senha e política de limitação de tentativas de login. |
| DP-10 | Modelo de preço-base, formato/validade de desconto, arredondamento, aplicação a vendas e tratamento da receita após estorno. Desconto por produto já decidido; não introduzir desconto por lote. |
| DP-11 | Metas mensuráveis de desempenho, volume, disponibilidade, backup e recuperação; critérios de publicação pública. |
| DP-12 | Alcance das chaves de idempotência de baixas e vendas: por lote, estabelecimento, tipo de movimento ou global; definir resultado e tratamento da mesma chave com conteúdo divergente (quantidade, motivo, lote ou, em vendas, valor) e distinguir reenvio idêntico de operação diferente. Hoje a baixa consulta a chave por lote sem comparar o conteúdo, enquanto o esquema estabelece unicidade global. Não presumir uma política nova antes da decisão. |

## 13. Fora do escopo atual

Proposta de delimitação desta versão: integração fiscal, emissão de nota fiscal, pagamentos, marketplace, integração automática com PDV de terceiros, contabilidade completa, previsão de demanda por IA, aplicativo móvel nativo e implantação pública. Nenhum desses itens é necessário para implementar o escopo aprovado; reavaliar somente mediante decisão do responsável. Registro de vendas neste PRD não equivale a um sistema fiscal ou de pagamentos.

## 14. Critérios gerais de conclusão de uma entrega

Uma tarefa pode ser considerada concluída quando:

1. O requisito e os critérios de aceitação aplicáveis foram identificados e respeitados.
2. Decisões pendentes que afetam a tarefa foram resolvidas ou o escopo foi explicitamente limitado.
3. O código preserva regras de negócio, isolamento e segurança do AGENTS.md.
4. Testes pertinentes foram executados, incluindo casos válidos, inválidos e de acesso indevido; limitações foram comunicadas.
5. Quando houver interface, foram verificadas responsividade, teclado, contraste e feedback relevantes, com teste manual quando necessário.
6. A documentação foi atualizada e o estado do requisito reflete evidência real, não apenas código adicionado.

Para alterações estruturais, apresentar proposta e testes antes da implementação; nenhuma tabela, coluna, migração ou integração externa é autorizada automaticamente por este PRD.

## 15. Utilização pelo Codex e gestão de mudanças

- **AGENTS.md:** como o agente atua, permissões e restrições.
- **README.md:** como instalar, executar e entender a implementação atual.
- **PRD.md:** objetivos, requisitos aprovados, critérios de aceitação, prioridades e decisões pendentes.
- **Levantamento técnico e docs/SUS.md:** evidências para planejamento e revisão; consultar a base SUS em tarefas de interface ou usabilidade.

Ao receber uma tarefa, identificar o RF/RN/RNF aplicável, consultar código e testes, investigar dependências, respeitar AGENTS.md e limitar alterações ao escopo solicitado. Não confundir requisito planejado com autorização para execução imediata. Em divergências entre código e PRD, comunicar a diferença e propor correção, sem alterar unilateralmente o requisito. Atualizar o estado e registrar evidências após validação autorizada.

## 16. Fontes e rastreabilidade

1. **Relatório de levantamento técnico e funcional — Valida+**, Codex, 25/11/2026 (arquivo compartilhado na conversa). Análise estática: funcionalidades e rotas (§§ 2–3), segurança (§ 4), regras (§ 5), lacunas (§§ 7–9), testes (§ 10), decisões (§ 11). Não verificou em execução o banco ou os testes.
2. **RELATÓRIO_AVALIAÇÃO_SUS_VALIDA+.docx**, indicado pelo responsável: tabela de respostas e observações das Avaliações 1 e 2. Conferência dos cálculos em 26/11/2026, exclusão do terceiro registro e limitações documentadas em [docs/SUS.md](docs/SUS.md). O original foi consultado em Downloads, preservado e não estava em `docs/`; sua incorporação ao acervo continua pendente. Não houve verificação separada dos formulários individuais ou nova avaliação de usuários.
3. **Decisões de produto do responsável**, 25/11/2026: D-01 a D-08, registradas na seção 5.3.
4. **Objetivos e personas do Valida+**, documentação e discussões anteriores do projeto: mercadinhos, simplicidade, acompanhamento de validade e horizonte de 15 dias para alertas.
5. **AGENTS.md e README.md**, documentação do ambiente; resultados históricos de integração e auditoria de contraste comunicados pelo responsável. Revisão documental de 25/11/2026 preserva as restrições do agente e diferencia confirmação do responsável sobre credenciais de verificação técnica independente; não representa nova execução de testes.
6. **Relatórios de consistência documental e rechecagem do README**, Codex, 25/11/2026, registrados na conversa: divergências entre documentos e código, critérios atuais/futuros, idempotência, dependências, estratégia de testes e rastreabilidade. A versão 1.1 aplica as correções documentais autorizadas; pendências de implementação continuam abertas.

### Histórico de versões

| Versão | Data | Alteração |
|---|---|---|
| 1.0 | 25/11/2026 | Consolidação inicial do MVP existente, oito decisões de produto, evidências SUS reais, critérios de aceitação, roadmap proposto e decisões pendentes. |
| 1.1 | 25/11/2026 | Revisão de consistência documental: critérios atuais e futuros separados; esclarecimentos sobre validade na baixa, indicadores e notificações, proibição operacional de SMTP e URL pendente; DP-12 para idempotência; protocolo proposto de usabilidade, fixtures/datas, limitações de contraste, dependências técnicas e aceitação por etapa de RF-13. Oito decisões aprovadas e resultados SUS preservados; originais SUS pendentes de incorporação. Nenhuma implementação ou nova execução de testes. |
| 1.2 | 26/11/2026 | Reorganização aprovada: banner e coroa em composição 60/40, quatro indicadores com fórmulas preservadas e “Produtos com lotes”, prioridades e baixas recentes em largura integral; Inventário concentra consulta e ações de validade, com redirecionamentos compatíveis e contexto da baixa. Integração 19/19, regressões no Edge aprovadas e auditoria com 645 textos/cinco apontamentos anteriores em Sobre nós. Sem nova avaliação SUS; avaliação visual do responsável pendente. |
| 1.3 | 27/11/2026 | RF-05/14: catálogo completo, produtos sem lotes e primeira entrada, bloqueio de novas entradas vencidas nas duas rotas. Separação entre gravação e recarga, feedback persistente de entrada e sucesso de baixa após commit. Sem mudanças no CSS, composição do dashboard, estrutura ou proteções do banco. Integração 22/22 e regressões focadas no Edge; validação manual pendente. |
