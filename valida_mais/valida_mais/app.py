import hashlib
import os
import re
import secrets
import smtplib
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from email.message import EmailMessage
from functools import wraps
from pathlib import Path
from zoneinfo import ZoneInfo
from uuid import UUID
from urllib.parse import parse_qsl, urlencode, urlsplit
import psycopg2
from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
import precos
import vendas_operacionais
from vendas import ErroVenda, impressao_operacao
from db import get_cursor, get_connection
ROOT = Path(__file__).resolve().parent
LOCAL_TZ = ZoneInfo('America/Sao_Paulo')


def today_local():
    return datetime.now(LOCAL_TZ).date()
app = Flask(__name__, template_folder=ROOT.parent / 'templates', static_folder=ROOT.parent / 'static')
secret = os.getenv('SECRET_KEY')
if not secret:
    secret_file = ROOT / '.session-secret'
    try:
        with secret_file.open('x', encoding='utf-8') as f:
            f.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    secret = secret_file.read_text(encoding='utf-8').strip()
app.config.update(SECRET_KEY=secret, SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=os.getenv('COOKIE_SECURE') == '1',
    PERMANENT_SESSION_LIFETIME=timedelta(days=7), MAX_CONTENT_LENGTH=64 * 1024)


def csrf_token():
    if '_csrf' not in session:
        session['_csrf'] = secrets.token_urlsafe(32)
    return session['_csrf']


@app.before_request
def security():
    g.user = None
    if request.endpoint == 'static':
        return
    if request.method in {'POST', 'PUT', 'PATCH', 'DELETE'}:
        token = request.headers.get('X-CSRF-Token') or request.form.get('csrf_token', '')
        if not session.get('_csrf') or not secrets.compare_digest(session['_csrf'], token):
            abort(400, description='Sua sessão expirou. Atualize a página e tente novamente.')
    if session.get('usuario_id'):
        with get_cursor() as cur:
            cur.execute('''
                SELECT u.id, u.estabelecimento_id, u.nome, u.perfil_comercial, e.nome AS estabelecimento
                FROM usuarios u JOIN estabelecimentos e ON e.id=u.estabelecimento_id
                WHERE u.id=%s AND u.ativo
            ''', (session['usuario_id'],))
            g.user = cur.fetchone()
        if not g.user:
            session.clear()


@app.context_processor
def template_context():
    return dict(csrf_token=csrf_token, current_user=g.get('user'))


@app.after_request
def headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'same-origin'
    if request.endpoint != 'static':
        response.headers['Cache-Control'] = 'no-store'
    return response


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not g.user:
            if request.path.startswith('/api/'):
                return jsonify(erro='Faça login para continuar.'), 401
            return redirect(url_for('login'))
        return view(*args, **kwargs)
    return wrapped


def responsavel_required(view):
    @login_required
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user.get('perfil_comercial') != 'responsavel':
            mensagem = 'Esta operação é reservada ao responsável pelo estabelecimento.'
            if request.path.startswith('/api/'):
                return jsonify(erro=mensagem), 403
            return render_template('erro.html', message=mensagem), 403
        return view(*args, **kwargs)
    return wrapped


def equipe_comercial_required(view):
    @login_required
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user.get('perfil_comercial') not in {'responsavel', 'funcionario'}:
            mensagem = 'Seu perfil comercial não tem acesso a esta operação.'
            if request.path.startswith('/api/'):
                return jsonify(erro=mensagem), 403
            return render_template('erro.html', message=mensagem), 403
        return view(*args, **kwargs)
    return wrapped


@app.errorhandler(psycopg2.Error)
def database_error(error):
    if (
        request.endpoint == 'excluir_lote'
        and isinstance(error, (
            psycopg2.errors.ForeignKeyViolation,
            psycopg2.errors.RestrictViolation
        ))
        and error.diag.constraint_name == 'venda_alocacoes_lote_fk'
    ):
        return jsonify(
            erro='Este lote possui vendas registradas e não pode ser excluído.'
        ), 409
    app.logger.error('Falha no banco (%s)', type(error).__name__)
    message = 'Não foi possível acessar os dados. Verifique a conexão com o banco e tente novamente.'
    if request.path.startswith('/api/'):
        return jsonify(erro=message), 503
    return render_template('erro.html', message=message), 503


@app.errorhandler(400)
@app.errorhandler(404)
def request_error(error):
    if request.path.startswith('/api/'):
        return jsonify(erro=error.description), error.code
    return render_template('erro.html', message=error.description), error.code


