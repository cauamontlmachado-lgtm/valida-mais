"""Contratos de venda com estoque e preços fictícios, sem I/O de aplicação."""

import unittest
from dataclasses import FrozenInstanceError, replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, localcontext

from valida_mais.valida_mais import precos
from valida_mais.valida_mais.indicadores_comerciais import TotaisVendas, consolidar_vendas
from valida_mais.valida_mais.vendas import (
    MAX_BIGINT, MAX_INTEIRO, CabecalhoVenda, DescontoAplicado, ErroVenda, ItemConfirmado,
    LoteDisponivel, PedidoVenda, PedidoVendaCompleto, QuantidadePorLote, confirmar_lotes,
    cotar_preco, impressao_operacao, impressao_pedido, preparar_venda, preparar_venda_completa,
    referencia_cotacao, sugerir_fefo,
)


HOJE = date(2026, 11, 27)
ONTEM = HOJE - timedelta(days=1)
AMANHA = HOJE + timedelta(days=1)


def lote(lote_id, validade=HOJE, saldo=3, estabelecimento_id=1, produto_id=10):
    return LoteDisponivel(lote_id, estabelecimento_id, produto_id, f'L-{lote_id}', validade, saldo)


def pedido(*alocacoes, quantidade=4, estabelecimento_id=1, produto_id=10):
    return PedidoVenda(estabelecimento_id, produto_id, quantidade, tuple(
        QuantidadePorLote(lote_id, unidades) for lote_id, unidades in alocacoes
    ))


class LotesVendaTest(unittest.TestCase):
    def test_fefo_ordena_por_validade_e_id_e_distribui(self):
        estoque = [lote(1, AMANHA, 9), lote(6, HOJE, 2), lote(4, HOJE, 1), lote(2, ONTEM, 20),
                   lote(3, HOJE, 0), lote(5, HOJE, 20, estabelecimento_id=2),
                   lote(7, HOJE, 20, produto_id=11)]
        self.assertEqual(sugerir_fefo(1, 10, 4, iter(estoque), HOJE), (
            QuantidadePorLote(4, 1), QuantidadePorLote(6, 2), QuantidadePorLote(1, 1),
        ))
        self.assertEqual([item.saldo for item in estoque], [9, 2, 1, 20, 0, 20, 20])

    def test_fefo_exige_distribuicao_completa(self):
        for estoque in ([], [lote(1), lote(2, ONTEM, 20), lote(3, saldo=0)]):
            with self.subTest(estoque=estoque), self.assertRaisesRegex(ErroVenda, 'Saldo insuficiente'):
                sugerir_fefo(1, 10, 4, estoque, HOJE)

    def test_validacao_de_quantidades_e_soma(self):
        for valor in (None, True, 0, -1, 1.0, '1', MAX_INTEIRO + 1):
            with self.subTest(valor=valor):
                with self.assertRaises(ErroVenda):
                    sugerir_fefo(1, 10, valor, [], HOJE)
                with self.assertRaises(ErroVenda):
                    QuantidadePorLote(1, valor)
                with self.assertRaises(ErroVenda):
                    pedido((1, 1), quantidade=valor)
        for confirmados in ((), ((1, 3),), ((1, 4), (2, 1))):
            with self.subTest(confirmados=confirmados), self.assertRaisesRegex(ErroVenda, 'soma'):
                pedido(*confirmados)
        with self.assertRaises(ErroVenda):
            lote(1, saldo=-1)
        with self.assertRaisesRegex(ErroVenda, 'cada alocação'):
            PedidoVenda(1, 10, 1, ({'lote_id': 1, 'quantidade': 1},))

    def test_confirmacao_preserva_escolha_e_registra_dados_dos_lotes(self):
        estoque = [lote(1, HOJE, 10), lote(2, AMANHA, 3), lote(3, HOJE, 1)]
        self.assertEqual(sugerir_fefo(1, 10, 4, estoque, HOJE), (QuantidadePorLote(1, 4),))
        efetivos = confirmar_lotes(pedido((2, 3), (3, 1)), estoque, HOJE)
        self.assertEqual([(item.lote_id, item.numero_lote, item.validade, item.quantidade)
                          for item in efetivos], [(2, 'L-2', AMANHA, 3), (3, 'L-3', HOJE, 1)])

    def test_repeticao_soma_quantidades_antes_de_validar_o_saldo(self):
        entrada = pedido((2, 2), (2, 2))
        self.assertEqual(entrada.lotes, (QuantidadePorLote(2, 4),))
        with self.assertRaisesRegex(ErroVenda, 'superior ao saldo'):
            confirmar_lotes(entrada, [lote(2, saldo=3)], HOJE)
        self.assertEqual(confirmar_lotes(entrada, [lote(2, saldo=4)], HOJE)[0].quantidade, 4)

    def test_confirmacao_bloqueia_lote_vencido_ausente_ou_fora_do_escopo(self):
        casos = [(lote(2, ONTEM, 8), 'vencido'), (lote(3), 'não encontrado'),
                 (lote(2, estabelecimento_id=2), 'não encontrado'),
                 (lote(2, produto_id=11), 'não encontrado'), (lote(2, saldo=0), 'superior ao saldo')]
        for item, mensagem in casos:
            with self.subTest(item=item), self.assertRaisesRegex(ErroVenda, mensagem):
                confirmar_lotes(pedido((1, 3), (2, 1)), [lote(1), item], HOJE)
        self.assertEqual(confirmar_lotes(pedido((2, 1), quantidade=1), [lote(2)], HOJE)[0].validade, HOJE)
        with self.assertRaisesRegex(ErroVenda, 'vencido'):
            confirmar_lotes(pedido((2, 1), quantidade=1), [lote(2)], AMANHA)

    def test_rejeita_registros_repetidos_no_estoque(self):
        with self.assertRaisesRegex(ErroVenda, 'registros repetidos'):
            sugerir_fefo(1, 10, 4, [lote(2), lote(2)], HOJE)


