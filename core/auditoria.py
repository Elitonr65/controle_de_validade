import csv
from datetime import datetime

from core import session
from core.appdata import get_loja_padrao
from core.lojas import arquivo_auditoria, listar_lojas
from core.permissoes import eh_admin


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def _parse_data(valor):
    txt = _txt(valor)
    if not txt:
        return None
    try:
        return datetime.strptime(txt, "%d/%m/%Y").date()
    except ValueError:
        return None


def _parse_data_hora(valor):
    txt = _txt(valor)
    if not txt:
        return datetime.min

    for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M"):
        try:
            return datetime.strptime(txt, fmt)
        except ValueError:
            pass

    return datetime.min


def _pode_ver_todas_lojas():
    perfil = _txt(session.PERFIL_LOGADO).lower()
    if not perfil:
        return True
    return eh_admin(perfil)


def _loja_restrita_usuario():
    return _txt(getattr(session, "LOJA_VINCULADA", None) or session.LOJA_ATUAL or get_loja_padrao())


def _resolver_loja_alvo(loja):
    alvo = _txt(loja if loja is not None else session.LOJA_ATUAL) or get_loja_padrao()

    if _pode_ver_todas_lojas():
        return alvo

    if alvo == "GERAL":
        return _loja_restrita_usuario()

    base = _loja_restrita_usuario()
    if alvo != base:
        return base

    return alvo


def registrar_acao(modulo, acao, detalhes="", loja=None, usuario=None):
    loja_nome = _resolver_loja_alvo(loja)
    linha = [
        datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        _txt(usuario) or _txt(session.USUARIO_LOGADO),
        _txt(modulo),
        _txt(acao),
        loja_nome,
        _txt(detalhes),
    ]

    with open(arquivo_auditoria(loja_nome), "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(linha)

    return linha


def _listar_arquivo(loja_nome):
    itens = []

    with open(arquivo_auditoria(loja_nome), encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 6:
                continue

            itens.append(
                {
                    "data_hora": row[0],
                    "usuario": row[1],
                    "modulo": row[2],
                    "acao": row[3],
                    "loja": row[4] or loja_nome,
                    "detalhes": row[5],
                }
            )

    return itens


def listar_auditoria(loja=None, data_inicio=None, data_fim=None, limite=300):
    alvo = _resolver_loja_alvo(loja)
    dt_ini = _parse_data(data_inicio)
    dt_fim = _parse_data(data_fim)

    itens = []
    if alvo == "GERAL" and _pode_ver_todas_lojas():
        for loja_nome in listar_lojas():
            itens.extend(_listar_arquivo(loja_nome))
    else:
        itens.extend(_listar_arquivo(alvo))

    filtrados = []
    for it in itens:
        data_item = _parse_data(_txt(it["data_hora"])[:10])
        if dt_ini and (not data_item or data_item < dt_ini):
            continue
        if dt_fim and (not data_item or data_item > dt_fim):
            continue
        filtrados.append(it)

    filtrados.sort(key=lambda x: _parse_data_hora(x["data_hora"]), reverse=True)

    if limite and limite > 0:
        return filtrados[:limite]

    return filtrados
