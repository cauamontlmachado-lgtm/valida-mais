"""Integração com o PostgreSQL exclusivo do agente.

Os testes utilizam o banco valida_estoque_agente.
As chamadas compartilham uma transação externa
e utilizam savepoints.

Os registros transacionais são revertidos ao final
de cada teste. As sequências de IDs podem avançar.
"""
import hashlib
import os
import sys
import unittest
from contextlib import contextmanager
from datetime import date, timedelta, datetime, timezone
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'valida_mais' / 'valida_mais'))
import app as web
from db import get_connection
from psycopg2.extras import RealDictCursor


class MVPTest(unittest.TestCase):
    def setUp(self):
        self.conn = get_connection()
        self.addCleanup(self.conn.close)
        self.addCleanup(self.conn.rollback)
        self.seq = 0

        @contextmanager
        def cursor(commit=False):
            self.seq += 1
            savepoint = 'test_' + str(self.seq)
            with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute('SAVEPOINT ' + savepoint)
                try:
                    yield cur
                except Exception:
                    cur.execute('ROLLBACK TO SAVEPOINT ' + savepoint)
                    raise
                finally:
                    cur.execute('RELEASE SAVEPOINT ' + savepoint)

        self.addCleanup(patch.stopall)
        self.reference = date(2026, 11, 27)
        patch.object(web, 'today_local', return_value=self.reference).start()
        patch.object(web, 'get_cursor', cursor).start()
        web.app.config['TESTING'] = True
        self.client = web.app.test_client()

    def csrf(self, client=None):
        client = client or self.client
        client.get('/login')
        with client.session_transaction() as sess:
            return sess['_csrf']

    def register(self, client=None, other=False):
        client = client or self.client
        data = dict(store_name='Estabelecimento de teste transacional', owner_name='Responsável',
                    document='52998224725' if not other else '11144477735', phone='11999999999',
                    address='Endereço de teste', city='São Paulo', state='SP',
                    email=('segundo' if other else 'primeiro') + '@example.invalid',
                    password='SenhaDeTeste#123', confirm_password='SenhaDeTeste#123',
                    csrf_token=self.csrf(client))
        response = client.post('/cadastro', data=data)
        self.assertEqual(response.status_code,302, response.get_data(as_text=True))
        return data

    def create_lot(self, client=None, **changes):
        client = client or self.client
        data = dict(name='Produto de teste transacional', barcode='', category='Mercearia',
                    lot='L1', quantity=10, expiry=self.reference.isoformat(), cost='4.50')
        data.update(changes)
        return client.post('/api/produtos', json=data, headers={'X-CSRF-Token':self.csrf(client)})

    def baixa(self, lot, quantity=3, reason='vencimento', key=None, client=None):
        client = client or self.client
        # Simula estoque que venceu depois de uma entrada válida.
        with patch.object(web, 'today_local', return_value=self.reference + timedelta(days=1)):
            return client.post(f'/api/lotes/{lot}/baixas', json=dict(quantity=quantity, reason=reason,
                               note='Teste transacional', operation_key=key or str(uuid4())),
                               headers={'X-CSRF-Token':self.csrf(client)})

    def test_database_identity(self):
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT current_database(), current_user"
            )

            banco, usuario = cur.fetchone()
            self.assertEqual(
                banco,
                "valida_estoque_agente"
            )
            self.assertEqual(
                usuario,
                "valida_agente_000777"
            )

    def test_auth_and_csrf(self):
        self.assertEqual(self.client.get('/').status_code,200)
        self.assertIn('Sobre o Valida+'.lower(),self.client.get('/').get_data(as_text=True).lower())
        self.assertEqual(self.client.get('/painel').status_code,302)
        self.assertEqual(self.client.get('/baixa/1').status_code,302)
        self.assertEqual(self.client.get('/api/produtos').status_code,401)
        self.assertEqual(self.client.get('/api/catalogo').status_code,401)
        self.assertEqual(self.client.post('/cadastro', data={}).status_code,400)

    def test_register_login_and_logout(self):
        data = self.register()
        self.assertEqual(self.client.get('/').status_code,200)
        self.assertEqual(self.client.get('/api/produtos').json,[])
        self.assertEqual(self.client.post('/sair',data={'csrf_token':self.csrf()}).status_code,302)
        token = self.csrf()
        response = self.client.post('/login', data={'email':data['email'], 'password':data['password'], 'csrf_token':token})
        self.assertEqual(response.status_code,302)
        self.assertEqual(self.client.get('/produtos').status_code,200)

    def test_multiple_lots_same_product_and_duplicate(self):
        self.register()
        a = self.create_lot()
        self.assertEqual(a.status_code,201,a.json)
        b = self.create_lot(lot='L2')
        self.assertEqual(b.status_code,201,b.json)
        self.assertEqual(self.create_lot().status_code,409)
        lots = self.client.get('/api/produtos').json
        self.assertEqual(len(lots),2)
        self.assertEqual(lots[0]['product_id'],lots[1]['product_id'])
        self.assertEqual(lots[0]['expiry'],self.reference.isoformat())
        for path in ('/', '/painel', f'/lote/{a.json["id"]}', f'/baixa/{a.json["id"]}'):
            self.assertEqual(self.client.get(path).status_code,200,path)

    def test_legacy_expiry_and_inventory_return(self):
        self.assertEqual(self.client.get('/validade').status_code, 302)
        self.assertIn('login', self.client.get('/validade').location)
        self.register()
        for path in ('/validade', '/validade.html'):
            response = self.client.get(path, query_string={'filtro': 'vencidos', 'q': 'leite', 'categoria': 'Mercearia'})
            self.assertEqual(response.status_code, 302)
            target = urlsplit(response.location)
            self.assertEqual(target.path, '/produtos')
            self.assertEqual(parse_qs(target.query), dict(filtro=['vencidos'], q=['leite'],
                categoria=['Mercearia'], saldo=['com-saldo'], ordenar=['validade']))
        lot = self.create_lot().json['id']
        context = '/produtos?q=teste&filtro=8-15&saldo=com-saldo'
        for path in (f'/lote/{lot}', f'/baixa/{lot}'):
            response = self.client.get(path, query_string={'retorno': context})
            self.assertEqual(response.status_code, 200)
            self.assertIn('filtro=8-15', response.get_data(as_text=True))
            for invalid in ('https://example.invalid/produtos', '//example.invalid/produtos', '/login', '/produtos#externo'):
                html = self.client.get(path, query_string={'retorno': invalid}).get_data(as_text=True)
                self.assertNotIn('example.invalid', html)
                if path.startswith('/baixa'):
                    self.assertIn('data-return=""', html)

    def test_new_lot_expiry_limits_in_both_entries(self):
        self.register()
        yesterday = (self.reference - timedelta(days=1)).isoformat()
        invalid = self.create_lot(name='Entrada rejeitada', expiry=yesterday)
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(invalid.json['campo'], 'expiry')
        self.assertEqual(self.client.get('/api/catalogo').json, [])
        self.assertEqual(self.client.get('/api/lotes').json, [])
        for days in (0, 1):
            expiry = (self.reference + timedelta(days=days)).isoformat()
            created = self.create_lot(lot=f'INICIAL-{days}', expiry=expiry)
            self.assertEqual(created.status_code, 201, created.json)
            if days == 0:
                today_lot = created.json['id']
        product_id = self.client.get('/api/catalogo').json[0]['id']
        target = f'/api/produtos/{product_id}/lotes'
        data = dict(lot='NOVO', quantity=2, cost='1.50', expiry=yesterday)
        response = self.client.post(target, json=data, headers={'X-CSRF-Token': self.csrf()})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json['campo'], 'expiry')
        self.assertEqual(len(self.client.get('/api/lotes').json), 2)
        for days in (0, 1):
            data.update(lot=f'ENTRADA-{days}', expiry=(self.reference + timedelta(days=days)).isoformat())
            response = self.client.post(target, json=data, headers={'X-CSRF-Token': self.csrf()})
            self.assertEqual(response.status_code, 201, response.json)
        # Hoje ainda não permite baixa por vencimento; depois de vencer o lote é preservado.
        lot = today_lot
        self.assertEqual(self.client.post(f'/api/lotes/{lot}/baixas', json=dict(
            quantity=1, reason='vencimento', operation_key=str(uuid4())),
            headers={'X-CSRF-Token': self.csrf()}).status_code, 400)
        with patch.object(web, 'today_local', return_value=self.reference + timedelta(days=2)):
            self.assertEqual(self.client.get(f'/lote/{lot}').status_code, 200)
            self.assertIn('Vencido', self.client.get(f'/baixa/{lot}').get_data(as_text=True))
            self.assertEqual(self.client.post(f'/api/lotes/{lot}/baixas', json=dict(
                quantity=1, reason='vencimento', operation_key=str(uuid4())),
                headers={'X-CSRF-Token': self.csrf()}).status_code, 200)

    def test_catalog_includes_products_without_lots_and_preserves_scope(self):
        self.register()
        first = self.create_lot().json['id']
        self.create_lot(lot='OUTRO')
        with self.client.session_transaction() as sess:
            user_id = sess['usuario_id']
        with self.conn.cursor() as cur:
            cur.execute('SELECT estabelecimento_id FROM usuarios WHERE id=%s', (user_id,))
            establishment = cur.fetchone()[0]
            cur.execute('INSERT INTO produtos (estabelecimento_id,nome,codigo_barras,categoria) VALUES (%s,%s,%s,%s) RETURNING id',
                        (establishment, 'Produto sem lotes', '00001234', 'Mercearia'))
            product_id = cur.fetchone()[0]
        catalog = self.client.get('/api/catalogo').json
        self.assertEqual(len(catalog), 2)
        self.assertTrue(any(p['id'] == product_id and p['barcode'] == '00001234' for p in catalog))
        self.assertEqual(len(self.client.get('/api/produtos').json), 2)
        self.assertEqual(self.baixa(first, quantity=10).status_code, 200)
        self.assertEqual(self.client.get('/api/produtos').json[0]['quantity'], 0)
        self.assertEqual(len(self.client.get('/api/catalogo').json), 2)
        target = f'/api/produtos/{product_id}/lotes'
        data = dict(lot='PRIMEIRO', quantity=3, cost='2.00', expiry=self.reference.isoformat())
        self.assertEqual(self.client.post(target, json=data).status_code, 400)
        other = web.app.test_client()
        self.register(other, other=True)
        self.assertEqual(other.get(f'/api/catalogo?estabelecimento_id={establishment}').json, [])
        self.assertEqual(other.post(target, json=data, headers={'X-CSRF-Token': self.csrf(other)}).status_code, 404)
        self.assertEqual(self.client.post(target, json=data, headers={'X-CSRF-Token': self.csrf()}).status_code, 201)
        self.assertEqual(len(self.client.get('/api/catalogo').json), 2)
        self.assertEqual(len(self.client.get('/api/lotes').json), 3)
        with self.conn.cursor() as cur:
            cur.execute('UPDATE produtos SET ativo=FALSE WHERE id=%s AND estabelecimento_id=%s', (product_id, establishment))
        data['lot'] = 'INATIVO'
        self.assertEqual(self.client.post(target, json=data, headers={'X-CSRF-Token': self.csrf()}).status_code, 404)

    def test_preco_base_permissoes_csrf_e_isolamento(self):
        self.register()
        lote_id = self.create_lot().get_json()['id']
        cadastro = self.client.get('/api/catalogo').get_json()[0]
        produto_id = cadastro['id']
        self.assertIsNone(cadastro['preco_base'])
        preco = f'/promocoes/{produto_id}/preco'

        self.assertEqual(self.client.post(preco, data={'preco_base': '10'}).status_code, 400)
        token = self.csrf()
        for invalido in ('0', '-1', 'NaN', '1.002', '10000000000'):
            with self.subTest(invalido=invalido):
                response = self.client.post(preco, data={'preco_base': invalido, 'csrf_token': token})
                self.assertEqual(response.status_code, 400)
        self.assertIsNone(self.client.get('/api/catalogo').get_json()[0]['preco_base'])
        response = self.client.post(preco, data={'preco_base': '10,50', 'csrf_token': token})
        self.assertEqual(response.status_code, 303)
        self.assertEqual(self.client.get('/api/catalogo').get_json()[0]['preco_base'], '10.50')
        self.assertEqual(self.client.get('/promocoes').status_code, 200)

        outro = web.app.test_client()
        self.register(outro, other=True)
        self.assertEqual(outro.post(preco, data={'preco_base': '99', 'csrf_token': self.csrf(outro)}).status_code, 404)
        self.assertEqual(outro.get(f'/promocoes?produto={produto_id}').status_code, 404)
        self.assertEqual(outro.get('/api/catalogo').get_json(), [])

        with self.client.session_transaction() as sessao:
            responsavel_id = sessao['usuario_id']
        with self.conn.cursor() as cur:
            cur.execute('SELECT estabelecimento_id FROM usuarios WHERE id=%s', (responsavel_id,))
            estabelecimento_id = cur.fetchone()[0]

        for perfil in ('funcionario', None):
            with self.subTest(perfil=perfil), self.conn.cursor() as cur:
                # A conta operacional cria fixtures neste rollback, mas não altera perfis existentes.
                cur.execute("""
                    INSERT INTO usuarios (estabelecimento_id, nome, email, senha_hash, perfil_comercial)
                    VALUES (%s, 'Fixture sem acesso a promoções', %s, 'login-desabilitado', %s) RETURNING id
                """, (estabelecimento_id, f'{uuid4().hex}@example.invalid', perfil))
                usuario_id = cur.fetchone()[0]
                cliente = web.app.test_client()
                with cliente.session_transaction() as sessao:
                    sessao['usuario_id'] = usuario_id
                csrf_perfil = self.csrf(cliente)
                self.assertEqual(cliente.get('/promocoes').status_code, 403)
                self.assertEqual(cliente.post(preco, data={'preco_base': '20', 'csrf_token': csrf_perfil}).status_code, 403)
                self.assertEqual(cliente.post(f'/promocoes/{produto_id}/descontos', data={'csrf_token': csrf_perfil}).status_code, 403)
                self.assertEqual(cliente.post(f'/promocoes/{produto_id}/descontos/1/encerrar', data={'csrf_token': csrf_perfil}).status_code, 403)
                self.assertEqual(cliente.get('/api/catalogo').get_json()[0]['preco_base'], '10.50')
                for metodo in ('PUT', 'DELETE'):
                    self.assertEqual(cliente.open(f'/api/lotes/{lote_id}', method=metodo,
                                                   headers={'X-CSRF-Token': csrf_perfil}).status_code, 403)

    def test_descontos_vigencia_sobreposicao_e_historico(self):
        self.register()
        self.create_lot()
        produto_id = self.client.get('/api/catalogo').get_json()[0]['id']
        url = f'/promocoes/{produto_id}'
        token = self.csrf()
        agora = datetime(2026, 11, 27, 10, tzinfo=web.LOCAL_TZ)

        def preco(valor):
            return self.client.post(url + '/preco', data=dict(csrf_token=token, preco_base=valor))

        def desconto(tipo, valor, inicio, fim):
            return self.client.post(url + '/descontos', data=dict(csrf_token=token, tipo=tipo,
                                    valor=valor, inicio=inicio, fim=fim))

        with patch.object(web, 'agora_comercial', return_value=agora) as relogio:
            self.assertEqual(preco('10').status_code, 303)
            self.assertEqual(desconto('percentual', '100', '', '2026-11-27T11:00').status_code, 400)
            self.assertEqual(desconto('fixo', '10', '', '2026-11-27T11:00').status_code, 400)
            self.assertEqual(desconto('fixo', '1', '', '').status_code, 400)
            self.assertEqual(desconto('fixo', '3', '2026-11-27T11:00', '2026-11-27T12:00').status_code, 303)
            self.assertEqual(desconto('percentual', '50', '2026-11-27T11:30', '2026-11-27T12:30').status_code, 409)
            self.assertEqual(preco('3').status_code, 409)
            self.assertEqual(desconto('percentual', '50', '2026-11-27T12:00', '2026-11-27T13:00').status_code, 303)
            self.assertIn('Programado', self.client.get(f'/promocoes?produto={produto_id}').text)
            self.assertIsNone(self.client.get('/api/catalogo').get_json()[0]['preco_promocional'])

            relogio.return_value = agora + timedelta(hours=1)
            self.assertEqual(self.client.get('/api/catalogo').get_json()[0]['preco_promocional'], '7.00')
            with self.conn.cursor() as cur:
                cur.execute("SELECT id FROM descontos_produto WHERE produto_id=%s AND tipo='fixo'", (produto_id,))
                desconto_id = cur.fetchone()[0]
            encerrar = url + f'/descontos/{desconto_id}/encerrar'
            self.assertEqual(self.client.post(encerrar, data=dict(csrf_token=token)).status_code, 303)
            self.assertIn('Encerrado antecipadamente', self.client.get(f'/promocoes?produto={produto_id}').text)
            self.assertEqual(self.client.post(encerrar, data=dict(csrf_token=token)).status_code, 409)
            self.assertEqual(desconto('fixo', '1', '', '2026-11-27T12:00').status_code, 303)
            self.assertEqual(self.client.get('/api/catalogo').get_json()[0]['preco_promocional'], '9.00')

            relogio.return_value = agora + timedelta(hours=2)
            self.assertEqual(self.client.get('/api/catalogo').get_json()[0]['preco_promocional'], '5.00')
            self.assertIn('Expirado', self.client.get(f'/promocoes?produto={produto_id}').text)
            self.assertEqual(desconto('fixo', '2', '2026-11-27T14:00', '2026-11-27T15:00').status_code, 303)
            with self.conn.cursor() as cur:
                cur.execute('SELECT MAX(id) FROM descontos_produto WHERE produto_id=%s', (produto_id,))
                programado_id = cur.fetchone()[0]
            self.assertEqual(self.client.post(url + f'/descontos/{programado_id}/encerrar',
                                             data=dict(csrf_token=token)).status_code, 303)
            self.assertIn('Cancelado', self.client.get(f'/promocoes?produto={produto_id}').text)
            self.assertEqual(desconto('fixo', '2', '2026-11-27T14:00', '2026-11-27T15:00').status_code, 303)
            with self.conn.cursor() as cur:
                cur.execute('SELECT fim_em, encerrado_em FROM descontos_produto WHERE id=%s', (desconto_id,))
                fim_original, encerramento = cur.fetchone()
                self.assertEqual(fim_original, agora + timedelta(hours=2))
                self.assertEqual(encerramento, agora + timedelta(hours=1))

    def test_successful_baixa_feedback_and_repeated_confirmation(self):
        self.register()
        lot = self.create_lot().json['id']
        key = str(uuid4())
        self.assertEqual(self.baixa(lot, key=key).status_code, 200)
        html = self.client.get(f'/lote/{lot}').get_data(as_text=True)
        self.assertIn('Baixa registrada com sucesso.', html)
        self.assertNotIn('Baixa registrada com sucesso.', self.client.get(f'/lote/{lot}').get_data(as_text=True))
        self.assertEqual(self.baixa(lot, key=key).status_code, 200)
        self.assertIn('Baixa já registrada.', self.client.get(f'/lote/{lot}').get_data(as_text=True))
        self.assertEqual(self.client.get('/api/lotes').json[0]['quantity'], 7)
        with self.conn.cursor() as cur:
            cur.execute('SELECT COUNT(*) FROM baixas_estoque WHERE lote_id=%s', (lot,))
            self.assertEqual(cur.fetchone()[0], 1)

    def test_dashboard_recent_history_limit_order_and_isolation(self):
        self.register()
        lot = self.create_lot(quantity=12, lot='HISTORICO-PRINCIPAL').json['id']
        keys = []
        for _ in range(6):
            key = str(uuid4())
            keys.append(key)
            self.assertEqual(self.baixa(lot, quantity=2, key=key).status_code, 200)
        # A mesma data exercita o desempate por identificador; só dados deste teste.
        with self.conn.cursor() as cur:
            for index, key in enumerate(keys):
                cur.execute('UPDATE baixas_estoque SET criado_em=%s, observacao=%s WHERE lote_id=%s AND chave_operacao=%s',
                            (datetime(2026, 11, 26, 15, tzinfo=timezone.utc), f'Evento {index}', lot, key))
        from flask import template_rendered
        captured = []
        def capture(sender, template, context, **extra):
            if template.name == 'index_1.html':
                captured.append(context['recent_history'])
        template_rendered.connect(capture, web.app)
        try:
            html = self.client.get('/painel').get_data(as_text=True)
            self.assertIn('HISTORICO-PRINCIPAL', html)
            self.assertIn('26/11/2026 12:00', html)
            self.assertEqual(len(captured[-1]), 5)
            self.assertEqual([entry['id'] for entry in captured[-1]], sorted([entry['id'] for entry in captured[-1]], reverse=True))
            with self.conn.cursor() as cur:
                cur.execute('SELECT id FROM baixas_estoque WHERE lote_id=%s ORDER BY id DESC LIMIT 5', (lot,))
                self.assertEqual([entry['id'] for entry in captured[-1]], [row[0] for row in cur.fetchall()])
            self.assertEqual(self.client.get('/api/produtos').json[0]['quantity'], 0)
            other = web.app.test_client()
            self.register(other, other=True)
            self.assertNotIn('HISTORICO-PRINCIPAL', other.get('/painel').get_data(as_text=True))
            self.assertEqual(captured[-1], [])
        finally:
            template_rendered.disconnect(capture, web.app)

    def test_barcode_cannot_identify_different_products(self):
        self.register()
        first = self.create_lot(barcode='0012345678901')
        self.assertEqual(first.status_code,201)
        response = self.create_lot(name='Outro produto',lot='L2',barcode='0012345678901')
        self.assertEqual(response.status_code,409,response.json)
        self.assertEqual(response.json['campo'],'barcode')
        self.assertEqual(len(self.client.get('/api/produtos').json),1)
        response = self.create_lot(category='Bebidas',lot='L2',barcode='0012345678901')
        self.assertEqual(response.status_code,409)
        response = self.create_lot(name='PRODUTO DE TESTE TRANSACIONAL',lot='L2',barcode=' 0012345678901 ')
        self.assertEqual(response.status_code,201,response.json)
        lots = self.client.get('/api/produtos').json
        self.assertEqual(lots[0]['product_id'],lots[1]['product_id'])

    def test_existing_duplicate_barcode_is_not_silently_merged(self):
        self.register()
        lot_id = self.create_lot(barcode='0012345678901').json['id']
        with self.client.session_transaction() as sess:
            user_id = sess['usuario_id']
        with self.conn.cursor() as cur:
            cur.execute('SELECT estabelecimento_id FROM usuarios WHERE id=%s',(user_id,))
            establishment = cur.fetchone()[0]
            cur.execute('INSERT INTO produtos (estabelecimento_id,nome,categoria,codigo_barras) VALUES (%s,%s,%s,%s)',(establishment,'Outro cadastro legado','Mercearia','0012345678901'))
        response = self.create_lot(lot='L2',barcode='0012345678901')
        self.assertEqual(response.status_code,409,response.json)
        self.assertIn('duplicado',response.json['erro'])
        self.assertEqual(self.client.get('/api/produtos').json[0]['id'],lot_id)
        with self.conn.cursor() as cur:
            cur.execute('SELECT COUNT(*) FROM produtos WHERE estabelecimento_id=%s',(establishment,))
            self.assertEqual(cur.fetchone()[0],2)

    def test_barcode_can_exist_in_different_establishments(self):
        self.register()
        self.assertEqual(self.create_lot(barcode='0012345678901').status_code,201)
        other = web.app.test_client()
        self.register(other,other=True)
        self.assertEqual(self.create_lot(client=other,barcode='0012345678901').status_code,201)

    def test_different_products_without_barcode_remain_allowed(self):
        self.register()
        self.assertEqual(self.create_lot().status_code,201)
        self.assertEqual(self.create_lot(name='Produto sem código diferente').status_code,201)
        self.assertEqual(len(self.client.get('/api/produtos').json),2)

    def test_validation_does_not_save_invalid_products(self):
        self.register()
        for changes in ({'quantity':0},{'quantity':1.5},{'cost':'NaN'},{'cost':'-1'}, {'cost':'1.234'},{'expiry':'invalida'},{'name':''}):
            self.assertEqual(self.create_lot(**changes).status_code,400,changes)
        self.assertEqual(self.client.get('/api/produtos').json,[])

    def test_partial_full_and_repeated_baixa(self):
        self.register()
        lot = self.create_lot().json['id']
        key = str(uuid4())
        self.assertEqual(self.baixa(lot,key=key).status_code,200)
        self.assertEqual(self.baixa(lot,key=key).status_code,200)
        self.assertEqual(self.client.get('/api/produtos').json[0]['quantity'],7)
        self.assertEqual(self.baixa(lot,quantity=8).status_code,400)
        self.assertEqual(self.baixa(lot,quantity=7).status_code,200)
        self.assertEqual(self.client.get('/api/produtos').json[0]['quantity'],0)
        self.assertIn('Teste transacional', self.client.get(f'/lote/{lot}').get_data(as_text=True))
        confirmation = self.client.get(f'/baixa/{lot}').get_data(as_text=True)
        self.assertIn('Este lote está sem estoque.', confirmation)
        self.assertRegex(confirmation, r'id="discard-quantity"[^>]*disabled')
        self.assertRegex(confirmation, r'type="submit"[^>]*disabled')

    def test_confirmation_expiry_and_identification(self):
        self.register()
        reference = date(2026, 11, 26)
        for days, label in [(-1, 'Vencido'), (0, 'Vence hoje'), (1, 'Urgente'),
                            (7, 'Urgente'), (8, 'Próximo'), (15, 'Próximo'), (16, 'No prazo')]:
            with self.subTest(days=days):
                expiry = (reference + timedelta(days=days)).isoformat()
                with patch.object(web, 'today_local', return_value=min(reference, date.fromisoformat(expiry))):
                    lot = self.create_lot(lot=f'VALIDADE-{days}', expiry=expiry).json['id']
                with patch.object(web, 'today_local', return_value=reference):
                    response = self.client.get(f'/baixa/{lot}')
                self.assertEqual(response.status_code, 200)
                html = response.get_data(as_text=True)
                self.assertIn('Produto de teste transacional', html)
                self.assertIn(f'VALIDADE-{days}', html)
                self.assertIn(f'<time datetime="{expiry}">', html)
                self.assertIn(f'>{label}</span>', html)
                self.assertIn('10 unidades', html)
                self.assertIn('Quantidade que será retirada', html)
                self.assertIn('Confirmar baixa', html)

    def test_establishment_isolation(self):
        self.register()
        lot = self.create_lot().json['id']
        other = web.app.test_client()
        self.register(other,other=True)
        self.assertEqual(other.get('/api/produtos').json,[])
        self.assertEqual(other.get(f'/lote/{lot}').status_code,404)
        self.assertEqual(other.get(f'/baixa/{lot}').status_code,404)
        self.assertEqual(self.baixa(lot,client=other).status_code,404)

    def test_future_expiry_and_non_expiry_loss(self):
        self.register()
        lot = self.create_lot(expiry=(self.reference+timedelta(days=30)).isoformat()).json['id']
        self.assertEqual(self.baixa(lot).status_code,400)
        self.assertEqual(self.baixa(lot,reason='avaria').status_code,200)

    def test_duplicate_registration_rolls_back_establishment(self):
        data = self.register()
        self.client.post('/sair',data={'csrf_token':self.csrf()})
        data['document'] = '11144477735'
        data['csrf_token'] = self.csrf()
        response = self.client.post('/cadastro',data=data)
        self.assertIn('Documento ou e-mail já cadastrado.',response.get_data(as_text=True))
        with self.conn.cursor() as cur:
            cur.execute('SELECT COUNT(*) FROM estabelecimentos WHERE documento=%s',(data['document'],))
            self.assertEqual(cur.fetchone()[0],0)

    def test_recovery_missing_configuration_is_honest(self):
        with patch.dict(os.environ, {'SMTP_HOST':''}):
            response = self.client.post('/recuperar-senha',data={'email':'primeiro@example.invalid','csrf_token':self.csrf()})
        self.assertEqual(response.status_code,503)
        self.assertIn('ainda não foi configurado',response.get_data(as_text=True))

    def test_recovery_blocks_smtp_with_complete_configuration(self):
        data = self.register()
        configuration = {
            'SMTP_HOST': 'smtp.example.invalid',
            'SMTP_PORT': '587',
            'SMTP_USER': 'remetente@example.invalid',
            'SMTP_PASSWORD': 'senha-ficticia-sem-acesso',
            'SMTP_STARTTLS': '1',
            'MAIL_FROM': 'remetente@example.invalid',
            'APP_BASE_URL': 'http://127.0.0.1:5001',
        }
        with patch.dict(os.environ, configuration), \
                patch.object(web.smtplib, 'SMTP') as smtp, \
                patch.object(web.smtplib, 'SMTP_SSL') as smtp_ssl, \
                patch.object(web, 'send_reset', wraps=web.send_reset) as send_reset:
            response = self.client.post('/recuperar-senha', data={
                'email': data['email'], 'csrf_token': self.csrf(),
            })
        send_reset.assert_called_once()
        smtp.assert_not_called()
        smtp_ssl.assert_not_called()
        self.assertEqual(response.status_code, 503)
        self.assertIn('temporariamente indisponível', response.get_data(as_text=True))

    def test_reset_link_works_once(self):
        data = self.register()
        with self.client.session_transaction() as sess:
            user = sess['usuario_id']
        self.client.post('/sair',data={'csrf_token':self.csrf()})
        token = 'token-de-teste'
        with self.conn.cursor() as cur:
            cur.execute('INSERT INTO redefinicoes_senha (usuario_id,token_hash,expira_em) VALUES (%s,%s,%s)',
                        (user,hashlib.sha256(token.encode()).hexdigest(),datetime.now(timezone.utc)+timedelta(hours=1)))
        path = '/redefinir-senha/' + token
        self.assertEqual(self.client.get(path).status_code,200)
        result = self.client.post(path,data={'password':'OutraSenha#456','confirm_password':'OutraSenha#456','csrf_token':self.csrf()})
        self.assertEqual(result.status_code,302)
        self.assertEqual(self.client.get(path).status_code,400)
        result = self.client.post('/login',data={'email':data['email'],'password':'OutraSenha#456','csrf_token':self.csrf()})
        self.assertEqual(result.status_code,302)


if __name__ == '__main__':
    unittest.main(verbosity=2)
