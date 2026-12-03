
import os
import re
import sys
from contextlib import contextmanager
from pathlib import Path

import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent

if not (sys.platform == 'linux' and os.getenv('VERCEL') == '1'):
    load_dotenv(ROOT / ".env")

ALLOWED_DB = "valida_estoque_agente"
ALLOWED_USER = "valida_agente_000777"
ALLOWED_HOSTS = {"localhost", "127.0.0.1", "::1"}
ALLOWED_PORT = "5432"


class DatabaseAccessError(RuntimeError):
    pass


_preview_settings = None
_LEITURA_CONSISTENTE = "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"


def enable_academic_preview():
    """Habilita o adaptador Neon apenas pela entrada WSGI do Preview acadêmico."""
    global _preview_settings
    if (sys.platform != 'linux' or os.getenv('VERCEL') != '1'
            or os.getenv('VERCEL_ENV') != 'preview'
            or os.getenv('VALIDA_ACADEMIC_PREVIEW') != '1'):
        raise DatabaseAccessError('Perfil de banco acadêmico indisponível.')

    host = os.getenv('DEMO_DB_HOST', '')
    password = os.getenv('DEMO_DB_PASSWORD')
    if not re.fullmatch(r'ep-[a-z0-9-]+-pooler\.[a-z0-9.-]+\.neon\.tech', host) or not password:
        raise DatabaseAccessError('Configure o endpoint pooled e a senha operacional do Neon.')
    if psycopg2.extensions.libpq_version() < 170000:
        raise DatabaseAccessError('O Preview acadêmico requer libpq 17 ou superior.')
    from certifi import where

    ca_bundle = Path(where())
    if not ca_bundle.is_file():
        raise DatabaseAccessError('Bundle de certificados CA indisponível no Preview.')
    _preview_settings = dict(
        host=host,
        port=5432,
        dbname='valida_demo_preview',
        user='valida_demo_app',
        password=password,
        connect_timeout=5,
        sslmode='verify-full',
        sslrootcert=str(ca_bundle),
        channel_binding='require',
    )


def _connect_academic_preview(settings, *, leitura_consistente=False):
    conn = None
    try:
        conn = psycopg2.connect(**settings)
        with conn.cursor() as cur:
            if leitura_consistente:
                # A identidade também é consultada dentro da transação do pool.
                cur.execute(_LEITURA_CONSISTENTE)
            cur.execute('SELECT current_database(), current_user')
            if cur.fetchone() != (settings['dbname'], settings['user']):
                raise DatabaseAccessError('Identidade do banco acadêmico não autorizada.')
            # A configuração vale apenas para a transação da requisição no pool.
            cur.execute("SET LOCAL TIME ZONE 'America/Sao_Paulo'")
        return conn
    except (psycopg2.Error, DatabaseAccessError):
        if conn is not None:
            conn.close()
        raise psycopg2.OperationalError('Banco acadêmico indisponível.') from None


def get_connection(*, leitura_consistente=False):
    if _preview_settings is not None:
        return _connect_academic_preview(_preview_settings, leitura_consistente=leitura_consistente)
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
        if leitura_consistente:
            with conn.cursor() as cur:
                cur.execute(_LEITURA_CONSISTENTE)
        return conn

    except Exception:
        conn.close()
        raise


@contextmanager
def get_cursor(commit=False, *, leitura_consistente=False):
    if leitura_consistente and commit:
        raise ValueError("A leitura consistente não permite commit.")
    conn = get_connection(leitura_consistente=True) if leitura_consistente else get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            yield cur

        if commit:
            conn.commit()
        elif leitura_consistente:
            conn.rollback()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
