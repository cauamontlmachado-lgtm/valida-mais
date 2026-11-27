# Valida+ — MVP local | Ambiente do agente

O Valida+ é uma aplicação web para mercadinhos e pequenos estabelecimentos comerciais, destinada ao controle de produtos, estoques, lotes e vencimentos, com o objetivo de reduzir desperdícios e prejuízos.

A aplicação utiliza Python, Flask, templates Jinja, HTML, CSS, JavaScript e PostgreSQL (conexão via psycopg2). O servidor local utiliza Waitress. As telas operacionais consultam dados do banco, sem registros de demonstração ou armazenamento de estoque no navegador. Os testes visuais utilizam Node.js, Playwright e Microsoft Edge, com fixtures em memória separadas do banco.

Este README se refere exclusivamente à **cópia de desenvolvimento destinada ao agente**, não ao ambiente original nem a uma implantação pública.

## 1. Documentação do projeto

- `AGENTS.md`: regras de atuação, autonomia, segurança e procedimentos do agente.
- `README.md`: configuração, execução, funcionalidades existentes e limitações técnicas.
- `PRD.md`: requisitos do produto, decisões aprovadas, critérios de aceitação e evolução planejada.

O agente deve consultar o `AGENTS.md` antes de atuar e o `PRD.md` para compreender o escopo da tarefa. Requisitos planejados não devem ser interpretados como funcionalidades implementadas.

## 2. Ambiente autorizado

| Configuração | Valor |
|---|---|
| Banco de dados | `valida_estoque_agente` |
| Usuário PostgreSQL | `valida_agente_000777` |
| Host local recomendado | `localhost` |
| Porta PostgreSQL | `5432` |
| Porta da aplicação | `5001` |
| URL local | `http://127.0.0.1:5001/` |
| Fuso de referência | `America/Sao_Paulo` |

Os bancos `valida_estoque`, `valida_estoque_teste`, `postgres` e quaisquer outros bancos não autorizados estão fora do escopo do agente.

O arquivo `db.py` centraliza a conexão, valida os parâmetros autorizados antes de conectar e confirma a identidade do banco e do usuário após a conexão. O PostgreSQL possui restrições adicionais de autenticação para a conta dedicada, verificadas durante a preparação deste ambiente.

Não utilizar credenciais administrativas, conexões alternativas, nem alterar ou contornar as proteções. A restrição da conta dedicada não garante isolamento contra acesso por outras credenciais ou a arquivos externos à cópia.

## 3. Preparação do ambiente

Execute os comandos a partir da raiz do repositório, onde estão `AGENTS.md`, `README.md`, `PRD.md` e `run.py`.

### Python

Se for necessário preparar um ambiente virtual novo e houver autorização para instalar dependências:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Se o ambiente virtual existente estiver funcionando, não o recrie.

### PostgreSQL e configuração local

O banco exclusivo do agente já foi preparado. Em outro computador, o responsável deve provisionar previamente um ambiente equivalente e suas restrições de acesso; não utilize os bancos protegidos como alternativa.

O `.env` deve ficar ao lado de `db.py`, em `valida_mais/valida_mais/`. Consulte o `.env.example` como referência, sem sobrescrever configurações locais existentes. O aplicativo lê o arquivo por caminho absoluto.

Parâmetros esperados:

```dotenv
DB_HOST=localhost
DB_PORT=5432
DB_NAME=valida_estoque_agente
DB_USER=valida_agente_000777
DB_PASSWORD=
PORT=5001
APP_BASE_URL=http://127.0.0.1:5001
COOKIE_SECURE=0
```

O bloco é ilustrativo: a senha e a chave secreta devem ser configuradas localmente pelo responsável, nunca publicadas. As configurações de sessão devem permanecer separadas das do ambiente original. `COOKIE_SECURE=0` destina-se exclusivamente ao acesso HTTP local.

