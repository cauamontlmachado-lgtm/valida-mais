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
                    lot='L1', quantity=10, expiry=(date.today()-timedelta(days=1)).isoformat(), cost='4.50')
        data.update(changes)
        return client.post('/api/produtos', json=data, headers={'X-CSRF-Token':self.csrf(client)})

    def baixa(self, lot, quantity=3, reason='vencimento', key=None, client=None):
        client = client or self.client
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
        self.assertEqual(self.client.get('/api/produtos').status_code,401)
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
        self.assertEqual(lots[0]['expiry'],(date.today()-timedelta(days=1)).isoformat())
        for path in ('/', '/validade', f'/lote/{a.json["id"]}', f'/baixa/{a.json["id"]}'):
            self.assertEqual(self.client.get(path).status_code,200,path)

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

    def test_establishment_isolation(self):
        self.register()
        lot = self.create_lot().json['id']
        other = web.app.test_client()
        self.register(other,other=True)
        self.assertEqual(other.get('/api/produtos').json,[])
        self.assertEqual(other.get(f'/lote/{lot}').status_code,404)
        self.assertEqual(self.baixa(lot,client=other).status_code,404)

    def test_future_expiry_and_non_expiry_loss(self):
        self.register()
        lot = self.create_lot(expiry=(date.today()+timedelta(days=30)).isoformat()).json['id']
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
