-- Valida+ 3.1. Aplicar uma única vez via db.py em uma transação autorizada.
-- A transação deve ser aberta pelo chamador e revertida por inteiro em caso de erro.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

ALTER TABLE produtos
    ADD COLUMN preco_base NUMERIC(12, 2),
    ADD CONSTRAINT produtos_preco_base_valido
        CHECK (preco_base BETWEEN 0.01 AND 9999999999.99);

ALTER TABLE usuarios
    ADD COLUMN perfil_comercial TEXT,
    ADD CONSTRAINT usuarios_perfil_comercial_valido
        CHECK (perfil_comercial IN ('responsavel', 'funcionario'));

CREATE TABLE descontos_produto (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    produto_id BIGINT NOT NULL REFERENCES produtos(id) ON DELETE RESTRICT,
    tipo TEXT NOT NULL CHECK (tipo IN ('percentual', 'fixo')),
    valor NUMERIC(12, 2) NOT NULL CHECK (valor BETWEEN 0.01 AND 9999999999.99),
    inicio_em TIMESTAMPTZ NOT NULL CHECK (isfinite(inicio_em)),
    fim_em TIMESTAMPTZ NOT NULL CHECK (isfinite(fim_em)),
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    criado_por BIGINT NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    encerrado_em TIMESTAMPTZ CHECK (isfinite(encerrado_em)),
    encerrado_por BIGINT REFERENCES usuarios(id) ON DELETE RESTRICT,
    CHECK (tipo <> 'percentual' OR valor < 100),
    CHECK (inicio_em < fim_em),
    CHECK (encerrado_em IS NULL OR encerrado_em < fim_em),
    CHECK ((encerrado_em IS NULL) = (encerrado_por IS NULL))
);

CREATE INDEX descontos_produto_vigencia_idx
    ON descontos_produto (produto_id, inicio_em, fim_em);
