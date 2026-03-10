import os
import shutil
import csv
from datetime import datetime

import core.config as cfg
from core.config import BASE
from core.appdata import get_loja_padrao, set_loja_padrao
from core import session


def _loja_padrao():
    try:
        txt = str(get_loja_padrao() or "").strip()
        return txt or "Matriz"
    except Exception:
        return "Matriz"


def _normalizar_loja(nome):
    if nome is None:
        return _loja_padrao()
    nome = str(nome).strip()
    if not nome:
        return _loja_padrao()
    return nome.replace(" ", "_")


def _base_dados():
    base = os.path.join(BASE, "dados")
    os.makedirs(base, exist_ok=True)
    return base


def _loja_tem_dados(pasta):
    if not pasta or not os.path.isdir(pasta):
        return False
    try:
        for raiz, _dirs, arquivos in os.walk(pasta):
            for nome in arquivos:
                caminho = os.path.join(raiz, nome)
                try:
                    if os.path.getsize(caminho) > 0:
                        return True
                except Exception:
                    continue
    except Exception:
        return False
    return False


def corrigir_loja_padrao():
    base = _base_dados()
    padrao = _normalizar_loja(get_loja_padrao())
    pasta_padrao = os.path.join(base, padrao)
    pasta_matriz = os.path.join(base, "Matriz")

    # Se a loja padrao aponta para algo que nao existe, mas a Matriz existe, corrige.
    if padrao != "Matriz" and not os.path.exists(pasta_padrao) and os.path.exists(pasta_matriz):
        set_loja_padrao("Matriz")
        padrao = "Matriz"
        pasta_padrao = pasta_matriz

    # Se existem Matriz e loja padrao, remove duplicado vazio para evitar Matriz_Nova perdida.
    if padrao != "Matriz" and os.path.exists(pasta_padrao) and os.path.exists(pasta_matriz):
        padrao_tem_dados = _loja_tem_dados(pasta_padrao)
        matriz_tem_dados = _loja_tem_dados(pasta_matriz)

        if padrao_tem_dados and not matriz_tem_dados:
            try:
                shutil.rmtree(pasta_matriz)
            except Exception:
                pass
            meta = _ler_meta_lojas()
            if "Matriz" in meta:
                del meta["Matriz"]
                _salvar_meta_lojas(meta)
        elif matriz_tem_dados and not padrao_tem_dados:
            try:
                shutil.rmtree(pasta_padrao)
            except Exception:
                pass
            meta = _ler_meta_lojas()
            if padrao in meta:
                del meta[padrao]
                _salvar_meta_lojas(meta)
            set_loja_padrao("Matriz")
            padrao = "Matriz"

    return padrao


def _arquivo_lojas_meta():
    return os.path.join(_base_dados(), "lojas_meta.csv")


def _ler_meta_lojas():
    path = _arquivo_lojas_meta()
    meta = {}

    if not os.path.exists(path):
        return meta

    with open(path, encoding="utf-8") as f:
        for row in csv.reader(f):
            if not row:
                continue

            nome = _normalizar_loja(row[0])
            meta[nome] = {
                "nome": nome,
                "endereco": row[1] if len(row) > 1 else "",
                "cidade": row[2] if len(row) > 2 else "",
                "telefone": row[3] if len(row) > 3 else "",
                "cnpj": row[4] if len(row) > 4 else "",
            }

    return meta


def _salvar_meta_lojas(meta):
    path = _arquivo_lojas_meta()

    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        for nome in sorted(meta.keys()):
            d = meta[nome]
            w.writerow(
                [
                    nome,
                    d.get("endereco", ""),
                    d.get("cidade", ""),
                    d.get("telefone", ""),
                    d.get("cnpj", ""),
                ]
            )


def _sincronizar_meta():
    base = _base_dados()
    meta = _ler_meta_lojas()

    pastas = [
        p for p in os.listdir(base)
        if os.path.isdir(os.path.join(base, p))
    ]

    alterou = False

    for loja in pastas:
        if loja not in meta:
            meta[loja] = {
                "nome": loja,
                "endereco": "",
                "cidade": "",
                "telefone": "",
                "cnpj": "",
            }
            alterou = True

    for loja in list(meta.keys()):
        if loja not in pastas:
            del meta[loja]
            alterou = True

    if alterou:
        _salvar_meta_lojas(meta)

    return meta, pastas


def pasta_loja(loja=None):
    loja_nome = _normalizar_loja(loja if loja is not None else session.LOJA_ATUAL)

    path = os.path.join(_base_dados(), loja_nome)
    os.makedirs(path, exist_ok=True)
    return path


