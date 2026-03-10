import os
from datetime import datetime

from core.config import BASE, USUARIOS
from core.lojas import listar_lojas, pasta_loja


def verificar_saude():

    status = {}

    # ================= PASTA BASE =================

    status["base_ok"] = os.path.exists(BASE)


    # ================= USUÁRIOS =================

    total_users = 0

    if os.path.exists(USUARIOS):

        with open(USUARIOS, encoding="utf-8") as f:

            for l in f:

                if not l.strip():
                    continue

                total_users += 1

    status["usuarios_total"] = total_users
    status["usuarios_ativos"] = total_users



    # ================= LOJAS =================

    lojas = listar_lojas()

    status["total_lojas"] = len(lojas)



    lojas_ok = 0
    lojas_erro = 0


    for loja in lojas:

        pasta = pasta_loja(loja)
        prod = os.path.join(pasta, "produtos.csv")
        backup = os.path.join(pasta, "backup")


        if os.path.exists(prod) and os.path.exists(backup):
            lojas_ok += 1
        else:
            lojas_erro += 1


    status["lojas_ok"] = lojas_ok
    status["lojas_erro"] = lojas_erro



    # ================= BACKUP =================

    backups = 0


    for loja in lojas:

        pasta = os.path.join(pasta_loja(loja), "backup")

        if os.path.exists(pasta):

            if os.listdir(pasta):
                backups += 1


    status["backup_ok"] = backups
    status["backup_total"] = len(lojas)



    # ================= DATA =================

    status["ultima_verificacao"] = datetime.now().strftime(
        "%d/%m/%Y %H:%M"
    )


    return status
