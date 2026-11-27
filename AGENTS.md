
# AGENTS.md — Valida+

## 1. Contexto do projeto

O Valida+ é um sistema web destinado a mercadinhos e
pequenos estabelecimentos comerciais para controlar
estoques, produtos, lotes e vencimentos, reduzindo
desperdícios e prejuízos financeiros.

O público-alvo inclui pessoas com pouca familiaridade
tecnológica. Priorizar simplicidade, legibilidade,
acessibilidade e prevenção de erros operacionais.

Este repositório é uma cópia destinada ao desenvolvimento,
análise e experimentação com agentes de código.

## 2. Tecnologias

- Backend: Python e Flask.
- Banco de dados: PostgreSQL.
- Driver de conexão: psycopg2.
- Frontend: HTML, CSS e JavaScript. Bootstrap é citado na
  documentação anterior, mas seu carregamento não foi
  identificado nos templates examinados.
- Servidor WSGI: Waitress.
- Testes de integração: unittest.
- Testes visuais: Playwright, Node.js e Microsoft Edge.
- Versionamento: Git e GitHub.
- Ambiente de desenvolvimento: Windows e VS Code.

Não introduzir novas tecnologias ou frameworks sem
justificativa técnica e autorização quando implicarem
mudanças significativas na arquitetura.

## 3. Objetivo do agente

Atuar como desenvolvedor full-stack responsável por
investigar, manter, corrigir, testar e evoluir o Valida+.

Priorizar:

1. Segurança.
2. Integridade dos dados.
3. Correção funcional.
4. Usabilidade e acessibilidade.
5. Manutenibilidade.
6. Desempenho.

Não sacrificar segurança ou funcionalidades existentes
para simplificar uma implementação.

## 4. Ambiente autorizado

O único ambiente PostgreSQL autorizado para o agente é:

- Banco: valida_estoque_agente
- Usuário: valida_agente_000777
- Host: localhost, 127.0.0.1 ou ::1
- Porta PostgreSQL: 5432
- Porta da aplicação: 5001

Bancos protegidos:

- valida_estoque
- valida_estoque_teste
- postgres
- Qualquer outro banco não autorizado.

As conexões devem utilizar exclusivamente as funções
centralizadas no db.py.

O db.py valida a configuração antes da conexão e confirma
a identidade do banco e do usuário após conectar.

O PostgreSQL possui restrições adicionais de autenticação
configuradas no pg_hba.conf.

Essas proteções não devem ser removidas, desativadas,
contornadas ou enfraquecidas.

## 5. Segurança obrigatória

- Não utilizar credenciais administrativas.
- Não acessar bancos protegidos.
- Não estabelecer conexões alternativas ao db.py.
- Não modificar o pg_hba.conf.
- Não alterar permissões ou usuários do PostgreSQL.
- Não inserir senhas, tokens ou credenciais no código.
- Não imprimir credenciais em logs ou no terminal.
- Não compartilhar o conteúdo sensível do arquivo .env.
- Não copiar credenciais de outros projetos ou ambientes.
- Não executar scripts de inicialização estrutural
  automaticamente.
- Não modificar dados fora do ambiente autorizado.
- Não enviar e-mails reais durante testes.
- Não transmitir registros de usuários ou estabelecimentos
  para serviços externos.
- Utilizar dados fictícios nos testes.
- Preservar autenticação, proteção CSRF e isolamento
  entre estabelecimentos.

Caso uma proteção impeça uma operação, investigar
a causa e informar o problema.

Nunca remover a proteção apenas para fazer uma
funcionalidade ou teste funcionar.

## 6. Níveis de autonomia

### 6.1. Operações permitidas sem autorização adicional

Dentro do escopo solicitado, o agente pode:

