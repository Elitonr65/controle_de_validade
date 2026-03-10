import csv
from datetime import datetime

from core import session
from core.appdata import get_loja_padrao
from core.lojas import arquivo_inventario, listar_lojas
from core.permissoes import eh_admin


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def _to_int(valor):
    txt = _txt(valor)
    return int(txt) if txt.lstrip("-").isdigit() else None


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


def registrar_contagem(produto, qtd_contada, loja=None, usuario=None, observacao=""):
    p = produto or {}
    loja_nome = _resolver_loja_alvo(loja or p.get("loja"))
    qtd_sistema = _to_int(p.get("qtd"))
    qtd_cont = _to_int(qtd_contada)

    if qtd_sistema is None:
        return False, "Quantidade atual do produto inválida."
    if qtd_cont is None or qtd_cont < 0:
        return False, "Quantidade contada inválida."

    divergencia = qtd_cont - qtd_sistema
    status = "OK" if divergencia == 0 else "DIVERGENCIA"

    linha = [
        datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        _txt(p.get("codigo")),
        _txt(p.get("descricao") or p.get("nome") or p.get("produto")),
        _txt(p.get("lote")),
        str(qtd_sistema),
        str(qtd_cont),
        str(divergencia),
        status,
        _txt(observacao),
        _txt(usuario) or _txt(session.USUARIO_LOGADO),
    ]

    with open(arquivo_inventario(loja_nome), "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(linha)

    return True, {
        "data_hora": linha[0],
        "codigo": linha[1],
        "descricao": linha[2],
        "lote": linha[3],
        "qtd_sistema": qtd_sistema,
        "qtd_contada": qtd_cont,
        "divergencia": divergencia,
        "status": status,
        "observacao": linha[8],
        "usuario": linha[9],
        "loja": loja_nome,
    }


def _listar_arquivo(loja_nome):
    itens = []
    with open(arquivo_inventario(loja_nome), encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 8:
                continue
            itens.append(
                {
                    "data_hora": _txt(row[0]),
                    "codigo": _txt(row[1]),
                    "descricao": _txt(row[2]),
                    "lote": _txt(row[3]),
                    "qtd_sistema": _to_int(row[4]) if len(row) > 4 else 0,
                    "qtd_contada": _to_int(row[5]) if len(row) > 5 else 0,
                    "divergencia": _to_int(row[6]) if len(row) > 6 else 0,
                    "status": _txt(row[7]),
                    "observacao": _txt(row[8]) if len(row) > 8 else "",
                    "usuario": _txt(row[9]) if len(row) > 9 else "",
                    "loja": loja_nome,
                }
            )
    return itens


def listar_contagens(loja=None, codigo=None, apenas_divergencia=False, limite=400):
    alvo = _resolver_loja_alvo(loja)
    codigo_txt = _txt(codigo)
    itens = []

    if alvo == "GERAL" and _pode_ver_todas_lojas():
        for loja_nome in listar_lojas():
            itens.extend(_listar_arquivo(loja_nome))
    else:
        itens.extend(_listar_arquivo(alvo))

    filtrados = []
    for it in itens:
        if codigo_txt and _txt(it.get("codigo")) != codigo_txt:
            continue
        if apenas_divergencia and _txt(it.get("status")).upper() == "OK":
            continue
        filtrados.append(it)

    filtrados.sort(key=lambda x: _parse_data_hora(x.get("data_hora")), reverse=True)
    if limite and limite > 0:
        return filtrados[:limite]
    return filtrados


def resumo_inventario(loja=None):
    itens = listar_contagens(loja=loja, limite=0)
    total = len(itens)
    divergentes = sum(1 for it in itens if _txt(it.get("status")).upper() != "OK")
    sem_div = max(total - divergentes, 0)
    perc = (divergentes / total * 100.0) if total > 0 else 0.0
    return {
        "total": total,
        "divergentes": divergentes,
        "ok": sem_div,
        "percentual_divergencia": perc,
    }
