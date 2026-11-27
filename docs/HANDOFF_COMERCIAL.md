# Valida+ — Handoff comercial e preparação da fase 3.0

## 1. Contexto e fontes

**Fatos confirmados por leitura.** Worktree valida_mais-comerciais, branch funcionalidades-comerciais, checkpoint 755a478 e PRD v1.3 (27/11/2026). O Valida+ atende mercadinhos e pequenos estabelecimentos com controle de estoque e vencimentos. A base é Flask/Jinja, HTML/CSS/JS, Waitress e PostgreSQL via psycopg2. Há cadastro, sessão/CSRF, isolamento por estabelecimento, catálogo com produtos sem lotes, inventário, entradas, indicadores de vencimento e baixas transacionais. Há APIs de alteração e exclusão de lote com verificação de propriedade. Perfis explícitos, preços, descontos, vendas, estornos comerciais, receita e notificações persistentes ainda são evoluções.

**Contexto informado pelo responsável.** O Cursor está indisponível e o Codex assume o desenvolvimento comercial. A worktree de ambiente-agente foi informada como pausada com mudanças de segurança locais ainda sem commit. O estado dessas mudanças ficou fora da análise. O levantamento anterior não localizou handoff do Cursor no histórico da branch comercial.

**Decisões vigentes.** Venda vinculada ao lote efetivo, saldo e histórico atualizados atomicamente, desconto por produto, perda separada de venda, perfis distintos, alteração/exclusão de lote reservada ao responsável com histórico e proteção de lotes movimentados. O custo em risco continua sendo saldo × custo dos lotes de hoje a 15 dias, excluídos os já vencidos. As aplicações comerciais preservam BRL, America/Sao_Paulo, identidade visual e WCAG 2.2 AA como objetivo verificável.

**Evidência e limites.** O README registra 22 testes de integração aprovados em 27/11/2026. A suíte com uma conexão e savepoints não demonstra concorrência real. O schema versionado é referência estática. A estrutura instalada, a identidade atual da conexão e os dados da instância não foram inspecionados nesta etapa. O SUS reúne duas avaliações reais (56,25 de média) e indica a importância de deixar lote e validade fáceis de conferir. A avaliação manual do checkpoint e os apontamentos de contraste em Sobre nós permanecem pendentes.

**Skills aplicadas.** $valida-backend e $valida-database, pelas instruções locais na worktree comercial. A skill de backend antecede o checkpoint e descreve a rejeição de novas entradas vencidas como pendente e omite o catálogo independente. O PRD 1.3 e o código já registram ambas as entregas. $valida-testing, $valida-accessibility e $valida-code-review ficam para as respectivas etapas. $frontend-design e $caveman não constam no catálogo disponível da sessão nem no inventário de skills desta worktree.

Fontes: [PRD](../PRD.md), [README](../README.md), [AGENTS](../AGENTS.md), [SUS](SUS.md), [rotas Flask](../valida_mais/valida_mais/app.py), [conexões](../valida_mais/valida_mais/db.py) e [schema de referência](../valida_mais/valida_mais/schema.sql).

## 2. Propostas de decisão comercial

As diretrizes encaminhadas abaixo são compatíveis com o propósito do PRD. Os detalhes propostos e a autorização de execução aguardam aprovação. A fase 3.0 não altera o PRD.

| Decisão | Diretriz encaminhada | Conciliação e pontos para aprovação |
|---|---|---|
| DP-01 | Responsável e funcionário registram vendas e consultam estoque, preços e histórico operacional. Responsável administra preços e promoções, autoriza estornos e consulta indicadores financeiros. | Compatível com D-01. Proposta: histórico do funcionário exibe transação, lote, quantidade, data, operador e situação. Valores da venda corrente aparecem na confirmação. Totais históricos, descontos históricos detalhados e indicadores financeiros ficam restritos ao responsável. Confirmar essa visibilidade e a regra de identificação dos responsáveis existentes. |
| DP-02 | Bloquear venda de vencidos, sugerir FEFO, confirmar o lote efetivo, aceitar vários lotes, preservar vendas/estornos e repor somente mercadoria devolvida em condição apropriada. | RF-15 registra o lote efetivo. Uma venda com múltiplas alocações atende ao requisito se cada unidade estiver vinculada a um lote. Proposta: hoje é vendável, lotes elegíveis são ordenados por validade e ID, e a sugestão pode ser ajustada antes de confirmar. Aprovar estornos totais e parciais em unidades inteiras, motivo obrigatório, declaração de devolução e condição, e reposição apenas no lote de origem ainda válido e apto. Vale seguir a validade corrente no momento do retorno. Correções de entrada, validade retroativa e estorno de baixa manual permanecem em aberto. |
| DP-10 | Preço-base por produto, desconto percentual ou fixo programável por produto, dinheiro decimal, preço efetivo histórico e apuração diária em São Paulo. | Proposta: uma promoção por produto e instante, valor fixo por unidade, intervalos com início inclusivo e fim exclusivo, informados em São Paulo. Arredondar o desconto unitário ao centavo com ROUND_HALF_UP, calcular o preço efetivo e multiplicá-lo pela quantidade. Percentual de 0 a 100, desconto nunca superior à base, impedir sobreposição e preço novo incompatível com promoção ativa ou futura. Confirmar venda a valor zero (proposta: permitir com preço explícito), regra de arredondamento, limites monetários e estornos financeiros. |
| DP-12 | Chave por estabelecimento e tipo. Reenvio idêntico devolve o resultado original e conteúdo divergente recebe conflito. | Aplicar a venda e estorno desde a primeira entrega. A baixa atual usa unicidade global e consulta por lote sem comparar conteúdo, portanto ainda não atende à política proposta. Conservar o contrato legado durante a primeira entrega comercial e aprovar separadamente eventual transição, escopo de compatibilidade e retenção de chaves. A autorização atual vale também para reenvios. |

**Apuração proposta (DP-02/10).** Exibir vendas brutas pelo valor efetivo das vendas registradas naquele dia, estornos pelos valores originais das unidades estornadas na data do estorno e receita líquida registrada como a diferença. Um estorno em outro dia aparece naquele dia e não reescreve a venda anterior. Usar intervalo entre dois inícios de dia locais, convertido em instantes, e apresentar quantidade vendida e estornada. Ao filtrar por lote, apurar quantidade e valor pela alocação e pelo preço original por unidade, evitando repetir o total da venda para cada lote. Valor em risco, perdas, lucro e recebimento financeiro são métricas distintas. Esta entrega não calcula lucro nem concilia recebimentos.

## 3. Configuração e isolamento propostos

Na raiz da worktree comercial, após aprovação das operações correspondentes:

    git --no-optional-locks status --short --branch
    py -3 -m venv venv
    .\venv\Scripts\python.exe -m pip install -r requirements.txt
    npm.cmd ci

O venv é local à worktree. Usar npm apenas quando forem necessários os testes de navegador. O Playwright está no lockfile e os testes usam o Edge instalado. A instalação de dependências exige aprovação pontual. A disponibilidade do launcher, do Python e do Edge será conferida quando houver autorização para preparar o ambiente. No levantamento, .env, venv e dependências JS locais estavam ausentes.

Criar valida_mais/valida_mais/.env localmente usando apenas a estrutura de .env.example. O responsável provisiona a senha do usuário dedicado por canal local e uma SECRET_KEY exclusiva, sem copiar arquivos de outra worktree, exibir valores, passá-los como argumentos ou versioná-los. Confirmar a regra de exclusão do Git antes de preencher. Usar processo PowerShell dedicado sem variáveis de outra worktree, pois variáveis já exportadas podem prevalecer sobre o dotenv. Manter SMTP sem configuração real e considerar perfil de navegador separado para sessões locais.

    DB_HOST=localhost
    DB_PORT=5432
    DB_NAME=valida_estoque_agente
    DB_USER=valida_agente_000777
    DB_PASSWORD=
    SECRET_KEY=
    PORT=5001
    APP_BASE_URL=http://127.0.0.1:5001
    COOKIE_SECURE=0

