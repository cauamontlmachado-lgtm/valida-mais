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
from flask import Flask, g, jsonify, render_template, session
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

@preview.get('/')
@preview.get('/<path:path>')
def page(path=''):
    pages = {'':'sobre_nos.html','login':'login.html','cadastro':'cadastro_estabelecimento.html',
             'recuperar-senha':'recuperar_senha.html','redefinir-senha':'redefinir_senha.html',
             'painel':'index_1.html','produtos':'produtos.html','validade':'validade.html',
             'lote/1':'detalhes_lote.html','baixa/1':'confirmacao_baixa.html'}
    template = pages.get(path)
    if template is None:
        return '',404
    with web.app.test_request_context('/'+path):
        g.user = None if path in ('','login','cadastro','recuperar-senha','redefinir-senha') else dict(
            id=1, estabelecimento_id=1, nome='Verificação', estabelecimento='Ambiente de teste')
        session['_csrf'] = 'preview-only'
        web.flash('Operação concluída.', 'sucesso')
        web.flash('Confira os dados informados.', 'erro')
        return render_template(template, lot=lot, days=-1, history=[])

if __name__ == '__main__':
    server = make_server('127.0.0.1', 0, preview)
    print('PORT=' + str(server.server_port), flush=True)
    server.serve_forever()
