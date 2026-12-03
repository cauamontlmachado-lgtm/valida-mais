"""Operações comerciais. O chamador controla a transação e a autorização Flask."""

import hashlib
import json
import re
from datetime import date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from psycopg2.extras import Json

if __package__:
    from . import vendas
else:
    import vendas


FUSO = ZoneInfo('America/Sao_Paulo')
VERSAO_IMPRESSAO = 1


class ErroOperacao(ValueError):
    def __init__(self, mensagem, status=400):
        super().__init__(mensagem)
        self.status = status


def _objeto(dados, campos, opcionais=()):
    if not isinstance(dados, dict) or not set(campos) <= dados.keys() <= set(campos) | set(opcionais):
        raise ErroOperacao('Dados da operação inválidos.')
    return dados


def _lista(valor, aceita_vazia=False):
    if not isinstance(valor, list) or (not valor and not aceita_vazia):
        raise ErroOperacao('Informe uma lista válida de itens.')
    return valor


def identificador(valor):
    if isinstance(valor, str) and re.fullmatch(r'[1-9][0-9]{0,18}', valor):
        valor = int(valor)
    if type(valor) is not int or not 1 <= valor <= vendas.MAX_BIGINT:
        raise ErroOperacao('Identificador inválido.')
    return valor


def _quantidade(valor):
    if type(valor) is not int or not 1 <= valor <= vendas.MAX_INTEIRO:
        raise ErroOperacao('Informe uma quantidade inteira positiva.')
    return valor


def _chave(valor):
    try:
        if isinstance(valor, str) and str(UUID(valor)) == valor:
            return valor
    except ValueError:
        pass
    raise ErroOperacao('Chave de operação inválida.')


def ler_venda(dados, estabelecimento_id):
    dados = _objeto(dados, ('chave_operacao', 'itens'))
    itens = []
    for item in _lista(dados['itens']):
        item = _objeto(item, ('produto_id', 'quantidade', 'cotacao', 'lotes'))
        lotes = []
        for lote in _lista(item['lotes']):
            lote = _objeto(lote, ('lote_id', 'quantidade'))
            lotes.append(vendas.QuantidadePorLote(identificador(lote['lote_id']), _quantidade(lote['quantidade'])))
        pedido = vendas.PedidoVenda(
            estabelecimento_id, identificador(item['produto_id']), _quantidade(item['quantidade']), tuple(lotes),
        )
        itens.append(vendas.ItemConfirmado(pedido, item['cotacao']))
    return _chave(dados['chave_operacao']), vendas.PedidoVendaCompleto(estabelecimento_id, tuple(itens))


def ler_estorno(dados):
    dados = _objeto(dados, ('chave_operacao',), ('motivo', 'devolucoes'))
    motivo = dados.get('motivo', '')
    if not isinstance(motivo, str) or len(motivo) > 2000 or '\x00' in motivo:
        raise ErroOperacao('Motivo inválido.')
    devolucoes = {}
    for item in _lista(dados.get('devolucoes', []), aceita_vazia=True):
        item = _objeto(item, ('lote_id', 'quantidade', 'retorno_fisico', 'quantidade_em_condicao_revenda'))
        lote_id = identificador(item['lote_id'])
        if lote_id in devolucoes or item['retorno_fisico'] is not True:
            raise ErroOperacao('Informe cada lote devolvido uma vez e confirme o retorno físico e a condição.')
        quantidade = _quantidade(item['quantidade'])
        em_condicao_revenda = item['quantidade_em_condicao_revenda']
        if type(em_condicao_revenda) is not int or not 0 <= em_condicao_revenda <= quantidade:
            raise ErroOperacao('A quantidade em condição de revenda deve estar entre zero e a devolvida.')
        devolucoes[lote_id] = (quantidade, em_condicao_revenda)
    return _chave(dados['chave_operacao']), motivo.strip(), dict(sorted(devolucoes.items()))


