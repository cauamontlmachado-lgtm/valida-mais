"""Entrada WSGI da avaliação acadêmica protegida na Vercel."""

import os
import re
import sys
from pathlib import Path


if sys.platform != 'linux' or os.getenv('VERCEL') != '1' or os.getenv('VERCEL_ENV') != 'preview':
    raise RuntimeError('Entrada acadêmica disponível somente no Preview da Vercel.')

preview_host = os.getenv('VERCEL_URL', '')
if not re.fullmatch(r'[a-z0-9][a-z0-9-]*\.vercel\.app', preview_host):
    raise RuntimeError('Host do Preview acadêmico inválido.')
if len(os.getenv('SECRET_KEY', '')) < 32:
    raise RuntimeError('Configure uma chave de sessão forte no Preview acadêmico.')

sys.path.insert(0, str(Path(__file__).resolve().parent / 'valida_mais' / 'valida_mais'))

from flask import abort
from werkzeug.exceptions import SecurityError
from db import enable_academic_preview

enable_academic_preview()

from app import app

app.config.update(
    DEBUG=False,
    TESTING=False,
    TRUSTED_HOSTS=[preview_host],
    SESSION_COOKIE_NAME='__Host-valida-academico',
    SESSION_COOKIE_PATH='/',
    SESSION_COOKIE_DOMAIN=None,
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    PREFERRED_URL_SCHEME='https',
)


@app.errorhandler(SecurityError)
def reject_untrusted_host(_error):
    return 'Solicitação inválida.', 400


def unavailable_online(**_):
    abort(404)


for endpoint in ('db_check', 'recuperar_senha', 'redefinir_senha'):
    app.view_functions[endpoint] = unavailable_online
