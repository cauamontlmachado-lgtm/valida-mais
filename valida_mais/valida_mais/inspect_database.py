"""Diagnóstico somente leitura, sem exibir registros pessoais."""
from manage import connect

with connect() as conn:
    with conn.cursor() as cur:
        for table in ('estabelecimentos', 'usuarios', 'produtos', 'lotes', 'baixas_estoque', 'redefinicoes_senha'):
            # Os identificadores são constantes deste arquivo, nunca entrada do usuário.
            cur.execute(f'SELECT COUNT(*) FROM {table}')
            print(table, 'registros:', cur.fetchone()[0])
        cur.execute("SELECT tablename, indexdef FROM pg_indexes WHERE schemaname='public'")
        for row in cur.fetchall():
            print(row)
        cur.execute("SELECT conrelid::regclass::text, conname, pg_get_constraintdef(oid) FROM pg_constraint WHERE connamespace='public'::regnamespace")
        for row in cur.fetchall():
            print(row)
        cur.execute("SELECT table_name, column_name, column_default, is_nullable FROM information_schema.columns WHERE table_schema='public'")
        for row in cur.fetchall():
            print(row)