def _reserva(cur, loja, tipo, chave, impressao):
    cur.execute("""
        INSERT INTO public.idempotencia_comercial (estabelecimento_id, tipo, chave, versao_impressao, impressao)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (estabelecimento_id, tipo, chave) DO NOTHING
        RETURNING chave
    """, (loja, tipo, chave, VERSAO_IMPRESSAO, impressao))
    if cur.fetchone() is not None:
        return None
    # Em READ COMMITTED, esta nova instrução enxerga o resultado confirmado pelo vencedor.
    cur.execute("""
        SELECT versao_impressao, impressao, status_http, resposta
        FROM public.idempotencia_comercial WHERE estabelecimento_id=%s AND tipo=%s AND chave=%s
    """, (loja, tipo, chave))
    registro = cur.fetchone()
    if registro is None or registro['status_http'] is None:
        raise ErroOperacao('Resultado temporariamente indisponível. Reenvie a mesma chave.', 503)
    if registro['versao_impressao'] != VERSAO_IMPRESSAO or registro['impressao'] != impressao:
        raise ErroOperacao('Esta chave já foi usada em uma operação diferente.', 409)
    return registro['resposta'], registro['status_http']


def _concluir(cur, loja, tipo, chave, venda_id, resposta):
    cur.execute("""
        UPDATE public.idempotencia_comercial
        SET resultado_venda_id=%s, resultado_estorno_venda_id=%s, status_http=201, resposta=%s
        WHERE estabelecimento_id=%s AND tipo=%s AND chave=%s AND status_http IS NULL
    """, (venda_id if tipo == 'venda' else None, venda_id if tipo == 'estorno' else None,
          Json(resposta), loja, tipo, chave))
    if cur.rowcount != 1:
        raise ErroOperacao('Não foi possível confirmar a operação. Reenvie a mesma chave.', 503)
    return resposta, 201


def _produtos(cur, loja, ids):
    # Mesmo lock de preço e promoções, em ordem determinística para vendas com vários itens.
    cur.execute("""
        SELECT p.id, p.preco_base, p.ativo FROM public.produtos AS p
        WHERE p.estabelecimento_id=%s AND p.id=ANY(%s::bigint[])
        ORDER BY p.id FOR UPDATE OF p
    """, (loja, ids))
    produtos = cur.fetchall()
    if len(produtos) != len(ids):
        raise ErroOperacao('Produto não encontrado.', 404)
    if any(not produto['ativo'] for produto in produtos):
        raise ErroOperacao('Um produto está indisponível para venda.', 409)
    return produtos


def _lotes(cur, loja, *, ids=None, produto_id=None):
    # A prévia bloqueia o produto antes desta leitura. A confirmação bloqueia os lotes efetivos.
    if ids is None:
        cur.execute("""
            SELECT l.id, l.produto_id, l.numero_lote, l.data_validade, l.quantidade_atual
            FROM public.lotes AS l JOIN public.produtos AS p ON p.id=l.produto_id
            WHERE p.estabelecimento_id=%s AND l.produto_id=%s
            ORDER BY l.id
        """, (loja, produto_id))
    else:
        cur.execute("""
            SELECT l.id, l.produto_id, l.numero_lote, l.data_validade, l.quantidade_atual
            FROM public.lotes AS l JOIN public.produtos AS p ON p.id=l.produto_id
            WHERE p.estabelecimento_id=%s AND l.id=ANY(%s::bigint[])
            ORDER BY l.id FOR UPDATE OF l
        """, (loja, ids))
    return tuple(vendas.LoteDisponivel(
        row['id'], loja, row['produto_id'], row['numero_lote'], row['data_validade'], row['quantidade_atual'],
    ) for row in cur.fetchall())


def _cotacoes(cur, produtos, agora):
    cur.execute("""
        SELECT id, produto_id, tipo, valor FROM public.descontos_produto
        WHERE produto_id=ANY(%s::bigint[]) AND encerrado_em IS NULL AND inicio_em<=%s AND fim_em>%s
    """, ([produto['id'] for produto in produtos], agora, agora))
    descontos = {}
    for row in cur.fetchall():
        if row['produto_id'] in descontos:
            raise ErroOperacao('Há promoções conflitantes para o produto.', 409)
        descontos[row['produto_id']] = vendas.DescontoAplicado(row['id'], row['tipo'], row['valor'])
    try:
        return {p['id']: vendas.cotar_preco(p['id'], p['preco_base'], descontos.get(p['id'])) for p in produtos}
    except vendas.precos.ErroComercial as exc:
        raise ErroOperacao(str(exc), 409) from exc


