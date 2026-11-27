"""Regras de preço, sem Flask, credenciais ou PostgreSQL."""

import sys
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'valida_mais' / 'valida_mais'))
import precos


class PrecosTest(unittest.TestCase):
    agora = datetime(2026, 11, 27, 10, tzinfo=timezone(timedelta(hours=-3)))

    def test_valor_monetario(self):
        self.assertEqual(precos.valor_decimal(' 10,2 ', 'valor'), Decimal('10.20'))
        self.assertEqual(precos.valor_decimal('9999999999.99', 'valor'), precos.MAX_VALOR)
        invalidos = ('0', '-1', '0.001', '1e2', 'NaN', 'Infinity', '1.000,00',
                     '10000000000', '', None, True, 12.34)
        for entrada in invalidos:
            with self.subTest(entrada=entrada), self.assertRaises(precos.ErroComercial) as erro:
                precos.valor_decimal(entrada, 'valor')
            self.assertEqual(erro.exception.campo, 'valor')

    def test_calculo_e_arredondamento(self):
        self.assertEqual(precos.preco_promocional(Decimal('10.01'), 'percentual', Decimal('50')), Decimal('5.00'))
        self.assertEqual(precos.preco_promocional(Decimal('10'), 'fixo', Decimal('2.30')), Decimal('7.70'))
        precos.validar_preco_promocional(Decimal('0.02'), 'fixo', Decimal('0.01'))
        for base, tipo, valor in [('0.01', 'percentual', '50'), ('10', 'fixo', '10'), ('10', 'fixo', '11')]:
            with self.subTest(base=base, valor=valor), self.assertRaises(precos.ErroComercial):
                precos.validar_preco_promocional(Decimal(base), tipo, Decimal(valor))
        with self.assertRaises(precos.ErroComercial):
            precos.validar_preco_promocional(None, 'fixo', Decimal('1'))

    def test_vigencia_imediata_programada_e_invalida(self):
        inicio, fim = precos.ler_vigencia('', '2026-11-27T11:00', self.agora)
        self.assertEqual(inicio, self.agora)
        self.assertEqual(fim, self.agora + timedelta(hours=1))
        self.assertEqual(precos.ler_vigencia('2026-11-27T11:00', '2026-11-27T12:00', self.agora)[0], fim)
        for inicio, fim in [('2026-11-27T09:59', '2026-11-27T11:00'),
                            ('2026-11-27T11:00', '2026-11-27T11:00'),
                            ('', ''), ('', '2026-02-30T13:00'), ('', '2026-11-27T11:00Z')]:
            with self.subTest(inicio=inicio, fim=fim), self.assertRaises(precos.ErroComercial):
                precos.ler_vigencia(inicio, fim, self.agora)

    def test_estado_nos_limites_e_apos_encerramento(self):
        inicio = self.agora
        fim = inicio + timedelta(hours=2)
        desconto = dict(inicio_em=inicio, fim_em=fim, encerrado_em=None)
        for agora, estado in [(inicio - timedelta(seconds=1), 'Programado'),
                              (inicio, 'Ativo'), (fim, 'Expirado')]:
            self.assertEqual(precos.situacao_desconto(desconto, agora), estado)
        desconto['encerrado_em'] = inicio - timedelta(seconds=1)
        self.assertEqual(precos.situacao_desconto(desconto, fim), 'Cancelado')
        desconto['encerrado_em'] = inicio
        self.assertEqual(precos.situacao_desconto(desconto, fim), 'Encerrado antecipadamente')


if __name__ == '__main__':
    unittest.main()