**Isolamento.** Worktrees, venvs e .env separados isolam arquivos e processos. O único banco permitido, valida_estoque_agente no PostgreSQL local porta 5432, é um recurso possivelmente compartilhado, assim como a porta 5001. Enquanto a exclusividade for desconhecida, usar análise estática e fixtures em memória sem PostgreSQL. Para integração, reservar com o responsável uma janela exclusiva, confirmar que aplicações, testes e demais clientes da outra worktree estão parados e impedir uso simultâneo. Usar estabelecimentos fictícios exclusivos por execução e as conexões do db.py, que valida parâmetros e identidade. Se a janela não puder ser garantida, adiar os testes que gravam no banco.

Uma janela resolve concorrência de uso durante os testes. Uma mudança de schema persiste após a janela e pode afetar a outra worktree na retomada. Antes de qualquer DDL, o responsável deve aprovar permanência e compatibilidade com a outra worktree ou uma estratégia aprovada de reversão e verificação, além da própria migração. Se for necessário isolamento simultâneo permanente, escalar a decisão ao responsável. A autorização vigente não contempla um segundo banco, esquema alternativo para contornar as proteções, outra conta ou configuração de conexão fora do db.py.

Somente após aprovação pontual e confirmação de isolamento, o diagnóstico previsto é:

    .\venv\Scripts\python.exe valida_mais\valida_mais\_try_db.py

Para inspeção de estrutura, se autorizada e pertinente, usar manage.py inspect. Para iniciar a aplicação local em janela aprovada, usar .\venv\Scripts\python.exe run.py e confirmar a identidade pelo /api/db-check após login se aplicável. Divergência interrompe a execução. O schema.sql permanece referência e manage.py init está desativado.

## 4. Modelo lógico proposto

Os nomes abaixo servem à discussão do desenho. A criação de migrações, tabelas, colunas, restrições e índices exige autorização específica.

| Entidade | Campos e invariantes |
|---|---|
| Preço-base atual | Um registro por produto do estabelecimento, valor monetário decimal não negativo, versão, ator e instante da alteração. Produto sem preço permanece consultável. A primeira venda exige preço explicitamente cadastrado. |
| Desconto | Produto e estabelecimento, tipo percentual ou fixo, valor decimal, início/fim, situação e versão. Validar limites e ausência de sobreposição na gravação. Alteração, encerramento e cancelamento geram histórico. |
| Venda | ID, estabelecimento, autor, instante efetivo, total e situação derivada dos estornos. Arquivar valores efetivos confirmados. |
| Item de venda | Venda, produto, quantidade inteira, referências e cópias de preço-base, desconto aplicado, valor do desconto, preço efetivo unitário e total. Nome e identificadores úteis à consulta histórica ficam registrados no momento da venda. |
| Alocação de item | Item, lote, quantidade positiva, número e validade do lote no momento da venda. Soma alocada igual à quantidade do item. Permite dividir um item entre lotes sem dividir sua política de desconto. |
| Estorno e alocações estornadas | Evento ligado à venda, usuário responsável, data/hora e motivo. Cada linha referencia a alocação original, quantidade estornada, valor original proporcional às unidades, quantidade efetivamente reposta e informação de devolução/condição. Acumulado estornado por alocação limitado ao vendido e estoque reposto limitado ao devolvido e estornado. |
| Idempotência | Registro único por estabelecimento, tipo e chave, com impressão da solicitação normalizada, ID do resultado e resposta original de sucesso (status e corpo). Venda e estorno são tipos distintos. |
| Histórico | Eventos anexados com estabelecimento, ator, data/hora, ação, entidade e valores anteriores/novos quando aplicáveis. Preço/promoção registram mudanças. Venda/estorno mantêm trilhas próprias vinculadas à operação. Sem exclusão em cascata do histórico comercial quando um objeto operacional puder ser removido. |

Usar decimal finito em Python/PostgreSQL, escala monetária de dois decimais e precisão compatível com totais e limites aprovados. Serializar dinheiro no JSON como texto decimal. Aplicar CHECKs para valores e quantidades de cada linha, unicidade, referências com restrição de exclusão e verificações transacionais para regras entre linhas. Manter coerência produto/estabelecimento/lote por chaves consistentes quando a estrutura existente permitir e pelas consultas de propriedade no backend. Uma FK restritiva entre alocação e lote protege lotes vendidos mesmo após estorno integral. A API de exclusão deve reconhecer vendas e informar conflito de negócio, mantendo também a proteção atual de baixas. Propor índices para consulta por estabelecimento e instante, filtros por produto/lote e busca de promoção por produto e vigência, confirmando necessidade conforme as consultas.

## 5. Transações e concorrência

1. **Preço e promoção.** Aplicar sessão, autorização, CSRF e propriedade. Bloquear o produto durante a validação de preço e vigência, repetir a verificação no servidor e confirmar mudança e evento de auditoria juntos. A venda consulta a política de preço sob o mesmo bloqueio de produto, para evitar confirmar uma cotação já alterada. Exibir a nova cotação e pedir confirmação quando preço ou promoção mudar.
2. **Venda.** Normalizar o pedido, validar estrutura, autenticação, papel e escopo, reservar a chave idempotente, bloquear os produtos em ordem de ID e os lotes em ordem de ID no mesmo nível adotado na baixa (FOR UPDATE OF l). Após obter os bloqueios, fixar o instante e a data comercial de São Paulo, validar preços, vigência, propriedade, validade e saldo agregado por lote, inclusive se o lote vier repetido. Gravar venda, itens, alocações, histórico e reduções de saldo na mesma transação. Retornar sucesso após o commit.
3. **Estorno.** Autorizar o responsável e bloquear primeiro o registro da venda; serializar estornos e calcular os limites acumulados por alocação. Bloquear os lotes afetados em ordem de ID, validar condição, data corrente e origem, aplicar reposição elegível sem exceder o saldo inicial, gravar o estorno, o histórico e o resultado idempotente na mesma transação. Uma devolução inelegível não volta ao saldo vendável. Se o pedido solicitar uma reposição inelegível, rejeitar a confirmação e permitir que o responsável revise o estorno sem reposição.
4. **Reenvios.** Usar restrição única e reserva transacional antes dos bloqueios de negócio. O segundo pedido aguarda o desfecho da transação que reservou a chave. Após commit, revalidar acesso e comparar a impressão do conteúdo normalizado, incluindo lotes, quantidades, preços/cotação confirmados quando aplicável, e dados do estorno. Retornar o resultado original para equivalência e 409 para divergência. Uma tentativa que falha antes do commit libera a reserva com o rollback. Chave nova representa nova ação confirmada. Repetir o pedido após timeout usa a mesma chave.
5. **Rollback e ordem de locks.** Usar transações centralizadas em db.py, SQL parametrizado e exceções que saiam do contexto antes de mapear falhas após escrita para HTTP. Um return normal dentro de get_cursor(commit=True) pode confirmar escritas anteriores. Revalidar com locks saldo, validade e estado do produto. Manter a ordem chave → venda, quando houver → produtos, quando necessários → lotes, e auditar demais rotas quanto à ausência de aquisição inversa. Se houver impasse ou timeout de lock, reverter tudo e devolver falha recuperável com orientação para reenvio da mesma chave. Conservar o isolamento atual e testar concorrência efetiva. A baixa atual usa o mesmo lock de lote, portanto compete pelo saldo mesmo enquanto sua política de idempotência permanece legada.

