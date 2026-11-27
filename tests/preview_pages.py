"""Servidor temporário de inspeção visual. Não acessa nem grava no banco.

Os dados abaixo são fixtures de teste, visíveis somente neste servidor separado.
O servidor principal continua usando exclusivamente os registros reais.
"""
import sys
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'valida_mais' / 'valida_mais'))
import app as web
from flask import Flask, g, jsonify, render_template, request, session
from werkzeug.serving import make_server

preview = Flask(__name__, static_folder=web.ROOT.parent / 'static', static_url_path='/static')
now = datetime.now(web.LOCAL_TZ)
lot = dict(id=1, product_id=1, name='Produto de verificação', barcode='0012345678901',
           category='Mercearia', lot='VERIFICACAO', quantity=10, cost=Decimal('4.50'),
           expiry=(now.date()-timedelta(days=1)).isoformat(), created=now)

@preview.get('/api/produtos')
def products():
    return jsonify([lot, {**lot, 'id':2, 'expiry':(now.date()+timedelta(days=3)).isoformat()},
                    {**lot, 'id':3, 'expiry':(now.date()+timedelta(days=30)).isoformat()}])

@preview.get('/api/catalogo')
def catalog():
    return jsonify([dict(id=1, name=lot['name'], barcode=lot['barcode'],
                         category=lot['category'], active=True)])

@preview.get('/')
@preview.get('/<path:path>')
def page(path=''):
    legacy_expiry = path in ('validade', 'validade.html')
    if path == 'produtos.html':
        path = 'produtos'
    pages = {'':'sobre_nos.html','login':'login.html','cadastro':'cadastro_estabelecimento.html',
             'recuperar-senha':'recuperar_senha.html','redefinir-senha':'redefinir_senha.html',
             'painel':'index_1.html','produtos':'produtos.html',
             'lote/1':'detalhes_lote.html','baixa/1':'confirmacao_baixa.html'}
    template = pages.get(path)
    if template is None and not legacy_expiry:
        return '',404
    fixture = lot
    days = -1
    if path == 'baixa/1':
        scenario = request.args.get('cenario', '')
        days = {'hoje': 0, 'amanha': 1, '7dias': 7, '8dias': 8,
                '15dias': 15, 'no-prazo': 16}.get(scenario, -1)
        fixture = {**lot, 'expiry': (now.date()+timedelta(days=days)).isoformat()}
        if scenario == 'zerado':
            fixture['quantity'] = 0
        if scenario == 'nome-longo':
            fixture.update(name='Produto de verificação com nome muito longo para testar leitura em telas pequenas ' * 2,
                           lot='LOTE' * 30)
    with web.app.test_request_context(request.full_path):
        g.user = None if path in ('','login','cadastro','recuperar-senha','redefinir-senha') else dict(
            id=1, estabelecimento_id=1, nome='Verificação', estabelecimento='Ambiente de teste')
        session['_csrf'] = 'preview-only'
        if legacy_expiry:
            return web.validade()
        if path not in ('painel', 'produtos'):
            web.flash('Operação concluída.', 'sucesso')
            web.flash('Confira os dados informados.', 'erro')
        recent = [dict(id=i, lote_id=1, quantidade=i, motivo='avaria',
                       criado_em=now-timedelta(minutes=i), produto=lot['name'],
                       numero_lote=lot['lot'], responsavel='Responsável de teste')
                  for i in range(1, 6)]
        if request.args.get('cenario') == 'sem-baixas':
            recent = []
        return render_template(template, lot=fixture, days=days, history=[],
                               recent_history=recent, local_tz=web.LOCAL_TZ,
                               reference_date=now.date().isoformat(),
                               inventory_return=web.inventory_return())

if __name__ == '__main__':
    server = make_server('127.0.0.1', 0, preview)
    print('PORT=' + str(server.server_port), flush=True)
    server.serve_forever()