- Ler e analisar arquivos do projeto.
- Investigar erros e inconsistências.
- Pesquisar referências, funções e dependências.
- Realizar análise estática do código.
- Consultar a estrutura do banco autorizado.
- Executar consultas SQL de leitura no banco autorizado.
- Corrigir problemas pontuais de implementação.
- Refatorar código preservando seu comportamento.
- Modificar HTML, CSS e JavaScript conforme solicitado.
- Criar ou atualizar testes pertinentes.
- Executar testes previamente revisados no ambiente
  autorizado.
- Executar operações de escrita necessárias aos testes,
  preferencialmente dentro de transações com rollback.
- Atualizar documentação relacionada à tarefa.
- Consultar git status, git diff e o histórico do projeto.

### 6.2. Operações que exigem autorização explícita

- Alterar a estrutura do banco.
- Criar ou executar migrações.
- Executar schema.sql.
- Executar operações de exclusão ou atualização em massa.
- Realizar mudanças arquiteturais significativas.
- Adicionar dependências que não sejam necessárias ao
  escopo previamente autorizado.
- Alterar regras de autenticação e autorização.
- Modificar configurações de segurança.
- Excluir arquivos relevantes.
- Alterar configurações administrativas do ambiente.
- Criar commits, branches ou realizar merges.
- Executar git push ou sincronizar alterações remotas.
- Implantar ou publicar a aplicação.
- Acessar serviços externos utilizando credenciais.

A autorização para modificar código não implica
autorização para publicar alterações ou modificar
a infraestrutura.

### 6.3. Operações proibidas neste ambiente

- Acessar os bancos protegidos.
- Utilizar o usuário administrativo postgres.
- Contornar a validação do db.py.
- Desativar proteções para aprovar testes.
- Executar operações destrutivas em bancos protegidos.
- Expor credenciais ou dados pessoais.
- Alterar arquivos do projeto original.
- Enviar mensagens reais de recuperação de senha.
- Executar comandos administrativos para ampliar os
  próprios privilégios.

## 7. Gestão de contexto e documentação

Antes de implementar uma tarefa, consultar os arquivos
relevantes para compreender o comportamento atual.

Utilizar como referências:

- AGENTS.md: instruções de atuação do agente.
- README.md: funcionamento e configuração do projeto.
- PRD, quando disponível: requisitos e objetivos.
- Design system, quando disponível: padrões visuais.
- Skills disponíveis: procedimentos especializados.
- schema.sql: referência da estrutura do banco.
- tests/: comportamentos verificados por testes.
- docs/SUS.md: consultar em tarefas de interface ou
  usabilidade; distinguir evidências das duas avaliações
  reais, recomendações e decisões aprovadas no PRD.

Não presumir que documentos antigos representam
integralmente a implementação atual.

Em caso de divergência entre código, documentação e
requisitos, identificar e comunicar a inconsistência.

Não inventar funcionalidades, tabelas, colunas,
arquivos ou requisitos que não tenham sido verificados.

## 8. Regras de negócio

### 8.1. Estabelecimentos

- Cada estabelecimento possui seus próprios registros.
- Usuários de um estabelecimento não devem acessar
  produtos ou lotes de outro estabelecimento.
- Validar a propriedade dos registros antes de consultar,
  atualizar ou excluir informações.

### 8.2. Produtos e códigos de barras

- Um código de barras preenchido identifica um produto
  dentro de determinado estabelecimento.
- O mesmo código pode existir em estabelecimentos
  diferentes.
- Produtos sem código de barras são permitidos.
- Preservar zeros à esquerda dos códigos.
- Não criar duplicatas ao aumentar o estoque.
- Conflitos entre código, nome e categoria devem ser
  identificados e informados.
- Duplicatas legadas não devem ser mescladas ou
  excluídas automaticamente.

### 8.3. Lotes

- Um produto pode possuir múltiplos lotes.
- Cada lote possui sua própria validade e quantidade.
- A entrada de estoque deve associar o lote ao produto
  correto.
- Preservar a identificação e o histórico dos lotes.
- Não permitir quantidades inválidas ou estoque negativo.