def sugerir(cur, loja, produto_id, quantidade):
    produto_id, quantidade = identificador(produto_id), _quantidade(quantidade)
    produtos = _produtos(cur, loja, [produto_id])
    lotes = _lotes(cur, loja, produto_id=produto_id)
    agora = datetime.now(FUSO)
    preco = _cotacoes(cur, produtos, agora)[produto_id]
    escolhidos = vendas.sugerir_fefo(loja, produto_id, quantidade, lotes, agora.date())
    return {
        'produto_id': str(produto_id), 'quantidade': quantidade,
        'cotacao': vendas.referencia_cotacao(preco),
        'promocao_id': str(preco.desconto.desconto_id) if preco.desconto else None,
        'preco_base': str(preco.preco_base), 'desconto_unitario': str(preco.desconto_unitario),
        'preco_unitario': str(preco.preco_unitario), 'total': str(preco.total_para(quantidade)),
        'sugestao': [{'lote_id': str(item.lote_id), 'quantidade': item.quantidade} for item in escolhidos],
        'lotes': [{'lote_id': str(lote.lote_id), 'numero_lote': lote.numero_lote,
                   'validade': lote.validade.isoformat(), 'saldo': lote.saldo}
                  for lote in lotes if lote.validade >= agora.date() and lote.saldo > 0],
    }


def registrar_venda(cur, loja, operador, chave, pedido, impressao):
    reenvio = _reserva(cur, loja, 'venda', chave, impressao)
    if reenvio is not None:
        return reenvio
    produtos = _produtos(cur, loja, [item.pedido.produto_id for item in pedido.itens])
    ids_lotes = sorted({lote.lote_id for item in pedido.itens for lote in item.pedido.lotes})
    lotes = _lotes(cur, loja, ids=ids_lotes)
    agora = datetime.now(FUSO)
    precos = _cotacoes(cur, produtos, agora)
    # A identidade precisa existir em memória para o contrato auditado de VendaCompleta.
    cur.execute("SELECT nextval(pg_get_serial_sequence('public.vendas', 'id')::regclass) AS id")
    venda_id = cur.fetchone()['id']
    venda = vendas.preparar_venda_completa(vendas.CabecalhoVenda(venda_id, loja, operador, agora), pedido, lotes, precos)
    cur.execute("""
        INSERT INTO public.vendas (id, estabelecimento_id, operador_id, registrada_em, total)
        OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s, %s, %s)
    """, (venda_id, loja, operador, agora, venda.total))
    for item in venda.itens:
        preco = item.preco
        desconto = preco.desconto
        produto_id = item.pedido.produto_id
        cur.execute("""
            INSERT INTO public.venda_itens (venda_id, estabelecimento_id, produto_id, quantidade,
                preco_base, promocao_id, promocao_tipo, promocao_valor, desconto_unitario, preco_efetivo_unitario)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (venda_id, loja, produto_id, item.pedido.quantidade, preco.preco_base,
              desconto.desconto_id if desconto else None, desconto.tipo if desconto else None,
              desconto.valor if desconto else None, preco.desconto_unitario, preco.preco_unitario))
        for lote in item.lotes:
            cur.execute("""
                INSERT INTO public.venda_alocacoes (venda_id, produto_id, lote_id, quantidade, numero_lote, validade)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (venda_id, produto_id, lote.lote_id, lote.quantidade, lote.numero_lote, lote.validade))
            cur.execute("""
                UPDATE public.lotes SET quantidade_atual=quantidade_atual-%s, atualizado_em=%s
                WHERE id=%s AND produto_id=%s AND quantidade_atual>=%s
            """, (lote.quantidade, agora, lote.lote_id, produto_id, lote.quantidade))
            if cur.rowcount != 1:
                raise ErroOperacao('Saldo insuficiente para confirmar a venda.', 409)
    resposta = {'venda_id': str(venda_id), 'registrada_em': agora.isoformat(), 'total': str(venda.total)}
    return _concluir(cur, loja, 'venda', chave, venda_id, resposta)


def _impressao_estorno(venda_id, motivo, devolucoes):
    conteudo = ['estorno-integral-v1', venda_id, motivo, sorted(devolucoes.items())]
    return hashlib.sha256(json.dumps(conteudo, separators=(',', ':')).encode('utf-8')).hexdigest()


