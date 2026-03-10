import os
import shutil
import zipfile
from datetime import datetime

from core.lojas import (
    arquivo_produtos,
    arquivo_produtos_mestre,
    arquivo_movimentacoes,
    arquivo_funcionarios,
    arquivo_perdas,
    arquivo_auditoria,
    arquivo_penalidades,
    arquivo_plano_acao,
    arquivo_solicitacoes_baixa,
    pasta_loja,
    pasta_backup,
)
from core import session
from core.appdata import get_loja_padrao
from core.auditoria import registrar_acao


def backup_auto():

    arq = arquivo_produtos()

    if not os.path.exists(arq):
        return

    agora = datetime.now().strftime("%Y-%m-%d_%H-%M")

    nome = f"{session.LOJA_ATUAL}_{agora}.csv"

    destino = os.path.join(pasta_backup(), nome)

    shutil.copy(arq, destino)


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def _resolver_loja(loja=None):
    return _txt(loja if loja is not None else session.LOJA_ATUAL) or get_loja_padrao()


def _registrar_evento(acao, detalhes, loja):
    try:
        registrar_acao("sistema", acao, detalhes, loja=loja)
    except Exception:
        pass


def criar_backup_manual(loja=None):
    loja_nome = _resolver_loja(loja)
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    nome = f"{loja_nome}_{ts}_backup.zip"
    destino = os.path.join(pasta_backup(loja_nome), nome)

    arquivos = {
        "produtos.csv": arquivo_produtos(loja_nome),
        "produtos_mestre.csv": arquivo_produtos_mestre(loja_nome),
        "movimentacoes.csv": arquivo_movimentacoes(loja_nome),
        "funcionarios.csv": arquivo_funcionarios(loja_nome),
        "perdas.csv": arquivo_perdas(loja_nome),
        "auditoria.csv": arquivo_auditoria(loja_nome),
        "penalidades.csv": arquivo_penalidades(loja_nome),
        "plano_acao.csv": arquivo_plano_acao(loja_nome),
        "solicitacoes_baixa.csv": arquivo_solicitacoes_baixa(loja_nome),
    }

    with zipfile.ZipFile(destino, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for nome_interno, caminho in arquivos.items():
            if os.path.exists(caminho):
                zf.write(caminho, arcname=nome_interno)
            else:
                zf.writestr(nome_interno, "")

    _registrar_evento("backup_manual", f"arquivo={os.path.basename(destino)}", loja_nome)
    return destino


def listar_backups(loja=None):
    loja_nome = _resolver_loja(loja)
    pasta = pasta_backup(loja_nome)

    arquivos = []
    for nome in os.listdir(pasta):
        if nome.lower().endswith(".zip"):
            arquivos.append(os.path.join(pasta, nome))

    arquivos.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    return arquivos


def restaurar_backup(arquivo_zip, loja=None):
    loja_nome = _resolver_loja(loja)
    caminho = _txt(arquivo_zip)

    if not caminho or not os.path.exists(caminho):
        return False, "Arquivo de backup não encontrado."

    destino = pasta_loja(loja_nome)
    # Preserva trilha de auditoria atual; restauracao recai apenas sobre dados operacionais.
    permitidos = {
        "produtos.csv",
        "produtos_mestre.csv",
        "movimentacoes.csv",
        "funcionarios.csv",
        "perdas.csv",
        "penalidades.csv",
        "plano_acao.csv",
        "solicitacoes_baixa.csv",
    }

    try:
        with zipfile.ZipFile(caminho, "r") as zf:
            nomes = set(zf.namelist())
            if not nomes.intersection(permitidos):
                return False, "Backup inválido (sem arquivos reconhecidos)."

            for nome in permitidos:
                if nome in nomes:
                    zf.extract(nome, path=destino)
    except zipfile.BadZipFile:
        return False, "Arquivo de backup corrompido."
    except Exception as exc:
        return False, f"Falha ao restaurar backup: {exc}"

    _registrar_evento("restaurar_backup", f"arquivo={os.path.basename(caminho)}", loja_nome)
    return True, "OK"
