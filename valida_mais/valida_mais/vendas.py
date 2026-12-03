"""Cotação e confirmação em memória de vendas com vários produtos e lotes."""

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Context, Decimal, ROUND_HALF_UP, localcontext
from typing import Iterable, Mapping, Optional, Tuple
from zoneinfo import ZoneInfo

if __package__:
    from . import precos
    from .indicadores_comerciais import AlocacaoRegistrada, VendaRegistrada
else:
    import precos
    from indicadores_comerciais import AlocacaoRegistrada, VendaRegistrada


MAX_INTEIRO = 2**31 - 1
MAX_BIGINT = 2**63 - 1


class ErroVenda(ValueError):
    """Pedido inválido ou incompatível com o estoque ou a cotação atual."""


def _validar_inteiro(valor: int, campo: str, minimo: int = 1) -> None:
    if type(valor) is not int or not minimo <= valor <= MAX_INTEIRO:
        raise ErroVenda(f'{campo} deve ser um inteiro entre {minimo} e {MAX_INTEIRO}.')


def _validar_id(valor: int, campo: str) -> None:
    if type(valor) is not int or not 1 <= valor <= MAX_BIGINT:
        raise ErroVenda(f'{campo} deve ser um identificador BIGINT positivo.')


@dataclass(frozen=True)
class LoteDisponivel:
    lote_id: int
    estabelecimento_id: int
    produto_id: int
    numero_lote: str
    validade: date
    saldo: int

    def __post_init__(self):
        _validar_id(self.lote_id, 'Lote')
        _validar_id(self.estabelecimento_id, 'Estabelecimento')
        _validar_id(self.produto_id, 'Produto')
        _validar_inteiro(self.saldo, 'Saldo', minimo=0)
        if type(self.validade) is not date:
            raise ErroVenda('A validade deve ser uma data.')


@dataclass(frozen=True)
class QuantidadePorLote:
    lote_id: int
    quantidade: int

    def __post_init__(self):
        _validar_id(self.lote_id, 'Lote')
        _validar_inteiro(self.quantidade, 'Quantidade')


@dataclass(frozen=True)
class PedidoVenda:
    estabelecimento_id: int
    produto_id: int
    quantidade: int
    lotes: Tuple[QuantidadePorLote, ...]

    def __post_init__(self):
        _validar_id(self.estabelecimento_id, 'Estabelecimento')
        _validar_id(self.produto_id, 'Produto')
        _validar_inteiro(self.quantidade, 'Quantidade')
        por_lote = {}
        for item in self.lotes:
            if not isinstance(item, QuantidadePorLote):
                raise ErroVenda('Informe o lote e a quantidade de cada alocação.')
            por_lote[item.lote_id] = por_lote.get(item.lote_id, 0) + item.quantidade
        if sum(por_lote.values()) != self.quantidade:
            raise ErroVenda('A soma dos lotes deve ser igual à quantidade da venda.')
        object.__setattr__(self, 'lotes', tuple(
            QuantidadePorLote(lote_id, quantidade) for lote_id, quantidade in sorted(por_lote.items())
        ))


@dataclass(frozen=True)
class LoteVendido:
    lote_id: int
    numero_lote: str
    validade: date
    quantidade: int


@dataclass(frozen=True)
class DescontoAplicado:
    desconto_id: int
    tipo: str
    valor: Decimal


@dataclass(frozen=True)
class PrecoPraticado:
    produto_id: int
    preco_base: Decimal
    desconto: Optional[DescontoAplicado]
    desconto_unitario: Decimal
    preco_unitario: Decimal

    def total_para(self, quantidade: int) -> Decimal:
        _validar_inteiro(quantidade, 'Quantidade')
        with localcontext(Context(prec=28, rounding=ROUND_HALF_UP)):
            return self.preco_unitario * quantidade


@dataclass(frozen=True)
class VendaPreparada:
    pedido: PedidoVenda
    lotes: Tuple[LoteVendido, ...]
    preco: PrecoPraticado
    total: Decimal


def _lotes_do_produto(
    estabelecimento_id: int, produto_id: int, lotes: Iterable[LoteDisponivel], data_local: date,
):
    _validar_id(estabelecimento_id, 'Estabelecimento')
    _validar_id(produto_id, 'Produto')
    if type(data_local) is not date:
        raise ErroVenda('Informe a data comercial de São Paulo.')
    por_id = {}
    for lote in lotes:
        if lote.estabelecimento_id != estabelecimento_id or lote.produto_id != produto_id:
            continue
        if lote.lote_id in por_id:
            raise ErroVenda('Há registros repetidos para o mesmo lote no estoque informado.')
        por_id[lote.lote_id] = lote
    return por_id