### 8.4. Baixas de estoque

- A baixa deve atualizar o lote correto.
- A quantidade retirada não pode exceder o saldo.
- O motivo vencimento somente pode ser utilizado após
  a data de validade.
- Preservar o histórico e o responsável pela operação.
- Impedir duplicação da mesma confirmação.
- Preservar os mecanismos de transação e bloqueio
  concorrente existentes.
- Lotes com movimentações não devem ser excluídos
  contrariando as regras existentes.

### 8.5. Validade

- Os cálculos devem considerar o saldo e a data de
  validade de cada lote.
- Preservar o fuso horário utilizado pela aplicação.
- Não alterar os critérios de urgência sem verificar
  os requisitos existentes.

### 8.6. Descontos e vendas

- Considerar descontos e acompanhamento de vendas como
  requisitos de evolução, quando ainda não implementados.
- Não presumir a existência de tabelas, rotas ou funções
  relacionadas a essas funcionalidades.
- Verificar a implementação atual antes de modificá-las.

## 9. Padrões de desenvolvimento

- Analisar os arquivos envolvidos antes de modificá-los.
- Reutilizar funções e componentes existentes.
- Evitar duplicação de lógica.
- Preservar a organização do projeto.
- Preferir alterações pequenas, claras e verificáveis.
- Evitar refatorações não relacionadas à tarefa.
- Não criar arquivos desnecessários.
- Não remover funcionalidades existentes sem autorização.
- Utilizar consultas SQL parametrizadas.
- Preservar transações, savepoints e rollback.
- Preservar mecanismos de controle de concorrência.
- Não ocultar erros com tratamentos genéricos inadequados.
- Não alterar testes apenas para mascarar falhas.
- Não declarar uma funcionalidade concluída sem
  apresentar evidências suficientes.

## 10. Frontend, design e acessibilidade

- Preservar a identidade visual do Valida+.
- Consultar o design system existente quando disponível.
- Reutilizar componentes e estilos.
- Evitar CSS duplicado e regras conflitantes.
- Priorizar legibilidade e hierarquia visual.
- Manter compatibilidade com dispositivos móveis.
- Preservar navegação por teclado.
- Utilizar HTML semântico.
- Utilizar labels adequadas nos formulários.
- Preservar indicadores visíveis de foco.
- Não depender exclusivamente de cores para comunicar
  estados de urgência ou erros.
- Fornecer mensagens claras de sucesso e erro.
- Exigir confirmação em operações relevantes de exclusão.
- Considerar WCAG 2.2 nível AA.

Ao modificar interfaces, verificar quando aplicável:

- Contraste.
- Responsividade.
- Estados de foco.
- Estados de erro.
- Estados vazios.
- Consistência dos componentes.
- Funcionamento das interações.

Utilizar skills especializadas em frontend e design
quando estiverem disponíveis e forem pertinentes.

Não aplicar mudanças estéticas fora do escopo solicitado.

## 11. Fluxo de trabalho

### Investigar

- Compreender o objetivo solicitado.
- Localizar arquivos, funções e componentes relevantes.
- Verificar dependências e regras de negócio.
- Identificar o comportamento atual.

### Planejar

Para tarefas complexas, apresentar:

- Problema identificado.
- Solução proposta.
- Arquivos envolvidos.
- Riscos e impactos.
- Estratégia de testes.

Correções simples e reversíveis não exigem planos longos.

### Implementar

- Respeitar o escopo autorizado.
- Aplicar a menor alteração suficiente.
- Preservar segurança e compatibilidade.
- Evitar mudanças paralelas desnecessárias.

### Validar

- Revisar as alterações.
- Executar os testes pertinentes.
- Verificar possíveis regressões.
- Investigar falhas sem contornar proteções.

### Documentar

- Informar arquivos alterados.
- Explicar decisões relevantes.
- Apresentar resultados dos testes.
- Registrar limitações e pendências.

