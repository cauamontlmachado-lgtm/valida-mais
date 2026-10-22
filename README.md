# Valida+ — MVP local

Aplicação Flask com PostgreSQL para cadastro de estabelecimentos, acesso por e-mail e senha, produtos com vários lotes, alertas por validade e registro de baixas com histórico. As telas usam os dados do banco, sem registros de demonstração e sem armazenamento de estoque no navegador.

## Acessar

Na pasta `C:\Users\layla\Downloads\valida_mais`, execute no PowerShell:

```powershell
.\venv\Scripts\python.exe run.py
```

Também pode executar `iniciar.ps1`. Com o processo rodando, abra **http://127.0.0.1:5000/**. A jornada começa na página **Sobre nós**, com opções para **Criar conta** e **Entrar**. Após o acesso, o painel fica em `/painel`. Os templates não devem ser abertos diretamente no navegador: precisam das rotas do Flask.

O servidor escuta somente neste computador, com Waitress e sem depuração. Para encerrar, pressione Ctrl+C no terminal onde iniciou.

## Instalação em outro computador

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Instale PostgreSQL e crie um banco UTF-8 chamado `valida_estoque`. Copie `valida_mais\valida_mais\.env.example` para `.env` na mesma pasta e preencha a conexão. O aplicativo lê esse arquivo por caminho absoluto, mesmo se for iniciado em outro diretório.

```powershell
.\venv\Scripts\python.exe valida_mais\valida_mais\manage.py inspect
.\venv\Scripts\python.exe valida_mais\valida_mais\manage.py init
```

`inspect` consulta a estrutura. `init` cria as seis tabelas e adapta as tabelas vazias da primeira versão, preservando os dados. É reaplicável. Se houver dados antigos sem estabelecimento, eles exigem associação explícita ao proprietário; o aplicativo não atribui esses registros a um usuário automaticamente.

## DBeaver

Conecte em `localhost:5432`, banco `valida_estoque`, com o usuário configurado no `.env`. Atualize o navegador de objetos e expanda `Schemas > public > Tabelas`:

- `estabelecimentos`: nome, documento, telefone e endereço;
- `usuarios`: responsável, e-mail e hash de senha;
- `produtos`: produto, código de barras e categoria, vinculados ao estabelecimento;
- `lotes`: identificação, quantidades, custo e validade;
- `baixas_estoque`: quantidade retirada, motivo, responsável, custo e observação;
- `redefinicoes_senha`: token protegido, validade e uso da recuperação.

O esquema executado está em `valida_mais\valida_mais\schema.sql`. Pode ser executado pelo editor SQL do DBeaver conectado ao banco correto. O comando `manage.py init` aplica todas as alterações em uma única transação.

## Operação

1. Crie sua conta e informe os dados reais do estabelecimento.
2. Em Produtos e lotes, cadastre a mercadoria e seu lote. Para outro lote do mesmo produto, repita nome, código e categoria, usando outro número de lote.
3. Consulte o painel e os filtros da central de validades. Eles são calculados a partir do saldo e da validade de cada lote, no horário de São Paulo.
4. Abra os detalhes de um lote e clique em Registrar baixa. A quantidade não pode exceder o saldo; o motivo de vencimento só é aceito após a validade.
5. A baixa reduz o estoque, preserva o histórico e evita duplicação da mesma confirmação. Lotes zerados permanecem disponíveis para consulta.

As contas de estabelecimentos diferentes não acessam os dados umas das outras. Senhas são armazenadas como hash; formulários e chamadas de alteração exigem token CSRF.

### Códigos de barras e duplicidade

Um código preenchido identifica um produto dentro de cada estabelecimento. Outro lote reutiliza esse produto quando o nome e a categoria conferem. Se o código estiver associado a outro nome ou categoria, o formulário mostra o conflito e mantém os dados digitados. Os zeros à esquerda são preservados. Produtos sem código continuam permitidos.

Quando os registros antigos já têm mais de um produto com o mesmo código, o sistema bloqueia novos lotes para esse código até a revisão dos cadastros. Esta correção não mescla nem apaga dados antigos e não aplica uma nova restrição UNIQUE de código de barras. A futura restrição por estabelecimento deverá ser aplicada separadamente, após a revisão dos duplicados.

## Recuperação de senha

Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM` e `APP_BASE_URL` no `.env`. O envio usa STARTTLS por padrão na porta 587. O link expira em uma hora e só funciona uma vez. Sem serviço de e-mail configurado, a tela informa que o envio está indisponível, sem simular envio.

Para acesso público, configure HTTPS e `COOKIE_SECURE=1`, use uma conta de banco dedicada, configure backups e defina as políticas reais do estabelecimento. O projeto entregue é um MVP local; não configura hospedagem pública.

## Verificação

```powershell
.\venv\Scripts\python.exe tests\test_mvp.py
```

Os testes verificam cadastro, login, CSRF, duplicidade, dois lotes de um produto, isolamento por estabelecimento, validação dos dados, baixas parciais/totais e link de senha de uso único. Eles compartilham uma transação com savepoints e fazem rollback: nenhum cadastro de teste permanece. As sequências de IDs podem avançar, o que é normal no PostgreSQL.

`tests/check_contrast.cjs` verifica o contraste dos textos renderizados (mínimo de 4,5:1), inclusive placeholders e gradientes. Requer Node, Playwright e Microsoft Edge. O teste inicia e encerra um servidor temporário separado, com fixtures em memória e sem acesso ao banco. Ele não modifica nem semeia o ambiente principal. A inspeção de contraste não substitui uma auditoria completa de acessibilidade.

## Arquivos principais

`run.py` inicia o servidor. `valida_mais/valida_mais/app.py` contém rotas e validações; `db.py` centraliza a conexão; `schema.sql` mantém o esquema; `templates/` contém as páginas e `static/` o CSS e JavaScript. `.env` e `.session-secret` são locais e estão ignorados no Git. Não compartilhe esses arquivos.
