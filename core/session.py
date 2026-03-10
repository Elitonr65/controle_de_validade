# core/session.py

from core.appdata import get_loja_padrao


def _loja_padrao():
    try:
        return get_loja_padrao()
    except Exception:
        return "Matriz"


USUARIO_LOGADO = None
PERFIL_LOGADO = None
LOJA_ATUAL = _loja_padrao()
LOJA_VINCULADA = _loja_padrao()


def set_usuario(user, perfil, loja):

    global USUARIO_LOGADO, PERFIL_LOGADO, LOJA_ATUAL, LOJA_VINCULADA

    loja_base = loja or _loja_padrao()
    USUARIO_LOGADO = user
    PERFIL_LOGADO = perfil
    LOJA_VINCULADA = loja_base
    LOJA_ATUAL = loja_base


def set_loja(loja):

    global LOJA_ATUAL

    alvo = loja or _loja_padrao()
    perfil = str(PERFIL_LOGADO or "").strip().lower()

    if perfil and perfil != "admin":
        LOJA_ATUAL = LOJA_VINCULADA or _loja_padrao()
        return

    LOJA_ATUAL = alvo


def limpar_sessao():
    global USUARIO_LOGADO, PERFIL_LOGADO, LOJA_ATUAL, LOJA_VINCULADA

    USUARIO_LOGADO = None
    PERFIL_LOGADO = None
    LOJA_ATUAL = _loja_padrao()
    LOJA_VINCULADA = _loja_padrao()