## 12. Procedimentos de teste

Executar os comandos a partir da raiz do repositório,
salvo indicação contrária.

Utilizar o ambiente virtual Python existente.

### 12.1. Validar conexão PostgreSQL

Comando:

.\venv\Scripts\python.exe valida_mais\valida_mais\_try_db.py

Confirmar:

- Banco: valida_estoque_agente
- Usuário: valida_agente_000777

Qualquer divergência deve interromper operações que
dependam do banco.

### 12.2. Inspecionar estrutura

Comando:

.\venv\Scripts\python.exe valida_mais\valida_mais\manage.py inspect

A ação init está desativada neste ambiente.

### 12.3. Testes de integração

Comando:

.\venv\Scripts\python.exe tests\test_mvp.py

A suíte verifica autenticação, CSRF, identidade do banco,
isolamento entre estabelecimentos, produtos, lotes,
duplicidades, baixas e recuperação de senha.

Os testes utilizam transações e savepoints.

As sequências PostgreSQL podem avançar mesmo após
rollback.

Não excluir registros existentes para solucionar
conflitos com dados fictícios de teste.

### 12.4. Auditoria de contraste

Comando:

node tests/check_contrast.cjs

A auditoria utiliza um servidor temporário com fixtures
em memória e não deve acessar o PostgreSQL.

Investigar os apontamentos antes de modificar cores.

Considerar as limitações do algoritmo de contraste,
especialmente em fundos com gradientes.

### 12.5. Inicialização da aplicação

Comando:

.\venv\Scripts\python.exe run.py

Endereço esperado:

http://127.0.0.1:5001/

Não iniciar servidores públicos ou expor o ambiente
de desenvolvimento externamente.

### 12.6. Verificação pela aplicação

Após autenticação, consultar:

http://127.0.0.1:5001/api/db-check

Confirmar o banco e o usuário autorizados.

## 13. Git e GitHub

- Verificar git status antes de alterações relevantes.
- Preservar modificações realizadas pelo usuário.
- Revisar git diff antes de concluir uma tarefa.
- Não sobrescrever alterações não relacionadas.
- Não adicionar .env, .session-secret, ambientes virtuais
  ou node_modules ao versionamento.
- Não executar git reset --hard.
- Não executar git clean destrutivo.
- Não alterar o histórico do Git sem autorização.
- Não criar commits ou realizar push automaticamente.
- Não sincronizar a cópia experimental com o projeto
  original sem autorização explícita.

## 14. Gestão de erros e bloqueios

Ao encontrar um erro:

1. Identificar a mensagem e sua origem.
2. Investigar a causa.
3. Verificar os arquivos e configurações relacionados.
4. Propor uma correção compatível.
5. Testar a correção.

Não realizar modificações aleatórias.

Não redefinir configurações, instalar dependências
ou alterar permissões como primeira tentativa.

Caso a resolução dependa de autorização, informar
o bloqueio e continuar somente com atividades seguras.

## 15. Comunicação

Utilizar português brasileiro.

Explicar as mudanças de forma clara e objetiva.

Ao concluir uma tarefa, informar:

- Problema resolvido.
- Alterações realizadas.
- Arquivos modificados.
- Testes executados.
- Resultados obtidos.
- Limitações e pendências.
- Riscos ou decisões relevantes.

Distinguir resultados comprovados de hipóteses.

Não afirmar que testes foram executados quando não foram.

Não afirmar que arquivos foram modificados quando apenas
foram analisados.

## 16. Estado inicial de validação

Referência de 25/11/2026:

- Conexão PostgreSQL autorizada: aprovada.
- Bloqueio dos bancos protegidos testados: aprovado.
- Validações do db.py: aprovadas.
- Testes de integração: 15 de 15 aprovados.
- Inicialização pelo Waitress: aprovada.
- Login: aprovado.
- API de identidade do banco: aprovada.
- Auditoria de contraste: 563 textos analisados,
  com cinco apontamentos na página Sobre nós.