def sugerir_fefo(
    estabelecimento_id: int, produto_id: int, quantidade: int,
    lotes: Iterable[LoteDisponivel], data_local: date,
) -> Tuple[QuantidadePorLote, ...]:
    """Propõe uma distribuição completa por validade crescente e ID."""
    _validar_inteiro(quantidade, 'Quantidade')
    por_id = _lotes_do_produto(estabelecimento_id, produto_id, lotes, data_local)
    elegiveis = (lote for lote in por_id.values() if lote.validade >= data_local and lote.saldo > 0)
    sugestao = []
    restante = quantidade
    for lote in sorted(elegiveis, key=lambda item: (item.validade, item.lote_id)):
        alocacao = min(restante, lote.saldo)
        sugestao.append(QuantidadePorLote(lote.lote_id, alocacao))
        restante -= alocacao
        if restante == 0:
            return tuple(sugestao)
    raise ErroVenda('Saldo insuficiente em lotes dentro da validade.')


def confirmar_lotes(
    pedido: PedidoVenda, lotes: Iterable[LoteDisponivel], data_local: date,
) -> Tuple[LoteVendido, ...]:
    """Valida os lotes escolhidos e captura seus dados para o histórico."""
    por_id = _lotes_do_produto(pedido.estabelecimento_id, pedido.produto_id, lotes, data_local)
    confirmados = []
    for item in pedido.lotes:
        lote = por_id.get(item.lote_id)
        if lote is None:
            raise ErroVenda('Lote não encontrado para o produto neste estabelecimento.')
        if lote.validade < data_local:
            raise ErroVenda('O lote confirmado está vencido.')
        if item.quantidade > lote.saldo:
            raise ErroVenda('Quantidade confirmada superior ao saldo do lote.')
        confirmados.append(LoteVendido(lote.lote_id, lote.numero_lote, lote.validade, item.quantidade))
    return tuple(confirmados)


def cotar_preco(
    produto_id: int, preco_base: Optional[Decimal], desconto_ativo: Optional[DescontoAplicado] = None,
) -> PrecoPraticado:
    """Usa o preço-base e a promoção vigente do produto, resolvidos pelo chamador."""
    _validar_id(produto_id, 'Produto')
    if preco_base is None:
        raise ErroVenda('Cadastre o preço-base do produto antes da venda.')
    if not isinstance(preco_base, Decimal):
        raise ErroVenda('O preço-base deve ser fornecido como Decimal.')

    with localcontext(Context(prec=28, rounding=ROUND_HALF_UP)):
        base = precos.valor_decimal(str(preco_base), 'preco_base')
        unitario = base
        if desconto_ativo is not None:
            _validar_id(desconto_ativo.desconto_id, 'Desconto')
            tipo = desconto_ativo.tipo
            if not isinstance(tipo, str) or tipo not in precos.TIPOS_DESCONTO:
                raise ErroVenda('Tipo de desconto inválido.')
            if not isinstance(desconto_ativo.valor, Decimal):
                raise ErroVenda('O valor do desconto deve ser fornecido como Decimal.')
            valor = precos.valor_decimal(str(desconto_ativo.valor), 'valor')
            if tipo == 'percentual' and valor >= 100:
                raise ErroVenda('O percentual deve ser menor que 100%.')
            precos.validar_preco_promocional(base, tipo, valor)
            unitario = precos.preco_promocional(base, tipo, valor)
            desconto_ativo = DescontoAplicado(desconto_ativo.desconto_id, tipo, valor)
        return PrecoPraticado(produto_id, base, desconto_ativo, base - unitario, unitario)