Não preencher variáveis SMTP com credenciais reais no ambiente do agente.

### Node.js e Playwright

Necessários para auditoria visual, não para executar o servidor Flask.

```powershell
node -v
npm.cmd -v
npm.cmd list playwright
```

Se for necessário restaurar as dependências JavaScript, mediante autorização e com `package-lock.json` válido:

```powershell
npm.cmd ci
```

O teste utiliza o Microsoft Edge instalado no computador. Não é necessário baixar outro navegador se esse teste já funciona.

## 4. Verificação e acesso à aplicação

### Diagnóstico do banco

```powershell
.\venv\Scripts\python.exe valida_mais\valida_mais\_try_db.py
.\venv\Scripts\python.exe valida_mais\valida_mais\manage.py inspect
```

Confirme o banco `valida_estoque_agente` e o usuário `valida_agente_000777`. O comando `inspect` consulta a estrutura. Se a identidade divergir ou a validação falhar, interrompa as operações dependentes do banco.

O comando `manage.py init` está desativado nesta cópia. Não execute o `schema.sql` ou scripts de criação do banco automaticamente. Alterações estruturais e migrações dependem de autorização explícita e planejamento.

### Inicialização

```powershell
.\venv\Scripts\python.exe run.py
```

Abra [http://127.0.0.1:5001/](http://127.0.0.1:5001/).

A jornada começa na página Sobre nós, com opções Criar conta e Entrar. Após autenticação, o painel fica em `/painel`. Os templates precisam das rotas Flask e não devem ser abertos diretamente.

O servidor usa Waitress, sem depuração, com acesso local. Para encerrar, pressione `Ctrl+C`.

O procedimento recomendado é usar `run.py`, que valida o ambiente antes de iniciar. Não utilize inicializadores alternativos sem confirmar que preservam as mesmas proteções.

### Confirmação pela aplicação

Autentique-se com uma conta de teste e acesse [http://127.0.0.1:5001/api/db-check](http://127.0.0.1:5001/api/db-check).

A resposta deve identificar:

```json
{
  "banco": "valida_estoque_agente",
  "usuario": "valida_agente_000777"
}
```

Campos adicionais de diagnóstico podem estar presentes.

## 5. DBeaver e estrutura do banco

Utilize somente a conexão dedicada ao agente: `localhost:5432`, banco `valida_estoque_agente`, usuário `valida_agente_000777`. Não utilize conexões administrativas ou de ambientes protegidos.

Em `Schemas > public > Tabelas`, as seis tabelas principais são:

| Tabela | Finalidade |
|---|---|
| `estabelecimentos` | Identificação e dados cadastrais do estabelecimento |
| `usuarios` | Usuários vinculados ao estabelecimento, e-mail, hash de senha e situação |
| `produtos` | Produtos, códigos de barras, categorias e estabelecimento |
| `lotes` | Identificação, quantidade inicial/atual, custo e validade |
| `baixas_estoque` | Quantidade retirada, motivo, responsável, custo e observação |
| `redefinicoes_senha` | Hash do token, expiração e utilização |

O `schema.sql` é referência documental da estrutura; confirme as restrições efetivamente instaladas antes de desenvolver consultas. Não execute o esquema como parte da inicialização normal.

## 6. Operação e funcionalidades existentes

1. Na página inicial, crie uma conta com dados fictícios ou utilize uma conta de teste existente.
2. No Inventário, cadastre a mercadoria e seu primeiro lote.
3. Para uma nova entrega de produto existente, utilize o botão **+ Lote** no inventário e informe número do lote, quantidade, validade e custo.
4. Consulte a Visão geral e o Inventário, com busca e filtros combinados de categoria, validade e saldo.
5. Abra os detalhes de um lote e consulte sua validade, saldo e histórico.
6. Selecione Registrar baixa, informe quantidade, motivo e observação, e confirme.

A confirmação de baixa apresenta o produto em destaque e separa número do lote, data de validade, situação do vencimento e saldo com rótulos explícitos. A quantidade digitada atualiza o resumo da retirada e o valor antes do botão Confirmar baixa. A tela orienta sobre os limites e o motivo de vencimento, informa saldo zero e mantém erros da operação visíveis. Preserva as faixas de validade e a data de referência de São Paulo. A eficácia dessa apresentação com usuários ainda depende de nova avaliação; não foi medido ganho de SUS.

Os motivos atuais de baixa são vencimento, avaria, perda e outro. A quantidade não pode exceder o saldo e o motivo vencimento é aceito somente após a data de validade. A baixa atualiza o saldo e registra o histórico em uma transação. Lotes zerados permanecem disponíveis para consulta.

Há proteção contra reenvio de baixa por chave de operação, mas o comportamento para a mesma chave com conteúdo divergente ainda precisa ser definido e testado.

### Códigos de barras e duplicidade

- Código preenchido identifica um produto dentro do estabelecimento. Os zeros à esquerda são preservados; produtos sem código são permitidos.
- No cadastro geral, o produto é reutilizado quando os dados são compatíveis. Conflitos de nome ou categoria são rejeitados.
- Duplicidades legadas de código bloqueiam novas entradas pelo cadastro geral. Os registros existentes não são mesclados nem apagados automaticamente.
- A entrada por ID, acionada pelo botão **+ Lote**, verifica propriedade, situação ativa e número do lote, mas não repete a verificação de duplicidade legada de código. A uniformização dessas rotas permanece pendente (PRD, DP-05).
- O esquema ainda não possui uma restrição de unicidade específica para código de barras por estabelecimento. A eventual implantação dessa restrição requer revisão dos registros e autorização para mudança estrutural.

### Validades e indicadores

Os indicadores utilizam o saldo e a validade dos lotes e a referência de data de São Paulo. As faixas atuais são:

| Faixa | Estado |
|---|---|
| Antes de hoje | Vencido |
| Hoje até 7 dias | Urgente |
| 8 a 15 dias | Próximo |
| Acima de 15 dias | No prazo |

Os indicadores visuais de vencimento e o valor em risco consideram lotes com saldo positivo. O valor em risco soma saldo × custo dos lotes que vencem entre hoje e quinze dias, excluindo os já vencidos. Esses indicadores são calculados para as telas; não equivalem a notificações persistentes, com eventos, destinatários e controle de entregas, ainda não implementadas (PRD, RF-10).

O indicador “Lotes vencidos” mantém a contagem de lotes com saldo positivo. Em 27/11/2026, “Produtos cadastrados” passou a contar o catálogo completo do estabelecimento, incluindo produtos sem lotes e produtos com lotes zerados, uma vez por ID. As fórmulas de vencimento e valor em risco foram preservadas.

A navegação principal tem somente **Visão geral** (`/painel`) e **Inventário** (`/produtos`). O painel combina banner azul (aproximadamente 60% da largura) e coroa com legenda (40%); abaixo ficam quatro indicadores, até cinco lotes prioritários e as cinco baixas mais recentes do estabelecimento, em seções de largura integral. Em telas menores, a composição é vertical. A coroa conta lotes com saldo positivo nas quatro faixas exclusivas da tabela acima, com contagem, percentual e consulta filtrada na legenda.

A consulta de validades foi incorporada ao Inventário: nome/código/lote, categoria, intervalos de validade, saldo, prazo, valor em estoque, detalhes e registro de baixa. Os filtros de hoje a 7/15/30 dias são cumulativos; 8–15 dias é um recorte próprio. Busca e filtros são mantidos na URL; as estatísticas do inventário resumem todos os lotes carregados, enquanto o texto de resultados identifica o recorte aplicado. Lotes zerados permanecem consultáveis.

`/validade` e `/validade.html` redirecionam para o inventário com saldo positivo e ordem de validade, preservando os parâmetros de consulta reconhecidos, inclusive `filtro=vencidos`. O template legado não é mais renderizado pelas rotas. A confirmação de baixa mantém as melhorias anteriores e o destino de sucesso nos detalhes; o parâmetro de retorno é limitado ao inventário local e seus filtros conhecidos. Ao restaurar painel/inventário pelo cache de navegação, a página é recarregada para atualizar saldo e histórico. O histórico recente usa leitura das tabelas existentes, sem nova estrutura ou histórico global independente.

Ambas as entradas rejeitam no backend validade anterior a hoje, com data de referência de São Paulo. Hoje e datas futuras são aceitos; os formulários também informam a data mínima. A regra não altera os lotes existentes: os que vencerem após uma entrada válida continuam consultáveis e sujeitos à baixa.

### Operações parcialmente implementadas

Existem APIs de alteração de validade e exclusão de lote, com verificações de propriedade e restrições. Não foram identificados controles correspondentes na interface. A exclusão é bloqueada quando há histórico de baixa ou diferença entre saldo inicial e atual.

O controle dessas ações exclusivamente pelo responsável, com histórico de alterações, é requisito futuro. Atualmente não há perfis de usuário diferenciados implementados.

Produtos sem lotes aparecem no Inventário com identificação própria, saldo agregado zero, validade não aplicável e entrada direta pelo botão + Lote, quando ativos. Não são lotes fictícios nem se confundem com lotes zerados. Há filtros distintos para essas duas situações; filtros de validade só se aplicam a lotes. Busca por nome/código e categoria também encontra produtos sem lotes.

`GET /api/catalogo` retorna o catálogo autenticado do estabelecimento; `GET /api/produtos` e `/api/lotes` mantêm seu contrato de lotes. O carregamento e a recarga da interface só substituem seus dados depois que ambas as consultas concluem.

As duas entradas separam o POST de gravação da recarga. Após confirmação da API, o formulário fecha e é limpo; a mensagem persistente confirma o registro. Se apenas a recarga falhar, informa “listagem desatualizada” e orienta não repetir a entrada. Falha do POST conserva os campos e exibe erro no formulário. A baixa confirma seu resultado antes de navegar; o servidor registra a mensagem de sucesso após sair da transação, para exibição nos detalhes. Reenvio já registrado informa essa condição, sem uma nova baixa.

## 7. Autenticação e recuperação de senha

O sistema utiliza autenticação por e-mail e senha, hash de senha, proteção CSRF nas operações de alteração e filtros de isolamento por estabelecimento. Os cookies de sessão têm `HttpOnly` e `SameSite=Lax`, com `Secure` condicionado à configuração.

A recuperação de senha possui token protegido, validade de uma hora e uso único. O envio de recuperação nesta cópia possui bloqueio técnico: `send_reset()` lança `smtplib.SMTPException` antes de instanciar a conexão SMTP, mesmo com configuração de envio completa.

**No ambiente do agente, o envio real de e-mails continua proibido pelo AGENTS.md.** Não configurar SMTP real, não disparar mensagens reais e utilizar simulação nos testes. Sem configuração de envio suficiente, o aplicativo informa indisponibilidade. O teste `test_recovery_blocks_smtp_with_complete_configuration` exercita a rota com usuário cadastrado, configuração totalmente fictícia e o `send_reset()` real: verifica resposta 503 e que os construtores `SMTP` e `SMTP_SSL` não são chamados. A suíte de integração foi executada em 26/11/2026 no banco autorizado: **16/16 testes aprovados**, sem envio de e-mails reais.

As variáveis relacionadas ao recurso são `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM` e `APP_BASE_URL`. A URL local esperada é `http://127.0.0.1:5001`; a URL padrão de recuperação em `send_reset()` foi corrigida para essa mesma porta. O envio permanece bloqueado independentemente dessa configuração.

Não foram identificados limitação geral de tentativas de login nem revogação das sessões de outros navegadores após redefinição de senha. São pontos de evolução de segurança, não proteções já implementadas.

## 8. Testes automatizados

### Integração

```powershell
.\venv\Scripts\python.exe tests\test_mvp.py
```

Os 22 métodos contemplam identidade do banco, cadastro, login, CSRF, duplicidade, múltiplos lotes, isolamento entre estabelecimentos, validação de dados, baixas parciais/totais, apresentação da confirmação nos limites das faixas de validade, recuperação de senha de uso único e bloqueio da conexão SMTP mesmo com configuração fictícia completa.

A suíte utiliza a conexão autorizada, transações, savepoints e rollback. As sequências de IDs podem avançar mesmo após rollback. Não apagar dados existentes para resolver conflitos com fixtures.

A cobertura atual não comprova concorrência real entre conexões independentes. A integração cobre entrada por ID, limites de validade, CSRF, isolamento e produto inativo. As regressões de navegador com fixtures verificam indicadores e interações do frontend. Permanecem lacunas de testes específicos para alteração de validade, exclusão de lote e seus cenários de isolamento.

As fixtures de entrada usam data válida e a suíte controla `today_local()` para simular vencimento posterior, sem depender da data local do host. A cobertura distingue rejeição de nova entrada vencida, aceitação de hoje/amanhã nas duas rotas e preservação do estoque e da baixa após o vencimento.

### Auditoria visual

```powershell
node tests/check_contrast.cjs
```

O teste inicia um servidor temporário com fixtures em memória, separado do PostgreSQL. Verifica textos renderizados, placeholders, gradientes e alguns cenários de transbordamento horizontal.

O algoritmo usa um limiar uniforme de 4,5:1, enquanto o PRD distingue 4,5:1 para texto normal e 3:1 para texto grande, observadas as exceções aplicáveis. O script possui limitações na avaliação de gradientes, fotografias de fundo, responsividade e navegação por teclado. Um apontamento não comprova, isoladamente, violação de WCAG 2.2 AA.

A auditoria não substitui testes funcionais no navegador nem avaliação completa de acessibilidade.

### Confirmação de baixa no navegador

```powershell
node tests/check_baixa.cjs
```

Usa Playwright e Edge existentes, com servidor temporário e fixtures em memória, sem acessar PostgreSQL. Verifica identificação, faixas de validade, teclado/foco, limites de quantidade, resumo/valor, erro persistente, bloqueio de envio simultâneo, chave preservada na tentativa seguinte, redirecionamento, saldo zero, nomes longos, larguras de 1366/390/320 px e ampliação do texto a 200%. As respostas de gravação são simuladas; saldo e histórico reais são verificados pela integração. As capturas ficam na pasta temporária informada pelo comando. Os testes bloqueiam fontes externas e não substituem avaliação com leitor de tela ou usuários.

Para inspecionar sem alterar estoque, execute `.\venv\Scripts\python.exe tests\preview_pages.py` e abra `http://127.0.0.1:PORT/baixa/1`, substituindo `PORT` pelo número exibido. Os cenários `?cenario=hoje`, `amanha`, `7dias`, `8dias`, `15dias`, `no-prazo`, `zerado` e `nome-longo` usam somente dados fictícios. Esse preview não grava baixas. Encerre com `Ctrl+C`.

Validação de 26/11/2026 desta melhoria: **17/17 testes de integração aprovados** no banco autorizado; regressão de baixa no Edge aprovada e capturas desktop/celular revisadas. A auditoria de contraste analisou 573 textos e retornou cinco apontamentos na página pública Sobre nós, nenhum na confirmação de baixa. O comando global continua retornando falha por esses apontamentos fora do escopo. Não houve nova avaliação SUS nem certificação de conformidade WCAG.

### Dashboard e inventário no navegador

```powershell
node tests/check_stock.cjs
```

Usa Edge/Playwright já disponíveis e o preview de fixtures, sem PostgreSQL. Verifica faixas exclusivas e filtros cumulativos, fórmulas e unidades, coroa, composição do dashboard, busca/filtros combinados, links antigos, retorno da baixa, teclado nos dois modais, estados vazio/erro, larguras de 1440/1366/1024/768/390/320 px e texto ampliado. As gravações são simuladas; a integração verifica a persistência real no banco isolado, com rollback. Capturas são gravadas na pasta temporária indicada na saída. Não substitui leitor de tela nem avaliação com pessoas.

### Validação da reorganização — 26/11/2026

- Diagnóstico pelo `db.py`: banco `valida_estoque_agente` e usuário `valida_agente_000777` confirmados.
- Integração: **19/19 testes aprovados**, com dados fictícios, savepoints e rollback; inclui limite/ordenação/isolamento do histórico recente, links antigos e validação do retorno interno. Sequências podem avançar após rollback.
- `node tests/check_baixa.cjs`: aprovado; melhorias anteriores da confirmação preservadas.
- `node tests/check_stock.cjs`: aprovado, incluindo layout, filtros, contexto, modais, estados e responsividade. Capturas de desktop e celular revisadas; avaliação visual do responsável pendente.
- `node tests/check_contrast.cjs`: **645 textos**, cinco apontamentos na página pública Sobre nós, nenhum nas telas alteradas. O comando global permanece com saída de falha por esses apontamentos anteriores, fora do escopo. O primeiro início do preview falhou; a repetição concluiu a auditoria. Os apontamentos exigem análise contextual e não certificam violações automaticamente.
- Diagnóstico e testes locais precisaram de execução fora da restrição de rede/processos da sandbox. Não foram alteradas proteções, credenciais, estrutura do banco ou hospedagem. Não houve instalação de dependências, envio real de e-mail, commit ou push.

Não houve avaliação com usuários, leitor de tela ou prova de concorrência real nesta reorganização. A percepção de usabilidade permanece pendente de avaliação; não foi medido ganho de SUS.

### Correções operacionais — 27/11/2026

- Integração: **22/22 testes aprovados** no banco `valida_estoque_agente`, usuário `valida_agente_000777`, via `db.py`, com savepoints e rollback. Datas fixas e avanço controlado substituem entradas já vencidas nas fixtures. Sequências podem avançar.
- `node tests/check_operations.cjs`: regressão focada em catálogo/contagem, sem lotes versus saldo zero, busca/filtros, primeira entrada, limites de validade e gravação versus recarga nas duas entradas. Usa somente fixtures, sem PostgreSQL; capturas restritas ao Inventário e entrada.
- `node tests/check_baixa.cjs`: regressão da confirmação aprovada; a integração verifica saldo, histórico e mensagem de sucesso após gravação e reenvio.
- Não foi repetida a auditoria visual global nem a auditoria de composição do dashboard, pois há ajustes visuais manuais em andamento. `tests/check_stock.cjs` foi atualizado para a consulta de catálogo, mas não reexecutado nesta etapa.
- `style_2.css`, a composição do banner/coroa, o esquema, credenciais, permissões e isolamento não foram alterados pelo agente. Não houve instalação, commit ou push.

Validação manual, no ambiente autorizado e com dados fictícios: tentar ontem/hoje/amanhã nas duas entradas; buscar um produto já existente sem lotes e adicionar seu primeiro lote; comparar com um lote zerado; conferir contagem de produtos e mensagem/histórico após baixa. A falha específica de recarga após POST confirmado é exercitada pela regressão automatizada, separadamente de uma falha de gravação.

### Referência histórica — 25/11/2026

- Diagnóstico da conexão e bloqueio dos bancos protegidos testados: aprovados.
- Testes de integração: 15/15 aprovados.
- Inicialização pelo servidor, login e API de identidade: aprovados.
- Auditoria de contraste: 563 textos analisados, cinco apontamentos, contraste mínimo reportado de 1,09:1.
- Substituição das credenciais anteriormente expostas: confirmada pelo responsável em 25/11/2026. Trata-se de declaração do responsável, não de verificação técnica independente desta revisão; permanecem as restrições e a investigação de possíveis credenciais administrativas remanescentes previstas no AGENTS.md.

O levantamento e a revisão documental posteriores foram análises estáticas; não repetiram esses testes. Os resultados históricos não garantem aprovação após alterações.

## 9. Evolução aprovada no PRD

Os itens a seguir não devem ser tratados como recursos já entregues:

- Responsável e funcionários com permissões distintas.
- Vendas por lote, redução automática do saldo e acompanhamento da receita.
- Descontos por produto.
- Notificações persistentes no sistema, por e-mail e WhatsApp; os indicadores visuais de vencimento existentes não representam a entrega completa desse requisito.
- Categorias padrão com possibilidade de personalização.
- Alterações de lotes restritas ao responsável, com histórico.

Consulte o `PRD.md` para os critérios de aceitação, as prioridades e as decisões pendentes. Não implemente melhorias apenas por estarem listadas neste README.

## 10. Arquivos principais

```text
valida_mais/                       # raiz do repositório
├── AGENTS.md
├── README.md
├── PRD.md
├── requirements.txt
├── package.json
├── package-lock.json
├── run.py
├── iniciar.ps1
├── tests/
│   ├── test_mvp.py
│   ├── check_contrast.cjs
│   └── preview_pages.py
└── valida_mais/
    ├── templates/
    ├── static/
    │   ├── app.js
    │   ├── style_2.css
    │   └── images/
    └── valida_mais/
        ├── app.py
        ├── db.py
        ├── manage.py
        ├── _try_db.py
        ├── schema.sql
        ├── .env.example
        └── .env                 # local; não versionar
```

- `run.py`: inicialização e validação do servidor.
- `app.py`: rotas, consultas e regras da aplicação.
- `db.py`: conexão, validação e transações.
- `manage.py`: inspeção da estrutura no ambiente do agente.
- `_try_db.py`: diagnóstico da conexão autorizada.
- `schema.sql`: referência estrutural.
- `templates/` e `static/`: páginas, estilos e scripts.
- `tests/`: testes de integração e auditoria visual.

A árvore apresenta os arquivos principais, não todos os arquivos do repositório. Bootstrap é citado na documentação anterior, mas seu carregamento não foi identificado nos templates examinados; não é tratado aqui como dependência confirmada.

## 11. Segurança, versionamento e limitações

- Não versionar `.env`, `.session-secret`, `venv/`, `node_modules/` ou outros arquivos com segredos.
- Manter `.env.example` sem credenciais reais.
- Não publicar alterações nem sincronizar a cópia com o projeto original sem autorização.
- Utilizar dados fictícios nos testes e avaliar a anonimização dos dados copiados.
- Não contornar as restrições do `AGENTS.md`.
- Investigar os apontamentos de contraste, inconsistências de estoque e lacunas de cobertura conforme prioridades do PRD.
- Verificar a existência de credenciais administrativas remanescentes e preservar o bloqueio técnico de envio SMTP de recuperação na cópia do agente.

O Valida+ continua sendo um MVP local. Uma implantação pública exigirá planejamento específico de HTTPS, cookies seguros, gestão de credenciais, privacidade, backups, recuperação e infraestrutura. Não está autorizada automaticamente.

## 12. Referências de atualização

Este README foi revisado com base no levantamento técnico e nos relatórios de consistência documental de 25/11/2026, nas configurações de isolamento confirmadas pelo responsável e nas decisões de produto preservadas no PRD v1.1.

A revisão deste documento não modifica a implementação. As informações devem ser novamente confrontadas com o código local antes de considerar a documentação validada.