## 6. Dependências mínimas e inconsistências legadas

- **Fase 2:** a sessão existe, mas o esquema atual não identifica explicitamente o responsável. Usar o usuário e o estabelecimento já carregados no Flask. Proposta: acrescentar a atribuição explícita de perfil ao modelo existente, com compatibilidade para contas atuais, identificação validada pelo responsável e autorização do backend em cada rota nova. Sem papel confirmado, preservar as jornadas correntes e bloquear ações comerciais até a atribuição. O desenho de atribuição para estabelecimentos novos também requer aprovação. A introdução de funcionários exige fechar o acesso deles ao PUT/DELETE legado de lote, que hoje verifica propriedade, mas não papel. A interface e a auditoria completas do RF-13 podem seguir como entrega própria. Gestão de categorias, convite completo, política de login e revogação de sessões seguem fora desta preparação.
- **Duplicatas (DP-05):** código de barras pode apontar para registros legados distintos dentro do estabelecimento. Preço, desconto e venda devem usar IDs de produto e lote. Busca pelo código ambíguo mostra os registros discrimináveis e exige escolha explícita. Sem elementos que permitam distinção segura, impedir a seleção automática e solicitar conferência operacional. Preservar zeros à esquerda e o tratamento atual nas entradas. Qualquer unicidade nova ou saneamento requer decisão e aprovação próprias.
- **Saldo, lotes e valores históricos:** lote zerado pode continuar no histórico, mas não é elegível para vender até ter saldo válido. Antes de migrar, inspecionar as restrições realmente instaladas e caracterizar divergências de saldo ou vínculos no banco autorizado, se aprovado. Não reconciliar registros automaticamente. Preços ausentes começam sem preço, sem inferência a partir do custo de entrada. Revalidar a exclusão de lote após vendas ou estornos.

## 7. Rotas, interfaces e arquivos previstos

| Etapa | Rotas Flask propostas | Navegação e comportamento |
|---|---|---|
| 3.1, RF-16 | GET /promocoes para o responsável. GET e PUT /api/produtos/<id>/preco, GET e POST /api/produtos/<id>/descontos, PATCH /api/descontos/<id> para edição/encerramento. | Inventário → produto → consulta de preço. Responsável abre Promoções para criar/editar preço, tipo, valor e período, com prévia e erros vinculados aos campos. Funcionário vê somente a consulta permitida de preço e promoção aplicável. A lista administrativa de promoções e o histórico de alterações ficam restritos ao responsável. |
| 3.2, RF-15 | GET /vendas/nova, GET /api/produtos/<id>/lotes-vendaveis, POST /api/vendas e POST /api/vendas/<id>/estornos. | Nova venda → busca por produto/código → sugestão FEFO → distribuição e confirmação dos lotes → conferência de quantidade e preço → comprovante de registro. Em detalhe autorizado, responsável informa motivo, quantidade e devolução, revisa efeito e confirma estorno. |
| 3.3, RF-17 | GET /vendas e GET /api/vendas com filtros, GET /api/vendas/<id> e GET /api/receita-diaria, restrita ao responsável. | Vendas → histórico operacional por data/produto/lote → detalhes. Responsável também vê indicadores com vendas, estornos, receita registrada e estado vazio. |

Preservar os contratos de /api/produtos, /api/lotes e /api/catalogo. Derivar estabelecimento e ator da sessão. Usar 401 para ausência de sessão, 403 para perfil sem permissão, 404 para recurso ausente ou de outro estabelecimento, 400 para entrada inválida, 409 para conflitos de saldo/cotação/estado/chave e falha de disponibilidade compatível com o contrato existente. Usar rótulos, foco visível, navegação por teclado, mensagens acessíveis e texto que identifique validade e erros. Preservar dados de formulário, separar gravação de recarga e evitar confirmação duplicada pela interface e pelo backend.

**Arquivos previstos após aprovação.** app.py para rotas e autorização, templates novos de promoções, venda e histórico e links nos templates existentes, static/app.js e static/style_2.css no recorte comercial, testes em tests/ e documentação PRD/README conforme as decisões e evidências aprovadas. Persistência e migrações versionadas serão delineadas após autorização estrutural. Reutilizar db.py como ponto de acesso, com eventual extensão de escopo transacional avaliada se necessária. O schema.sql não será usado como instalador. A fase 4 pode requerer código e persistência de eventos/entregas próprios após definição técnica.

## 8. Aceitação e estratégia de testes

| Cenário | Resultado esperado |
|---|---|
| Preço, desconto e vigência | Aceitar os dois tipos dentro dos limites aprovados, validar centavos, sobreposição, limites de horário e preço ausente. Rejeitar edição não autorizada, promoção incompatível e cotação desatualizada. |
| Venda válida e falta de saldo | Fazer venda parcial ou total com lote único ou múltiplos. Com saldo insuficiente em qualquer lote, lote inválido ou falha entre escritas, reverter venda, estoque, histórico e chave. |
| Saldo e vencimento | Hoje, amanhã e ontem sob relógio controlado de São Paulo. Excluir vencidos da sugestão e bloquear a venda também por API. Verificar a apresentação da sugestão FEFO e a confirmação explícita do lote efetivo. |
| Concorrência | Usar requisições e conexões PostgreSQL independentes, com barreiras que assegurem disputa pelo mesmo saldo. Verificar venda × venda, venda × baixa, estorno × estorno, venda × alteração de preço e exclusão de lote × venda. Quando a soma ultrapassar o saldo, somente operações válidas confirmam. Conferir saldo, registros, estornos e ausência de duplicação após o desfecho. |
| Isolamento e papéis | Acesso direto por IDs, histórico, filtros, preço e estorno entre dois estabelecimentos fictícios. Verificar sessão, CSRF, permissões do funcionário, privacidade de indicadores e reutilização de chave entre estabelecimentos/tipos autorizados. |
| Idempotência | Concorrer com chave igual e conteúdo idêntico ou divergente. Conferir mesma resposta para o reenvio idêntico, 409 no divergente, recuperação após rollback ou resposta perdida e uma única movimentação confirmada. Caracterizar o legado da baixa sem mascarar sua diferença. |
| Receita e estorno | Alterar preço/desconto após venda e conferir que os totais antigos permanecem. Testar estornos parciais e totais, devolução apta/inapta, ausência de devolução, lote já vencido, valor original por unidade, limite acumulado e estorno entre dias. Conferir filtros por data/produto/lote, virada de dia local, estado vazio e exclusão de perdas da receita. |
| Regressão e interface | Preservar cadastro, login, recuperação bloqueada para SMTP real, entrada, catálogo, filtros, painel, baixa e histórico. Verificar confirmação, foco, teclado, responsividade e feedback em preview com fixtures locais e sem serviços externos. |

Manter a suíte atual com dados fictícios e rollback. Para concorrência, preparar um conjunto mínimo dedicado com marcador exclusivo por execução. Parte dos cenários pode exercitar locks com transações revertidas. Onde a visibilidade após commit e o replay exigirem persistência real, aprovar antes a estratégia de dados confirmados, as verificações em conexões independentes e a destinação dos registros ao final. Evitar limpeza ampla. Se uma remoção pontual for indispensável, requer decisão e autorização específica conforme o AGENTS. A fase 3.0 não executou testes.

## 9. Entregas incrementais e próximos pontos de decisão

