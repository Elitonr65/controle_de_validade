# =====================================================
# SISTEMA DE PERMISSOES
# =====================================================


PERMISSOES = {
    "user": {
        "dashboard": True,
        "produtos": True,
        "relatorios": True,
        "admin": False,
    },
    "gerente": {
        "dashboard": True,
        "produtos": True,
        "relatorios": True,
        "admin": False,
    },
    "admin": {
        "dashboard": True,
        "produtos": True,
        "relatorios": True,
        "admin": True,
    },
}


def pode(perfil, area):
    perfil_norm = str(perfil or "").strip().lower()

    if perfil_norm not in PERMISSOES:
        return False

    return PERMISSOES[perfil_norm].get(area, False)


def eh_admin(perfil):
    return pode(perfil, "admin")


def eh_gerente(perfil):
    return str(perfil or "").strip().lower() == "gerente"


def pode_painel_master(perfil):
    perfil_norm = str(perfil or "").strip().lower()
    return perfil_norm in ("admin", "gerente")


def pode_relatorios_sensiveis(perfil):
    perfil_norm = str(perfil or "").strip().lower()
    return perfil_norm in ("admin", "gerente")


def pode_aprovar_baixa(perfil):
    perfil_norm = str(perfil or "").strip().lower()
    return perfil_norm in ("admin", "gerente")
