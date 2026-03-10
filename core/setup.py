# core/setup.py

import os

from core.config import USUARIOS
from core.appdata import get_loja_padrao


def _garantir_loja_padrao():
    # Import local para evitar dependencias circulares durante bootstrap
    from core.lojas import criar_loja, listar_lojas, corrigir_loja_padrao

    corrigir_loja_padrao()
    loja = str(get_loja_padrao() or "Matriz").strip() or "Matriz"
    if loja not in listar_lojas():
        criar_loja(loja)


def verificar_primeiro_acesso():
    primeiro_acesso = False

    if not os.path.exists(USUARIOS):
        criar_admin_padrao()
        primeiro_acesso = True
    elif os.path.getsize(USUARIOS) == 0:
        criar_admin_padrao()
        primeiro_acesso = True

    # Mesmo que nao seja primeiro acesso, garante a loja base
    _garantir_loja_padrao()

    return primeiro_acesso


def criar_admin_padrao():
    loja = str(get_loja_padrao() or "Matriz").strip() or "Matriz"
    with open(USUARIOS, "w", encoding="utf-8") as f:
        f.write(f"admin;admin123;admin;1;{loja}")

    # Cria estrutura da Matriz junto com o admin inicial
    _garantir_loja_padrao()
