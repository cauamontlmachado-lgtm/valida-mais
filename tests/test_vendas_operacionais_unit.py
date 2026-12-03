"""Fluxos Flask e transações usando apenas cursores simulados."""

import os
import sys
import unittest
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from unittest.mock import call, patch
from zoneinfo import ZoneInfo

from valida_mais.valida_mais import vendas
from valida_mais.valida_mais import vendas_operacionais as operacoes

# O aplicativo suporta a importação histórica feita pelos entrypoints do projeto.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'valida_mais' / 'valida_mais'))
with patch.dict(os.environ, {'SECRET_KEY': 'somente-fixture-ficticia-de-teste'}):
    with patch('psycopg2.connect', side_effect=AssertionError('PostgreSQL bloqueado no teste')):
        import app as web
        import db


FUSO = ZoneInfo('America/Sao_Paulo')
AGORA = datetime(2026, 11, 27, 15, tzinfo=FUSO)
CHAVE = 'af9c1463-65c7-4cc1-a535-732ff2037c65'
LOJA = 41
VENDA = 301


def lote(lote_id, produto, saldo=5, validade=AGORA.date()):
    return dict(id=lote_id, produto_id=produto, numero_lote=f'L{lote_id}',
                data_validade=validade, quantidade_atual=saldo)


class CursorSimulado:
    def __init__(self, caso, instrucoes):
        self.caso = caso
        self.instrucoes = list(instrucoes)
        self.resposta = None
        self.rowcount = -1
        self.chamadas = []

    def execute(self, sql, parametros=None):
        sql = ' '.join(sql.split())
        self.caso.assertTrue(self.instrucoes, f'Consulta inesperada: {sql}')
        trecho, self.resposta = self.instrucoes.pop(0)
        self.caso.assertIn(trecho, sql)
        self.chamadas.append((sql, parametros))
        if isinstance(self.resposta, Exception):
            raise self.resposta
        self.rowcount = self.resposta if type(self.resposta) is int else -1

    def fetchone(self):
        return self.resposta

    def fetchall(self):
        return self.resposta


class ConexaoSimulada:
    def __init__(self, cursor):
        self.cursor_interno = cursor
        self.confirmacoes = 0
        self.reversoes = 0
        self.fechada = False

    @contextmanager
    def cursor(self, **kwargs):
        yield self.cursor_interno

    def commit(self):
        self.confirmacoes += 1

    def rollback(self):
        self.reversoes += 1

    def close(self):
        self.fechada = True