| Etapa | Escopo proposto |
|---|---|
| 3.1 | Fechar autorização mínima e DP-10. Entregar preço-base, promoções, regras de vigência, interface e testes autorizados. |
| 3.2 | Fechar DP-02 e DP-12. Entregar seleção de lotes, venda atômica, concorrência, reenvios e estornos. Integrar proteção de histórico de lotes vendidos. |
| 3.3 | Entregar histórico operacional, filtros, totais diários e indicadores restritos, com regressão do inventário e painel. |
| 4 | Fechar DP-06 sobre frequência, horário, agrupamento, destinatários, consentimento, vencidos e provedores. Entregar primeiro notificações internas persistentes para o horizonte de 15 dias, com identidade de evento, disparo periódico, reprocessamento e recuperação. Depois, controlar tentativas e simular e-mail e WhatsApp. |
| 5 | Avaliar de forma opcional perecíveis sob DP-08 e escala, paginação, CSS e arquitetura sob DP-11. Usar medições e evidência de uso antes de propor mudanças. |

**Aprovações pendentes.** Para iniciar 3.1, aprovar o recorte de DP-01 e a identificação do responsável, a política de preço/desconto de DP-10 e o desenho técnico mínimo. Para 3.2/3.3, confirmar as regras propostas de estorno, reposição, receita e idempotência, inclusive a fronteira com a baixa legada. DP-05, DP-06, DP-08 e DP-11 seguem para quando suas entregas dependerem deles.

**Autorizações operacionais.** Preparação com instalação de dependências, diagnóstico, testes de integração, testes de navegador e preview pedem aprovação pontual (nível amarelo). Identificar nível, finalidade, comando, recursos, gravações/comunicação e mudanças pertinentes nos scripts. Criação ou execução de migração, alteração de estrutura ou de autorização, mudanças administrativas e eventual limpeza destrutiva pedem autorização explícita, em nível vermelho quando previsto no AGENTS. A preparação e os testes dependentes de PostgreSQL aguardam janela de exclusividade. Nenhuma alteração na worktree de segurança, commit, merge, push ou mensagem externa integra esta entrega.

**Estado da fase 3.0.** Planejamento entregue. O início da fase 3.1 aguarda aprovação do responsável.

## 10. Fase 3.1 — código entregue, validação operacional pendente

**Decisões aprovadas nas etapas A/B e complementos.** DP-01 valendo para o recorte comercial. Contas antigas mantêm login e consultas com perfil indefinido até atribuição explícita. Novos estabelecimentos recebem a conta responsável na mesma transação. A gestão de funcionários fica fora desta fase. DP-10 adota preço unitário positivo em BRL, desconto fixo por unidade ou percentual, limite de R$ 0,01 no preço promocional e arredondamento ROUND_HALF_UP do desconto unitário ao centavo. A vigência usa [início, fim) e horário de São Paulo. É possível iniciar imediatamente ou agendar. O inventário conserva produtos sem preço.

**Implementação.** A página /promocoes usa formulários HTML e CSRF da aplicação. O responsável cadastra preço, cria promoções e encerra ou cancela sem perder o período original. A página distingue programadas, ativas, expiradas, encerradas antecipadamente e canceladas. Os registros guardam os atores e instantes de criação e encerramento. Preço e desconto são exibidos no inventário junto ao produto. O contrato de /api/catalogo ganha preço-base e promocional como texto decimal ou nulos. Foram mantidos os contratos de lotes e baixas. O backend também restringe PUT/DELETE de lote ao responsável; a interface e a auditoria próprias de RF-13 continuam fora do recorte. O controle de sessão e CSRF existente é reaproveitado.

**Arquivos.** Backend em [app.py](../valida_mais/valida_mais/app.py) e [precos.py](../valida_mais/valida_mais/precos.py). Interface em [promocoes.html](../valida_mais/templates/promocoes.html), templates de inventário e painel, app.js e style_2.css. Testes em test_precos_unit.py, test_mvp.py, check_concorrencia_precos.py, preview_pages.py e check_contrast.cjs, todos em tests/.

**Migração pendente.** O SQL final está em [01_precos_descontos.sql](../valida_mais/valida_mais/sql/01_precos_descontos.sql). As três novas FKs usam BIGINT, o mesmo tipo das chaves de produtos e usuários no schema versionado. O SQL é aditivo e requer uma única aplicação via db.py, com get_cursor(commit=True), janela exclusiva, identidade e permissões de DDL confirmadas previamente. O arquivo limita o tempo de espera por locks e por instrução. Os handlers comerciais serializam a escrita pela linha do produto e verificam as regras após o lock. Confirmar o isolamento READ COMMITTED na inspeção antes da execução da integração. Uma falha reverte a transação inteira. Após commit, reverter a versão da aplicação é a primeira opção de recuperação; retirar tabelas/colunas ou dados pede revisão e autorização específica. A aplicação comercial depende do schema novo. A versão anterior pode operar no schema aditivo, mas seus endpoints de lotes não aplicam os perfis novos; a reabertura da outra worktree com acesso ao banco compartilhado requer decisão de compatibilidade.

**Atribuição de perfis existentes, para execução futura.** O responsável pelo ambiente confirma, com registro de cadastro confiável ou designação formal, o estabelecimento, a conta e o perfil de cada pessoa. Uma conta sem origem verificável fica indefinida. Em janela confirmada e após autorização específica, revisar a lista localmente, conferir a identidade via db.py e executar atualização parametrizada na transação. Usar predicado por id de usuário, id de estabelecimento, conta ativa e perfil ainda nulo, com RETURNING id. Divergência ou quantidade de linhas inesperada deve abortar o lote. Conferir a lista aprovada e o total na mesma transação antes do commit e registrar o ato no registro administrativo autorizado, sem segredos. Nenhuma conta existente foi alterada nesta etapa.

**Ambiente.** O launcher py não localizou o Python instalado. O venv comercial foi criado com python -m venv venv (Python 3.13). pip install -r requirements.txt e npm.cmd ci concluíram após nova tentativa autorizada fora do sandbox por falha de DNS. O .env local foi preparado com senha e chave de sessão vazias. Git ignora .env, .session-secret, venv e node_modules. O responsável ainda precisa preencher as credenciais localmente e confirmar a janela exclusiva. Nenhuma conexão ao PostgreSQL foi aberta.

**Testes.**
- Executado: .\venv\Scripts\python.exe -B tests/test_precos_unit.py -v, 4 de 4 aprovados. Cobertura de valores inválidos, cálculo, arredondamento, vigência e estados. Verificações de sintaxe Python/JavaScript e smoke Flask/Jinja com cursor em memória também passaram. O smoke confirmou a renderização da tela de promoção e a rejeição de mutação sem CSRF.
- Preparado: .\venv\Scripts\python.exe -B tests/test_mvp.py, para o banco autorizado com registros fictícios e rollback. Exercita regras persistidas, isolamento, CSRF, permissões, fronteiras de vigência, cancelamento e regressões do MVP. Sequências podem avançar.
- Preparado: .\venv\Scripts\python.exe -B tests/check_concorrencia_precos.py --estabelecimento ID --produto ID --usuario ID. Usa duas conexões reais pelo db.py, produto fictício identificado, contenção nos dois sentidos e rollback nas duas transações. Requer fixture aprovada e previamente provisionada. A configuração da fixture e a execução dependem de autorização específica.
- Preparado: node tests/check_contrast.cjs --promocoes para teclado, foco, erro, contraste e larguras de tela. node tests/check_operations.cjs, node tests/check_baixa.cjs e node tests/check_stock.cjs são as regressões de navegador propostas. Usam preview local e fixtures em memória, sem PostgreSQL ou comunicação externa nos fluxos revisados.
- Integração e navegador ainda sem execução autorizada. Nenhuma conformidade WCAG foi certificada por esta entrega.

