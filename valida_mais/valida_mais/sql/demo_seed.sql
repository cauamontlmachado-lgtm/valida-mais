-- Executar uma vez pelo operador Neon no banco fictício, após cadastrar as duas contas.
BEGIN;
SET LOCAL search_path TO public;
SET LOCAL TIME ZONE 'America/Sao_Paulo';

DO $$
DECLARE
    loja_a BIGINT;
    loja_b BIGINT;
    responsavel_a BIGINT;
    arroz_id BIGINT;
    leite_id BIGINT;
    cafe_id BIGINT;
BEGIN
    IF current_database() <> 'valida_demo_preview' OR current_user = 'valida_demo_app' THEN
        RAISE EXCEPTION 'Destino acadêmico ou papel de operação incorreto.';
    END IF;

    SELECT estabelecimento_id, id INTO STRICT loja_a, responsavel_a
      FROM usuarios WHERE email = 'feira@example.invalid'
        AND ativo AND perfil_comercial = 'responsavel';
    SELECT estabelecimento_id INTO STRICT loja_b
      FROM usuarios WHERE email = 'bairro@example.invalid'
        AND ativo AND perfil_comercial = 'responsavel';

    IF loja_a = loja_b OR EXISTS (
        SELECT 1 FROM produtos WHERE estabelecimento_id IN (loja_a, loja_b)
    ) THEN
        RAISE EXCEPTION 'As contas devem pertencer a duas lojas fictícias sem produtos.';
    END IF;

    INSERT INTO produtos (estabelecimento_id, nome, codigo_barras, categoria, preco_base)
    VALUES (loja_a, 'Arroz de demonstração', '0000000000101', 'Mercearia', 19.90)
    RETURNING id INTO arroz_id;
    INSERT INTO produtos (estabelecimento_id, nome, codigo_barras, categoria, preco_base)
    VALUES (loja_a, 'Leite de demonstração', '0000000000102', 'Laticínios', 6.50)
    RETURNING id INTO leite_id;
    INSERT INTO produtos (estabelecimento_id, nome, codigo_barras, categoria, preco_base)
    VALUES (loja_b, 'Café de demonstração', '0000000000101', 'Mercearia', 23.90)
    RETURNING id INTO cafe_id;
    INSERT INTO produtos (estabelecimento_id, nome, categoria)
    VALUES (loja_a, 'Farinha sem lotes', 'Mercearia');

    INSERT INTO lotes
        (produto_id, numero_lote, quantidade_inicial, quantidade_atual, custo_unitario, data_validade)
    VALUES
        (arroz_id, 'AR-01', 20, 20, 12.50, CURRENT_DATE + 30),
        (arroz_id, 'AR-02', 8, 8, 12.50, CURRENT_DATE + 10),
        (leite_id, 'LE-01', 12, 12, 4.10, CURRENT_DATE + 2),
        (leite_id, 'LE-02', 4, 4, 4.10, CURRENT_DATE - 1),
        (cafe_id, 'CA-01', 14, 14, 17.50, CURRENT_DATE + 18);

    INSERT INTO descontos_produto (produto_id, tipo, valor, inicio_em, fim_em, criado_por)
    VALUES
        (arroz_id, 'percentual', 10, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP + INTERVAL '3 days', responsavel_a),
        (leite_id, 'fixo', 1, CURRENT_TIMESTAMP + INTERVAL '1 day',
            CURRENT_TIMESTAMP + INTERVAL '3 days', responsavel_a);
END $$;

COMMIT;
