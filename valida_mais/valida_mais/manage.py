"""Inspeção e inicialização aditiva do banco configurado no .env."""
import argparse
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')

def connect():
    return psycopg.connect(host=os.getenv('DB_HOST', 'localhost'),
        port=os.getenv('DB_PORT', '5432'), dbname=os.getenv('DB_NAME', 'valida_estoque'),
        user=os.getenv('DB_USER', 'postgres'), password=os.getenv('DB_PASSWORD', ''),
        connect_timeout=5, options='-c timezone=America/Sao_Paulo')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['inspect', 'init'])
    args = parser.parse_args()
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute('SELECT current_database()')
            print('Banco:', cur.fetchone()[0])
            if args.action == 'init':
                cur.execute('SELECT pg_advisory_xact_lock(20261020)')
                cur.execute((ROOT / 'schema.sql').read_text(encoding='utf-8'))
                print('Esquema aplicado. Nenhum dado de exemplo foi inserido.')
            cur.execute("SELECT table_name, column_name, data_type FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name, ordinal_position")
            for row in cur.fetchall():
                print(' | '.join(row))