**Revisão.** Os formulários usam a proteção CSRF existente. A revisão confirmou filtros de propriedade, reaproveitamento do lock por produto e preservação do contrato de entradas e baixas. O conflito entre períodos usa o intervalo efetivo, incluindo encerramento antecipado e cancelamento. A validação de constraints, contenção e interface no Edge depende dos testes operacionais.

**Próximos passos.** Autorizar a aplicação do SQL final no banco do agente e os testes operacionais indicados, após confirmar credenciais locais, janela e decisão de compatibilidade. Revisar a interface no Edge e testar os fluxos comerciais antes de liberar a etapa. Para a fase 3.2, fechar DP-02 e DP-12, validar como a venda guardará os valores efetivos e planejar a disputa de saldo com a baixa já existente. A fase 3.2 requer aprovação.

## 11. Validação operacional da fase 3.1

**Situação.** Revisão estática concluída. A confirmação do preenchimento local do .env e da janela exclusiva ainda é necessária para conferir o ambiente e abrir a conexão autorizada. Nenhuma inspeção do PostgreSQL ou execução de testes foi feita nesta revisão.

**Pré-verificação sem segredos.** Depois da confirmação, conferir Python, dependências e Playwright com a versão do venv, pip check e npm ls playwright. Rodar _try_db.py e manage.py inspect via db.py. Complementar com consulta de metadados em transação somente leitura para confirmar endereço e porta reais do servidor, versão do PostgreSQL, schema efetivo, isolamento READ COMMITTED, tipos, chaves, constraints, índices e propriedade dos objetos. Conferir se os nomes novos já existem e se a sessão resolve produtos e usuarios para public. Comparar com o schema de referência e interromper diante de desvio relevante. Emitir apenas identidade não secreta e metadados previstos. Em falhas, registrar classe e código SQLSTATE quando disponível, sem imprimir .env, DSN, senha ou detalhes do driver.

**SQL candidato à aplicação.** [01_precos_descontos.sql](../valida_mais/valida_mais/sql/01_precos_descontos.sql), SHA-256 13b87dc56d79e3f9b8d0e1862b6034e3139954957a01ca7819a93f02e6af1887. No schema versionado, as FKs usam BIGINT e referenciam as chaves BIGINT de produtos e usuarios. A estrutura instalada e a ausência de mudanças inesperadas seguem sem verificação. A presença de algum objeto novo já instalado exige conciliação antes de aplicar o arquivo.

**Numeração e integração futura.** O usuário informou a existência de 01_auth_security.sql em ambiente-agente. No snapshot Git consultado dessa branch só constava 00_create_database.sql no diretório SQL, portanto o conteúdo e as dependências do arquivo de segurança continuam por revisar. Os nomes relatados são distintos e compartilham o ordinal 01. Antes de aplicar ambos, definir uma ordem explícita em função das dependências e identificar cada migração pelo nome completo e SHA-256. Se nenhuma tiver sido aplicada, pode-se reservar 01 para segurança e 02 para preços se a revisão confirmar essa ordem. Se a comercial já estiver aplicada quando ocorrer a futura integração, registrar a correspondência entre identificadores e a ordem real, sem reaplicar por efeito de uma renomeação. Não há mudança de nome nesta revisão.

**Fonte única de autorização.** A futura integração deve revisar o schema e as permissões introduzidas pela migração de segurança, mapear os perfis comerciais por usuário e estabelecimento verificados e usar a política de autorização resultante em todos os endpoints. Sem prova ou com divergência, manter a conta sem concessão comercial até revisão. Fazer a troca da fonte autoritativa no mesmo corte de implantação, evitando permissões somadas e fallback que promova contas indefinidas. A versão anterior pode manter mutações de lote sem checar perfil e cadastrar contas sem preenchê-lo. As FKs de descontos também podem restringir futuras exclusões físicas de usuários ou produtos com histórico. Reabrir a versão anterior sobre o banco compartilhado requer verificação dessa compatibilidade de aplicação e decisão do responsável.

**Backup, aplicação e recuperação.** Antes do DDL, o responsável deve confirmar um ponto de recuperação do banco autorizado obtido pela rotina de backup já autorizada e documentar a cobertura e o procedimento de restauração. A aplicação exige aprovação específica. Em janela exclusiva, validar de novo a identidade via db.py e aplicar o arquivo inteiro em um único get_cursor(commit=True), resolvendo o schema public verificado, com os limites locais do próprio SQL. Conferir tipos e restrições resultantes na mesma transação antes do commit. Qualquer falha provoca rollback, inclusive de DDL. Após commit, preservar o schema aditivo enquanto se avalia recuperação. Retomar uma versão anterior exige a checagem de permissões acima. Restauração integral ou retirada de objetos/dados exige aprovação separada e análise dos dados gravados desde o ponto de recuperação.

**Atribuição explícita.** Usar a lista de contas comprovadas do procedimento da seção 10. Conferir usuário, estabelecimento, situação ativa e perfil ainda indefinido. Após autorização específica, atualizar por parâmetros e exigir exatamente uma linha para cada par aprovado. Divergência aborta a transação. Contas sem confirmação mantêm o perfil indefinido e o acesso de consulta.

**Testes, efeitos e limpeza.**
- Integração (aprovação pontual) — .\venv\Scripts\python.exe -B tests/test_mvp.py. Usa uma transação externa e savepoints, com rollback dos registros fictícios. A suíte tem identificadores fixos, cuja disponibilidade deve ser conferida antes. Interromper em colisão e preservar dados preexistentes. As sequências podem avançar.
- Contenção (aprovação pontual) — .\venv\Scripts\python.exe -B tests/check_concorrencia_precos.py --estabelecimento ID --produto ID --usuario ID. Requer uma fixture fictícia já confirmada e visível às duas sessões, sem promoções. O teste atual usa rollback independente de cada conexão e confere preço original e ausência de descontos no final. Pode avançar sequências. Demonstra contenção, liberação e rollback, com verificação posterior. A criação ou remoção da fixture fica sujeita a aprovação própria.
- Observação de commit — o teste atual não demonstra que o concorrente revalida a regra depois de um commit do primeiro escritor. Se essa evidência for exigida, escrever e aprovar um cenário separado com fixture dedicada, IDs registrados, alterações persistidas limitadas ao cenário e destino previamente combinado. Um rollback em outra conexão não remove dados confirmados. Limpeza, se autorizada, será transacional por IDs e ordem de FKs, com conferência de resíduo. Sequências não serão reiniciadas.
- Navegador (aprovação pontual) — node tests/check_contrast.cjs --promocoes. Usa Edge, preview local e fixtures em memória. Verifica teclado, foco, erro, contraste e refluxo. O preview importa app.py, que pode criar .session-secret se não houver segredo disponível. Prover chave efêmera de teste somente no processo para evitar essa gravação. Sem PostgreSQL. As demais regressões opcionais foram listadas na seção 10.

**Limites desta revisão.** Nenhuma migração, atribuição de perfil ou teste foi executado. A estrutura instalada segue pendente de diagnóstico confirmado. A fase 3.2 está fora deste recorte.

## 12. Resolução dos bloqueadores da fase 3.1

### Validação de navegador concluída

No Edge, o painel respondeu 200 e a fixture de responsável navegou para /promocoes sem redirecionamento. O DOM tinha um controle #produto e a árvore de acessibilidade o expunha como combobox “Produto”. O texto do label HTML incluía as opções aninhadas. Por isso, o getByLabel exato não encontrou o controle, apesar de o nome acessível estar correto. O teste agora usa getByRole com papel e nome acessível exatos, aguarda a rota com o produto selecionado após Enter e restringe o tráfego do modo de promoções ao preview local. O timeout, as verificações e o design foram preservados.

