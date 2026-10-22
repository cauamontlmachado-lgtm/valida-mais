"""Inicialização local com servidor WSGI; execute a partir de qualquer pasta."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'valida_mais' / 'valida_mais'))
from app import app
from waitress import serve

if __name__ == '__main__':
    port = int(os.getenv('PORT','5000'))
    print(f'Valida+ disponível em http://127.0.0.1:{port}/', flush=True)
    serve(app, host='127.0.0.1', port=port)