class PrecoVendaTest(unittest.TestCase):
    def test_arredonda_desconto_por_unidade_com_o_contrato_real(self):
        base = Decimal('10.01')
        promocao = DescontoAplicado(15, 'percentual', Decimal('50'))
        with localcontext() as contexto:
            contexto.prec = 3
            preco = cotar_preco(10, base, promocao)
            total = preco.total_para(3)
        self.assertEqual(preco.preco_unitario, precos.preco_promocional(base, promocao.tipo, promocao.valor))
        self.assertEqual(preco.desconto_unitario, Decimal('5.01'))
        self.assertEqual(preco.preco_unitario, Decimal('5.00'))
        self.assertEqual(str(total), '15.00')

    def test_preco_sem_promocao_e_com_desconto_fixo(self):
        base = Decimal('10')
        sem_promocao = cotar_preco(10, base)
        self.assertIsNone(sem_promocao.desconto)
        self.assertEqual(str(sem_promocao.desconto_unitario), '0.00')
        self.assertEqual(str(sem_promocao.total_para(3)), '30.00')
        preco = cotar_preco(10, base, DescontoAplicado(20, 'fixo', Decimal('2.30')))
        self.assertEqual(str(preco.preco_unitario), '7.70')
        self.assertEqual(str(preco.total_para(3)), '23.10')

    def test_total_mantem_centavos_no_limite_de_preco_e_quantidade(self):
        maximo = cotar_preco(10, precos.MAX_VALOR)
        self.assertEqual(str(maximo.total_para(MAX_INTEIRO)), '21474836469978525163.53')

    def test_bloqueia_precos_e_descontos_invalidos(self):
        for base in (None, 10.01, Decimal('0'), Decimal('-1'), Decimal('NaN'),
                     Decimal('Infinity'), Decimal('0.001')):
            with self.subTest(base=base), self.assertRaises((ErroVenda, precos.ErroComercial)):
                cotar_preco(10, base)
        for tipo, valor in [('fixo', '10.01'), ('fixo', '11'), ('percentual', '100'),
                            ('percentual', 'NaN'), ('desconhecido', '5'), ([], '5')]:
            with self.subTest(tipo=tipo, valor=valor), self.assertRaises((ErroVenda, precos.ErroComercial)):
                cotar_preco(10, Decimal('10.01'), DescontoAplicado(15, tipo, Decimal(valor)))
        with self.assertRaises(precos.ErroComercial):
            cotar_preco(10, Decimal('0.01'), DescontoAplicado(15, 'percentual', Decimal('50')))

    def test_venda_preserva_preco_original_e_concilia_total_por_lote(self):
        entrada = pedido((1, 3), (2, 1))
        precificado = cotar_preco(10, Decimal('10.01'), DescontoAplicado(15, 'percentual', Decimal('50')))
        referencia = referencia_cotacao(precificado)
        venda = preparar_venda(entrada, [lote(1), lote(2)], HOJE, precificado, referencia)
        self.assertEqual(venda.preco, precificado)
        self.assertEqual(venda.total, Decimal('20.00'))
        self.assertEqual(venda.total, sum(venda.preco.total_para(item.quantidade) for item in venda.lotes))
        with self.assertRaises(FrozenInstanceError):
            venda.preco.preco_unitario = Decimal('0')
        nova_cotacao = cotar_preco(10, Decimal('11'))
        with self.assertRaisesRegex(ErroVenda, 'cotação mudou'):
            preparar_venda(entrada, [lote(1), lote(2)], HOJE, nova_cotacao, referencia)
        self.assertEqual(venda.total, Decimal('20.00'))

    def test_cotacao_de_outro_produto_e_rejeitada(self):
        preco = cotar_preco(11, Decimal('10'))
        with self.assertRaisesRegex(ErroVenda, 'cotação mudou'):
            preparar_venda(pedido((1, 3), (2, 1)), [lote(1), lote(2)], HOJE, preco, referencia_cotacao(preco))