def registrar_estorno(cur, loja, operador, chave, venda_id, motivo, devolucoes):
    reenvio = _reserva(cur, loja, 'estorno', chave, _impressao_estorno(venda_id, motivo, devolucoes))
    if reenvio is not None:
        return reenvio
    cur.execute("""
        SELECT total FROM public.vendas WHERE estabelecimento_id=%s AND id=%s FOR UPDATE
    """, (loja, venda_id))
    venda = cur.fetchone()
    if venda is None:
        raise ErroOperacao('Venda não encontrada.', 404)
    cur.execute("SELECT 1 FROM public.venda_estornos WHERE estabelecimento_id=%s AND venda_id=%s", (loja, venda_id))
    if cur.fetchone() is not None:
        raise ErroOperacao('A venda já foi estornada.', 409)
    originais = {}
    lotes = ()
    if devolucoes:
        cur.execute("""
            SELECT produto_id, lote_id, quantidade FROM public.venda_alocacoes
            WHERE venda_id=%s AND lote_id=ANY(%s::bigint[])
        """, (venda_id, sorted(devolucoes)))
        originais = {row['lote_id']: row for row in cur.fetchall()}
        if originais.keys() != devolucoes.keys():
            raise ErroOperacao('A devolução deve usar os lotes da venda original.')
        lotes = _lotes(cur, loja, ids=sorted(devolucoes))
        if len(lotes) != len(originais):
            raise ErroOperacao('Lote original indisponível.', 409)
    agora = datetime.now(FUSO)
    for lote in lotes:
        quantidade, _ = devolucoes[lote.lote_id]
        if quantidade > originais[lote.lote_id]['quantidade']:
            raise ErroOperacao('A quantidade devolvida excede a vendida no lote.')
    cur.execute("""
        INSERT INTO public.venda_estornos (venda_id, estabelecimento_id, operador_id, estornada_em, motivo)
        VALUES (%s, %s, %s, %s, %s)
    """, (venda_id, loja, operador, agora, motivo or None))
    repostas = []
    for lote in lotes:
        quantidade, em_condicao_revenda = devolucoes[lote.lote_id]
        reposta = em_condicao_revenda if lote.validade >= agora.date() else 0
        if reposta:
            cur.execute("""
                UPDATE public.lotes SET quantidade_atual=quantidade_atual+%s, atualizado_em=%s
                WHERE id=%s AND produto_id=%s AND quantidade_atual<=quantidade_inicial-%s
            """, (reposta, agora, lote.lote_id, lote.produto_id, reposta))
            if cur.rowcount != 1:
                raise ErroOperacao('A reposição excederia o saldo inicial do lote.', 409)
        cur.execute("""
            INSERT INTO public.venda_devolucoes
                (venda_id, produto_id, lote_id, quantidade_vendida,
                 quantidade_devolvida, quantidade_apta, quantidade_reposta)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (venda_id, lote.produto_id, lote.lote_id, originais[lote.lote_id]['quantidade'],
              quantidade, em_condicao_revenda, reposta))
        repostas.append({'lote_id': str(lote.lote_id), 'quantidade_devolvida': quantidade, 'quantidade_reposta': reposta})
    resposta = {'venda_id': str(venda_id), 'estornada_em': agora.isoformat(),
                'valor_estornado': str(venda['total']), 'devolucoes': repostas}
    return _concluir(cur, loja, 'estorno', chave, venda_id, resposta)


def ler_periodo(inicio, fim):
    try:
        hoje = datetime.now(FUSO).date()
        primeira = date.fromisoformat(inicio) if inicio is not None else hoje
        ultima = date.fromisoformat(fim) if fim is not None else primeira
        if ultima < primeira:
            raise ValueError()
        return datetime.combine(primeira, time.min, FUSO), datetime.combine(ultima + timedelta(days=1), time.min, FUSO)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ErroOperacao('Informe um período válido.') from exc


def _cabecalho(row, financeiro):
    resultado = {'venda_id': str(row['id']), 'operador_id': str(row['operador_id']),
                 'registrada_em': row['registrada_em'].astimezone(FUSO).isoformat(),
                 'estornada': row['estornada']}
    if financeiro:
        resultado['total'] = str(row['total'])
    return resultado


def ler_filtros(produto, lote):
    return tuple(identificador(valor) if valor not in (None, '') else None for valor in (produto, lote))


def historico(cur, loja, periodo, antes_id, financeiro, filtros=(None, None)):
    produto, lote = filtros
    cur.execute("""
        SELECT v.id, v.operador_id, v.registrada_em, v.total, e.venda_id IS NOT NULL AS estornada,
               e.estornada_em
        FROM public.vendas AS v LEFT JOIN public.venda_estornos AS e
          ON e.estabelecimento_id=v.estabelecimento_id AND e.venda_id=v.id
        WHERE v.estabelecimento_id=%s
          AND ((v.registrada_em>=%s AND v.registrada_em<%s) OR (e.estornada_em>=%s AND e.estornada_em<%s))
          AND (%s::bigint IS NULL OR v.id<%s)
          AND EXISTS (
              SELECT 1 FROM public.venda_alocacoes AS a WHERE a.venda_id=v.id
                AND (%s::bigint IS NULL OR a.produto_id=%s)
                AND (%s::bigint IS NULL OR a.lote_id=%s)
          )
        ORDER BY v.id DESC LIMIT 101
    """, (loja, *periodo, *periodo, antes_id, antes_id, produto, produto, lote, lote))
    linhas = cur.fetchall()
    vendas_periodo = []
    for row in linhas[:100]:
        venda = _cabecalho(row, financeiro)
        venda['estornada_em'] = row['estornada_em'].astimezone(FUSO).isoformat() if row['estornada_em'] else None
        vendas_periodo.append(venda)
    resultado = {'vendas': vendas_periodo, 'proximo_antes_id': str(linhas[99]['id']) if len(linhas) > 100 else None}
    if antes_id is None:
        resultado['consolidado'] = _consolidado(cur, loja, periodo, filtros, financeiro=False)
    return resultado


def detalhe(cur, loja, venda_id, financeiro):
    cur.execute("""
        SELECT v.id, v.operador_id, v.registrada_em, v.total, e.venda_id IS NOT NULL AS estornada,
               e.estornada_em, e.operador_id AS operador_estorno
        FROM public.vendas AS v LEFT JOIN public.venda_estornos AS e
          ON e.estabelecimento_id=v.estabelecimento_id AND e.venda_id=v.id
        WHERE v.estabelecimento_id=%s AND v.id=%s
    """, (loja, venda_id))
    row = cur.fetchone()
    if row is None:
        raise ErroOperacao('Venda não encontrada.', 404)
    resposta = _cabecalho(row, financeiro)
    resposta['estornada_em'] = row['estornada_em'].astimezone(FUSO).isoformat() if row['estornada'] else None
    resposta['operador_estorno'] = str(row['operador_estorno']) if row['estornada'] else None
    cur.execute("""
        SELECT i.produto_id, p.nome AS produto_nome, i.quantidade,
               i.preco_base, i.promocao_id, i.promocao_tipo, i.promocao_valor,
               i.desconto_unitario, i.preco_efetivo_unitario, i.subtotal,
               a.lote_id, a.numero_lote, a.validade, a.quantidade AS alocada,
               d.quantidade_devolvida, d.quantidade_reposta
        FROM public.venda_itens AS i
        JOIN public.produtos AS p ON p.id=i.produto_id AND p.estabelecimento_id=i.estabelecimento_id
        JOIN public.venda_alocacoes AS a USING (venda_id, produto_id)
        LEFT JOIN public.venda_devolucoes AS d ON %s
          AND d.venda_id=a.venda_id AND d.produto_id=a.produto_id AND d.lote_id=a.lote_id
        WHERE i.estabelecimento_id=%s AND i.venda_id=%s
        ORDER BY i.produto_id, a.lote_id
    """, (row['estornada'], loja, venda_id))
    itens = {}
    for linha in cur.fetchall():
        produto_id = str(linha['produto_id'])
        item = itens.setdefault(produto_id, {'produto_id': produto_id, 'produto_nome': linha['produto_nome'],
                                             'quantidade': linha['quantidade'], 'lotes': []})
        item['lotes'].append({'lote_id': str(linha['lote_id']), 'numero_lote': linha['numero_lote'],
                              'validade': linha['validade'].isoformat(), 'quantidade': linha['alocada'],
                              'quantidade_devolvida': linha['quantidade_devolvida'] or 0,
                              'quantidade_reposta': linha['quantidade_reposta'] or 0})
        if financeiro:
            for campo in ('preco_base', 'promocao_id', 'promocao_tipo', 'promocao_valor',
                          'desconto_unitario', 'preco_efetivo_unitario', 'subtotal'):
                item[campo] = str(linha[campo]) if linha[campo] is not None else None
    resposta['itens'] = list(itens.values())
    return resposta


def receita(cur, loja, periodo, filtros=(None, None)):
    return _consolidado(cur, loja, periodo, filtros, financeiro=True)


def _consolidado(cur, loja, periodo, filtros, financeiro):
    produto, lote = filtros
    # Um snapshot para totais, detalhamento e opções. O estorno integral percorre
    # as alocações originais uma vez, independentemente de devolução ou reposição.
    cur.execute("""
        WITH movimentos AS (
            SELECT id AS venda_id, estabelecimento_id, registrada_em AS instante, FALSE AS estorno
            FROM public.vendas WHERE estabelecimento_id=%s AND registrada_em>=%s AND registrada_em<%s
            UNION ALL
            SELECT venda_id, estabelecimento_id, estornada_em, TRUE
            FROM public.venda_estornos WHERE estabelecimento_id=%s AND estornada_em>=%s AND estornada_em<%s
        ), base AS (
            SELECT (m.instante AT TIME ZONE 'America/Sao_Paulo')::date AS dia,
                   a.produto_id, a.lote_id, a.numero_lote, a.quantidade, m.estorno,
                   CASE WHEN %s THEN i.preco_efetivo_unitario * a.quantidade ELSE 0.00::numeric END AS valor
            FROM movimentos AS m
            JOIN public.venda_itens AS i
              ON i.venda_id=m.venda_id AND i.estabelecimento_id=m.estabelecimento_id
            JOIN public.venda_alocacoes AS a ON a.venda_id=i.venda_id AND a.produto_id=i.produto_id
        ), resumo AS (
            SELECT dia, produto_id, lote_id, MIN(numero_lote) AS numero_lote,
                   COALESCE(SUM(quantidade) FILTER (WHERE NOT estorno), 0) AS unidades_vendidas,
                   COALESCE(SUM(quantidade) FILTER (WHERE estorno), 0) AS unidades_estornadas,
                   COALESCE(SUM(valor) FILTER (WHERE NOT estorno), 0.00) AS vendas_brutas,
                   COALESCE(SUM(valor) FILTER (WHERE estorno), 0.00) AS estornos,
                   COALESCE(SUM(CASE WHEN estorno THEN -valor ELSE valor END), 0.00) AS receita_liquida
            FROM base
            WHERE (%s::bigint IS NULL OR produto_id=%s) AND (%s::bigint IS NULL OR lote_id=%s)
            GROUP BY GROUPING SETS ((dia), (produto_id), (produto_id, lote_id), ())
        ), linhas AS (
            SELECT resumo.*, FALSE AS opcao FROM resumo
            UNION ALL
            SELECT NULL::date, produto_id, lote_id, MIN(numero_lote), 0, 0, 0.00, 0.00, 0.00, TRUE
            FROM base GROUP BY produto_id, lote_id
        )
        SELECT l.*, p.nome AS produto_nome FROM linhas AS l
        LEFT JOIN public.produtos AS p ON p.id=l.produto_id AND p.estabelecimento_id=%s
        ORDER BY l.opcao, l.dia NULLS LAST, p.nome, l.produto_id, l.numero_lote, l.lote_id
    """, (loja, *periodo, loja, *periodo, financeiro, produto, produto, lote, lote, loja))
    resultado = {'dias': [], 'total': {}, 'por_produto': [], 'por_lote': [], 'opcoes': []}
    for row in cur.fetchall():
        identidade = {}
        if row['produto_id'] is not None:
            identidade.update(produto_id=str(row['produto_id']), produto_nome=row['produto_nome'])
        if row['lote_id'] is not None:
            identidade.update(lote_id=str(row['lote_id']), numero_lote=row['numero_lote'])
        if row['opcao']:
            resultado['opcoes'].append(identidade)
            continue
        valores = {campo: str(row[campo]) for campo in ('unidades_vendidas', 'unidades_estornadas')}
        if financeiro:
            valores.update({campo: str(row[campo]) for campo in ('vendas_brutas', 'estornos', 'receita_liquida')})
        if row['dia'] is not None:
            resultado['dias'].append({'dia': row['dia'].isoformat(), **valores})
        elif row['lote_id'] is not None:
            resultado['por_lote'].append({**identidade, **valores})
        elif row['produto_id'] is not None:
            resultado['por_produto'].append({**identidade, **valores})
        else:
            resultado['total'] = valores
    return resultado