def text(data, key, maximum, required=True):
    value = data.get(key, '')
    if not isinstance(value, str):
        raise ValueError('Preencha os campos corretamente.')
    value = value.strip()
    if (required and not value) or len(value) > maximum:
        raise ValueError('Revise os campos obrigatórios e o tamanho dos textos.')
    return value


def integer(value):
    if not re.fullmatch(r'[1-9][0-9]{0,8}', str(value)):
        raise ValueError('Informe uma quantidade inteira maior que zero.')
    return int(value)


def new_lot_expiry(value):
    try:
        expiry = date.fromisoformat(str(value))
    except ValueError:
        raise ValueError('Informe uma data de validade válida.') from None
    if expiry < today_local():
        raise ValueError('A validade do novo lote deve ser hoje ou uma data futura.')
    return expiry


@app.route('/sobre-nos')
@app.route('/')
def sobre_nos():
    return render_template('sobre_nos.html')


@app.route('/index_1.html')
@app.route('/index.html')
@app.route('/painel')
@login_required
def index():
    with get_cursor() as cur:
        cur.execute('''
            SELECT b.id, b.lote_id, b.quantidade, b.motivo, b.criado_em,
                   p.nome AS produto, l.numero_lote, u.nome AS responsavel
            FROM baixas_estoque b
            JOIN lotes l ON l.id = b.lote_id
            JOIN produtos p ON p.id = l.produto_id
            LEFT JOIN usuarios u ON u.id = b.usuario_id
            WHERE p.estabelecimento_id = %s
            ORDER BY b.criado_em DESC, b.id DESC
            LIMIT 5
        ''', (g.user['estabelecimento_id'],))
        recent_history = cur.fetchall()
    return render_template('index_1.html', recent_history=recent_history,
                           reference_date=today_local().isoformat(), local_tz=LOCAL_TZ)