def pasta_midia(loja=None, categoria="geral"):
    loja_nome = _normalizar_loja(loja if loja is not None else session.LOJA_ATUAL)
    cat = str(categoria or "geral").strip().lower().replace(" ", "_")
    if not cat:
        cat = "geral"

    path = os.path.join(_base_dados(), loja_nome, "midia", cat)
    os.makedirs(path, exist_ok=True)
    return path


def _nome_arquivo_seguro(nome):
    base = os.path.basename(str(nome or "").strip())
    if not base:
        return "arquivo"

    seguro = "".join(ch if (ch.isalnum() or ch in ("_", "-", ".")) else "_" for ch in base)
    seguro = seguro.strip("._")
    return seguro or "arquivo"


def salvar_arquivo_midia(origem, loja=None, categoria="geral", prefixo="arquivo"):
    caminho_origem = str(origem or "").strip()
    if not caminho_origem:
        return ""

    if not os.path.exists(caminho_origem):
        return ""

    pasta_destino = pasta_midia(loja, categoria)
    caminho_origem_abs = os.path.abspath(caminho_origem)
    pasta_destino_abs = os.path.abspath(pasta_destino)

    # Evita duplicar copia quando o arquivo ja foi salvo na pasta de midia da loja.
    if caminho_origem_abs.startswith(pasta_destino_abs + os.sep) and os.path.isfile(caminho_origem_abs):
        return caminho_origem_abs

    nome_origem = _nome_arquivo_seguro(os.path.basename(caminho_origem_abs))
    _, ext = os.path.splitext(nome_origem)
    if not ext:
        ext = ".img"

    pref = _nome_arquivo_seguro(prefixo or "arquivo").replace(".", "_")
    ts = datetime.now().strftime("%Y%m%d%H%M%S%f")
    nome_final = f"{pref}_{ts}{ext.lower()}"
    destino = os.path.join(pasta_destino, nome_final)

    try:
        shutil.copy2(caminho_origem_abs, destino)
    except Exception:
        return ""

    return destino


def arquivo_produtos(loja=None):
    pasta = pasta_loja(loja)
    return os.path.join(pasta, "produtos.csv")


def arquivo_produtos_mestre(loja=None):
    pasta = pasta_loja(loja)
    path = os.path.join(pasta, "produtos_mestre.csv")

    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8"):
            pass

    return path


def arquivo_movimentacoes(loja=None):
    pasta = pasta_loja(loja)
    path = os.path.join(pasta, "movimentacoes.csv")

    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8"):
            pass

    return path


def arquivo_funcionarios(loja=None):
    pasta = pasta_loja(loja)
    path = os.path.join(pasta, "funcionarios.csv")

    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8"):
            pass

    return path


def arquivo_perdas(loja=None):
    pasta = pasta_loja(loja)
    path = os.path.join(pasta, "perdas.csv")

    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8"):
            pass

    return path


def arquivo_auditoria(loja=None):
    pasta = pasta_loja(loja)
    path = os.path.join(pasta, "auditoria.csv")

    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8"):
            pass

    return path


def arquivo_penalidades(loja=None):
    pasta = pasta_loja(loja)
    path = os.path.join(pasta, "penalidades.csv")

    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8"):
            pass

    return path


def arquivo_plano_acao(loja=None):
    pasta = pasta_loja(loja)
    path = os.path.join(pasta, "plano_acao.csv")

    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8"):
            pass

    return path


def arquivo_solicitacoes_baixa(loja=None):
    pasta = pasta_loja(loja)
    path = os.path.join(pasta, "solicitacoes_baixa.csv")

    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8"):
            pass

    return path


def arquivo_historico_precos(loja=None):
    pasta = pasta_loja(loja)
    path = os.path.join(pasta, "historico_precos.csv")

    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8"):
            pass

    return path


def arquivo_inventario(loja=None):
    pasta = pasta_loja(loja)
    path = os.path.join(pasta, "inventario_rotativo.csv")

    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8"):
            pass

    return path


def pasta_backup(loja=None):
    pasta = os.path.join(pasta_loja(loja), "backup")
    os.makedirs(pasta, exist_ok=True)
    return pasta


def listar_lojas():
    _meta, pastas = _sincronizar_meta()
    return sorted(pastas)


def listar_lojas_detalhes():
    meta, pastas = _sincronizar_meta()
    detalhes = []

    for nome in sorted(pastas):
        d = meta.get(
            nome,
            {
                "nome": nome,
                "endereco": "",
                "cidade": "",
                "telefone": "",
                "cnpj": "",
            },
        )
        detalhes.append(d)

    return detalhes


