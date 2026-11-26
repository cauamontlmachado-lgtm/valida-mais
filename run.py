
"""Inicialização local do ambiente exclusivo do agente."""

import os
import sys
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parent
        / 'valida_mais'
        / 'valida_mais'
    )
)

from app import app
from db import get_connection
from waitress import serve


if __name__ == '__main__':
    conn = get_connection()
    conn.close()

    port = int(os.getenv('PORT', '5001'))

    print(
        'Ambiente exclusivo do agente validado.',
        flush=True
    )

    print(
        f'Valida+ disponível em http://127.0.0.1:{port}/',
        flush=True
    )

    serve(
        app,
        host='127.0.0.1',
        port=port
    )
