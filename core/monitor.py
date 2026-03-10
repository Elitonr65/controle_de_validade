import os
import csv
from datetime import datetime

from core.lojas import listar_lojas, arquivo_produtos
from core.produtos import classificar_dias


def status_lojas():
    dados = []
    hoje = datetime.now().date()

    for loja in listar_lojas():
        arquivo = arquivo_produtos(loja)

        total = 0
        saldo_qtd = 0
        vencidos = 0
        ate_3 = 0
        ate_7 = 0
        ate_15 = 0
        ate_30 = 0
        qtd_vencidos = 0
        qtd_ate_3 = 0
        qtd_ate_7 = 0
        qtd_ate_15 = 0
        qtd_ate_30 = 0

        if os.path.exists(arquivo):
            with open(arquivo, encoding="utf-8") as f:
                for row in csv.reader(f):
                    if len(row) < 6:
                        continue

                    total += 1
                    qtd = 0
                    if len(row) > 3:
                        txt_qtd = str(row[3] or "").strip()
                        if txt_qtd.lstrip("-").isdigit():
                            qtd = max(int(txt_qtd), 0)
                    saldo_qtd += qtd

                    try:
                        validade = datetime.strptime(row[5], "%d/%m/%Y").date()
                    except ValueError:
                        continue

                    dias = (validade - hoje).days
                    status, faixa = classificar_dias(dias)

                    if status == "vencido":
                        vencidos += 1
                        qtd_vencidos += qtd
                    elif faixa == "7":
                        ate_7 += 1
                        qtd_ate_7 += qtd
                        if dias <= 3:
                            ate_3 += 1
                            qtd_ate_3 += qtd
                    elif faixa == "15":
                        ate_15 += 1
                        qtd_ate_15 += qtd
                    elif faixa == "30":
                        ate_30 += 1
                        qtd_ate_30 += qtd

        alerta = ate_7 + ate_15 + ate_30

        dados.append(
            {
                "loja": loja,
                "total": total,
                "saldo_qtd": saldo_qtd,
                "vencidos": vencidos,
                "ate_3": ate_3,
                "ate_7": ate_7,
                "ate_15": ate_15,
                "ate_30": ate_30,
                "alerta": alerta,
                "qtd_vencidos": qtd_vencidos,
                "qtd_ate_3": qtd_ate_3,
                "qtd_ate_7": qtd_ate_7,
                "qtd_ate_15": qtd_ate_15,
                "qtd_ate_30": qtd_ate_30,
                "qtd_alerta": qtd_ate_7 + qtd_ate_15 + qtd_ate_30,
            }
        )

    return dados