@app.route('/login', methods=['GET', 'POST'])
@app.route('/login.html', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        with get_cursor() as cur:
            cur.execute('SELECT id, senha_hash FROM usuarios WHERE email=%s AND ativo', (email,))
            user = cur.fetchone()
        if user and check_password_hash(user['senha_hash'], request.form.get('password', '')):
            session.clear()
            session['usuario_id'] = user['id']
            session.permanent = bool(request.form.get('remember'))
            return redirect(url_for('index'))
        flash('E-mail ou senha inválidos.', 'erro')
    return render_template('login.html')


@app.post('/sair')
def sair():
    session.clear()
    return redirect(url_for('sobre_nos'))


@app.route('/cadastro', methods=['GET', 'POST'])
@app.route('/cadastro_estabelecimento.html', methods=['GET', 'POST'])
def cadastro_estabelecimento():
    if request.method == 'POST':
        try:
            data = request.form
            values = [text(data, k, limit) for k, limit in [('store_name',150),('document',25),('phone',20),('address',255),('city',100),('state',2)]]
            values[1] = re.sub(r'\D', '', values[1])
            if len(values[1]) not in (11,14) or values[-1] not in 'AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split():
                raise ValueError('Informe CPF/CNPJ e estado válidos.')
            owner = text(data, 'owner_name', 150)
            email = text(data, 'email', 254).lower()
            password = data.get('password','')
            if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
                raise ValueError('Informe um e-mail válido.')
            if len(password) < 8 or len(password) > 128 or password != data.get('confirm_password'):
                raise ValueError('Use uma senha de 8 a 128 caracteres e confirme a mesma senha.')
            with get_cursor(commit=True) as cur:
                cur.execute('INSERT INTO estabelecimentos (nome,documento,telefone,endereco,cidade,estado) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id', values)
                establishment = cur.fetchone()['id']
                cur.execute('''
                    INSERT INTO usuarios (estabelecimento_id, nome, email, senha_hash, perfil_comercial)
                    VALUES (%s, %s, %s, %s, 'responsavel') RETURNING id
                ''', (establishment, owner, email, generate_password_hash(password)))
                user_id = cur.fetchone()['id']
            session.clear()
            session['usuario_id'] = user_id
            return redirect(url_for('index'))
        except ValueError as exc:
            flash(str(exc), 'erro')
        except psycopg2.IntegrityError:
            flash('Documento ou e-mail já cadastrado.', 'erro')
    return render_template('cadastro_estabelecimento.html')


def send_reset(email, token):
    raise smtplib.SMTPException("Envio real desativado no ambiente do agente.")
    base = os.getenv('APP_BASE_URL', 'http://127.0.0.1:5001').rstrip('/')
    msg = EmailMessage()
    msg['Subject'] = 'Valida+ — Redefinição de senha'
    msg['From'] = os.getenv('MAIL_FROM', os.getenv('SMTP_USER', ''))
    msg['To'] = email
    msg.set_content('Para redefinir sua senha, acesse o link em até uma hora:\n' + base + url_for('redefinir_senha', token=token) + '\nSe não solicitou a alteração, ignore esta mensagem.')
    with smtplib.SMTP(os.environ['SMTP_HOST'], int(os.getenv('SMTP_PORT','587')), timeout=15) as smtp:
        if os.getenv('SMTP_STARTTLS','1') == '1':
            smtp.starttls()
        if os.getenv('SMTP_USER'):
            smtp.login(os.environ['SMTP_USER'], os.environ['SMTP_PASSWORD'])
        smtp.send_message(msg)


@app.route('/recuperar-senha', methods=['GET','POST'])
@app.route('/recuperar_senha.html', methods=['GET','POST'])
def recuperar_senha():
    if request.method == 'POST':
        if not os.getenv('SMTP_HOST') or not (os.getenv('MAIL_FROM') or os.getenv('SMTP_USER')):
            flash('O envio de recuperação ainda não foi configurado. Entre em contato com o responsável pelo sistema.', 'erro')
            return render_template('recuperar_senha.html'), 503
        email = request.form.get('email','').strip().lower()
        try:
            with get_cursor(commit=True) as cur:
                cur.execute('SELECT id FROM usuarios WHERE email=%s AND ativo', (email,))
                user = cur.fetchone()
                if user:
                    cur.execute("SELECT id FROM redefinicoes_senha WHERE usuario_id=%s AND criado_em > CURRENT_TIMESTAMP - INTERVAL '1 minute'", (user['id'],))
                    if not cur.fetchone():
                        token = secrets.token_urlsafe(32)
                        cur.execute('INSERT INTO redefinicoes_senha (usuario_id,token_hash,expira_em) VALUES (%s,%s,%s)', (user['id'],hashlib.sha256(token.encode()).hexdigest(),datetime.now(timezone.utc)+timedelta(hours=1)))
                        send_reset(email, token)
        except (smtplib.SMTPException, OSError):
            flash('O envio está temporariamente indisponível. Tente novamente mais tarde.', 'erro')
            return render_template('recuperar_senha.html'), 503
        flash('Se o e-mail estiver cadastrado, enviaremos as instruções de recuperação.', 'sucesso')
        return redirect(url_for('login'))
    return render_template('recuperar_senha.html')


@app.route('/redefinir-senha/<token>', methods=['GET','POST'])
def redefinir_senha(token):
    digest = hashlib.sha256(token.encode()).hexdigest()
    with get_cursor(commit=True) as cur:
        cur.execute('SELECT id,usuario_id FROM redefinicoes_senha WHERE token_hash=%s AND usado_em IS NULL AND expira_em>CURRENT_TIMESTAMP FOR UPDATE', (digest,))
        reset = cur.fetchone()
        if not reset:
            abort(400, description='Link inválido ou expirado. Solicite uma nova recuperação.')
        if request.method == 'POST':
            password = request.form.get('password','')
            if not 8 <= len(password) <= 128 or password != request.form.get('confirm_password'):
                flash('Use uma senha de 8 a 128 caracteres e repita a mesma senha.', 'erro')
            else:
                cur.execute('UPDATE usuarios SET senha_hash=%s WHERE id=%s', (generate_password_hash(password),reset['usuario_id']))
                cur.execute('UPDATE redefinicoes_senha SET usado_em=CURRENT_TIMESTAMP WHERE usuario_id=%s AND usado_em IS NULL', (reset['usuario_id'],))
                session.clear()
                flash('Senha atualizada. Entre com sua nova senha.', 'sucesso')
                return redirect(url_for('login'))
    return render_template('redefinir_senha.html')


@app.route('/produtos')
@app.route('/produtos.html')
@login_required
def produtos():
    return render_template('produtos.html', reference_date=today_local().isoformat())


def inventory_query(values):
    """Parâmetros locais de consulta; nunca são usados como autoridade de acesso."""
    result = {}
    for key, limit in (('q', 150), ('categoria', 80)):
        value = values.get(key, '').strip()[:limit]
        if value:
            result[key] = value
    for key, allowed in (
        ('filtro', {'vencidos', '7', '8-15', '15', '30', 'mais15', 'atencao'}),
        ('saldo', {'com-saldo', 'zerado', 'sem-lotes'}),
        ('ordenar', {'validade'}),
    ):
        if values.get(key) in allowed:
            result[key] = values[key]
    return result


def inventory_return():
    """Aceita somente retorno ao inventário local, com parâmetros conhecidos."""
    try:
        target = urlsplit(request.args.get('retorno', ''))
    except ValueError:
        return None
    if target.scheme or target.netloc or target.path != '/produtos' or target.fragment:
        return None
    query = urlencode(inventory_query(dict(parse_qsl(target.query))))
    return '/produtos' + ('?' + query if query else '')


@app.route('/validade')
@app.route('/validade.html')
@login_required
def validade():
    query = inventory_query(request.args)
    query.update(saldo='com-saldo', ordenar='validade')
    return redirect('/produtos?' + urlencode(query))
LOT_SQL = '''SELECT l.id,p.id AS product_id,p.nome AS name,p.codigo_barras AS barcode,
    p.categoria AS category,l.numero_lote AS lot,l.quantidade_atual AS quantity,
    l.data_validade::text AS expiry,l.custo_unitario AS cost,l.criado_em AS created
    FROM lotes l JOIN produtos p ON p.id=l.produto_id WHERE p.estabelecimento_id=%s'''


def get_lot(lote_id):
    with get_cursor() as cur:
        cur.execute(LOT_SQL + ' AND l.id=%s', (g.user['estabelecimento_id'], lote_id))
        lot = cur.fetchone()
    if not lot:
        abort(404, description='Lote não encontrado.')
    return lot


@app.route('/lote/<int:lote_id>')
@app.route('/detalhes_lote.html', defaults={'lote_id':None})
@login_required
def detalhes_lote(lote_id):
    if lote_id is None:
        return redirect(url_for('produtos'))
    lot = get_lot(lote_id)
    with get_cursor() as cur:
        cur.execute('SELECT b.quantidade,b.motivo,b.observacao,b.criado_em,u.nome AS responsavel FROM baixas_estoque b LEFT JOIN usuarios u ON u.id=b.usuario_id WHERE b.lote_id=%s ORDER BY b.criado_em DESC', (lote_id,))
        history = cur.fetchall()
    return render_template('detalhes_lote.html', lot=lot, history=history,
                           days=(date.fromisoformat(lot['expiry'])-today_local()).days,
                           inventory_return=inventory_return())


@app.route('/baixa/<int:lote_id>')
@app.route('/confirmacao_baixa.html', defaults={'lote_id':None})
@login_required
def confirmacao_baixa(lote_id):
    if lote_id is None:
        return redirect(url_for('produtos'))
    lot = get_lot(lote_id)
    return render_template('confirmacao_baixa.html', lot=lot,
                           days=(date.fromisoformat(lot['expiry'])-today_local()).days,
                           inventory_return=inventory_return())


def agora_comercial():
    return datetime.now(LOCAL_TZ)


def render_promocoes(produto_id=None, erro=None, dados=None, formulario=None):
    agora = agora_comercial()
    with get_cursor() as cur:
        cur.execute('''
            SELECT id, nome, codigo_barras, categoria, preco_base
            FROM produtos WHERE estabelecimento_id=%s ORDER BY nome, id
        ''', (g.user['estabelecimento_id'],))
        catalogo = cur.fetchall()
        produto = next((item for item in catalogo if item['id'] == produto_id), None)
        if produto is None and produto_id is not None:
            abort(404, description='Produto não encontrado.')
        descontos = []
        if produto is not None:
            cur.execute('''
                SELECT id, tipo, valor, inicio_em, fim_em, encerrado_em
                FROM descontos_produto
                WHERE produto_id=%s ORDER BY inicio_em DESC, id DESC
            ''', (produto['id'],))
            for desconto in cur.fetchall():
                situacao = precos.situacao_desconto(desconto, agora)
                descontos.append(dict(desconto, situacao=situacao))
    return render_template('promocoes.html', catalogo=catalogo, produto=produto,
                           descontos=descontos, erro=erro, dados=dados or {},
                           formulario=formulario, fuso=LOCAL_TZ)


@app.get('/promocoes')
@responsavel_required
def promocoes():
    produto_id = request.args.get('produto', type=int)
    return render_promocoes(produto_id)


def alterar_promocao(produto_id, formulario, operacao):
    dados = request.form
    try:
        with get_cursor(commit=True) as cur:
            produto = precos.bloquear_produto(cur, produto_id, g.user['estabelecimento_id'])
            mensagem = operacao(cur, produto, dados, agora_comercial(), g.user['id'])
    except precos.ErroComercial as erro:
        if erro.status == 404:
            abort(404, description=str(erro))
        return render_promocoes(produto_id, erro, dados, formulario), erro.status
    flash(mensagem, 'sucesso')
    return redirect(url_for('promocoes', produto=produto_id), code=303)


@app.post('/promocoes/<int:produto_id>/preco')
@responsavel_required
def salvar_preco(produto_id):
    return alterar_promocao(produto_id, 'preco', precos.alterar_preco)


@app.post('/promocoes/<int:produto_id>/descontos')
@responsavel_required
def aplicar_desconto(produto_id):
    return alterar_promocao(produto_id, 'desconto', precos.criar_desconto)


@app.post('/promocoes/<int:produto_id>/descontos/<int:desconto_id>/encerrar')
@responsavel_required
def fechar_desconto(produto_id, desconto_id):
    def encerrar(cur, produto, dados, agora, usuario_id):
        return precos.encerrar_desconto(cur, produto, desconto_id, agora, usuario_id)
    return alterar_promocao(produto_id, 'encerrar', encerrar)


@app.get('/api/catalogo')
@login_required
def api_catalogo():
    agora = agora_comercial()
    with get_cursor() as cur:
        cur.execute('''
            SELECT p.id, p.nome AS name, p.categoria AS category, p.codigo_barras AS barcode,
                   p.ativo AS active, p.preco_base, d.id AS promocao_id, d.tipo, d.valor
            FROM produtos p
            LEFT JOIN LATERAL (
                SELECT id, tipo, valor FROM descontos_produto
                WHERE produto_id=p.id AND encerrado_em IS NULL
                  AND inicio_em <= %s AND fim_em > %s
                ORDER BY inicio_em DESC, id DESC LIMIT 1
            ) d ON p.preco_base IS NOT NULL
            WHERE p.estabelecimento_id=%s ORDER BY p.nome, p.id
        ''', (agora, agora, g.user['estabelecimento_id']))
        catalogo = cur.fetchall()
    for produto in catalogo:
        tipo, valor = produto.pop('tipo'), produto.pop('valor')
        produto['produto_id'] = str(produto['id'])
        if produto['promocao_id'] is not None:
            produto['promocao_id'] = str(produto['promocao_id'])
        produto['preco_promocional'] = (
            precos.preco_promocional(produto['preco_base'], tipo, valor) if tipo is not None else None
        )
    return jsonify(catalogo)


@app.get('/vendas', defaults={'area': 'nova'})
@app.get('/vendas/<any(historico,indicadores):area>')
@equipe_comercial_required
def tela_vendas(area):
    if area == 'indicadores' and g.user['perfil_comercial'] != 'responsavel':
        return render_template('erro.html', message='Indicadores disponíveis apenas para o responsável.'), 403
    return render_template('vendas.html', area=area, hoje=today_local().isoformat())


def _executar_comercial(operacao, *argumentos, gravar=False, leitura_consistente=False):
    opcoes_cursor = {'leitura_consistente': True} if leitura_consistente else {}
    try:
        with get_cursor(commit=gravar, **opcoes_cursor) as cur:
            resultado = operacao(cur, g.user['estabelecimento_id'], *argumentos)
    except vendas_operacionais.ErroOperacao as erro:
        if gravar and erro.status in {400, 404, 409}:
            return jsonify(erro=str(erro), operacao_rejeitada=True), erro.status
        return jsonify(erro=str(erro)), erro.status
    except ErroVenda as erro:
        if gravar:
            return jsonify(erro=str(erro), operacao_rejeitada=True), 409
        return jsonify(erro=str(erro)), 409
    except (psycopg2.errors.LockNotAvailable, psycopg2.errors.SerializationFailure,
            psycopg2.errors.DeadlockDetected):
        mensagem = 'Operação temporariamente indisponível.'
        if gravar:
            mensagem += ' Reenvie a mesma chave.'
        return jsonify(erro=mensagem), 503
    if gravar:
        corpo, status = resultado
        return jsonify(corpo), status
    return jsonify(resultado)


@app.get('/api/produtos/<int:produto_id>/lotes-vendaveis')
@equipe_comercial_required
def cotar_venda(produto_id):
    quantidade = request.args.get('quantidade', type=int)
    return _executar_comercial(vendas_operacionais.sugerir, produto_id, quantidade)


@app.post('/api/vendas')
@equipe_comercial_required
def registrar_venda():
    try:
        chave, pedido = vendas_operacionais.ler_venda(request.get_json(silent=True), g.user['estabelecimento_id'])
        impressao = impressao_operacao(pedido)
    except (vendas_operacionais.ErroOperacao, ErroVenda) as erro:
        return jsonify(erro=str(erro), operacao_rejeitada=True), 400
    return _executar_comercial(vendas_operacionais.registrar_venda, g.user['id'], chave, pedido, impressao, gravar=True)


@app.get('/api/vendas')
@equipe_comercial_required
def historico_vendas():
    try:
        periodo = vendas_operacionais.ler_periodo(request.args.get('inicio'), request.args.get('fim'))
        antes = request.args.get('antes_id')
        antes_id = vendas_operacionais.identificador(antes) if antes is not None else None
        filtros = vendas_operacionais.ler_filtros(request.args.get('produto_id'), request.args.get('lote_id'))
    except vendas_operacionais.ErroOperacao as erro:
        return jsonify(erro=str(erro)), 400
    return _executar_comercial(
        vendas_operacionais.historico, periodo, antes_id, g.user['perfil_comercial'] == 'responsavel', filtros,
        leitura_consistente=antes_id is None,
    )


@app.get('/api/vendas/<int:venda_id>')
@equipe_comercial_required
def detalhe_venda(venda_id):
    try:
        venda_id = vendas_operacionais.identificador(venda_id)
    except vendas_operacionais.ErroOperacao as erro:
        return jsonify(erro=str(erro)), 400
    return _executar_comercial(vendas_operacionais.detalhe, venda_id, g.user['perfil_comercial'] == 'responsavel')


@app.post('/api/vendas/<int:venda_id>/estornos')
@responsavel_required
def estornar_venda(venda_id):
    try:
        venda_id = vendas_operacionais.identificador(venda_id)
        chave, motivo, devolucoes = vendas_operacionais.ler_estorno(request.get_json(silent=True))
    except vendas_operacionais.ErroOperacao as erro:
        return jsonify(erro=str(erro), operacao_rejeitada=True), 400
    return _executar_comercial(
        vendas_operacionais.registrar_estorno, g.user['id'], chave, venda_id, motivo, devolucoes, gravar=True,
    )


@app.get('/api/receita-diaria')
@responsavel_required
def receita_diaria():
    try:
        periodo = vendas_operacionais.ler_periodo(request.args.get('inicio'), request.args.get('fim'))
        filtros = vendas_operacionais.ler_filtros(request.args.get('produto_id'), request.args.get('lote_id'))
    except vendas_operacionais.ErroOperacao as erro:
        return jsonify(erro=str(erro)), 400
    return _executar_comercial(vendas_operacionais.receita, periodo, filtros)


@app.route('/api/produtos', methods=['GET','POST'])
@app.get('/api/lotes')
@login_required
def api_produtos():
    establishment = g.user['estabelecimento_id']
    if request.method == 'POST':
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            abort(400, description='Dados inválidos.')
        try:
            name, barcode, category, lot = (text(data,'name',150), text(data,'barcode',50,False), text(data,'category',80), text(data,'lot',80))
            quantity = integer(data.get('quantity'))
            try:
                expiry = new_lot_expiry(data.get('expiry', ''))
            except ValueError as exc:
                return jsonify(erro=str(exc), campo='expiry'), 400
            cost = Decimal(str(data.get('cost','')))
            if not cost.is_finite() or cost < 0 or cost >= Decimal('10000000000') or cost != cost.quantize(Decimal('.01')):
                raise ValueError('Informe um custo válido com até duas casas decimais.')
            with get_cursor(commit=True) as cur:
                # Serializa a criação de produtos do mesmo estabelecimento para evitar duplicatas concorrentes.
                cur.execute('SELECT id FROM estabelecimentos WHERE id=%s FOR UPDATE', (establishment,))
                if barcode:
                    # O código identifica o produto no estabelecimento, independentemente do nome.
                    # Não escolhemos um registro arbitrário quando o legado já contém duplicatas.
                    cur.execute('SELECT id,nome,categoria,ativo FROM produtos WHERE estabelecimento_id=%s AND btrim(codigo_barras)=%s ORDER BY id LIMIT 2', (establishment,barcode))
                    matches = cur.fetchall()
                    if len(matches) > 1:
                        return jsonify(erro='Este código de barras está duplicado nos cadastros existentes. Revise os produtos antes de adicionar outro lote.', campo='barcode'), 409
                    product = matches[0] if matches else None
                    if product:
                        if not product['ativo']:
                            return jsonify(erro='Este código pertence a um produto inativo. Revise o cadastro antes de adicionar um lote.', campo='barcode'), 409
                        normalize = lambda value: ' '.join(value.split()).casefold()
                        if normalize(product['nome']) != normalize(name) or normalize(product['categoria']) != normalize(category):
                            return jsonify(erro=f'Este código de barras já pertence ao produto "{product["nome"]}" (categoria: {product["categoria"]}). Use os dados desse produto para adicionar um novo lote.', campo='barcode'), 409
                else:
                    # Produtos sem código continuam permitidos; o nome identifica o cadastro.
                    cur.execute("SELECT id,categoria,ativo FROM produtos WHERE estabelecimento_id=%s AND lower(nome)=lower(%s) AND COALESCE(btrim(codigo_barras),'')='' ORDER BY id LIMIT 2", (establishment,name))
                    matches = cur.fetchall()
                    if len(matches) > 1:
                        return jsonify(erro='Há mais de um cadastro sem código para este nome. Revise os produtos antes de adicionar outro lote.'), 409
                    product = matches[0] if matches else None
                if product:
                    if not product['ativo']:
                        return jsonify(erro='Este produto está inativo.'), 409
                    product_id = product['id']
                    if product['categoria'].strip().casefold() != category.strip().casefold():
                        raise ValueError('Este produto já está cadastrado em outra categoria.')
                else:
                    cur.execute('INSERT INTO produtos (estabelecimento_id,nome,codigo_barras,categoria) VALUES (%s,%s,%s,%s) RETURNING id', (establishment,name,barcode or None,category))
                    product_id = cur.fetchone()['id']
                cur.execute('INSERT INTO lotes (produto_id,numero_lote,quantidade_inicial,quantidade_atual,custo_unitario,data_validade) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id', (product_id,lot,quantity,quantity,cost,expiry))
                lote_id = cur.fetchone()['id']
            return jsonify(id=lote_id, mensagem='Entrada de estoque registrada com sucesso!'), 201
        except (ValueError, InvalidOperation) as exc:
            return jsonify(erro=str(exc) if isinstance(exc,ValueError) else 'Informe um custo válido.'), 400
        except psycopg2.IntegrityError:
            return jsonify(erro='Este número de lote já existe para o produto.'), 409
    with get_cursor() as cur:
        cur.execute(LOT_SQL + ' ORDER BY l.data_validade,l.id', (establishment,))
        return jsonify(cur.fetchall())


@app.post('/api/produtos/<int:produto_id>/lotes')
@login_required
def adicionar_lote_produto(produto_id):
    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify(erro='Dados inválidos.'), 400

    try:
        numero_lote = text(dados, 'lot', 80)
        quantidade = integer(dados.get('quantity'))
        try:
            validade = new_lot_expiry(dados.get('expiry', ''))
        except ValueError as exc:
            return jsonify(erro=str(exc), campo='expiry'), 400
        custo = Decimal(str(dados.get('cost', '')))

        if (not custo.is_finite() or custo < 0
                or custo >= Decimal('10000000000')
                or custo != custo.quantize(Decimal('0.01'))):
            raise ValueError('Custo unitário inválido.')

    except (ValueError, InvalidOperation) as erro:
        return jsonify(erro=str(erro)), 400

    try:
        with get_cursor(commit=True) as cur:
            cur.execute("""
                SELECT id
                FROM produtos
                WHERE id = %s
                  AND estabelecimento_id = %s
                  AND ativo = TRUE
                FOR UPDATE
            """, (produto_id, g.user['estabelecimento_id']))

            if not cur.fetchone():
                return jsonify(
                    erro='Produto não encontrado ou inativo.'
                ), 404

            cur.execute("""
                SELECT id FROM lotes
                WHERE produto_id = %s AND numero_lote = %s
            """, (produto_id, numero_lote))

            if cur.fetchone():
                return jsonify(
                    erro='Este lote já está cadastrado para o produto.'
                ), 409

            cur.execute("""
                INSERT INTO lotes (
                    produto_id,
                    numero_lote,
                    quantidade_inicial,
                    quantidade_atual,
                    custo_unitario,
                    data_validade
                )
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                produto_id,
                numero_lote,
                quantidade,
                quantidade,
                custo,
                validade
            ))

            novo_id = cur.fetchone()['id']

        return jsonify(
            mensagem='Entrada de estoque registrada com sucesso!',
            lote_id=novo_id
        ), 201

    except psycopg2.IntegrityError:
        return jsonify(
            erro='Não foi possível cadastrar o lote. Verifique se já existe.'
        ), 409


@app.post('/api/lotes/<int:lote_id>/baixas')
@login_required
def api_baixar_lote(lote_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, description='Dados inválidos.')
    try:
        quantity = integer(data.get('quantity'))
        reason = text(data, 'reason', 30)
        note = text(data, 'note', 2000, False)
        operation = text(data, 'operation_key', 64)
        if reason not in {'vencimento', 'avaria', 'perda', 'outro'}:
            raise ValueError('Informe um motivo válido.')
        if str(UUID(operation)) != operation:
            raise ValueError('Chave de operação inválida.')
    except ValueError as exc:
        return jsonify(erro=str(exc)), 400
    with get_cursor(commit=True) as cur:
        cur.execute('''
            SELECT l.quantidade_atual, l.data_validade, l.custo_unitario
            FROM lotes l
            JOIN produtos p ON p.id = l.produto_id
            WHERE l.id = %s AND p.estabelecimento_id = %s
            FOR UPDATE OF l
        ''', (lote_id, g.user['estabelecimento_id']))
        lot = cur.fetchone()
        if not lot:
            abort(404, description='Lote não encontrado.')
        cur.execute(
            'SELECT id FROM baixas_estoque '
            'WHERE lote_id = %s AND chave_operacao = %s',
            (lote_id, operation)
        )
        if cur.fetchone():
            flash('Baixa já registrada.', 'sucesso')
            return jsonify(mensagem='Baixa já registrada.'), 200
        if quantity > lot['quantidade_atual']:
            return jsonify(erro='A quantidade excede o saldo disponível.'), 400
        if reason == 'vencimento' and lot['data_validade'] >= today_local():
            return jsonify(erro='Este lote ainda está no prazo de validade. Confira o motivo da baixa.'), 400
        cur.execute(
            'INSERT INTO baixas_estoque '
            '(lote_id, usuario_id, quantidade, motivo, observacao, custo_unitario, chave_operacao) '
            'VALUES (%s, %s, %s, %s, %s, %s, %s)',
            (lote_id, g.user['id'], quantity, reason, note or None,
             lot['custo_unitario'], operation)
        )
        cur.execute(
            'UPDATE lotes SET quantidade_atual = quantidade_atual - %s, '
            'atualizado_em = CURRENT_TIMESTAMP WHERE id = %s',
            (quantity, lote_id)
        )
    flash('Baixa registrada com sucesso.', 'sucesso')
    return jsonify(mensagem='Baixa registrada com sucesso.'), 200


@app.put('/api/lotes/<int:lote_id>')
@responsavel_required
def atualizar_lote(lote_id):
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        return jsonify(erro='Dados inválidos.'), 400
    try:
        nova_validade = date.fromisoformat(
            str(dados.get('expiry', ''))
        )
    except ValueError:
        return jsonify(erro='Informe uma data válida.'), 400
    with get_cursor(commit=True) as cur:
        cur.execute("""
            UPDATE lotes AS l
            SET data_validade = %s,
                atualizado_em = CURRENT_TIMESTAMP
            FROM produtos AS p
            WHERE l.produto_id = p.id
              AND l.id = %s
              AND p.estabelecimento_id = %s
            RETURNING l.id
        """, (
            nova_validade,
            lote_id,
            g.user['estabelecimento_id']
        ))
        atualizado = cur.fetchone()
    if not atualizado:
        return jsonify(erro='Lote não encontrado.'), 404
    return jsonify(
        mensagem='Lote atualizado com sucesso!'
    ), 200


@app.delete('/api/lotes/<int:lote_id>')
@responsavel_required
def excluir_lote(lote_id):
    with get_cursor(commit=True) as cur:
        cur.execute("""
            SELECT l.id, l.quantidade_inicial,
                   l.quantidade_atual
            FROM lotes AS l
            JOIN produtos AS p ON p.id = l.produto_id
            WHERE l.id = %s
              AND p.estabelecimento_id = %s
            FOR UPDATE OF l
        """, (
            lote_id,
            g.user['estabelecimento_id']
        ))
        lote = cur.fetchone()
        if not lote:
            return jsonify(
                erro='Lote não encontrado.'
            ), 404
        cur.execute("""
            SELECT 1 FROM baixas_estoque
            WHERE lote_id = %s
            LIMIT 1
        """, (lote_id,))
        possui_historico = cur.fetchone() is not None
        if (possui_historico or
                lote['quantidade_inicial'] !=
                lote['quantidade_atual']):
            return jsonify(
                erro='Este lote possui movimentações '
                     'e não pode ser excluído.'
            ), 409
        cur.execute(
            'DELETE FROM lotes WHERE id = %s',
            (lote_id,)
        )
    return jsonify(
        mensagem='Lote excluído com sucesso!'
    ), 200



@app.get('/api/db-check')
@login_required
def db_check():
    with get_cursor() as cur:
        cur.execute("""
            SELECT
                current_database() AS banco,
                current_user AS usuario
        """)

        resultado = cur.fetchone()

        return jsonify(
            ok=True,
            banco=resultado['banco'],
            usuario=resultado['usuario']
        )


if __name__ == '__main__':
    conn = get_connection()
    conn.close()

    print("Ambiente exclusivo do agente validado.")

    app.run(
        host='127.0.0.1',
        port=int(os.getenv('PORT', '5001')),
        debug=False
    )
