-- Valida+ 3.2. Executar após a 3.1 em uma transação autorizada.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

ALTER TABLE public.usuarios
    ADD CONSTRAINT usuarios_estabelecimento_id_id_uq UNIQUE (estabelecimento_id, id);
ALTER TABLE public.produtos
    ADD CONSTRAINT produtos_estabelecimento_id_id_uq UNIQUE (estabelecimento_id, id);
ALTER TABLE public.lotes
    ADD CONSTRAINT lotes_produto_id_id_uq UNIQUE (produto_id, id);
ALTER TABLE public.descontos_produto
    ADD CONSTRAINT descontos_produto_produto_id_id_uq UNIQUE (produto_id, id);

CREATE TABLE public.vendas (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    estabelecimento_id BIGINT NOT NULL REFERENCES public.estabelecimentos(id) ON DELETE RESTRICT,
    operador_id BIGINT NOT NULL,
    registrada_em TIMESTAMPTZ NOT NULL CHECK (isfinite(registrada_em)),
    total NUMERIC(41, 2) NOT NULL CHECK (total > 0 AND total < 'NaN'::numeric),
    UNIQUE (estabelecimento_id, id),
    FOREIGN KEY (estabelecimento_id, operador_id)
        REFERENCES public.usuarios(estabelecimento_id, id) ON DELETE RESTRICT
);

CREATE INDEX vendas_estabelecimento_data_idx
    ON public.vendas (estabelecimento_id, registrada_em, id);

CREATE TABLE public.venda_itens (
    venda_id BIGINT NOT NULL,
    estabelecimento_id BIGINT NOT NULL,
    produto_id BIGINT NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    preco_base NUMERIC(12, 2) NOT NULL CHECK (preco_base BETWEEN 0.01 AND 9999999999.99),
    promocao_id BIGINT,
    promocao_tipo TEXT,
    promocao_valor NUMERIC(12, 2),
    desconto_unitario NUMERIC(12, 2) NOT NULL CHECK (desconto_unitario BETWEEN 0 AND preco_base),
    preco_efetivo_unitario NUMERIC(12, 2) NOT NULL
        CHECK (preco_efetivo_unitario BETWEEN 0.01 AND preco_base),
    subtotal NUMERIC(22, 2) GENERATED ALWAYS AS (preco_efetivo_unitario * quantidade) STORED,
    PRIMARY KEY (venda_id, produto_id),
    FOREIGN KEY (estabelecimento_id, venda_id)
        REFERENCES public.vendas(estabelecimento_id, id) ON DELETE RESTRICT,
    FOREIGN KEY (estabelecimento_id, produto_id)
        REFERENCES public.produtos(estabelecimento_id, id) ON DELETE RESTRICT,
    FOREIGN KEY (produto_id, promocao_id)
        REFERENCES public.descontos_produto(produto_id, id) ON DELETE RESTRICT,
    CHECK (preco_efetivo_unitario = preco_base - desconto_unitario),
    CHECK (
        (promocao_id IS NULL AND promocao_tipo IS NULL AND promocao_valor IS NULL
         AND desconto_unitario = 0)
        OR
        (promocao_id IS NOT NULL AND promocao_tipo IS NOT NULL AND promocao_valor IS NOT NULL
         AND promocao_tipo IN ('fixo', 'percentual')
         AND promocao_valor BETWEEN 0.01 AND 9999999999.99
         AND (promocao_tipo <> 'percentual' OR promocao_valor < 100))
    )
);

CREATE INDEX venda_itens_estabelecimento_produto_idx
    ON public.venda_itens (estabelecimento_id, produto_id, venda_id);

CREATE TABLE public.venda_alocacoes (
    venda_id BIGINT NOT NULL,
    produto_id BIGINT NOT NULL,
    lote_id BIGINT NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    numero_lote VARCHAR(80) NOT NULL,
    validade DATE NOT NULL CHECK (isfinite(validade)),
    PRIMARY KEY (venda_id, produto_id, lote_id),
    UNIQUE (venda_id, produto_id, lote_id, quantidade),
    FOREIGN KEY (venda_id, produto_id)
        REFERENCES public.venda_itens(venda_id, produto_id) ON DELETE RESTRICT,
    CONSTRAINT venda_alocacoes_lote_fk FOREIGN KEY (produto_id, lote_id)
        REFERENCES public.lotes(produto_id, id) ON DELETE RESTRICT
);

CREATE INDEX venda_alocacoes_lote_idx ON public.venda_alocacoes (lote_id);

