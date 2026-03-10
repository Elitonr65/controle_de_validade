# core/users.py

import os

from core.config import USUARIOS
from core.lojas import listar_lojas


def _ler_linhas_validas():
    if not os.path.exists(USUARIOS):
        return []

    linhas = []

    with open(USUARIOS, encoding="utf-8") as f:
        for l in f:
            dados = l.strip().split(";")
            if len(dados) < 5:
                continue
            linhas.append(dados[:5])

    return linhas


def listar_usuarios():
    users = []

    for u, _s, p, a, lja in _ler_linhas_validas():
        users.append(
            {
                "user": u,
                "perfil": p,
                "ativo": a == "1",
                "loja": lja,
            }
        )

    return users


def obter_usuario(user, incluir_senha=False):
    alvo = str(user or "").strip()
    if not alvo:
        return None

    for u, s, p, a, lja in _ler_linhas_validas():
        if u == alvo:
            d = {
                "user": u,
                "perfil": p,
                "ativo": a == "1",
                "loja": lja,
            }
            if incluir_senha:
                d["senha"] = s
            return d

    return None


def atualizar_usuario(user, senha=None, perfil=None, loja=None, ativo=None):
    alvo = str(user or "").strip()
    if not alvo:
        return False, "Usuário inválido."

    if perfil is not None and perfil not in ("admin", "user", "gerente"):
        return False, "Perfil inválido."

    if loja is not None:
        lojas = listar_lojas()
        if loja not in lojas:
            return False, "Loja inválida."

    status_txt = None
    if ativo is not None:
        status_txt = "1" if bool(ativo) else "0"

    linhas = []
    achou = False

    for u, s, p, a, lja in _ler_linhas_validas():
        if u == alvo:
            achou = True
            if senha is not None and str(senha).strip():
                s = str(senha).strip()
            if perfil is not None and str(perfil).strip():
                p = str(perfil).strip()
            if status_txt is not None:
                a = status_txt
            if loja is not None and str(loja).strip():
                lja = str(loja).strip()

        linhas.append(f"{u};{s};{p};{a};{lja}\n")

    if not achou:
        return False, "Usuário não encontrado."

    with open(USUARIOS, "w", encoding="utf-8") as f:
        f.writelines(linhas)

    return True, "OK"


def criar_usuario(u, s, p, l):
    linhas = _ler_linhas_validas()

    for user, *_rest in linhas:
        if user == u:
            return False

    if p not in ("admin", "user", "gerente"):
        return False

    lojas = listar_lojas()
    if l not in lojas:
        return False

    with open(USUARIOS, "a", encoding="utf-8") as f:
        if os.path.getsize(USUARIOS) > 0:
            f.write("\n")
        f.write(f"{u};{s};{p};1;{l}")

    return True


def bloquear_usuario(user):
    _set_status(user, "0")


def ativar_usuario(user):
    _set_status(user, "1")


def _set_status(user, status):
    linhas = []

    for u, s, p, a, loja in _ler_linhas_validas():
        if u == user:
            a = status
        linhas.append(f"{u};{s};{p};{a};{loja}\n")

    with open(USUARIOS, "w", encoding="utf-8") as f:
        f.writelines(linhas)


def excluir_usuario(user):
    if not os.path.exists(USUARIOS):
        return False

    linhas = []

    for u, s, p, a, loja in _ler_linhas_validas():
        if u != user:
            linhas.append(f"{u};{s};{p};{a};{loja}\n")

    with open(USUARIOS, "w", encoding="utf-8") as f:
        f.writelines(linhas)

    return True
