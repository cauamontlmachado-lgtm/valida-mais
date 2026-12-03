"""Testes do RF-17 com vendas fictícias em memória."""

import unittest
from datetime import date, datetime, timezone
from decimal import Decimal, localcontext

from valida_mais.valida_mais.indicadores_comerciais import (
    AlocacaoRegistrada, TotaisVendas, VendaRegistrada, consolidar_vendas,
)


DIA = date(2026, 11, 27)


def alocacao(produto=1, lote=10, quantidade=1, total='0.10'):
    return AlocacaoRegistrada(produto, lote, quantidade, Decimal(total))


def venda(venda_id, *alocacoes, loja=1, instante='2026-11-27T15:00:00+00:00'):
    return VendaRegistrada(venda_id, loja, datetime.fromisoformat(instante), alocacoes)


def consolidar(vendas, inicio=DIA, fim=DIA):
    return consolidar_vendas(vendas, estabelecimento_id=1, inicio=inicio, fim=fim)


class IndicadoresComerciaisTest(unittest.TestCase):
    def test_sem_vendas(self):
        resultado = consolidar([])
        self.assertEqual(resultado.total, TotaisVendas(Decimal('0.00'), 0, 0))
        self.assertEqual(str(resultado.total.receita_registrada), '0.00')
        self.assertEqual((resultado.por_dia, resultado.por_produto, resultado.por_lote), ({}, {}, {}))

    def test_varias_vendas_no_mesmo_dia(self):
        resultado = consolidar(iter([venda(1, alocacao()), venda(2, alocacao(quantidade=3, total='2.20'))]))
        esperado = TotaisVendas(Decimal('2.30'), 4, 2)
        self.assertEqual(resultado.total, esperado)
        self.assertEqual(resultado.por_dia, {DIA: esperado})
        self.assertEqual(resultado.por_produto, {1: esperado})
        self.assertEqual(resultado.por_lote, {(1, 10): esperado})

    def test_grupos_contam_venda_uma_vez_com_varias_alocacoes(self):
        resultado = consolidar([venda(1, alocacao(2, 10, 1, '5.00'),
                                       alocacao(1, 11, 2, '6.00'), alocacao(1, 10, 3, '8.00'),
                                       alocacao(1, 10, 1, '2.00'))])
        self.assertEqual(resultado.total, TotaisVendas(Decimal('21.00'), 7, 1))
        self.assertEqual(resultado.por_dia, {DIA: resultado.total})
        self.assertEqual(resultado.por_produto, {
            1: TotaisVendas(Decimal('16.00'), 6, 1), 2: TotaisVendas(Decimal('5.00'), 1, 1),
        })
        self.assertEqual(resultado.por_lote, {
            (1, 10): TotaisVendas(Decimal('10.00'), 4, 1), (1, 11): TotaisVendas(Decimal('6.00'), 2, 1),
            (2, 10): TotaisVendas(Decimal('5.00'), 1, 1),
        })
        self.assertEqual(list(resultado.por_produto), [1, 2])
        self.assertEqual(list(resultado.por_lote), [(1, 10), (1, 11), (2, 10)])

    def test_periodo_inclusivo_e_virada_de_dia_em_sao_paulo(self):
        fim = date(2026, 11, 28)
        vendas = [venda(1, alocacao(), instante='2026-11-27T02:59:59.999999+00:00'),
                  venda(2, alocacao(), instante='2026-11-27T03:00:00+00:00'),
                  venda(3, alocacao(total='0.20'), instante='2026-11-28T02:59:59+00:00'),
                  venda(4, alocacao(total='0.40'), instante='2026-11-28T03:00:00+00:00'),
                  venda(5, alocacao(), instante='2026-11-29T03:00:00+00:00')]
        resultado = consolidar(reversed(vendas), DIA, fim)
        self.assertEqual(resultado.por_dia, {
            DIA: TotaisVendas(Decimal('0.30'), 2, 2), fim: TotaisVendas(Decimal('0.40'), 1, 1),
        })
        self.assertEqual(resultado.total, TotaisVendas(Decimal('0.70'), 3, 3))
        self.assertEqual(list(resultado.por_dia), [DIA, fim])
        self.assertEqual(resultado, consolidar(vendas, DIA, fim))

    def test_fuso_considera_horario_de_verao_historico(self):
        dia = date(2019, 1, 15)
        item = venda(1, alocacao(), instante='2019-01-15T02:30:00+00:00')
        self.assertEqual(consolidar([item], dia, dia).por_dia[dia].numero_vendas, 1)

    def test_preserva_subtotais_historicos_com_precisao_exata(self):
        vendas = [venda(1, alocacao(quantidade=3, total='123456789012345678901234567890.11')),
                  venda(2, alocacao(quantidade=3, total='0.22'))]
        with localcontext() as contexto:
            contexto.prec = 3
            total = consolidar(vendas).total
        self.assertEqual(total, TotaisVendas(Decimal('123456789012345678901234567890.33'), 6, 2))

    def test_isola_estabelecimentos_com_ids_iguais(self):
        resultado = consolidar([venda(1, alocacao(2, 20, 50, '100.00'), loja=2), venda(1, alocacao())])
        self.assertEqual(resultado.total, TotaisVendas(Decimal('0.10'), 1, 1))
        self.assertEqual(set(resultado.por_produto), {1})
        self.assertEqual(set(resultado.por_lote), {(1, 10)})

    def test_rejeita_venda_repetida_no_periodo(self):
        item = venda(1, alocacao())
        with self.assertRaisesRegex(ValueError, 'uma única vez'):
            consolidar([item, item])

    def test_rejeita_entradas_invalidas(self):
        for valor in (1.20, Decimal('NaN'), Decimal('Infinity'), Decimal('-0.10'), Decimal('0.001')):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                AlocacaoRegistrada(1, 10, 1, valor)
        with self.assertRaises(ValueError):
            alocacao(quantidade=True)
        with self.assertRaises(ValueError):
            VendaRegistrada(1, 1, datetime(2026, 11, 27), (alocacao(),))
        with self.assertRaises(ValueError):
            VendaRegistrada(1, 1, datetime(2026, 11, 27, tzinfo=timezone.utc), ())
        with self.assertRaises(ValueError):
            consolidar([], DIA, date(2026, 11, 26))
