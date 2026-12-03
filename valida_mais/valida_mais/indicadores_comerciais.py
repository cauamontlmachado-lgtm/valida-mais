"""Consolidação em memória de vendas registradas para o RF-17."""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Iterable
from zoneinfo import ZoneInfo


def _inteiro_positivo(valor: int, campo: str) -> None:
    if type(valor) is not int or valor <= 0:
        raise ValueError(f'{campo} deve ser um inteiro positivo.')


@dataclass(frozen=True)
class AlocacaoRegistrada:
    produto_id: int
    lote_id: int
    quantidade: int
    valor_registrado: Decimal

    def __post_init__(self):
        _inteiro_positivo(self.produto_id, 'Produto')
        _inteiro_positivo(self.lote_id, 'Lote')
        _inteiro_positivo(self.quantidade, 'Quantidade')
        _centavos(self.valor_registrado)


@dataclass(frozen=True)
class VendaRegistrada:
    venda_id: int
    estabelecimento_id: int
    registrada_em: datetime
    alocacoes: tuple[AlocacaoRegistrada, ...]

    def __post_init__(self):
        _inteiro_positivo(self.venda_id, 'Venda')
        _inteiro_positivo(self.estabelecimento_id, 'Estabelecimento')
        if not isinstance(self.registrada_em, datetime) or self.registrada_em.utcoffset() is None:
            raise ValueError('O instante da venda deve ter fuso horário.')
        alocacoes = tuple(self.alocacoes)
        if not alocacoes or any(not isinstance(item, AlocacaoRegistrada) for item in alocacoes):
            raise ValueError('Informe as alocações registradas da venda.')
        object.__setattr__(self, 'alocacoes', alocacoes)


@dataclass(frozen=True)
class TotaisVendas:
    receita_registrada: Decimal
    unidades_vendidas: int
    numero_vendas: int


@dataclass(frozen=True)
class IndicadoresComerciais:
    total: TotaisVendas
    por_dia: dict[date, TotaisVendas]
    por_produto: dict[int, TotaisVendas]
    por_lote: dict[tuple[int, int], TotaisVendas]


def _centavos(valor: Decimal) -> int:
    if not isinstance(valor, Decimal) or not valor.is_finite() or valor < 0:
        raise ValueError('O valor registrado deve ser um Decimal finito e não negativo.')
    numerador, denominador = valor.as_integer_ratio()
    centavos, restante = divmod(numerador * 100, denominador)
    if restante:
        raise ValueError('O valor registrado deve corresponder a centavos inteiros.')
    return centavos


@dataclass
class _Acumulador:
    centavos: int = 0
    unidades: int = 0
    vendas: set[int] = field(default_factory=set)

    def adicionar(self, venda_id: int, quantidade: int, centavos: int) -> None:
        self.centavos += centavos
        self.unidades += quantidade
        self.vendas.add(venda_id)

    def totais(self) -> TotaisVendas:
        # A soma em centavos é exata, independentemente do contexto Decimal do chamador.
        digitos = Decimal(self.centavos).as_tuple().digits
        receita = Decimal((0, digitos, -2))
        return TotaisVendas(receita, self.unidades, len(self.vendas))


def consolidar_vendas(
    vendas: Iterable[VendaRegistrada], *, estabelecimento_id: int, inicio: date, fim: date,
) -> IndicadoresComerciais:
    """Consolida vendas do estabelecimento entre duas datas locais inclusivas."""
    _inteiro_positivo(estabelecimento_id, 'Estabelecimento')
    if type(inicio) is not date or type(fim) is not date or inicio > fim:
        raise ValueError('Informe um período válido com datas inicial e final.')

    fuso = ZoneInfo('America/Sao_Paulo')
    total = _Acumulador()
    por_dia = defaultdict(_Acumulador)
    por_produto = defaultdict(_Acumulador)
    por_lote = defaultdict(_Acumulador)
    for venda in vendas:
        if venda.estabelecimento_id != estabelecimento_id:
            continue
        dia = venda.registrada_em.astimezone(fuso).date()
        if not inicio <= dia <= fim:
            continue
        if venda.venda_id in total.vendas:
            raise ValueError('Inclua cada venda do período uma única vez.')

        for item in venda.alocacoes:
            centavos = _centavos(item.valor_registrado)
            grupos = (total, por_dia[dia], por_produto[item.produto_id], por_lote[item.produto_id, item.lote_id])
            for grupo in grupos:
                grupo.adicionar(venda.venda_id, item.quantidade, centavos)

    return IndicadoresComerciais(
        total.totais(),
        {chave: grupo.totais() for chave, grupo in sorted(por_dia.items())},
        {chave: grupo.totais() for chave, grupo in sorted(por_produto.items())},
        {chave: grupo.totais() for chave, grupo in sorted(por_lote.items())},
    )
