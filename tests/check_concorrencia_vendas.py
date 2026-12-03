"""Integração concorrente autorizada. Cria e preserva registros fictícios.

Executar somente após a liberação das migrações, dos testes com gravação e
da janela exclusiva no banco do agente. A suíte unitária não importa este arquivo.
"""

import argparse
import os
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median
from threading import Barrier, Event
from time import perf_counter
from unittest.mock import patch
from uuid import uuid4


def executar(web, db):
    def criar_fixture():
        marcador = uuid4().hex
        with db.get_cursor(commit=True) as cur:
            cur.execute("""
                INSERT INTO estabelecimentos (nome, documento, telefone, endereco, cidade, estado)
                VALUES (%s, %s, '00000000000', 'Fixture', 'Fixture', 'SP') RETURNING id
            """, (f'Fixture concorrência 3.2 {marcador}', marcador[:18]))
            loja = cur.fetchone()['id']
            cur.execute("""
                INSERT INTO usuarios (estabelecimento_id, nome, email, senha_hash, perfil_comercial)
                VALUES (%s, 'Fixture responsável', %s, 'login-desabilitado', 'responsavel') RETURNING id
            """, (loja, f'{marcador}@example.invalid'))
            usuario = cur.fetchone()['id']
            cur.execute("""
                INSERT INTO produtos (estabelecimento_id, nome, categoria, preco_base)
                VALUES (%s, 'Fixture concorrência', 'Fixture', 1.25) RETURNING id
            """, (loja,))
            produto = cur.fetchone()['id']
            cur.execute("""
                INSERT INTO lotes (produto_id, numero_lote, quantidade_inicial, quantidade_atual,
                                   custo_unitario, data_validade)
                VALUES (%s, %s, 5, 5, 1.00, %s) RETURNING id
            """, (produto, marcador, web.today_local() + timedelta(days=2)))
            lote = cur.fetchone()['id']
        print(f'Fixture retida: {marcador}; estabelecimento {loja}')
        return loja, usuario, produto, lote

    class ConcorrenciaVendas(unittest.TestCase):
        def setUp(self):
            self.loja, self.usuario, self.produto, self.lote = criar_fixture()

        def requisitar(self, metodo, url, *, usuario=None, **kwargs):
            with web.app.test_client() as cliente:
                with cliente.session_transaction() as sessao:
                    sessao['usuario_id'] = self.usuario if usuario is None else usuario
                    sessao['_csrf'] = 'fixture-concorrencia'
                return cliente.open(url, method=metodo, headers={'X-CSRF-Token': 'fixture-concorrencia'}, **kwargs)

        def carga(self, quantidade, *, produto=None, usuario=None):
            produto = self.produto if produto is None else produto
            url = f'/api/produtos/{produto}/lotes-vendaveis?quantidade={quantidade}'
            resposta = self.requisitar('GET', url, usuario=usuario)
            self.assertEqual(resposta.status_code, 200, resposta.get_json())
            return {'chave_operacao': str(uuid4()), 'itens': [{
                'produto_id': str(produto), 'quantidade': quantidade,
                'lotes': resposta.json['sugestao'], 'cotacao': resposta.json['cotacao'],
            }]}

        def vender(self, carga, *, usuario=None):
            return self.requisitar('POST', '/api/vendas', usuario=usuario, json=carga)

        def baixa(self):
            return self.requisitar('POST', f'/api/lotes/{self.lote}/baixas', json={
                'quantity': 4, 'reason': 'perda', 'operation_key': str(uuid4()),
            })

        def simultaneas(self, ponto_sql, operacoes):
            barreira = Barrier(2, timeout=8)

            class CursorConcorrente:
                def __init__(self, cursor):
                    self.cursor = cursor

                def execute(self, sql, parametros=None):
                    if ponto_sql in ' '.join(sql.split()):
                        barreira.wait()
                    return self.cursor.execute(sql, parametros)

                def __getattr__(self, nome):
                    return getattr(self.cursor, nome)

            @contextmanager
            def cursor_concorrente(**opcoes):
                with db.get_cursor(**opcoes) as cur:
                    cur.execute("SET LOCAL lock_timeout = '5s'")
                    yield CursorConcorrente(cur)

            with patch.object(web, 'get_cursor', cursor_concorrente):
                with ThreadPoolExecutor(max_workers=2) as executor:
                    tarefas = [executor.submit(operacao) for operacao in operacoes]
                    return [tarefa.result(timeout=20) for tarefa in tarefas]

        def conferir_estado(self, saldo, vendas, baixas):
            with db.get_cursor() as cur:
                cur.execute("""
                    SELECT l.quantidade_atual,
                           (SELECT COUNT(*) FROM vendas WHERE estabelecimento_id=%s) AS vendas,
                           (SELECT COUNT(*) FROM baixas_estoque WHERE lote_id=l.id) AS baixas
                    FROM lotes AS l WHERE l.id=%s
                """, (self.loja, self.lote))
                self.assertEqual(cur.fetchone(), dict(quantidade_atual=saldo, vendas=vendas, baixas=baixas))

        def test_venda_contra_venda(self):
            primeira, segunda = self.carga(4), self.carga(4)
            respostas = self.simultaneas('FOR UPDATE OF p', [lambda: self.vender(primeira), lambda: self.vender(segunda)])
            self.assertEqual(sorted(r.status_code for r in respostas), [201, 409])
            self.conferir_estado(1, 1, 0)

        def test_venda_contra_baixa_manual(self):
            carga = self.carga(4)
            venda, baixa = self.simultaneas('FOR UPDATE OF l', [lambda: self.vender(carga), self.baixa])
            self.assertIn((venda.status_code, baixa.status_code), {(201, 400), (409, 200)})
            self.conferir_estado(1, int(venda.status_code == 201), int(baixa.status_code == 200))

        def test_rollback_depois_de_escrever_venda_e_saldo(self):
            carga = self.carga(4)
            erro = web.vendas_operacionais.ErroOperacao('Falha simulada antes de concluir.', 503)
            with patch.object(web.vendas_operacionais, '_concluir', side_effect=erro):
                self.assertEqual(self.vender(carga).status_code, 503)
            self.conferir_estado(5, 0, 0)
            self.assertEqual(self.vender(carga).status_code, 201)
            self.conferir_estado(1, 1, 0)

        def test_reenvios_concorrentes_e_preco_posterior(self):
            carga = self.carga(4)
            respostas = self.simultaneas('INSERT INTO public.idempotencia_comercial',
                                        [lambda: self.vender(carga), lambda: self.vender(carga)])
            self.assertEqual([r.status_code for r in respostas], [201, 201])
            self.assertEqual(respostas[0].json, respostas[1].json)
            original = respostas[0].json
            with db.get_cursor(commit=True) as cur:
                cur.execute('UPDATE produtos SET preco_base=5 WHERE id=%s AND estabelecimento_id=%s',
                            (self.produto, self.loja))
            self.assertEqual(self.vender(carga).json, original)
            divergente = dict(carga, itens=[dict(carga['itens'][0], cotacao='a' * 64)])
            self.assertEqual(self.vender(divergente).status_code, 409)
            self.assertEqual(self.vender(dict(carga, chave_operacao=str(uuid4()))).status_code, 409)
            self.conferir_estado(1, 1, 0)

            venda_id = original['venda_id']
            url = f'/api/vendas/{venda_id}/estornos'
            estorno = {'chave_operacao': str(uuid4()), 'devolucoes': [{
                'lote_id': str(self.lote), 'quantidade': 4, 'retorno_fisico': True,
                'quantidade_em_condicao_revenda': 4,
            }]}
            instante_venda = datetime.fromisoformat(original['registrada_em'])
            with patch.object(web.vendas_operacionais, 'datetime', wraps=datetime) as relogio:
                relogio.now.return_value = instante_venda + timedelta(days=1)
                resposta = self.requisitar('POST', url, json=estorno)
            self.assertEqual(resposta.status_code, 201, resposta.get_json())
            self.assertEqual(resposta.json['valor_estornado'], original['total'])
            self.assertEqual(self.requisitar('POST', url, json=estorno).json, resposta.json)
            segundo = dict(estorno, chave_operacao=str(uuid4()))
            self.assertEqual(self.requisitar('POST', url, json=segundo).status_code, 409)
            self.conferir_estado(5, 1, 0)
            self.assertEqual(self.requisitar('DELETE', f'/api/lotes/{self.lote}').status_code, 409)
            detalhe = self.requisitar('GET', f'/api/vendas/{venda_id}').json
            self.assertTrue(detalhe['estornada'])
            self.assertEqual(detalhe['total'], original['total'])
            dia_venda = instante_venda.date().isoformat()
            dia_estorno = (instante_venda + timedelta(days=1)).date().isoformat()
            filtros = f'produto_id={self.produto}&lote_id={self.lote}'
            receita = self.requisitar('GET', f'/api/receita-diaria?inicio={dia_venda}&fim={dia_estorno}&{filtros}')
            self.assertEqual(receita.status_code, 200, receita.get_json())
            dias = receita.json['dias']
            self.assertEqual([(linha['dia'], linha['vendas_brutas'], linha['estornos']) for linha in dias],
                             [(dia_venda, original['total'], '0.00'), (dia_estorno, '0.00', original['total'])])
            self.assertEqual(receita.json['total']['receita_liquida'], '0.00')
            self.assertEqual(receita.json['por_lote'][0]['unidades_vendidas'], '4')
            self.assertEqual(receita.json['por_lote'][0]['unidades_estornadas'], '4')
            historico = self.requisitar('GET', f'/api/vendas?inicio={dia_estorno}&fim={dia_estorno}&{filtros}')
            self.assertEqual(historico.status_code, 200, historico.get_json())
            self.assertEqual([venda['venda_id'] for venda in historico.json['vendas']], [venda_id])

        def test_venda_multi_item_fefo_perfis_isolamento_e_historico(self):
            agora = web.agora_comercial()
            with db.get_cursor(commit=True) as cur:
                cur.execute("""
                    INSERT INTO usuarios (estabelecimento_id, nome, email, senha_hash, perfil_comercial)
                    VALUES (%s, 'Fixture funcionário', %s, 'login-desabilitado', 'funcionario') RETURNING id
                """, (self.loja, f'{uuid4().hex}@example.invalid'))
                funcionario = cur.fetchone()['id']
                cur.execute("""
                    INSERT INTO produtos (estabelecimento_id, nome, categoria, preco_base)
                    VALUES (%s, 'Outro produto de teste', 'Fixture', 2.50) RETURNING id
                """, (self.loja,))
                segundo_produto = cur.fetchone()['id']
                lotes_novos = []
                for produto in (self.produto, segundo_produto):
                    cur.execute("""
                        INSERT INTO lotes (produto_id, numero_lote, quantidade_inicial,
                                           quantidade_atual, custo_unitario, data_validade)
                        VALUES (%s, %s, 3, 3, 1.00, %s) RETURNING id
                    """, (produto, uuid4().hex, agora.date() + timedelta(days=1)))
                    lotes_novos.append(cur.fetchone()['id'])
                cur.execute("""
                    INSERT INTO descontos_produto (produto_id, tipo, valor, inicio_em, fim_em, criado_por)
                    VALUES (%s, 'percentual', 20, %s, %s, %s) RETURNING id
                """, (self.produto, agora - timedelta(days=1), agora + timedelta(days=1), self.usuario))
                promocao = cur.fetchone()['id']

            carga = self.carga(6, usuario=funcionario)
            self.assertEqual(carga['itens'][0]['lotes'], [
                {'lote_id': str(lotes_novos[0]), 'quantidade': 3},
                {'lote_id': str(self.lote), 'quantidade': 3},
            ])
            carga['itens'].extend(self.carga(2, produto=segundo_produto, usuario=funcionario)['itens'])
            falta_saldo = {
                'chave_operacao': str(uuid4()),
                'itens': [carga['itens'][0], dict(carga['itens'][1], quantidade=4, lotes=[
                    {'lote_id': str(lotes_novos[1]), 'quantidade': 4},
                ])],
            }
            self.assertEqual(self.vender(falta_saldo, usuario=funcionario).status_code, 409)
            self.conferir_estado(5, 0, 0)
            resposta = self.vender(carga, usuario=funcionario)
            self.assertEqual(resposta.status_code, 201, resposta.get_json())
            self.assertEqual(resposta.json['total'], '11.00')
            venda_id = resposta.json['venda_id']
            url = f'/api/vendas/{venda_id}'

            with db.get_cursor(commit=True) as cur:
                cur.execute("""
                    UPDATE descontos_produto SET encerrado_em=%s, encerrado_por=%s
                    WHERE id=%s AND produto_id=%s
                """, (web.agora_comercial(), self.usuario, promocao, self.produto))
                cur.execute('UPDATE produtos SET preco_base=5 WHERE id=%s AND estabelecimento_id=%s',
                            (self.produto, self.loja))
                cur.execute('SELECT id, quantidade_atual FROM lotes WHERE id=ANY(%s::bigint[])',
                            ([self.lote, *lotes_novos],))
                saldos = {row['id']: row['quantidade_atual'] for row in cur.fetchall()}
            self.assertEqual(saldos, {self.lote: 2, lotes_novos[0]: 0, lotes_novos[1]: 1})
            self.assertEqual(self.vender(carga, usuario=funcionario).json, resposta.json)
            detalhe = self.requisitar('GET', url).json
            historico = next(item for item in detalhe['itens'] if item['produto_id'] == str(self.produto))
            self.assertEqual(historico['promocao_id'], str(promocao))
            self.assertEqual(historico['preco_efetivo_unitario'], '1.00')
            self.assertEqual(detalhe['total'], '11.00')
            dia = resposta.json['registrada_em'][:10]
            url_receita = f'/api/receita-diaria?inicio={dia}&fim={dia}'
            receita = self.requisitar('GET', f'{url_receita}&produto_id={self.produto}&lote_id={lotes_novos[0]}')
            self.assertEqual(receita.status_code, 200, receita.get_json())
            self.assertEqual(receita.json['total']['unidades_vendidas'], '3')
            self.assertEqual(receita.json['total']['vendas_brutas'], '3.00')

            detalhe_funcionario = self.requisitar('GET', url, usuario=funcionario)
            self.assertEqual(detalhe_funcionario.status_code, 200)
            self.assertNotIn('total', detalhe_funcionario.json)
            self.assertNotIn('preco_efetivo_unitario', detalhe_funcionario.json['itens'][0])
            self.assertEqual(self.requisitar('GET', '/api/receita-diaria', usuario=funcionario).status_code, 403)
            estorno = {'chave_operacao': str(uuid4())}
            self.assertEqual(self.requisitar('POST', f'{url}/estornos', usuario=funcionario, json=estorno).status_code, 403)

            _, outro_responsavel, _, _ = criar_fixture()
            self.assertEqual(self.requisitar('GET', url, usuario=outro_responsavel).status_code, 404)
            self.assertEqual(self.vender(carga, usuario=outro_responsavel).status_code, 404)
            self.assertEqual(self.requisitar('POST', f'{url}/estornos',
                                            usuario=outro_responsavel, json=estorno).status_code, 404)

        def _historico_durante(self, url, gravar):
            lista_lida = Event()
            gravacao_terminada = Event()
            consolidar = web.vendas_operacionais._consolidado

            def aguardar_gravacao(*args, **kwargs):
                lista_lida.set()
                if not gravacao_terminada.wait(timeout=15):
                    raise AssertionError('A gravação não terminou entre as duas consultas.')
                return consolidar(*args, **kwargs)

            with patch.object(web.vendas_operacionais, '_consolidado', side_effect=aguardar_gravacao):
                with ThreadPoolExecutor(max_workers=2) as executor:
                    leitura = executor.submit(self.requisitar, 'GET', url)
                    try:
                        self.assertTrue(lista_lida.wait(timeout=8), 'A lista do histórico não foi lida.')
                        escrita = executor.submit(gravar).result(timeout=8)
                        self.assertEqual(escrita.status_code, 201, escrita.get_json())
                    finally:
                        gravacao_terminada.set()
                    historico = leitura.result(timeout=10)
            self.assertEqual(historico.status_code, 200, historico.get_json())
            return historico.json, escrita.json

        def test_snapshot_consistente_em_venda_e_estorno_concorrentes(self):
            hoje = web.today_local()
            consulta = (f'inicio={hoje.isoformat()}&fim={(hoje + timedelta(days=1)).isoformat()}'
                        f'&produto_id={self.produto}&lote_id={self.lote}')
            url = f'/api/vendas?{consulta}'
            carga = self.carga(2)
            antes, venda = self._historico_durante(url, lambda: self.vender(carga))
            self.assertEqual(antes['vendas'], [])
            self.assertEqual(antes['consolidado']['total']['unidades_vendidas'], '0')
            venda_id = venda['venda_id']
            antes_estorno, _ = self._historico_durante(
                url, lambda: self.requisitar('POST', f'/api/vendas/{venda_id}/estornos',
                                             json={'chave_operacao': str(uuid4())}),
            )
            self.assertEqual([linha['venda_id'] for linha in antes_estorno['vendas']], [venda_id])
            self.assertFalse(antes_estorno['vendas'][0]['estornada'])
            self.assertEqual(antes_estorno['consolidado']['total'], {
                'unidades_vendidas': '2', 'unidades_estornadas': '0',
            })
            depois = self.requisitar('GET', url)
            self.assertEqual(depois.status_code, 200, depois.get_json())
            self.assertTrue(depois.json['vendas'][0]['estornada'])
            self.assertEqual(depois.json['consolidado']['total'], {
                'unidades_vendidas': '2', 'unidades_estornadas': '2',
            })
            self.conferir_estado(3, 1, 0)

            # Amostra de latência HTTP local sem a barreira, em fixture pequena.
            for nome, rota in [('histórico', url), ('indicadores', f'/api/receita-diaria?{consulta}')]:
                self.assertEqual(self.requisitar('GET', rota).status_code, 200)
                amostras = []
                for _ in range(20):
                    inicio = perf_counter()
                    resposta = self.requisitar('GET', rota)
                    amostras.append((perf_counter() - inicio) * 1000)
                    self.assertEqual(resposta.status_code, 200, resposta.get_json())
                print(f'Latência {nome}: mediana {median(amostras):.1f} ms, p95 {sorted(amostras)[18]:.1f} ms (n=20)')

    with db.get_cursor() as cur:
        cur.execute('SET TRANSACTION READ ONLY')
        cur.execute("""
            SELECT to_regclass('public.descontos_produto') IS NOT NULL AS precos,
                   to_regclass('public.idempotencia_comercial') IS NOT NULL AS vendas,
                   current_setting('transaction_isolation') AS isolamento,
                   (SELECT count(*) FROM pg_stat_activity
                    WHERE datname=current_database() AND pid<>pg_backend_pid()
                      AND backend_type='client backend') AS outras_sessoes
        """)
        estado = cur.fetchone()
        if not estado['precos'] or not estado['vendas'] or estado['isolamento'] != 'read committed':
            raise RuntimeError('Migrações 3.1/3.2 e READ COMMITTED são pré-condições.')
        if estado['outras_sessoes']:
            raise RuntimeError('Há outras sessões no banco do agente. Nenhuma fixture foi criada.')
        cur.execute("""
            SELECT has_column_privilege('public.usuarios', 'perfil_comercial', 'UPDATE') AS altera_perfil,
                   has_any_column_privilege('public.vendas', 'UPDATE') AS pode_travar_venda,
                   has_sequence_privilege(pg_get_serial_sequence('public.vendas', 'id'), 'USAGE') AS usa_sequencia
        """)
        privilegios = cur.fetchone()
        if privilegios['altera_perfil'] or not privilegios['pode_travar_venda'] or not privilegios['usa_sequencia']:
            raise RuntimeError('Privilégios comerciais incompatíveis. Nenhuma fixture foi criada.')
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ConcorrenciaVendas)
    return unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--confirmar-isolamento', action='store_true',
                        help='Confirma janela exclusiva e autorização para gravar fixtures e operações.')
    args = parser.parse_args()
    if not args.confirmar_isolamento or os.getenv('VERCEL') or os.getenv('VALIDA_ACADEMIC_PREVIEW'):
        parser.error('Exige banco local do agente, aprovação específica e janela exclusiva.')
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'valida_mais' / 'valida_mais'))
    with patch.dict(os.environ, {'SECRET_KEY': uuid4().hex}):
        import app as web
        import db
    return 0 if executar(web, db) else 1


if __name__ == '__main__':
    sys.exit(main())