O comando `node tests/check_contrast.cjs --promocoes` passou com fixtures em memória, com o acesso ao PostgreSQL bloqueado no processo. Tab, seta e Enter verificaram a seleção e abertura do produto. O teste também verificou o acionamento por Enter da opção de encerramento, o foco visível no seletor e o foco no campo inválido. A página de promoções apresentou 26 textos por largura, contraste mínimo 5,77:1 e nenhum transbordamento horizontal em 1366, 390 e 320 px. No inventário, os seis textos de preço medidos tiveram contraste mínimo 10,19:1. A fixture de funcionário exibiu preço e validade, com o link administrativo oculto. Os resultados se limitam às verificações executadas no Edge.

A revisão após a correção confirmou que o teste mantém a verificação do nome acessível, exige a navegação pelo teclado e mede contraste e refluxo nas larguras previstas. O DDL não foi modificado. Nenhuma operação administrativa ou acesso ao banco foi executado nesta etapa.

### Compatibilidade com o banco já inspecionado

- A chave instalada `public.produtos.id` é `INTEGER`. A FK proposta usa `BIGINT` e referencia uma PK B-tree. O PostgreSQL 18 procura um operador de igualdade entre os dois tipos na família do índice da PK. A família padrão `integer_ops` inclui igualdade entre `int4` e `int8`. A diferença por si só não exige alteração da FK ou dos tipos instalados. O procedimento abaixo confirma a família efetivamente usada pela PK antes do DDL. [Implementação das FKs](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/backend/commands/tablecmds.c) · [Operadores B-tree](https://raw.githubusercontent.com/postgres/postgres/REL_18_STABLE/src/include/catalog/pg_amop.dat)
- `usuarios.id` e as referências aos atores da promoção usam `BIGINT`. Os tipos legados de `lotes.id`, `lotes.produto_id` e `lotes.custo_unitario` ficam fora do DDL comercial. As ações `NO ACTION` instaladas em `lotes.produto_id` e `produtos.estabelecimento_id` diferem das declarações de criação do schema versionado e permanecem inalteradas. O DDL novo não depende da exclusão dessas linhas. As novas FKs `RESTRICT` preservam o histórico e bloqueiam futuras exclusões físicas de produtos ou atores referenciados por promoções.
- O SQL de 3.1 permanece [inalterado](../valida_mais/valida_mais/sql/01_precos_descontos.sql). Os bloqueadores comprovados são os privilégios de DDL da conta dedicada e a falta de confirmação de um backup recuperável. A conta da aplicação continua com papel exclusivamente operacional.

### Procedimento administrativo manual para o responsável

O responsável utiliza a conexão administrativa já autorizada, em janela exclusiva, com autorização específica para aplicar a migração. O procedimento preserva a conta da aplicação, os proprietários existentes e as permissões de outros bancos.

**1. Confirmar destino.** No DBeaver, abrir um editor SQL associado a `valida_estoque_agente` em `[::1]:5432`. Conferir o resultado antes de usar a função de backup. O usuário deve ser o operador autorizado, diferente da conta da aplicação.

```sql
SELECT current_database() AS banco, current_user AS operador,
       host(inet_server_addr()) AS servidor, inet_server_port() AS porta;
```

**2. Gerar e verificar o backup.** No DBeaver, usar **Tools → Backup**, escolher o banco confirmado, selecionar o backup completo e o formato **Custom**, sem filtros de tabela ou de schema. Usar cliente PostgreSQL 18 e guardar o arquivo em pasta local restrita, fora do repositório. O equivalente em PowerShell é o bloco abaixo. Os comandos de verificação leem o arquivo local. O dump pode conter dados e hashes de senha, portanto seu conteúdo deve permanecer restrito. [Backup no DBeaver](https://dbeaver.com/docs/dbeaver/Backup-Restore/) · [Backup lógico no PostgreSQL](https://www.postgresql.org/docs/18/backup-dump.html)

```powershell
$operador = Read-Host 'Usuário PostgreSQL autorizado'
$pastaPrivada = Read-Host 'Pasta local restrita já criada para o backup'
if (-not (Test-Path -LiteralPath $pastaPrivada -PathType Container)) { throw 'Pasta de backup indisponível' }
$arquivo = Join-Path $pastaPrivada ("valida_estoque_agente_pre_3_1_{0}.dump" -f (Get-Date -Format 'yyyyMMdd_HHmmss'))
if (Test-Path -LiteralPath $arquivo) { throw 'Arquivo de destino já existe' }
pg_dump --host=::1 --port=5432 --dbname=valida_estoque_agente --username="$operador" --password --format=custom --lock-wait-timeout=5s --file="$arquivo"
if ($LASTEXITCODE -ne 0) { throw 'Backup não concluído' }
pg_restore --list "$arquivo"
if ($LASTEXITCODE -ne 0) { throw 'Catálogo do arquivo ilegível' }
pg_restore --exit-on-error --file=NUL "$arquivo"
if ($LASTEXITCODE -ne 0) { throw 'Arquivo incompleto ou ilegível' }
Get-FileHash -Algorithm SHA256 -LiteralPath $arquivo
```

Conferir cabeçalho e entradas do catálogo para o banco e as tabelas esperadas, e registrar data, arquivo e hash separadamente. O backup lógico tem custo de leitura, pode aguardar locks e representa o estado no momento do dump. O catálogo, a leitura integral e o hash não comprovam restauração. Confirmar recuperação por ensaio em destino vazio e isolado, explicitamente autorizado e provisionado pelo responsável. Para o ensaio, o comando é `pg_restore --host="$hostEnsaio" --port="$portaEnsaio" --dbname="$bancoEnsaio" --username="$operador" --password --single-transaction --exit-on-error "$arquivo"`. Preencher as três variáveis do ensaio com o destino previamente aprovado e conferir a identidade no DBeaver. Interromper se algum parâmetro estiver vazio, se o destino for o banco de uso ou se a restauração puder atingir qualquer banco protegido. Validar tabelas, constraints e contagens agregadas após restaurar. Manter donos/ACLs no dump e prever os papéis existentes no destino. O ensaio grava no destino aprovado. Uma recuperação do banco de uso, se necessária após o commit, é uma decisão separada, pois um dump anterior não contém as gravações posteriores. [Opções e transação do pg_restore](https://www.postgresql.org/docs/18/app-pgrestore.html)

**3. Aplicar em transação.** Com o backup verificado e a estratégia de recuperação aprovada, usar o mesmo editor/conexão no DBeaver em modo de commit manual. Executar os blocos em ordem, sem confirmação automática ao fim do script. Se for necessário iniciar a transação explicitamente, executar `BEGIN;` uma vez. A checagem abaixo exige o banco, endpoint e família de operadores esperados. Não reaplicar se os objetos comerciais já existirem.

```sql
SET LOCAL search_path TO public;

DO $$
BEGIN
    IF current_database() <> 'valida_estoque_agente'
       OR host(inet_server_addr()) IS DISTINCT FROM '::1'
       OR inet_server_port() IS DISTINCT FROM 5432
       OR current_user = 'valida_agente_000777' THEN
        RAISE EXCEPTION 'Banco, endereço, porta ou operador incorreto';
    END IF;

    IF to_regclass('public.descontos_produto') IS NOT NULL
       OR EXISTS (
          SELECT 1 FROM information_schema.columns
          WHERE table_schema = 'public' AND
                (table_name, column_name) IN
                    (('produtos', 'preco_base'), ('usuarios', 'perfil_comercial'))
       ) THEN
        RAISE EXCEPTION 'Estrutura comercial existente ou parcialmente aplicada';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_index i
        JOIN pg_opclass oc ON oc.oid = i.indclass[0]
        JOIN pg_amop op ON op.amopfamily = oc.opcfamily
        WHERE i.indrelid = 'public.produtos'::regclass
          AND i.indisprimary AND i.indisvalid AND i.indnkeyatts = 1
          AND oc.opcintype = 'integer'::regtype
          AND op.amopmethod = (SELECT oid FROM pg_am WHERE amname = 'btree')
          AND op.amopstrategy = 3
          AND op.amoplefttype = 'integer'::regtype
          AND op.amoprighttype = 'bigint'::regtype
    ) THEN
        RAISE EXCEPTION 'Revisar compatibilidade da PK de produtos com a FK comercial';
    END IF;
END $$;
```

Na mesma transação, executar o conteúdo completo de [01_precos_descontos.sql](../valida_mais/valida_mais/sql/01_precos_descontos.sql). O arquivo limita a espera por lock a 5 s e a duração de cada instrução a 30 s. `ALTER TABLE` bloqueia operações concorrentes nas tabelas afetadas durante a transação. Manter a janela exclusiva e usar `ROLLBACK;` em erro, timeout ou divergência.

**4. Conferir os objetos e conceder os privilégios operacionais.** Confirmar objeto, tipos, índice e FKs antes de encerrar a transação.

```sql
SELECT table_name, column_name, data_type, numeric_precision, numeric_scale, is_identity
FROM information_schema.columns
WHERE table_schema = 'public'
  AND (table_name = 'descontos_produto'
       OR (table_name, column_name) IN
          (('produtos', 'preco_base'), ('usuarios', 'perfil_comercial')))
ORDER BY table_name, ordinal_position;

SELECT conname, pg_get_constraintdef(oid), convalidated
FROM pg_constraint
WHERE conrelid = 'public.descontos_produto'::regclass
   OR (conrelid = 'public.produtos'::regclass AND conname = 'produtos_preco_base_valido')
   OR (conrelid = 'public.usuarios'::regclass AND conname = 'usuarios_perfil_comercial_valido')
ORDER BY conname;

SELECT to_regclass('public.descontos_produto_vigencia_idx') AS indice;
```

Verificar primeiro as permissões efetivas das colunas novas nas tabelas existentes. Se `update_perfil` vier verdadeiro por herança prévia, interromper antes do commit e revisar essa autorização com o responsável. O plano não concede alteração de perfil de conta existente. Para cada verificação falsa entre as quatro primeiras, executar somente o GRANT correspondente no bloco seguinte.

```sql
SELECT
    has_column_privilege('valida_agente_000777', 'public.produtos', 'preco_base', 'SELECT') AS ler_preco,
    has_column_privilege('valida_agente_000777', 'public.produtos', 'preco_base', 'UPDATE') AS editar_preco,
    has_column_privilege('valida_agente_000777', 'public.usuarios', 'perfil_comercial', 'SELECT') AS ler_perfil,
    has_column_privilege('valida_agente_000777', 'public.usuarios', 'perfil_comercial', 'INSERT') AS inserir_perfil,
    has_column_privilege('valida_agente_000777', 'public.usuarios', 'perfil_comercial', 'UPDATE') AS update_perfil;

-- Executar apenas as linhas correspondentes a permissões operacionais ausentes.
GRANT SELECT (preco_base) ON public.produtos TO valida_agente_000777;
GRANT UPDATE (preco_base) ON public.produtos TO valida_agente_000777;
GRANT SELECT (perfil_comercial) ON public.usuarios TO valida_agente_000777;
GRANT INSERT (perfil_comercial) ON public.usuarios TO valida_agente_000777;

-- A aplicação lê a promoção e o retorno do encerramento, insere e encerra.
GRANT SELECT (id, produto_id, tipo, valor, inicio_em, fim_em, encerrado_em)
    ON public.descontos_produto TO valida_agente_000777;
GRANT INSERT (produto_id, tipo, valor, inicio_em, fim_em, criado_por)
    ON public.descontos_produto TO valida_agente_000777;
GRANT UPDATE (encerrado_em, encerrado_por)
    ON public.descontos_produto TO valida_agente_000777;
```

`UPDATE(preco_base)` também cobre o requisito de privilégio do `SELECT FOR UPDATE` em produtos. A inserção usa a coluna de identidade implicitamente, sem chamada direta à sequência. O PostgreSQL 18 dispensa privilégio explícito de sequência nesse caminho. [Privilégios no PostgreSQL 18](https://www.postgresql.org/docs/18/ddl-priv.html) · [Implementação da identidade](https://github.com/postgres/postgres/blob/REL_18_STABLE/src/backend/executor/execExprInterp.c)

```sql
WITH requisitos(tabela, colunas, operacao) AS (
    VALUES
        ('public.produtos', ARRAY['preco_base'], 'SELECT'),
        ('public.produtos', ARRAY['preco_base'], 'UPDATE'),
        ('public.usuarios', ARRAY['perfil_comercial'], 'SELECT'),
        ('public.usuarios', ARRAY['perfil_comercial'], 'INSERT'),
        ('public.descontos_produto', ARRAY['id','produto_id','tipo','valor','inicio_em','fim_em','encerrado_em'], 'SELECT'),
        ('public.descontos_produto', ARRAY['produto_id','tipo','valor','inicio_em','fim_em','criado_por'], 'INSERT'),
        ('public.descontos_produto', ARRAY['encerrado_em','encerrado_por'], 'UPDATE')
)
SELECT tabela, operacao,
       bool_and(has_column_privilege('valida_agente_000777', tabela, coluna, operacao)) AS permitido
FROM requisitos CROSS JOIN LATERAL unnest(colunas) AS c(coluna)
GROUP BY tabela, operacao ORDER BY tabela, operacao;

SELECT has_schema_privilege('valida_agente_000777', 'public', 'CREATE') AS criar_no_schema,
       has_table_privilege('valida_agente_000777', 'public.descontos_produto', 'DELETE') AS excluir,
       has_table_privilege('valida_agente_000777', 'public.descontos_produto', 'TRUNCATE') AS truncar,
       has_any_column_privilege('valida_agente_000777', 'public.descontos_produto', 'REFERENCES') AS referencias,
       has_column_privilege('valida_agente_000777', 'public.usuarios', 'perfil_comercial', 'UPDATE') AS update_perfil,
       has_column_privilege('valida_agente_000777', 'public.descontos_produto', 'valor', 'UPDATE') AS reescrever_desconto,
       (SELECT pg_has_role('valida_agente_000777', relowner, 'USAGE')
        FROM pg_class WHERE oid = 'public.descontos_produto'::regclass) AS acesso_papel_proprietario;
```

Exigir `permitido = true` nos requisitos e `false` na checagem das restrições. Se houver privilégio amplo herdado ou por ACL padrão, executar `ROLLBACK;` e revisar a origem desse direito com o responsável. Após confirmar objetos e permissões na mesma sessão, executar `COMMIT;` e registrar nome e hash da migração e a janela. Ficam preservadas as restrições da conta dedicada, os proprietários atuais e a atribuição explícita de perfis.

## 13. Fase 7 — candidata acadêmica Vercel + Neon

**Candidata.** Flask/Jinja em Preview protegido, GitHub privado e PostgreSQL Neon exclusivo com dados fictícios. [wsgi.py](../wsgi.py) é a entrada da Vercel, declarada em [pyproject.toml](../pyproject.toml). A plataforma chama WSGI diretamente. O build copia os arquivos existentes para `public/static` mantendo URLs e fontes originais. `requirements.txt` continua como manifesto Python. `run.py` continua iniciando Waitress em loopback. [Flask na Vercel](https://vercel.com/docs/frameworks/backend/flask)

| Ambiente | Configuração |
|---|---|
| Development | Waitress e a configuração local já autorizada. Credenciais e sessão locais. |
| Preview | Aplicar à branch comercial, somente após aprovação. Habilitar System Environment Variables da Vercel (`VERCEL`, `VERCEL_ENV`, `VERCEL_URL`). Definir `VALIDA_ACADEMIC_PREVIEW=1`, `DEMO_DB_HOST` com hostname pooled do projeto fictício, `DEMO_DB_PASSWORD` operacional e `SECRET_KEY` exclusiva, aleatória e estável entre instâncias. Inserir os segredos no painel da Vercel. |
| Production | Sem chave ou credenciais do Preview. A entrada acadêmica recusa inicializar nesse ambiente. Uma publicação futura exige proteção própria, banco e chaves separados. |

`db.py` mantém a validação local. O adaptador Neon só é ativado pela entrada acadêmica no Linux em Preview com opt-in. Ele exige endpoint pooled Neon, libpq 17+, TLS `verify-full` com raízes do sistema, channel binding e identidade `valida_demo_preview` / `valida_demo_app`. O fuso usa `SET LOCAL` em cada transação, compatível com o pool transacional. O servidor não precisa de arquivo persistente para sessão. O cookie assinado tem Secure, HttpOnly, SameSite=Lax, path / e escopo do host. O Preview aceita o host exato informado pela Vercel, tem debug desligado e oculta diagnóstico de banco e recuperação de senha. [Pooling Neon](https://neon.com/docs/connect/connection-pooling) · [TLS libpq](https://www.postgresql.org/docs/17/libpq-connect.html)

### Sequência após autorização

1. **GitHub e Vercel.** Publicar apenas o checkpoint revisado no GitHub privado após aprovação do destino e do push. Criar o projeto pessoal no Hobby sem importar o GitHub no primeiro deploy, evitando que a importação inicial dispare Production. Configurar Vercel Authentication com Standard Protection; definir variáveis exclusivamente para Preview; vincular a candidata ao projeto aprovado e executar apenas um Preview. Usar Share → Anyone with the link para um único Shareable Link no hostname do deploy imutável, em vez do alias da branch. O Hobby admite um link por conta. Quem obtiver esse link passa pela proteção da Vercel, enquanto as funções privadas continuam exigindo login no Valida+. Validar a URL sem link em janela limpa e o link em dois perfis limpos. Compartilhar apenas por canal privado e revogar após a avaliação. [Proteção](https://vercel.com/docs/deployment-protection) · [Shareable Links](https://vercel.com/docs/deployment-protection/methods-to-bypass-deployment-protection/sharable-links)
2. **Provisionamento Neon.** Criar projeto/branch fictício vazio e o banco `valida_demo_preview`. Usar conexão direta e TLS verificado para o operador. Confirmar projeto, endpoint e banco no console e conferir `SELECT current_database(), current_user;`. Criar o login SQL `CREATE ROLE valida_demo_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;` e definir a senha do papel via prompt `\password valida_demo_app` em psql, sem colocar senha em SQL, Git ou histórico de comando. O operador conserva a titularidade e DDL. Dar à aplicação somente a senha e o hostname pooled.
3. **Inicializar o banco vazio.** Na mesma sessão administrativa, verificar ausências com `SELECT to_regclass('public.produtos'), to_regclass('public.usuarios'), to_regclass('public.descontos_produto');`. Prosseguir somente com os três resultados nulos e após conferir a identidade. No psql usar `\set ON_ERROR_STOP on`, `BEGIN;`, `SET LOCAL search_path TO public;`, executar nesta ordem [schema.sql](../valida_mais/valida_mais/schema.sql), [01_precos_descontos.sql](../valida_mais/valida_mais/sql/01_precos_descontos.sql) e [demo_grants.sql](../valida_mais/valida_mais/sql/demo_grants.sql) com `\i`. Conferir tabelas/FKs e o papel operacional antes do `COMMIT;`. Em falha, usar `ROLLBACK;`. O script do banco local e seus backups ficam fora do procedimento. O SQL de grants distingue alterações operacionais de DDL e aborta se a conta já tiver privilégios administrativos.
4. **Dados fictícios.** Depois de liberar o Preview para o operador, cadastrar duas lojas fictícias vazias usando `feira@example.invalid` e `bairro@example.invalid`, senhas aleatórias distintas e documentos de fixture com 11 dígitos aceitos pela aplicação (por exemplo, `00000000000` e `11111111111`). Sem dados dos professores nos formulários. Executar [demo_seed.sql](../valida_mais/valida_mais/sql/demo_seed.sql) no Neon autorizado. O seed exige dois responsáveis de lojas distintas e sem produtos. Inclui lotes em faixas diferentes, um produto sem lotes, preços e promoção atual/programada. A senha continua separada do seed e do backup local.
5. **Aceitar antes dos convites.** Conferir que a URL HTTPS imutável exige Vercel Authentication sem sessão, inclusive em assets/APIs, e funciona com a identidade convidada. Conferir CSS/JS/imagens e layout no celular. Cadastrar e entrar com duas contas fictícias, conferir gráfico e inventário, adicionar lote, registrar baixa parcial e recarregar em outra sessão para confirmar persistência. Checar que uma conta não lê nem altera produto/lote da outra e que POST sem CSRF falha. Verificar preço, desconto ativo e programado, rejeição de sobreposição e autorização de responsável. Confirmar que os endpoints de diagnóstico e recuperação não mostram informação nem permitem envio. Checar flags do cookie e erro genérico, sem segredos em logs ou HTML.

**Revisão de publicação.** A triagem local do histórico alcançável e da worktree procurou arquivos sensíveis, URIs com credencial, tokens conhecidos e senhas literais sem imprimir valores. As ocorrências revisadas foram campos vazios, referências de ambiente e fixtures. Revisar novamente o diff exato antes do push. A análise de código encontrou hash de senha e troca de sessão no login, CSRF nos POST/PUT/PATCH/DELETE, SQL com parâmetros e escopo do estabelecimento derivado da sessão. As interpolações de nomes/categorias nas linhas do inventário usam escape e o Jinja usa autoescape. A validação online de isolamento, CSRF e XSS das jornadas permanece necessária. Login da aplicação fica atrás da proteção nominal da Vercel.

**Validação e alternativa.** Quatro testes locais sem rede e sem banco passaram. Exercitaram a guarda local, a rejeição de Production, identidade/TLS simulados e o WSGI com cookies, CSRF e rotas indisponíveis. O build local copiou os quatro assets e o hash do CSS bateu com a fonte. O build Linux da Vercel, o TLS real do Neon e a proteção de acesso na URL ainda precisam de teste online. A fase 3.1 entra como candidata e só deve ser anunciada após a bateria acima no Neon. Se a validação comercial travar o prazo, preparar publicação separada a partir de `755a478` com o mesmo entrypoint/proteção, schema base, grants ajustados e fixtures pelo fluxo normal. Validar esse artefato separadamente e preservar a worktree comercial. Permissões da migração local não são dependência para um banco Neon novo.

**Autorizações externas pendentes.** Checkpoint local autorizado. Para publicação, confirmar o proprietário do repositório privado, a conta pessoal Hobby e a organização Neon. Destinos propostos: GitHub privado VALIDA_OWNER/valida-academico, somente a branch funcionalidades-comerciais; Neon valida-academico, branch academic-preview, banco valida_demo_preview e papel operacional valida_demo_app; Vercel valida-academico, exclusivamente Preview. Aprovar separadamente criação dos recursos, push, DDL/grants/seed no Neon fictício e deploy/testes do Preview. O responsável confirma conta, autentica nos painéis, configura segredos diretamente e controla o envio privado do link. Nenhuma operação externa foi executada nesta etapa.