def criar_loja(nome, endereco="", cidade="", telefone="", cnpj=""):
    nome = _normalizar_loja(nome)

    base = _base_dados()
    pasta = os.path.join(base, nome)
    if os.path.exists(pasta):
        return False

    os.makedirs(pasta)
    os.makedirs(os.path.join(pasta, "backup"))

    with open(os.path.join(pasta, "produtos.csv"), "w", encoding="utf-8"):
        pass
    with open(os.path.join(pasta, "produtos_mestre.csv"), "w", encoding="utf-8"):
        pass
    with open(os.path.join(pasta, "movimentacoes.csv"), "w", encoding="utf-8"):
        pass
    with open(os.path.join(pasta, "funcionarios.csv"), "w", encoding="utf-8"):
        pass
    with open(os.path.join(pasta, "perdas.csv"), "w", encoding="utf-8"):
        pass
    with open(os.path.join(pasta, "auditoria.csv"), "w", encoding="utf-8"):
        pass
    with open(os.path.join(pasta, "penalidades.csv"), "w", encoding="utf-8"):
        pass
    with open(os.path.join(pasta, "plano_acao.csv"), "w", encoding="utf-8"):
        pass
    with open(os.path.join(pasta, "solicitacoes_baixa.csv"), "w", encoding="utf-8"):
        pass
    with open(os.path.join(pasta, "historico_precos.csv"), "w", encoding="utf-8"):
        pass
    with open(os.path.join(pasta, "inventario_rotativo.csv"), "w", encoding="utf-8"):
        pass

    meta = _ler_meta_lojas()
    meta[nome] = {
        "nome": nome,
        "endereco": str(endereco or "").strip(),
        "cidade": str(cidade or "").strip(),
        "telefone": str(telefone or "").strip(),
        "cnpj": str(cnpj or "").strip(),
    }
    _salvar_meta_lojas(meta)

    return True


def editar_loja(nome_atual, nome_novo=None, endereco=None, cidade=None, telefone=None, cnpj=None):
    atual = _normalizar_loja(nome_atual)
    novo = _normalizar_loja(nome_novo if nome_novo is not None else nome_atual)

    base = _base_dados()
    pasta_atual = os.path.join(base, atual)
    if not os.path.exists(pasta_atual):
        return False

    pasta_nova = os.path.join(base, novo)

    if novo != atual and os.path.exists(pasta_nova):
        # Se o destino existe, mas esta vazio, remove para permitir a renomeacao.
        if _loja_tem_dados(pasta_nova):
            return False
        try:
            shutil.rmtree(pasta_nova)
        except Exception:
            return False

    if novo != atual:
        os.rename(pasta_atual, pasta_nova)
        _atualizar_usuarios_loja(atual, novo)

        # Se a loja padrao foi renomeada, atualiza configuracao para evitar
        # recriar "Matriz" no proximo bootstrap.
        try:
            if _normalizar_loja(get_loja_padrao()) == atual:
                set_loja_padrao(novo)
        except Exception:
            pass

        if session.LOJA_ATUAL == atual:
            session.LOJA_ATUAL = novo
        if getattr(session, "LOJA_VINCULADA", None) == atual:
            session.LOJA_VINCULADA = novo

    meta = _ler_meta_lojas()

    dados_atuais = meta.get(
        atual,
        {
            "nome": atual,
            "endereco": "",
            "cidade": "",
            "telefone": "",
            "cnpj": "",
        },
    )

    if atual in meta and atual != novo:
        del meta[atual]

    meta[novo] = {
        "nome": novo,
        "endereco": str(dados_atuais["endereco"] if endereco is None else endereco).strip(),
        "cidade": str(dados_atuais["cidade"] if cidade is None else cidade).strip(),
        "telefone": str(dados_atuais["telefone"] if telefone is None else telefone).strip(),
        "cnpj": str(dados_atuais["cnpj"] if cnpj is None else cnpj).strip(),
    }

    _salvar_meta_lojas(meta)
    return True


def _atualizar_usuarios_loja(loja_antiga, loja_nova):
    path_usuarios = cfg.USUARIOS

    if not os.path.exists(path_usuarios):
        return

    linhas = []

    with open(path_usuarios, encoding="utf-8") as f:
        for linha in f:
            dados = linha.rstrip("\n").split(";")
            if len(dados) < 5:
                continue

            if dados[4].strip() == loja_antiga:
                dados[4] = loja_nova

            linhas.append(";".join(dados))

    with open(path_usuarios, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))


def excluir_loja(nome):
    nome = _normalizar_loja(nome)

    # Loja padrao (ex.: Matriz) nao deve ser removida.
    try:
        if nome == _normalizar_loja(get_loja_padrao()):
            return False
    except Exception:
        pass

    pasta = os.path.join(BASE, "dados", nome)

    if not os.path.exists(pasta):
        return False

    shutil.rmtree(pasta)

    meta = _ler_meta_lojas()
    if nome in meta:
        del meta[nome]
        _salvar_meta_lojas(meta)

    return True
