-- Operador Neon, na mesma transação que inicializa o banco acadêmico.
DO $$
BEGIN
    IF current_database() <> 'valida_demo_preview'
       OR current_user = 'valida_demo_app'
       OR pg_has_role('valida_demo_app', 'neon_superuser', 'MEMBER')
       OR has_schema_privilege('valida_demo_app', 'public', 'CREATE')
       OR EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'valida_demo_app'
                  AND (rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls)) THEN
        RAISE EXCEPTION 'Destino ou papel acadêmico inválido.';
    END IF;
END $$;

GRANT CONNECT ON DATABASE valida_demo_preview TO valida_demo_app;
GRANT USAGE ON SCHEMA public TO valida_demo_app;

GRANT SELECT, INSERT ON public.estabelecimentos, public.usuarios,
    public.produtos, public.lotes, public.baixas_estoque TO valida_demo_app;

-- A entrada de estoque serializa em estabelecimento e produto com FOR UPDATE.
GRANT UPDATE (nome) ON public.estabelecimentos TO valida_demo_app;
GRANT UPDATE (preco_base) ON public.produtos TO valida_demo_app;
GRANT UPDATE (quantidade_atual, data_validade, atualizado_em) ON public.lotes TO valida_demo_app;
GRANT DELETE ON public.lotes TO valida_demo_app;

GRANT SELECT (id, produto_id, tipo, valor, inicio_em, fim_em, encerrado_em)
    ON public.descontos_produto TO valida_demo_app;
GRANT INSERT (produto_id, tipo, valor, inicio_em, fim_em, criado_por)
    ON public.descontos_produto TO valida_demo_app;
GRANT UPDATE (encerrado_em, encerrado_por)
    ON public.descontos_produto TO valida_demo_app;
