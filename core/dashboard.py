# core/dashboard.py

import os
import csv
from datetime import datetime

from core import session
from core.appdata import get_loja_padrao
from core.lojas import arquivo_produtos, listar_lojas
from core.permissoes import eh_admin
from core.produtos import classificar_dias


def _vazio():
    return {
        "total": 0,
        "produtos": 0,
        "saldo_qtd": 0,
        "vencidos": 0,
        "ate_3": 0,
        "ate_7": 0,
        "ate_15": 0,
        "ate_30": 0,
        "alerta": 0,
        "ok": 0,
        "qtd_vencidos": 0,
        "qtd_ate_3": 0,
        "qtd_ate_7": 0,
        "qtd_ate_15": 0,
        "qtd_ate_30": 0,
        "qtd_alerta": 0,
        "qtd_ok": 0,
        "risco_3": 0,
        "risco_7": 0,
        "risco_15": 0,
    }


def _somar(dest, origem):
    for k in dest.keys():
        dest[k] += origem.get(k, 0)


def _pode_ver_todas_lojas():
    perfil = str(session.PERFIL_LOGADO or "").strip().lower()

    # Sem sessao autenticada (ex.: testes): nao restringe.
    if not perfil:
        return True

    return eh_admin(perfil)


def _loja_restrita_usuario():
    return getattr(session, "LOJA_VINCULADA", None) or session.LOJA_ATUAL or get_loja_padrao()


def _calcular_arquivo_detalhado(arquivo):
    dados = _vazio()

    if not os.path.exists(arquivo):
        return dados

    hoje = datetime.now().date()
    codigos = set()

    with open(arquivo, encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 6:
                continue

            dados["total"] += 1
            if len(row) > 0:
                codigo = str(row[0] or "").strip()
                if codigo:
                    codigos.add(codigo)

            qtd = 0
            if len(row) > 3:
                txt_qtd = str(row[3] or "").strip()
                if txt_qtd.lstrip("-").isdigit():
                    qtd = max(int(txt_qtd), 0)
            dados["saldo_qtd"] += qtd

            try:
                validade = datetime.strptime(row[5], "%d/%m/%Y").date()
            except ValueError:
                continue

            dias = (validade - hoje).days
            status, faixa = classificar_dias(dias)

            if status == "vencido":
                dados["vencidos"] += 1
                dados["qtd_vencidos"] += qtd
            elif faixa == "7":
                dados["ate_7"] += 1
                dados["qtd_ate_7"] += qtd
                if dias <= 3:
                    dados["ate_3"] += 1
                    dados["qtd_ate_3"] += qtd
            elif faixa == "15":
                dados["ate_15"] += 1
                dados["qtd_ate_15"] += qtd
            elif faixa == "30":
                dados["ate_30"] += 1
                dados["qtd_ate_30"] += qtd

    dados["alerta"] = dados["ate_7"] + dados["ate_15"] + dados["ate_30"]
    dados["ok"] = max(dados["total"] - dados["vencidos"] - dados["alerta"], 0)
    dados["qtd_alerta"] = dados["qtd_ate_7"] + dados["qtd_ate_15"] + dados["qtd_ate_30"]
    dados["qtd_ok"] = max(dados["saldo_qtd"] - dados["qtd_vencidos"] - dados["qtd_alerta"], 0)
    dados["risco_3"] = dados["ate_3"]
    dados["risco_7"] = dados["ate_3"] + dados["ate_7"]
    dados["risco_15"] = dados["ate_3"] + dados["ate_7"] + dados["ate_15"]
    dados["produtos"] = len(codigos)
    return dados


def calcular_dashboard_detalhado(loja=None):
    if loja == "GERAL" and _pode_ver_todas_lojas():
        total = _vazio()

        for loja_nome in listar_lojas():
            _somar(total, _calcular_arquivo_detalhado(arquivo_produtos(loja_nome)))

        return total

    alvo = loja
    if not _pode_ver_todas_lojas():
        loja_base = _loja_restrita_usuario()
        if alvo == "GERAL" or (alvo and alvo != loja_base):
            alvo = loja_base

    return _calcular_arquivo_detalhado(arquivo_produtos(alvo))


def calcular_dashboard(loja=None):
    dados = calcular_dashboard_detalhado(loja)
    return dados["total"], dados["vencidos"], dados["alerta"]
