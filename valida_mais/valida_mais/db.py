
import os
from contextlib import contextmanager
from pathlib import Path

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent

load_dotenv(ROOT / ".env")

ALLOWED_DB = "valida_estoque_agente"
ALLOWED_USER = "valida_agente_000777"
ALLOWED_HOSTS = {"localhost", "127.0.0.1", "::1"}
ALLOWED_PORT = "5432"


class DatabaseAccessError(RuntimeError):
    pass


def get_connection():
    db_host = os.getenv("DB_HOST")
    db_port = os.getenv("DB_PORT")
    db_name = os.getenv("DB_NAME")
    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")

    if db_name != ALLOWED_DB:
        raise DatabaseAccessError(
            "Banco de dados não autorizado."
        )

    if db_user != ALLOWED_USER:
        raise DatabaseAccessError(
            "Usuário PostgreSQL não autorizado."
        )

    if db_host not in ALLOWED_HOSTS:
        raise DatabaseAccessError(
            "Servidor PostgreSQL não autorizado."
        )

    if db_port != ALLOWED_PORT:
        raise DatabaseAccessError(
            "Porta PostgreSQL não autorizada."
        )

    if not db_password:
        raise DatabaseAccessError(
            "Senha do PostgreSQL não configurada."
        )

    conn = psycopg2.connect(
        host=db_host,
        port=db_port,
        dbname=db_name,
        user=db_user,
        password=db_password,
        connect_timeout=5,
        options="-c timezone=America/Sao_Paulo",
    )

    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT current_database(), current_user"
            )

            actual_db, actual_user = cur.fetchone()

        if actual_db != ALLOWED_DB or actual_user != ALLOWED_USER:
            raise DatabaseAccessError(
                "Identidade da conexão não autorizada."
            )

        conn.rollback()
        return conn

    except Exception:
        conn.close()
        raise


@contextmanager
def get_cursor(commit=False):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            yield cur

        if commit:
            conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
