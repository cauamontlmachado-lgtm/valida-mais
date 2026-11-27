"""Regras de preço e operações transacionais sobre um produto."""

import re
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP


CENTAVO = Decimal('0.01')
MAX_VALOR = Decimal('9999999999.99')
TIPOS_DESCONTO = {'fixo', 'percentual'}


class ErroComercial(ValueError):
    def __init__(self, mensagem, campo=None, status=400):
        super().__init__(mensagem)
        self.campo = campo
        self.status = status


def valor_decimal(raw, campo):
    if not isinstance(raw, str) or not re.fullmatch(r'[0-9]{1,10}(?:[.,][0-9]{1,2})?', raw.strip()):
        raise ErroComercial('Informe um valor válido, com até duas casas decimais.', campo)
    valor = Decimal(raw.strip().replace(',', '.'))
    if valor < CENTAVO or valor > MAX_VALOR:
        raise ErroComercial('Informe um valor entre 0,01 e 9.999.999.999,99.', campo)
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def preco_promocional(base, tipo, valor):
    desconto = base * valor / 100 if tipo == 'percentual' else valor
    return base - desconto.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def validar_preco_promocional(base, tipo, valor, campo='valor', status=400):
    if base is None:
        raise ErroComercial('Cadastre o preço-base antes de criar um desconto.', campo, 409)
    if preco_promocional(base, tipo, valor) < CENTAVO:
        raise ErroComercial('O preço após o desconto deve ser de pelo menos R$ 0,01.', campo, status)


def ler_vigencia(inicio, fim, agora):
    def ler_horario(valor, campo):
        if not isinstance(valor, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}', valor):
            raise ErroComercial('Informe data e hora válidas no horário de São Paulo.', campo)
        try:
            return datetime.fromisoformat(valor).replace(tzinfo=agora.tzinfo)
        except ValueError as exc:
            raise ErroComercial('Informe data e hora válidas no horário de São Paulo.', campo) from exc

    inicial = ler_horario(inicio, 'inicio') if inicio else agora
    final = ler_horario(fim, 'fim')
    if inicial < agora:
        raise ErroComercial('Escolha um início futuro ou deixe o campo vazio para começar agora.', 'inicio')
    if final <= inicial:
        raise ErroComercial('O término deve ser posterior ao início.', 'fim')
    return inicial, final


def situacao_desconto(desconto, agora):
    encerrado = desconto['encerrado_em']
    if encerrado is not None:
        return 'Cancelado' if encerrado < desconto['inicio_em'] else 'Encerrado antecipadamente'
    if agora < desconto['inicio_em']:
        return 'Programado'
    if agora < desconto['fim_em']:
        return 'Ativo'
    return 'Expirado'


def bloquear_produto(cur, produto_id, estabelecimento_id):
    cur.execute(
        'SELECT id, preco_base FROM produtos WHERE id=%s AND estabelecimento_id=%s FOR UPDATE',
        (produto_id, estabelecimento_id),
    )
    produto = cur.fetchone()
    if produto is None:
        raise ErroComercial('Produto não encontrado.', status=404)
    return produto


def alterar_preco(cur, produto, dados, agora, _usuario_id):
    novo_preco = valor_decimal(dados.get('preco_base'), 'preco_base')
    cur.execute('''
        SELECT tipo, valor FROM descontos_produto
        WHERE produto_id=%s AND encerrado_em IS NULL AND fim_em > %s
    ''', (produto['id'], agora))
    for desconto in cur.fetchall():
        if preco_promocional(novo_preco, desconto['tipo'], desconto['valor']) < CENTAVO:
            raise ErroComercial(
                'Este preço é incompatível com um desconto ativo ou programado. Confira as promoções.',
                'preco_base', 409,
            )
    cur.execute('UPDATE produtos SET preco_base=%s WHERE id=%s', (novo_preco, produto['id']))
    return 'Preço-base salvo.'


def criar_desconto(cur, produto, dados, agora, usuario_id):
    tipo = dados.get('tipo')
    if tipo not in TIPOS_DESCONTO:
        raise ErroComercial('Selecione o tipo de desconto.', 'tipo')
    valor = valor_decimal(dados.get('valor'), 'valor')
    if tipo == 'percentual' and valor >= 100:
        raise ErroComercial('O percentual deve ser menor que 100%.', 'valor')
    validar_preco_promocional(produto['preco_base'], tipo, valor)
    inicio, fim = ler_vigencia(dados.get('inicio'), dados.get('fim'), agora)
    cur.execute('''
        SELECT 1 FROM descontos_produto
        WHERE produto_id=%s
          AND tstzrange(inicio_em, GREATEST(inicio_em, COALESCE(encerrado_em, fim_em)), '[)')
              && tstzrange(%s, %s, '[)')
        LIMIT 1
    ''', (produto['id'], inicio, fim))
    if cur.fetchone():
        raise ErroComercial('Já existe um desconto para parte desse período.', 'inicio', 409)
    cur.execute('''
        INSERT INTO descontos_produto (produto_id, tipo, valor, inicio_em, fim_em, criado_por)
        VALUES (%s, %s, %s, %s, %s, %s)
    ''', (produto['id'], tipo, valor, inicio, fim, usuario_id))
    return 'Desconto cadastrado.'


def encerrar_desconto(cur, produto, desconto_id, agora, usuario_id):
    cur.execute('''
        UPDATE descontos_produto SET encerrado_em=%s, encerrado_por=%s
        WHERE id=%s AND produto_id=%s AND encerrado_em IS NULL AND fim_em > %s
        RETURNING id
    ''', (agora, usuario_id, desconto_id, produto['id'], agora))
    if not cur.fetchone():
        cur.execute('SELECT 1 FROM descontos_produto WHERE id=%s AND produto_id=%s',
                    (desconto_id, produto['id']))
        if not cur.fetchone():
            raise ErroComercial('Desconto não encontrado.', status=404)
        raise ErroComercial('Este desconto já terminou ou foi encerrado.', status=409)
    return 'Desconto encerrado.'