CREATE TABLE public.venda_estornos (
    venda_id BIGINT PRIMARY KEY,
    estabelecimento_id BIGINT NOT NULL,
    operador_id BIGINT NOT NULL,
    estornada_em TIMESTAMPTZ NOT NULL CHECK (isfinite(estornada_em)),
    motivo TEXT,
    UNIQUE (estabelecimento_id, venda_id),
    FOREIGN KEY (estabelecimento_id, venda_id)
        REFERENCES public.vendas(estabelecimento_id, id) ON DELETE RESTRICT,
    FOREIGN KEY (estabelecimento_id, operador_id)
        REFERENCES public.usuarios(estabelecimento_id, id) ON DELETE RESTRICT
);

CREATE INDEX venda_estornos_estabelecimento_data_idx
    ON public.venda_estornos (estabelecimento_id, estornada_em, venda_id);

CREATE TABLE public.venda_devolucoes (
    venda_id BIGINT NOT NULL REFERENCES public.venda_estornos(venda_id) ON DELETE RESTRICT,
    produto_id BIGINT NOT NULL,
    lote_id BIGINT NOT NULL,
    quantidade_vendida INTEGER NOT NULL,
    quantidade_devolvida INTEGER NOT NULL CHECK (quantidade_devolvida BETWEEN 1 AND quantidade_vendida),
    quantidade_apta INTEGER NOT NULL CHECK (quantidade_apta BETWEEN 0 AND quantidade_devolvida),
    quantidade_reposta INTEGER NOT NULL CHECK (quantidade_reposta BETWEEN 0 AND quantidade_apta),
    PRIMARY KEY (venda_id, produto_id, lote_id),
    FOREIGN KEY (venda_id, produto_id, lote_id, quantidade_vendida)
        REFERENCES public.venda_alocacoes(venda_id, produto_id, lote_id, quantidade) ON DELETE RESTRICT
);

CREATE TABLE public.idempotencia_comercial (
    estabelecimento_id BIGINT NOT NULL REFERENCES public.estabelecimentos(id) ON DELETE RESTRICT,
    tipo TEXT NOT NULL CHECK (tipo IN ('venda', 'estorno')),
    chave UUID NOT NULL,
    versao_impressao SMALLINT NOT NULL CHECK (versao_impressao > 0),
    impressao TEXT NOT NULL CHECK (impressao ~ '^[0-9a-f]{64}$'),
    resultado_venda_id BIGINT UNIQUE,
    resultado_estorno_venda_id BIGINT UNIQUE,
    status_http SMALLINT,
    resposta JSONB,
    PRIMARY KEY (estabelecimento_id, tipo, chave),
    FOREIGN KEY (estabelecimento_id, resultado_venda_id)
        REFERENCES public.vendas(estabelecimento_id, id) ON DELETE RESTRICT,
    FOREIGN KEY (estabelecimento_id, resultado_estorno_venda_id)
        REFERENCES public.venda_estornos(estabelecimento_id, venda_id) ON DELETE RESTRICT,
    CHECK (
        (status_http IS NULL AND resposta IS NULL
         AND resultado_venda_id IS NULL AND resultado_estorno_venda_id IS NULL)
        OR
        (status_http IS NOT NULL AND status_http BETWEEN 200 AND 299
         AND resposta IS NOT NULL AND jsonb_typeof(resposta) = 'object'
         AND (
             (tipo = 'venda' AND resultado_venda_id IS NOT NULL AND resultado_estorno_venda_id IS NULL)
             OR
             (tipo = 'estorno' AND resultado_estorno_venda_id IS NOT NULL AND resultado_venda_id IS NULL)
         ))
    )
);

CREATE FUNCTION public.exigir_resultado_idempotente()
RETURNS trigger LANGUAGE plpgsql AS $fn$
BEGIN
    IF EXISTS (
        SELECT 1 FROM public.idempotencia_comercial AS op
        WHERE op.estabelecimento_id = NEW.estabelecimento_id
          AND op.tipo = NEW.tipo AND op.chave = NEW.chave AND op.status_http IS NULL
    ) THEN
        RAISE EXCEPTION 'Operação comercial sem resultado confirmado'
            USING ERRCODE = '23514';
    END IF;
    RETURN NULL;
END;
$fn$;

CREATE CONSTRAINT TRIGGER idempotencia_comercial_resultado_obrigatorio
    AFTER INSERT OR UPDATE ON public.idempotencia_comercial
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION public.exigir_resultado_idempotente();