class IdempotenciaVendaTest(unittest.TestCase):
    def test_reenvio_normaliza_ordem_e_fragmentacao_do_mesmo_lote(self):
        referencia = referencia_cotacao(cotar_preco(10, Decimal('10')))
        primeiro = pedido((3, 3), (2, 1))
        reenvio = pedido((2, 1), (3, 1), (3, 2))
        self.assertEqual(impressao_pedido(primeiro, referencia), impressao_pedido(reenvio, referencia))
        self.assertEqual(referencia, referencia_cotacao(cotar_preco(10, Decimal('10.00'))))

    def test_identifica_mudancas_de_lote_quantidade_escopo_e_cotacao(self):
        desconto = DescontoAplicado(10, 'fixo', Decimal('2'))
        base = Decimal('10')
        referencia = referencia_cotacao(cotar_preco(10, base, desconto))
        original = pedido((3, 3), (2, 1))
        assinatura = impressao_pedido(original, referencia)
        for diferente in (pedido((4, 3), (2, 1)), pedido((3, 2), (2, 2)),
                          pedido((3, 3), quantidade=3), replace(original, estabelecimento_id=2),
                          replace(original, produto_id=11)):
            with self.subTest(diferente=diferente):
                self.assertNotEqual(assinatura, impressao_pedido(diferente, referencia))
        for preco in (cotar_preco(10, base, replace(desconto, desconto_id=11)),
                      cotar_preco(10, Decimal('11'), desconto), cotar_preco(10, base)):
            self.assertNotEqual(assinatura, impressao_pedido(original, referencia_cotacao(preco)))
        for cotacao_invalida in (None, '', '10.00'):
            with self.assertRaises(ErroVenda):
                impressao_pedido(original, cotacao_invalida)


