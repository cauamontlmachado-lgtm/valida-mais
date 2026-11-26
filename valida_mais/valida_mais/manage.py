
"""Inspeção segura do banco exclusivo do agente."""

import argparse
from contextlib import closing

from db import get_connection


def connect():
    return get_connection()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "action",
        choices=["inspect", "init"]
    )

    args = parser.parse_args()

    if args.action == "init":
        parser.error(
            "Inicialização estrutural desativada "
            "no ambiente do agente."
        )

    with closing(connect()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT current_database(), current_user"
            )

            banco, usuario = cur.fetchone()

            print("Banco:", banco)
            print("Usuário:", usuario)

            cur.execute("""
                SELECT
                    table_name,
                    column_name,
                    data_type
                FROM information_schema.columns
                WHERE table_schema = 'public'
                ORDER BY table_name, ordinal_position
            """)

            for row in cur.fetchall():
                print(" | ".join(row))
