"""Teste de bloqueio com duas conexões reais e rollback nas duas sessões.

Requer um produto fictício já provisionado com o nome exato abaixo, sem
promoções, em um estabelecimento fictício identificado pelo operador.
As transações não confirmam nenhuma mudança.
"""
import argparse
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'valida_mais' / 'valida_mais'))
from db import get_cursor
from psycopg2.errors import LockNotAvailable
import precos


def validar_fixture(estabelecimento_id, produto_id, usuario_id):
    with get_cursor() as cur:
        cur.execute('''
            SELECT 1 FROM produtos p JOIN usuarios u ON u.estabelecimento_id=p.estabelecimento_id
            WHERE p.id=%s AND p.estabelecimento_id=%s AND u.id=%s
              AND p.nome='Fixture concorrência Valida+ 3.1'
              AND u.perfil_comercial='responsavel' AND u.ativo
              AND NOT EXISTS (SELECT 1 FROM descontos_produto WHERE produto_id=p.id)
        ''', (produto_id, estabelecimento_id, usuario_id))
        if not cur.fetchone():
            raise ValueError('A fixture informada não corresponde ao cenário fictício aprovado.')


def verificar_concorrencia(estabelecimento_id, produto_id, usuario_id):
    validar_fixture(estabelecimento_id, produto_id, usuario_id)
    agora = datetime(2090, 1, 1, 10, tzinfo=timezone(timedelta(hours=-3)))
    desconto = dict(tipo='fixo', valor='1', fim='2090-01-01T11:00')

    def mudar_preco(cur, produto):
        precos.alterar_preco(cur, produto, {'preco_base': '20'}, agora, usuario_id)

    def criar_promocao(cur, produto):
        precos.criar_desconto(cur, produto, desconto, agora, usuario_id)

    def tentar(operacao):
        with get_cursor() as cur:
            cur.execute("SET LOCAL lock_timeout = '500ms'")
            operacao(cur, precos.bloquear_produto(cur, produto_id, estabelecimento_id))

    teste = unittest.TestCase()
    with get_cursor() as cur:
        preco_original = precos.bloquear_produto(cur, produto_id, estabelecimento_id)['preco_base']

    # A primeira transação cria o estado que mantém o lock e é revertida ao sair.
    # O segundo cursor tem outra conexão, logo um timeout revela disputa real pela linha.
    for primeira, segunda in [(mudar_preco, criar_promocao), (criar_promocao, mudar_preco)]:
        with ThreadPoolExecutor(max_workers=1) as executor:
            with get_cursor() as cur:
                produto = precos.bloquear_produto(cur, produto_id, estabelecimento_id)
                if produto['preco_base'] is None or produto['preco_base'] <= Decimal('1'):
                    mudar_preco(cur, produto)
                    produto = precos.bloquear_produto(cur, produto_id, estabelecimento_id)
                primeira(cur, produto)
                with teste.assertRaises(LockNotAvailable):
                    executor.submit(tentar, segunda).result(timeout=10)
            tentar(mudar_preco)

    with get_cursor() as cur:
        produto = precos.bloquear_produto(cur, produto_id, estabelecimento_id)
        teste.assertEqual(produto['preco_base'], preco_original)
        cur.execute('SELECT COUNT(*) AS total FROM descontos_produto WHERE produto_id=%s', (produto_id,))
        teste.assertEqual(cur.fetchone()['total'], 0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for recurso in ('estabelecimento', 'produto', 'usuario'):
        parser.add_argument('--' + recurso, type=int, required=True)
    args = parser.parse_args()
    verificar_concorrencia(args.estabelecimento, args.produto, args.usuario)
    print('Concorrência preço/desconto e rollback verificados.')
