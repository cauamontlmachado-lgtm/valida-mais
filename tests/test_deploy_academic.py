"""Verificações WSGI e do adaptador acadêmico sem rede nem banco."""

import os
import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import call, patch

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'valida_mais' / 'valida_mais'))
import db


class DeployAcademicTest(unittest.TestCase):
    preview_env = {
        'VERCEL': '1',
        'VERCEL_ENV': 'preview',
        'VERCEL_URL': 'valida-fixture.vercel.app',
        'VALIDA_ACADEMIC_PREVIEW': '1',
        'DEMO_DB_HOST': 'ep-fixture-pooler.us-east-2.aws.neon.tech',
        'DEMO_DB_PASSWORD': 'ficticia-apenas-para-mock',
        'SECRET_KEY': 'chave-ficticia-de-teste-sem-uso-operacional',
    }

    def setUp(self):
        self.addCleanup(patch.stopall)
        patch.object(db, '_preview_settings', None).start()
        self.connect = patch.object(db.psycopg2, 'connect').start()

    def test_local_guard_still_rejects_other_databases(self):
        with patch.dict(os.environ, {'DB_NAME': 'valida_estoque'}, clear=True):
            with self.assertRaises(db.DatabaseAccessError):
                db.get_connection()
        self.connect.assert_not_called()

    def test_preview_only_and_host_validation(self):
        with patch.object(sys, 'platform', 'linux'), patch.dict(os.environ, self.preview_env, clear=True):
            for env in ({'VERCEL_ENV': 'production'}, {'DEMO_DB_HOST': 'localhost'}):
                with self.subTest(env=env), patch.dict(os.environ, env):
                    with self.assertRaises(db.DatabaseAccessError):
                        db.enable_academic_preview()
            self.assertIsNone(db._preview_settings)
        self.connect.assert_not_called()

    def test_tls_identity_and_transaction_settings(self):
        connection = self.connect.return_value
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = ('valida_demo_preview', 'valida_demo_app')
        with patch.object(sys, 'platform', 'linux'), patch.dict(os.environ, self.preview_env, clear=True):
            db.enable_academic_preview()
            self.assertIs(db.get_connection(), connection)
        kwargs = self.connect.call_args.kwargs
        self.assertEqual(kwargs['sslmode'], 'verify-full')
        from certifi import where
        self.assertEqual(kwargs['sslrootcert'], where())
        self.assertEqual(kwargs['channel_binding'], 'require')
        cursor.execute.assert_called_with("SET LOCAL TIME ZONE 'America/Sao_Paulo'")

        cursor.fetchone.return_value = ('outro', 'valida_demo_app')
        with self.assertRaisesRegex(psycopg2.OperationalError, 'Banco acadêmico indisponível'):
            db.get_connection()
        connection.close.assert_called_once()

    def test_cursor_consistente_configura_snapshot_antes_da_identidade_no_pool(self):
        connection = self.connect.return_value
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = ('valida_demo_preview', 'valida_demo_app')
        with patch.object(sys, 'platform', 'linux'), patch.dict(os.environ, self.preview_env, clear=True):
            db.enable_academic_preview()
            with db.get_cursor(leitura_consistente=True) as cur:
                cur.execute('SELECT 1')

        self.assertEqual(cursor.execute.call_args_list, [
            call('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY'),
            call('SELECT current_database(), current_user'),
            call("SET LOCAL TIME ZONE 'America/Sao_Paulo'"),
            call('SELECT 1'),
        ])
        connection.rollback.assert_called_once_with()
        connection.commit.assert_not_called()
        connection.close.assert_called_once_with()

    def test_wsgi_cookie_and_hidden_routes(self):
        with patch.object(sys, 'platform', 'linux'), patch.dict(os.environ, self.preview_env, clear=True):
            app = runpy.run_path(str(ROOT / 'wsgi.py'))['app']
        client = app.test_client()
        base = 'https://' + self.preview_env['VERCEL_URL']
        response = client.get('/login', base_url=base)
        self.assertEqual(response.status_code, 200)
        cookie = response.headers['Set-Cookie']
        for flag in ('__Host-valida-academico=', 'Secure', 'HttpOnly', 'SameSite=Lax'):
            self.assertIn(flag, cookie)
        for route in ('/api/db-check', '/recuperar-senha', '/redefinir-senha/fixture'):
            self.assertEqual(client.get(route, base_url=base).status_code, 404)
        self.assertEqual(client.get('/', base_url='https://outro.vercel.app').status_code, 400)
        self.assertEqual(client.get('/api/produtos', base_url=base).status_code, 401)
        self.assertEqual(client.post('/cadastro', base_url=base).status_code, 400)
        self.assertFalse(app.debug)
        self.connect.assert_not_called()


if __name__ == '__main__':
    unittest.main()