class VendaCompletaTest(unittest.TestCase):
    def setUp(self):
        self.instante = datetime(2026, 11, 28, 2, tzinfo=timezone.utc)
        self.cabecalho = CabecalhoVenda(100, 1, 15, self.instante)
        self.preco1 = cotar_preco(10, Decimal('10.01'), DescontoAplicado(15, 'percentual', Decimal('50')))
        self.preco2 = cotar_preco(20, Decimal('0.11'))
        self.item1 = ItemConfirmado(pedido((2, 1), (1, 3)), referencia_cotacao(self.preco1))
        self.item2 = ItemConfirmado(
            pedido((3, 2), quantidade=2, produto_id=20), referencia_cotacao(self.preco2),
        )
        self.pedido = PedidoVendaCompleto(1, (self.item2, self.item1))
        self.estoque = [lote(1), lote(2), lote(3, produto_id=20)]
        self.precos = {10: self.preco1, 20: self.preco2}

    def test_bigint_e_limites_distintos_de_ids_e_quantidades(self):
        ids = (MAX_INTEIRO + 1, MAX_INTEIRO + 2, MAX_BIGINT)
        loja, produto, lote_id = ids
        estoque = [lote(lote_id, estabelecimento_id=loja, produto_id=produto)]
        preco = cotar_preco(produto, Decimal('1.00'), DescontoAplicado(MAX_BIGINT, 'fixo', Decimal('0.01')))
        cabecalho = CabecalhoVenda(MAX_BIGINT, loja, MAX_BIGINT, self.instante)
        alocacoes = sugerir_fefo(loja, produto, 1, estoque, HOJE)
        item = ItemConfirmado(PedidoVenda(loja, produto, 1, alocacoes), referencia_cotacao(preco))
        venda = preparar_venda_completa(cabecalho, PedidoVendaCompleto(loja, (item,)), estoque, {produto: preco})
        self.assertEqual(venda.para_indicadores().alocacoes[0].lote_id, lote_id)
        self.assertEqual(venda.total, Decimal('0.99'))
        for invalido in (True, 0, MAX_BIGINT + 1):
            with self.subTest(invalido=invalido), self.assertRaises(ErroVenda):
                QuantidadePorLote(invalido, 1)
        with self.assertRaises(ErroVenda):
            QuantidadePorLote(lote_id, MAX_INTEIRO + 1)

    def test_multiplos_produtos_e_lotes_geram_uma_venda_nos_indicadores(self):
        venda = preparar_venda_completa(self.cabecalho, self.pedido, iter(self.estoque), self.precos)
        self.assertEqual(venda.cabecalho, self.cabecalho)
        self.assertEqual([item.pedido.produto_id for item in venda.itens], [10, 20])
        self.assertEqual(venda.total, Decimal('20.22'))
        registrada = venda.para_indicadores()
        self.assertEqual(registrada.venda_id, self.cabecalho.venda_id)
        self.assertEqual(registrada.registrada_em, self.instante)
        resultado = consolidar_vendas([registrada], estabelecimento_id=1, inicio=HOJE, fim=HOJE)
        self.assertEqual(resultado.total, TotaisVendas(venda.total, 6, 1))
        self.assertEqual(resultado.por_dia, {HOJE: resultado.total})
        self.assertEqual(resultado.por_produto[10], TotaisVendas(Decimal('20.00'), 4, 1))
        self.assertEqual(resultado.por_lote[(10, 1)], TotaisVendas(Decimal('15.00'), 3, 1))
        self.assertEqual(resultado.por_lote[(20, 3)], TotaisVendas(Decimal('0.22'), 2, 1))

    def test_impressao_integral_independe_da_ordem_dos_itens_e_fragmentacao_dos_lotes(self):
        fragmentado = replace(self.item1, pedido=pedido((1, 1), (2, 1), (1, 2)))
        reenvio = PedidoVendaCompleto(1, (fragmentado, self.item2))
        assinatura = impressao_operacao(self.pedido)
        self.assertEqual(assinatura, impressao_operacao(reenvio))
        for item in (
            replace(self.item2, pedido=pedido((3, 3), quantidade=3, produto_id=20)),
            replace(self.item2, cotacao_confirmada=referencia_cotacao(cotar_preco(20, Decimal('0.12')))),
        ):
            self.assertNotEqual(assinatura, impressao_operacao(PedidoVendaCompleto(1, (item, self.item1))))

    def test_rejeita_promocao_alterada_mesmo_com_preco_efetivo_igual(self):
        promocao = replace(self.preco1.desconto, desconto_id=16)
        atual = cotar_preco(10, self.preco1.preco_base, promocao)
        self.assertEqual(atual.preco_unitario, self.preco1.preco_unitario)
        with self.assertRaisesRegex(ErroVenda, 'cotação mudou'):
            preparar_venda_completa(self.cabecalho, self.pedido, self.estoque, {10: atual, 20: self.preco2})

    def test_rejeita_item_repetido_cabecalho_invalido_e_lote_alheio(self):
        with self.assertRaisesRegex(ErroVenda, 'mesmo produto'):
            PedidoVendaCompleto(1, (self.item1, self.item1))
        with self.assertRaisesRegex(ErroVenda, 'estabelecimento'):
            PedidoVendaCompleto(2, (self.item1,))
        with self.assertRaisesRegex(ErroVenda, 'estabelecimento'):
            preparar_venda_completa(replace(self.cabecalho, estabelecimento_id=2),
                                    self.pedido, self.estoque, self.precos)
        with self.assertRaisesRegex(ErroVenda, 'fuso horário'):
            replace(self.cabecalho, registrada_em=self.instante.replace(tzinfo=None))
        with self.assertRaisesRegex(ErroVenda, 'não encontrado'):
            preparar_venda_completa(
                self.cabecalho, self.pedido, [*self.estoque[:2], replace(self.estoque[2], estabelecimento_id=2)],
                self.precos,
            )

    def test_rejeita_o_mesmo_id_de_lote_em_produtos_diferentes(self):
        estoque = [*self.estoque[:2], replace(self.estoque[2], lote_id=1)]
        with self.assertRaisesRegex(ErroVenda, 'registros repetidos'):
            preparar_venda_completa(self.cabecalho, self.pedido, estoque, self.precos)


if __name__ == '__main__':
    unittest.main()