class VendaOperacionalTest(unittest.TestCase):
    def setUp(self):
        self.client = web.app.test_client()
        with self.client.session_transaction() as sessao:
            sessao['usuario_id'] = 11
            sessao['_csrf'] = 'token-da-fixture'
        self.headers = {'X-CSRF-Token': 'token-da-fixture'}
        self.perfil = 'responsavel'
        conexao = patch('psycopg2.connect', side_effect=AssertionError('PostgreSQL bloqueado'))
        conexao.start()
        self.addCleanup(conexao.stop)
        patch_relogio = patch.object(web.vendas_operacionais, 'datetime', wraps=datetime)
        relogio = patch_relogio.start()
        self.addCleanup(patch_relogio.stop)
        relogio.now.return_value = AGORA

    def pedir(self, metodo, url, instrucoes, json=None, headers=None):
        sessao = CursorSimulado(self, [('WHERE u.id=%s AND u.ativo', {
            'id': 11, 'estabelecimento_id': LOJA, 'perfil_comercial': self.perfil,
        })])
        operacao = CursorSimulado(self, instrucoes)
        conexoes = [ConexaoSimulada(sessao), ConexaoSimulada(operacao)]
        with patch.object(db, 'get_connection', side_effect=conexoes if instrucoes else [conexoes[0]]) as conectar:
            resposta = self.client.open(url, method=metodo, json=json, headers=self.headers if headers is None else headers)
        self.chamadas_conexao = conectar.call_args_list
        self.assertFalse(operacao.instrucoes)
        return resposta, conexoes[1], operacao.chamadas

    def carga_venda(self):
        preco7 = vendas.cotar_preco(7, Decimal('10.01'), vendas.DescontoAplicado(100, 'percentual', Decimal('50')))
        preco8 = vendas.cotar_preco(8, Decimal('0.21'))
        return {'chave_operacao': CHAVE, 'itens': [
            {'produto_id': '8', 'quantidade': 1, 'cotacao': vendas.referencia_cotacao(preco8),
             'lotes': [{'lote_id': '13', 'quantidade': 1}]},
            {'produto_id': '7', 'quantidade': 3, 'cotacao': vendas.referencia_cotacao(preco7),
             'lotes': [{'lote_id': '12', 'quantidade': 1}, {'lote_id': '11', 'quantidade': 2}]},
        ]}

    def inicio_venda(self, saldo=5, promocao_id=100):
        return [
            ('INSERT INTO public.idempotencia_comercial', {'chave': CHAVE}),
            ('ORDER BY p.id FOR UPDATE OF p', [
                {'id': 7, 'preco_base': Decimal('10.01'), 'ativo': True},
                {'id': 8, 'preco_base': Decimal('0.21'), 'ativo': True},
            ]),
            ('ORDER BY l.id FOR UPDATE OF l', [lote(11, 7), lote(12, 7), lote(13, 8, saldo)]),
            ('FROM public.descontos_produto', [{'id': promocao_id, 'produto_id': 7, 'tipo': 'percentual',
                                               'valor': Decimal('50')}]),
            ('SELECT nextval(', {'id': VENDA}),
        ]

    def fim_venda(self):
        return [
            ('INSERT INTO public.vendas', None),
            ('INSERT INTO public.venda_itens', None),
            ('INSERT INTO public.venda_alocacoes', None),
            ('UPDATE public.lotes', 1),
            ('INSERT INTO public.venda_alocacoes', None),
            ('UPDATE public.lotes', 1),
            ('INSERT INTO public.venda_itens', None),
            ('INSERT INTO public.venda_alocacoes', None),
            ('UPDATE public.lotes', 1),
            ('UPDATE public.idempotencia_comercial', 1),
        ]

    def test_preview_fefo_e_promocao(self):
        instr = [
            ('ORDER BY p.id FOR UPDATE OF p', [{'id': 7, 'preco_base': Decimal('10.01'), 'ativo': True}]),
            ('ORDER BY l.id', [lote(10, 7, 5, date(2026, 11, 28)), lote(11, 7, 2)]),
            ('FROM public.descontos_produto', [{'id': 100, 'produto_id': 7, 'tipo': 'percentual',
                                               'valor': Decimal('50')}]),
        ]
        resposta, _, chamadas = self.pedir('GET', '/api/produtos/7/lotes-vendaveis?quantidade=3', instr)
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json['promocao_id'], '100')
        self.assertEqual(resposta.json['sugestao'], [{'lote_id': '11', 'quantidade': 2},
                                                    {'lote_id': '10', 'quantidade': 1}])
        self.assertEqual(chamadas[0][1], (LOJA, [7]))

    def test_venda_multi_item_confirma_preco_e_lotes_na_mesma_transacao(self):
        self.perfil = 'funcionario'
        resposta, db_falso, chamadas = self.pedir('POST', '/api/vendas', self.inicio_venda() + self.fim_venda(),
                                                  self.carga_venda())
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json['total'], '15.21')
        self.assertEqual(chamadas[1][1], (LOJA, [7, 8]))
        self.assertEqual(chamadas[2][1], (LOJA, [11, 12, 13]))
        self.assertEqual(chamadas[6][1][-5:], (100, 'percentual', Decimal('50.00'), Decimal('5.01'), Decimal('5.00')))
        self.assertEqual((db_falso.confirmacoes, db_falso.reversoes, db_falso.fechada), (1, 0, True))
        self.assertEqual(self.chamadas_conexao, [call(), call()])

    def test_saldo_insuficiente_e_promocao_trocada_revertem_reserva(self):
        for dados in ({'saldo': 0}, {'promocao_id': 101}):
            with self.subTest(dados=dados):
                resposta, db_falso, _ = self.pedir('POST', '/api/vendas', self.inicio_venda(**dados), self.carga_venda())
                self.assertEqual(resposta.status_code, 409)
                self.assertTrue(resposta.json['operacao_rejeitada'])
                self.assertEqual((db_falso.confirmacoes, db_falso.reversoes), (0, 1))

    def test_falha_depois_da_primeira_escrita_reverte_transacao(self):
        instr = self.inicio_venda() + self.fim_venda()[:6]
        instr[-1] = ('UPDATE public.lotes', 0)
        resposta, db_falso, _ = self.pedir('POST', '/api/vendas', instr, self.carga_venda())
        self.assertEqual(resposta.status_code, 409)
        self.assertEqual((db_falso.confirmacoes, db_falso.reversoes), (0, 1))

    def test_replay_retorna_resposta_original_e_divergencia_409(self):
        dados = self.carga_venda()
        _, pedido = operacoes.ler_venda(dados, LOJA)
        impressao = vendas.impressao_operacao(pedido)
        for impressao_salva, status in ((impressao, 201), ('a' * 64, 409)):
            inscricao = {'versao_impressao': 1, 'impressao': impressao_salva, 'status_http': 201,
                         'resposta': {'venda_id': '1', 'total': '99.05'}}
            instr = [('INSERT INTO public.idempotencia_comercial', None),
                     ('SELECT versao_impressao', inscricao)]
            resposta, db_falso, chamadas = self.pedir('POST', '/api/vendas', instr, dados)
            self.assertEqual(resposta.status_code, status)
            self.assertEqual(chamadas[1][1], (LOJA, 'venda', CHAVE))
            if status == 201:
                self.assertEqual(resposta.json, inscricao['resposta'])
            else:
                self.assertEqual(db_falso.reversoes, 1)

    def inicio_estorno(self, duplicado=False):
        return [('INSERT INTO public.idempotencia_comercial', {'chave': CHAVE}),
                ('FROM public.vendas WHERE estabelecimento_id=%s AND id=%s FOR UPDATE', {'total': Decimal('15.21')}),
                ('SELECT 1 FROM public.venda_estornos', {'registro': True} if duplicado else None)]

    def dados_estorno(self, quantidade=2, em_condicao_revenda=2):
        return {'chave_operacao': CHAVE, 'devolucoes': [
            {'lote_id': '11', 'quantidade': quantidade, 'retorno_fisico': True,
             'quantidade_em_condicao_revenda': em_condicao_revenda},
        ]}

    def test_estorno_integral_reposicao_correta_e_valor_historico(self):
        instr = self.inicio_estorno() + [
            ('FROM public.venda_alocacoes', [{'produto_id': 7, 'lote_id': 11, 'quantidade': 2}]),
            ('ORDER BY l.id FOR UPDATE OF l', [lote(11, 7)]),
            ('INSERT INTO public.venda_estornos', None),
            ('UPDATE public.lotes', 1),
            ('INSERT INTO public.venda_devolucoes', None),
            ('UPDATE public.idempotencia_comercial', 1),
        ]
        resposta, db_falso, chamadas = self.pedir(
            'POST', f'/api/vendas/{VENDA}/estornos', instr, self.dados_estorno(em_condicao_revenda=1),
        )
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json['valor_estornado'], '15.21')
        self.assertEqual(resposta.json['devolucoes'][0]['quantidade_reposta'], 1)
        self.assertEqual(chamadas[7][1], (VENDA, 7, 11, 2, 2, 1, 1))
        self.assertEqual(db_falso.confirmacoes, 1)

    def test_estorno_de_produto_vencido_ou_inapto_nao_repoe_saldo(self):
        for condicao, validade in ((2, date(2026, 11, 26)), (0, AGORA.date())):
            with self.subTest(condicao=condicao, validade=validade):
                instr = self.inicio_estorno() + [
                    ('FROM public.venda_alocacoes', [{'produto_id': 7, 'lote_id': 11, 'quantidade': 2}]),
                    ('ORDER BY l.id FOR UPDATE OF l', [lote(11, 7, validade=validade)]),
                    ('INSERT INTO public.venda_estornos', None),
                    ('INSERT INTO public.venda_devolucoes', None),
                    ('UPDATE public.idempotencia_comercial', 1),
                ]
                resposta, _, _ = self.pedir(
                    'POST', f'/api/vendas/{VENDA}/estornos', instr, self.dados_estorno(em_condicao_revenda=condicao),
                )
                self.assertEqual(resposta.status_code, 201)
                self.assertEqual(resposta.json['devolucoes'][0]['quantidade_reposta'], 0)

    def test_estorno_recusa_duplicacao_e_quantidade_acima_da_venda(self):
        url = f'/api/vendas/{VENDA}/estornos'
        resposta, db_falso, _ = self.pedir('POST', url, self.inicio_estorno(duplicado=True), self.dados_estorno())
        self.assertEqual(resposta.status_code, 409)
        self.assertEqual(db_falso.reversoes, 1)
        instr = self.inicio_estorno() + [
            ('FROM public.venda_alocacoes', [{'produto_id': 7, 'lote_id': 11, 'quantidade': 2}]),
            ('ORDER BY l.id FOR UPDATE OF l', [lote(11, 7)]),
        ]
        resposta, db_falso, _ = self.pedir('POST', url, instr, self.dados_estorno(quantidade=3))
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(db_falso.reversoes, 1)

    def test_autorizacao_csrf_e_escopo_por_loja(self):
        self.perfil = 'funcionario'
        resposta, _, _ = self.pedir('GET', '/api/receita-diaria', [])
        self.assertEqual(resposta.status_code, 403)
        resposta, _, _ = self.pedir('POST', f'/api/vendas/{VENDA}/estornos', [], self.dados_estorno())
        self.assertEqual(resposta.status_code, 403)
        self.perfil = None
        resposta, _, _ = self.pedir('POST', '/api/vendas', [], self.carga_venda())
        self.assertEqual(resposta.status_code, 403)
        with patch.object(db, 'get_connection', side_effect=AssertionError('CSRF deve negar antes da conexão')):
            resposta = self.client.post('/api/vendas', json=self.carga_venda())
        self.assertEqual(resposta.status_code, 400)
        self.assertNotIn('operacao_rejeitada', resposta.json)
        self.perfil = 'responsavel'
        resposta, _, chamadas = self.pedir('GET', '/api/vendas/1000', [('v.estabelecimento_id=%s AND v.id=%s', None)])
        self.assertEqual(resposta.status_code, 404)
        self.assertEqual(chamadas[0][1], (LOJA, 1000))

    def test_historico_de_funcionario_sem_valores_e_receita_no_dia_do_estorno(self):
        self.perfil = 'funcionario'
        venda = {'id': VENDA, 'operador_id': 11, 'registrada_em': AGORA,
                 'total': Decimal('15.21'), 'estornada': True, 'estornada_em': AGORA}
        evento = {'dia': AGORA.date(), 'produto_id': None, 'lote_id': None, 'opcao': False,
                  'unidades_vendidas': 0, 'unidades_estornadas': 3,
                  'vendas_brutas': Decimal('0.00'), 'estornos': Decimal('15.21'),
                  'receita_liquida': Decimal('-15.21')}
        linhas = [evento, {**evento, 'dia': None}]
        resposta, conexao, chamadas = self.pedir('GET', '/api/vendas', [
            ('ORDER BY v.id DESC LIMIT 101', [venda]), ('GROUP BY GROUPING SETS', linhas),
        ])
        self.assertEqual(self.chamadas_conexao, [call(), call(leitura_consistente=True)])
        self.assertEqual((conexao.confirmacoes, conexao.reversoes, conexao.fechada), (0, 1, True))
        self.assertEqual(resposta.status_code, 200)
        self.assertNotIn('total', resposta.json['vendas'][0])
        self.assertEqual(resposta.json['consolidado']['total'], {
            'unidades_vendidas': '0', 'unidades_estornadas': '3',
        })
        self.assertFalse(chamadas[1][1][6])
        self.perfil = 'responsavel'
        resposta, _, chamadas = self.pedir('GET', '/api/receita-diaria', [
            ('GROUP BY GROUPING SETS', linhas),
        ])
        self.assertEqual(self.chamadas_conexao, [call(), call()])
        self.assertEqual(resposta.json['total']['receita_liquida'], '-15.21')
        self.assertIn("m.instante AT TIME ZONE 'America/Sao_Paulo'", chamadas[0][0])
        self.assertEqual(chamadas[0][1][:7:3], (LOJA, LOJA, True))

    def test_consolidado_financeiro_filtra_alocacoes_e_expoe_opcoes_do_periodo(self):
        produto = 9007199254740993
        item = {'dia': None, 'produto_id': produto, 'produto_nome': 'Café', 'lote_id': 7,
                'numero_lote': 'CAF-A', 'opcao': False, 'unidades_vendidas': 2,
                'unidades_estornadas': 1, 'vendas_brutas': Decimal('20.00'),
                'estornos': Decimal('10.00'), 'receita_liquida': Decimal('10.00')}
        linhas = [item, {**item, 'lote_id': None}, {**item, 'produto_id': None, 'lote_id': None},
                  {**item, 'lote_id': 8, 'opcao': True, 'numero_lote': 'CAF-B'}]
        url = f'/api/receita-diaria?inicio=2026-11-26&fim=2026-11-27&produto_id={produto}&lote_id=7'
        resposta, _, chamadas = self.pedir('GET', url, [('GROUP BY GROUPING SETS', linhas)])
        self.assertEqual(resposta.status_code, 200)
        dados = resposta.json
        self.assertEqual(dados['por_produto'][0]['produto_id'], str(produto))
        self.assertEqual(dados['por_lote'][0]['lote_id'], '7')
        self.assertEqual(dados['por_lote'][0]['estornos'], '10.00')
        self.assertEqual(dados['total']['unidades_vendidas'], '2')
        self.assertEqual(dados['opcoes'][0]['lote_id'], '8')
        self.assertNotIn('vendas_brutas', dados['opcoes'][0])
        sql, parametros = chamadas[0]
        self.assertIn('i.preco_efetivo_unitario * a.quantidade', sql)
        self.assertIn('i.estabelecimento_id=m.estabelecimento_id', sql)
        self.assertIn('FROM public.venda_estornos WHERE estabelecimento_id=%s', sql)
        self.assertEqual(parametros[7:], (produto, produto, 7, 7, LOJA))
        self.assertEqual(parametros[1:3], parametros[4:6])
        self.assertEqual(parametros[1].isoformat(), '2026-11-26T00:00:00-03:00')
        self.assertEqual(parametros[2].isoformat(), '2026-11-28T00:00:00-03:00')

    def test_historico_paginado_preserva_filtros_e_valida_ids(self):
        self.perfil = 'funcionario'
        resposta, _, chamadas = self.pedir('GET', '/api/vendas?produto_id=4&lote_id=5&antes_id=99', [
            ('ORDER BY v.id DESC LIMIT 101', []),
        ])
        self.assertEqual(resposta.json, {'vendas': [], 'proximo_antes_id': None})
        self.assertEqual(self.chamadas_conexao, [call(), call()])
        self.assertIn('e.estornada_em>=%s', chamadas[0][0])
        self.assertEqual(chamadas[0][1][5:], (99, 99, 4, 4, 5, 5))
        resposta, _, _ = self.pedir('GET', '/api/vendas?lote_id=9223372036854775808', [])
        self.assertEqual(resposta.status_code, 400)

    def test_historico_primeira_pagina_encerra_snapshot_se_consolidado_falhar(self):
        falha = web.vendas_operacionais.ErroOperacao('Falha simulada no consolidado.', 503)
        resposta, conexao, _ = self.pedir('GET', '/api/vendas', [
            ('ORDER BY v.id DESC LIMIT 101', []), ('GROUP BY GROUPING SETS', falha),
        ])
        self.assertEqual(resposta.status_code, 503)
        self.assertNotIn('vendas', resposta.json)
        self.assertEqual(self.chamadas_conexao, [call(), call(leitura_consistente=True)])
        self.assertEqual((conexao.confirmacoes, conexao.reversoes, conexao.fechada), (0, 1, True))

    def test_leitura_consistente_configura_transacao_local_apos_validar_identidade(self):
        ambiente = {
            'DB_NAME': db.ALLOWED_DB, 'DB_USER': db.ALLOWED_USER, 'DB_HOST': '127.0.0.1',
            'DB_PORT': db.ALLOWED_PORT, 'DB_PASSWORD': 'fixture-sem-uso-fora-do-teste',
        }
        cursor = CursorSimulado(self, [
            ('SELECT current_database(), current_user', (db.ALLOWED_DB, db.ALLOWED_USER)),
            ('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY', None),
            ('SELECT 1', (1,)),
        ])
        conexao = ConexaoSimulada(cursor)
        with patch.dict(os.environ, ambiente), patch.object(db.psycopg2, 'connect', return_value=conexao):
            with db.get_cursor(leitura_consistente=True) as cur:
                self.assertEqual(conexao.reversoes, 1)  # A transação de identidade já terminou.
                cur.execute('SELECT 1')
                self.assertEqual(cur.fetchone(), (1,))
        self.assertFalse(cursor.instrucoes)
        self.assertEqual(cursor.chamadas[1], ('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY', None))
        self.assertEqual((conexao.confirmacoes, conexao.reversoes, conexao.fechada), (0, 2, True))

    def pedir_conta(self, url, instrucoes, dados):
        with self.client.session_transaction() as sessao:
            sessao.pop('usuario_id', None)
        cursor = CursorSimulado(self, instrucoes)
        conexao = ConexaoSimulada(cursor)
        with patch.object(db, 'get_connection', return_value=conexao):
            resposta = self.client.post(url, data=dados, headers=self.headers)
        self.assertFalse(cursor.instrucoes)
        return resposta, conexao, cursor.chamadas

    def test_cadastro_responsavel_ignora_perfil_e_estabelecimento_do_formulario(self):
        dados = {
            'store_name': 'Fixture', 'document': '00000000000', 'phone': '00000000000',
            'address': 'Fixture', 'city': 'Fixture', 'state': 'SP', 'owner_name': 'Responsável fictício',
            'email': 'fixture@example.invalid', 'password': 'SenhaFicticia#1', 'confirm_password': 'SenhaFicticia#1',
            'estabelecimento_id': '999', 'perfil_comercial': 'funcionario', 'ativo': 'false',
        }
        with patch.object(web, 'generate_password_hash', return_value='hash-simulado'):
            resposta, conexao, chamadas = self.pedir_conta('/cadastro', [
                ('INSERT INTO estabelecimentos', {'id': 91}),
                ('INSERT INTO usuarios (estabelecimento_id, nome, email, senha_hash, perfil_comercial)', {'id': 92}),
            ], dados)
        self.assertEqual(resposta.status_code, 302)
        sql, parametros = chamadas[1]
        self.assertIn("VALUES (%s, %s, %s, %s, 'responsavel')", sql)
        self.assertEqual(parametros, (91, 'Responsável fictício', 'fixture@example.invalid', 'hash-simulado'))
        self.assertEqual((conexao.confirmacoes, conexao.reversoes), (1, 0))
        with self.client.session_transaction() as sessao:
            self.assertEqual(sessao['usuario_id'], 92)

    def test_login_le_conta_ativa_sem_alterar_usuarios(self):
        senha = 'SenhaFicticia#1'
        registro = {'id': 92, 'senha_hash': web.generate_password_hash(senha, method='pbkdf2:sha256:1000')}
        resposta, conexao, chamadas = self.pedir_conta('/login', [
            ('SELECT id, senha_hash FROM usuarios WHERE email=%s AND ativo', registro),
        ], {'email': 'Fixture@example.invalid', 'password': senha})
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(chamadas[0][1], ('fixture@example.invalid',))
        self.assertEqual(conexao.confirmacoes, 0)
        with self.client.session_transaction() as sessao:
            self.assertEqual(sessao['usuario_id'], 92)

    def test_recuperacao_bloqueia_envio_e_reverte_token_sem_alterar_usuarios(self):
        with patch.dict(os.environ, {'SMTP_HOST': 'smtp.example.invalid', 'MAIL_FROM': 'fixture@example.invalid'}):
            with patch.object(web.smtplib, 'SMTP') as smtp:
                resposta, conexao, _ = self.pedir_conta('/recuperar-senha', [
                    ('SELECT id FROM usuarios WHERE email=%s AND ativo', {'id': 92}),
                    ('SELECT id FROM redefinicoes_senha', None),
                    ('INSERT INTO redefinicoes_senha', 1),
                ], {'email': 'fixture@example.invalid'})
        self.assertEqual(resposta.status_code, 503)
        self.assertEqual((conexao.confirmacoes, conexao.reversoes), (0, 1))
        smtp.assert_not_called()

    def test_redefinicao_atualiza_apenas_senha_hash_e_invalida_tokens(self):
        with patch.object(web, 'generate_password_hash', return_value='novo-hash-simulado'):
            resposta, conexao, chamadas = self.pedir_conta('/redefinir-senha/token-ficticio', [
                ('FOR UPDATE', {'id': 1, 'usuario_id': 92}),
                ('UPDATE usuarios SET senha_hash=%s WHERE id=%s', 1),
                ('UPDATE redefinicoes_senha SET usado_em=CURRENT_TIMESTAMP', 1),
            ], {'password': 'SenhaFicticia#2', 'confirm_password': 'SenhaFicticia#2', 'perfil_comercial': 'responsavel'})
        self.assertEqual(resposta.status_code, 302)
        self.assertEqual(chamadas[1][1], ('novo-hash-simulado', 92))
        self.assertEqual(conexao.confirmacoes, 1)

    def test_catalogo_preserva_contrato_e_inclui_promocao(self):
        linhas = [{'id': 7, 'preco_base': Decimal('10.01'), 'promocao_id': 100,
                   'tipo': 'percentual', 'valor': Decimal('50')},
                  {'id': 8, 'preco_base': None, 'promocao_id': None, 'tipo': None, 'valor': None}]
        resposta, _, _ = self.pedir('GET', '/api/catalogo', [('d.id AS promocao_id', linhas)])
        self.assertEqual([(row['promocao_id'], row['preco_promocional']) for row in resposta.json],
                         [('100', '5.00'), (None, None)])

    def test_telas_comerciais_renderizam_por_perfil(self):
        self.perfil = 'funcionario'
        tela, _, _ = self.pedir('GET', '/vendas', [])
        self.assertEqual(tela.status_code, 200)
        self.assertIn(b'id="form-cotacao"', tela.data)
        historico, _, _ = self.pedir('GET', '/vendas/historico', [])
        self.assertEqual(historico.status_code, 200)
        self.assertNotIn(b'id="form-estorno"', historico.data)
        indicadores, _, _ = self.pedir('GET', '/vendas/indicadores', [])
        self.assertEqual(indicadores.status_code, 403)

        self.perfil = 'responsavel'
        historico, _, _ = self.pedir('GET', '/vendas/historico', [])
        self.assertIn(b'id="form-estorno"', historico.data)
        indicadores, _, _ = self.pedir('GET', '/vendas/indicadores', [])
        self.assertEqual(indicadores.status_code, 200)
        self.assertIn(b'id="indicadores-totais"', indicadores.data)

    def test_baixa_manual_preserva_lock_e_contrato_legado(self):
        instr = [
            ('FOR UPDATE OF l', {'quantidade_atual': 5, 'data_validade': AGORA.date(),
                                 'custo_unitario': Decimal('2.00')}),
            ('SELECT id FROM baixas_estoque', None),
            ('INSERT INTO baixas_estoque', None),
            ('UPDATE lotes SET quantidade_atual', 1),
        ]
        resposta, db_falso, chamadas = self.pedir('POST', '/api/lotes/11/baixas', instr, {
            'quantity': 2, 'reason': 'perda', 'operation_key': CHAVE,
        })
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(chamadas[0][1], (11, LOJA))
        self.assertEqual(chamadas[3][1], (2, 11))
        self.assertEqual(db_falso.confirmacoes, 1)

    def test_reenvio_de_estorno_nao_revalida_lote_ou_repeticao_financeira(self):
        dados = self.dados_estorno()
        _, motivo, devolucoes = operacoes.ler_estorno(dados)
        registro = {'versao_impressao': 1,
                    'impressao': web.vendas_operacionais._impressao_estorno(VENDA, motivo, devolucoes),
                    'status_http': 201, 'resposta': {'venda_id': str(VENDA), 'valor_estornado': '15.21'}}
        resposta, _, chamadas = self.pedir('POST', f'/api/vendas/{VENDA}/estornos', [
            ('INSERT INTO public.idempotencia_comercial', None), ('SELECT versao_impressao', registro),
        ], dados)
        self.assertEqual((resposta.status_code, resposta.json), (201, registro['resposta']))
        self.assertEqual(chamadas[1][1], (LOJA, 'estorno', CHAVE))