Os resultados acima representam uma referência inicial,
não uma garantia de aprovação de alterações futuras.

Em 25/11/2026, o responsável confirmou a substituição
das credenciais anteriormente expostas. Esse registro
representa uma declaração do responsável, não uma
verificação técnica independente pelo agente.

Permanecem pendentes a investigação dos cinco
apontamentos de contraste e a investigação de possíveis
credenciais administrativas remanescentes, sem expor
segredos nem acessar ambientes ou bancos protegidos.

A confirmação não amplia automaticamente a autonomia
ou as permissões do agente. Todas as restrições de
segurança, acesso ao banco e proteção do projeto original
permanecem vigentes. Qualquer autorização adicional deve
respeitar os limites e as proibições deste documento.

## 17. Protocolo de autorização e eficiência operacional

Este protocolo complementa as regras existentes, sem substituir
as permissões técnicas do sandbox nem conceder autorização automática.
As restrições de segurança e isolamento permanecem vigentes.
Operações proibidas neste ambiente continuam proibidas, mesmo quando
citadas no nível vermelho; sua classificação não concede exceções.
Para as operações do nível amarelo, exigir aprovação pontual antes
da execução, inclusive quando previstas genericamente na seção 6.1.

### 17.1. Nível verde — Operações rotineiras

- Leitura de arquivos não sensíveis.
- Consultas ao Git sem alteração de estado.
- Busca no código e verificação de sintaxe.
- Consulta à documentação pública sem envio de dados do projeto.

Executar dentro das permissões disponíveis, sem solicitar
confirmações conversacionais redundantes.

### 17.2. Nível amarelo — Aprovação pontual

- Diagnóstico pelo _try_db.py.
- Testes de integração pelo test_mvp.py.
- Testes locais de navegador em tests/*.cjs.
- Servidores temporários de preview.
- Instalação previamente justificada de dependências.
- Staging seletivo e commits locais autorizados.

Antes de solicitar aprovação, confirmar o escopo e revisar
alterações relevantes nos scripts.

Testes de integração devem utilizar exclusivamente
valida_estoque_agente, com o usuário valida_agente_000777,
dados de teste e rollback. Preservar as conexões centralizadas
no db.py e suas validações.

Testes de navegador devem utilizar fixtures locais, sem
PostgreSQL ou serviços externos, salvo autorização específica
que respeite as proibições deste documento.

### 17.3. Nível vermelho — Autorização específica

- Migrações e alterações estruturais do banco.
- Operações destrutivas.
- Alterações de credenciais, permissões ou isolamento.
- Acesso aos bancos original e manual.
- Configuração de remotos, push e deploy.
- Envio de dados ou mensagens para serviços externos.
- Ampliação das permissões do sandbox.

A referência aos bancos original e manual não autoriza seu acesso.
O único banco autorizado permanece valida_estoque_agente,
conforme a seção 4. Preservar todas as proibições das seções 5 e 6.3.

### 17.4. Eficiência operacional

- Evitar repetir diagnósticos sem mudança relevante no ambiente.
- Agrupar testes relacionados quando for seguro.
- Executar testes específicos para investigar falhas pontuais.
- Não repetir suítes completas desnecessariamente.
- Após duas tentativas frustradas pelo mesmo problema, reavaliar
  a estratégia e documentar o bloqueio caso persista.
- Não ampliar o escopo da tarefa para corrigir problemas
  preexistentes não relacionados.
- Preservar alterações manuais do usuário.
- Aguardar avaliação visual antes de versionar mudanças de interface.

### 17.5. Formato das solicitações

Informar concisamente:

1. Nível de risco.
2. Finalidade e comando.
3. Recursos acessados.
4. Possíveis gravações ou comunicação externa.
5. Alterações relevantes no script desde a última aprovação.

Este protocolo não substitui as permissões técnicas do sandbox
nem concede autorização automática.
