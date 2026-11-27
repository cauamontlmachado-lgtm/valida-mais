"""Prepara os arquivos estáticos a partir da mesma fonte do Waitress."""

from pathlib import Path
from shutil import copytree


def build_static(root):
    copytree(root / 'valida_mais' / 'static', root / 'public' / 'static', dirs_exist_ok=True)


if __name__ == '__main__':
    build_static(Path(__file__).resolve().parent)
