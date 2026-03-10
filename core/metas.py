import csv
import os
from calendar import monthrange
from datetime import datetime

from core import session
from core.appdata import get_loja_padrao
import core.config as cfg
from core.lojas import listar_lojas
from core.perdas import listar_perdas
from core.permissoes import eh_admin


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def _to_float(valor):
    txt = _txt(valor).replace(",", ".")
    if not txt:
        return 0.0
    try:
        return float(txt)
    except ValueError:
        return 0.0


def _mes_ref(valor=None):
    txt = _txt(valor)
    if not txt:
        return datetime.now().strftime("%Y-%m")
    try:
        datetime.strptime(txt + "-01", "%Y-%m-%d")
        return txt
    except ValueError:
        return datetime.now().strftime("%Y-%m")


def _arquivo_metas():
    pasta = os.path.join(cfg.BASE, "dados")
    os.makedirs(pasta, exist_ok=True)
    path = os.path.join(pasta, "metas_perdas.csv")
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8"):
            pass
    return path


def _periodo_mes(mes=None):
    mes_ref = _mes_ref(mes)
    ano, mes_num = [int(x) for x in mes_ref.split("-")]
    ultimo = monthrange(ano, mes_num)[1]
    return f"01/{mes_num:02d}/{ano:04d}", f"{ultimo:02d}/{mes_num:02d}/{ano:04d}"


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


def listar_metas(mes=None):
    mes_ref = _mes_ref(mes)
    itens = []
    with open(_arquivo_metas(), encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 3:
                continue
            if _txt(row[1]) != mes_ref:
                continue
            itens.append(
                {
                    "loja": _txt(row[0]),
                    "mes": mes_ref,
                    "meta": _to_float(row[2]),
                }
            )
    return itens


def obter_meta(loja, mes=None):
    loja_nome = _txt(loja) or get_loja_padrao()
    mes_ref = _mes_ref(mes)
    for it in listar_metas(mes_ref):
        if _txt(it.get("loja")) == loja_nome:
            return _to_float(it.get("meta"))
    return 0.0


def definir_meta(loja, valor_meta, mes=None):
    loja_nome = _txt(loja) or get_loja_padrao()
    mes_ref = _mes_ref(mes)
    meta = _to_float(valor_meta)
    if meta < 0:
        return False, "Meta inválida."

    itens = []
    atualizado = False
    with open(_arquivo_metas(), encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 3:
                continue
            r_loja = _txt(row[0])
            r_mes = _txt(row[1])
            if r_loja == loja_nome and r_mes == mes_ref:
                itens.append([loja_nome, mes_ref, f"{meta:.2f}"])
                atualizado = True
            else:
                itens.append([r_loja, r_mes, f"{_to_float(row[2]):.2f}"])

    if not atualizado:
        itens.append([loja_nome, mes_ref, f"{meta:.2f}"])

    with open(_arquivo_metas(), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(itens)

    return True, "OK"


def resumo_meta_mes(loja=None, mes=None):
    mes_ref = _mes_ref(mes)
    ini, fim = _periodo_mes(mes_ref)

    alvo = _resolver_loja_alvo(loja)
    lojas = listar_lojas() if (alvo == "GERAL" and _pode_ver_todas_lojas()) else [alvo]

    meta_total = 0.0
    realizado_total = 0.0
    for loja_nome in lojas:
        meta_total += obter_meta(loja_nome, mes_ref)
        perdas = listar_perdas(loja=loja_nome, data_inicio=ini, data_fim=fim, incluir_venda=False)
        realizado_total += sum(_to_float(p.get("valor_total")) for p in perdas)

    saldo = meta_total - realizado_total
    percentual = (realizado_total / meta_total * 100.0) if meta_total > 0 else 0.0
    return {
        "loja": alvo,
        "mes": mes_ref,
        "meta": meta_total,
        "realizado": realizado_total,
        "saldo": saldo,
        "percentual": percentual,
        "periodo_inicio": ini,
        "periodo_fim": fim,
    }


def resumo_meta_lojas(mes=None):
    mes_ref = _mes_ref(mes)
    saida = []
    for loja_nome in listar_lojas():
        r = resumo_meta_mes(loja_nome, mes=mes_ref)
        saida.append(
            {
                "loja": loja_nome,
                "mes": mes_ref,
                "meta": r["meta"],
                "realizado": r["realizado"],
                "saldo": r["saldo"],
                "percentual": r["percentual"],
            }
        )
    return saida


def classificar_meta(percentual, meta):
    pct = _to_float(percentual)
    meta_val = _to_float(meta)

    if meta_val <= 0:
        return "Sem meta", "sem_meta"
    if pct <= 70:
        return "Dentro", "ok"
    if pct <= 100:
        return "Atenção", "atencao"
    return "Acima", "critico"
