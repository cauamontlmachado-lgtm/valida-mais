
"""Diagnóstico seguro da conexão PostgreSQL."""

from contextlib import closing

from db import get_connection


def main():
    with closing(get_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    current_database(),
                    current_user
            """)

            banco, usuario = cur.fetchone()

            print("Conexão estabelecida com sucesso.")
            print("Banco:", banco)
            print("Usuário:", usuario)


if __name__ == "__main__":
    main()