def _impressao(conteudo) -> str:
    serializado = json.dumps(conteudo, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(serializado.encode('utf-8')).hexdigest()


def referencia_cotacao(preco: PrecoPraticado) -> str:
    """Identifica os valores e a promoção confirmados pelo operador."""
    desconto = preco.desconto
    return _impressao({
        'contrato': 'cotacao-venda-v1',
        'produto': preco.produto_id,
        'base': str(preco.preco_base),
        'promocao': None if desconto is None else [desconto.desconto_id, desconto.tipo, str(desconto.valor)],
        'desconto_unitario': str(preco.desconto_unitario),
        'preco_unitario': str(preco.preco_unitario),
    })


def impressao_pedido(pedido: PedidoVenda, cotacao_confirmada: str) -> str:
    """Compara conteúdo de reenvios sem consultar saldo, data ou preço atuais."""
    if not isinstance(cotacao_confirmada, str) or not re.fullmatch(r'[0-9a-f]{64}', cotacao_confirmada):
        raise ErroVenda('Informe a referência da cotação confirmada.')
    return _impressao({
        'contrato': 'pedido-venda-v1',
        'estabelecimento': pedido.estabelecimento_id,
        'produto': pedido.produto_id,
        'quantidade': pedido.quantidade,
        'lotes': [(item.lote_id, item.quantidade) for item in pedido.lotes],
        'cotacao': cotacao_confirmada,
    })


def preparar_venda(
    pedido: PedidoVenda, lotes: Iterable[LoteDisponivel], data_local: date,
    preco_atual: PrecoPraticado, cotacao_confirmada: str,
) -> VendaPreparada:
    """Produz os dados da venda a partir de estoque e preço atuais, validados pelo chamador."""
    if preco_atual.produto_id != pedido.produto_id or referencia_cotacao(preco_atual) != cotacao_confirmada:
        raise ErroVenda('A cotação mudou. Confira o preço e confirme novamente.')
    confirmados = confirmar_lotes(pedido, lotes, data_local)
    return VendaPreparada(pedido, confirmados, preco_atual, preco_atual.total_para(pedido.quantidade))


@dataclass(frozen=True)
class ItemConfirmado:
    pedido: PedidoVenda
    cotacao_confirmada: str


@dataclass(frozen=True)
class PedidoVendaCompleto:
    estabelecimento_id: int
    itens: tuple[ItemConfirmado, ...]

    def __post_init__(self):
        _validar_id(self.estabelecimento_id, 'Estabelecimento')
        itens = tuple(self.itens)
        if not itens:
            raise ErroVenda('Informe ao menos um item para a venda.')
        produtos = set()
        for item in itens:
            if not isinstance(item, ItemConfirmado):
                raise ErroVenda('Informe o pedido e a cotação confirmada de cada item.')
            if item.pedido.estabelecimento_id != self.estabelecimento_id:
                raise ErroVenda('Todos os itens devem pertencer ao estabelecimento da venda.')
            if item.pedido.produto_id in produtos:
                raise ErroVenda('Agrupe todos os lotes do mesmo produto em um único item.')
            produtos.add(item.pedido.produto_id)
        object.__setattr__(self, 'itens', tuple(sorted(itens, key=lambda item: item.pedido.produto_id)))


@dataclass(frozen=True)
class CabecalhoVenda:
    venda_id: int
    estabelecimento_id: int
    operador_id: int
    registrada_em: datetime

    def __post_init__(self):
        _validar_id(self.venda_id, 'Venda')
        _validar_id(self.estabelecimento_id, 'Estabelecimento')
        _validar_id(self.operador_id, 'Operador')
        if not isinstance(self.registrada_em, datetime) or self.registrada_em.utcoffset() is None:
            raise ErroVenda('O instante da venda deve ter fuso horário.')


@dataclass(frozen=True)
class VendaCompleta:
    cabecalho: CabecalhoVenda
    itens: tuple[VendaPreparada, ...]
    total: Decimal

    def para_indicadores(self) -> VendaRegistrada:
        alocacoes = tuple(
            AlocacaoRegistrada(
                item.pedido.produto_id, lote.lote_id, lote.quantidade, item.preco.total_para(lote.quantidade),
            )
            for item in self.itens for lote in item.lotes
        )
        return VendaRegistrada(
            self.cabecalho.venda_id, self.cabecalho.estabelecimento_id, self.cabecalho.registrada_em, alocacoes,
        )


def impressao_operacao(pedido: PedidoVendaCompleto) -> str:
    """Normaliza todos os itens confirmados antes de consultar o estado atual."""
    return _impressao({
        'contrato': 'operacao-venda-v1',
        'estabelecimento': pedido.estabelecimento_id,
        'itens': [impressao_pedido(item.pedido, item.cotacao_confirmada) for item in pedido.itens],
    })


def preparar_venda_completa(
    cabecalho: CabecalhoVenda, pedido: PedidoVendaCompleto, lotes: Iterable[LoteDisponivel],
    precos_atuais: Mapping[int, PrecoPraticado],
) -> VendaCompleta:
    """Valida a operação inteira contra preços e saldos obtidos pelo servidor."""
    if cabecalho.estabelecimento_id != pedido.estabelecimento_id:
        raise ErroVenda('O estabelecimento da venda deve corresponder ao do pedido.')
    data_local = cabecalho.registrada_em.astimezone(ZoneInfo('America/Sao_Paulo')).date()
    lotes_por_produto = {}
    ids_lotes = set()
    for lote in lotes:
        if lote.estabelecimento_id == pedido.estabelecimento_id:
            if lote.lote_id in ids_lotes:
                raise ErroVenda('Há registros repetidos para o mesmo lote no estoque informado.')
            ids_lotes.add(lote.lote_id)
            lotes_por_produto.setdefault(lote.produto_id, []).append(lote)

    itens = []
    for item in pedido.itens:
        produto_id = item.pedido.produto_id
        preco = precos_atuais.get(produto_id)
        if preco is None:
            raise ErroVenda('Não foi possível cotar um dos produtos da venda.')
        itens.append(preparar_venda(
            item.pedido, lotes_por_produto.get(produto_id, ()), data_local, preco, item.cotacao_confirmada,
        ))

    # Cada produto aparece uma vez. BIGINT produtos com até INTEGER unidades
    # cada e preços de até 12 dígitos em centavos cabem nesta precisão.
    with localcontext(Context(prec=50, rounding=ROUND_HALF_UP)):
        total = sum((item.total for item in itens), Decimal('0.00'))
    return VendaCompleta(cabecalho, tuple(itens), total)
