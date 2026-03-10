import csv
import os
from datetime import datetime

from core import session
from core.appdata import get_loja_padrao
from core.config import ALERTA_DIAS
from core.lojas import (
    arquivo_movimentacoes,
    arquivo_produtos,
    arquivo_produtos_mestre,
    listar_lojas,
)
from core.permissoes import eh_admin


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def _to_int(valor):
    txt = _txt(valor)
    return int(txt) if txt.lstrip("-").isdigit() else None


def _to_float(valor):
    txt = _txt(valor).replace(",", ".")
    if not txt:
        return 0.0
    try:
        return float(txt)
    except ValueError:
        return 0.0


def _fmt_float(valor):
    try:
        return f"{float(valor):.2f}"
    except Exception:
        return "0.00"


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


def validar_data(valor):
    return _parse_data(valor) is not None


def gerar_codigo():
    return f"P{datetime.now().strftime('%Y%m%d%H%M%S%f')[-12:]}"


def classificar_dias(dias):
    if dias < 0:
        return "vencido", "vencido"
    if dias <= 7:
        return "alerta", "7"
    if dias <= 15:
        return "alerta", "15"
    if dias <= ALERTA_DIAS:
        return "alerta", "30"
    return "ok", "ok"


def _codigo_equivalente(codigo_a, codigo_b):
    a = _txt(codigo_a)
    b = _txt(codigo_b)

    if a == b:
        return True

    if a.isdigit() and b.isdigit():
        try:
            return int(a) == int(b)
        except Exception:
            return False

    return False


def _pode_ver_todas_lojas():
    perfil = _txt(session.PERFIL_LOGADO).lower()

    # Sem sessao autenticada (ex.: testes): nao restringe.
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


def _normalizar_linha_lote(row, loja_nome, lojas_existentes):
    if not row:
        return None

    row = [_txt(v) for v in row]
    hoje = datetime.now().strftime("%d/%m/%Y")

    codigo = ""
    descricao = ""
    barras = ""
    qtd = ""
    cadastro = ""
    validade = ""
    lote = ""
    loja_item = loja_nome
    foto = ""
    fornecedor = ""
    marca = ""
    valor_unitario = "0"
    custo_unitario = "0"

    if len(row) >= 13:
        codigo = row[0]
        descricao = row[1]
        barras = row[2]
        qtd = row[3]
        cadastro = row[4]
        validade = row[5]
        lote = row[6]
        loja_item = row[7] or loja_nome
        foto = row[8]
        fornecedor = row[9]
        marca = row[10]
        valor_unitario = row[11] or "0"
        custo_unitario = row[12] or "0"
    elif len(row) == 12:
        codigo = row[0]
        descricao = row[1]
        barras = row[2]
        qtd = row[3]
        cadastro = row[4]
        validade = row[5]
        lote = row[6]
        loja_item = row[7] or loja_nome
        foto = row[8]
        fornecedor = row[9]
        marca = row[10]
        valor_unitario = row[11] or "0"
    elif len(row) == 11:
        codigo = row[0]
        descricao = row[1]
        barras = row[2]
        qtd = row[3]
        cadastro = row[4]
        validade = row[5]
        lote = row[6]
        loja_item = row[7] or loja_nome
        foto = row[8]
        fornecedor = row[9]
        marca = row[10]
    elif len(row) == 10:
        codigo = row[0]
        descricao = row[1]
        barras = row[2]
        qtd = row[3]
        cadastro = row[4]
        validade = row[5]
        lote = row[6]
        loja_item = row[7] or loja_nome
        foto = row[8]
        fornecedor = row[9]
    elif len(row) >= 8:
        codigo = row[0]
        descricao = row[1]
        barras = row[2]
        qtd = row[3]
        cadastro = row[4]
        validade = row[5]
        lote = row[6]
        loja_item = row[7] or loja_nome
        if len(row) > 8:
            foto = row[8]
    elif len(row) == 7:
        # Formato legado (codigo, descricao, barras, qtd, cadastro, validade, lote)
        # ou simplificado (codigo, descricao, lote, qtd, cadastro, validade, loja)
        if row[6] == loja_nome or row[6] in lojas_existentes:
            codigo = row[0]
            descricao = row[1]
            barras = ""
            lote = row[2]
            qtd = row[3]
            cadastro = row[4]
            validade = row[5]
            loja_item = row[6] or loja_nome
        else:
            codigo = row[0]
            descricao = row[1]
            barras = row[2]
            qtd = row[3]
            cadastro = row[4]
            validade = row[5]
            lote = row[6]
    elif len(row) == 6:
        codigo = row[0]
        descricao = row[1]
        barras = row[2]
        qtd = row[3]
        cadastro = row[4]
        validade = row[5]
        lote = ""
    elif len(row) == 4:
        codigo = gerar_codigo()
        descricao = row[0]
        lote = row[1]
        qtd = row[2]
        cadastro = hoje
        validade = row[3]
    else:
        return None

    if not validar_data(validade):
        return None

    if not validar_data(cadastro):
        cadastro = hoje

    qtd_int = _to_int(qtd)
    if qtd_int is None:
        return None

    return {
        "codigo": codigo or gerar_codigo(),
        "descricao": descricao,
        "nome": descricao,
        "produto": descricao,
        "barras": barras,
        "lote": lote,
        "qtd": str(qtd_int),
        "cadastro": cadastro,
        "chegada": cadastro,
        "validade": validade,
        "loja": loja_item or loja_nome,
        "foto": foto,
        "fornecedor": fornecedor,
        "marca": marca,
        "valor_unitario": _txt(valor_unitario or "0"),
        "custo_unitario": _txt(custo_unitario or "0"),
    }


def _linha_canonica_lote(item, loja_nome):
    return [
        _txt(item.get("codigo")) or gerar_codigo(),
        _txt(item.get("descricao")),
        _txt(item.get("barras")),
        _txt(item.get("qtd")),
        _txt(item.get("cadastro")) or datetime.now().strftime("%d/%m/%Y"),
        _txt(item.get("validade")),
        _txt(item.get("lote")),
        _txt(item.get("loja")) or loja_nome,
        _txt(item.get("foto")),
        _txt(item.get("fornecedor")),
        _txt(item.get("marca")),
        _txt(item.get("valor_unitario") or "0"),
        _txt(item.get("custo_unitario") or "0"),
    ]


def _carregar_lotes(loja_nome):
    arquivo = arquivo_produtos(loja_nome)
    if not os.path.exists(arquivo):
        return []

    itens = []
    lojas_existentes = set(listar_lojas())

    with open(arquivo, encoding="utf-8") as f:
        for row in csv.reader(f):
            item = _normalizar_linha_lote(row, loja_nome, lojas_existentes)
            if not item:
                continue
            qtd = _to_int(item.get("qtd"))
            if qtd is None:
                continue
            item["qtd"] = str(max(qtd, 0))
            itens.append(item)

    return itens


def _salvar_lotes(loja_nome, itens):
    with open(arquivo_produtos(loja_nome), "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for item in itens:
            qtd = _to_int(item.get("qtd"))
            if qtd is None or qtd <= 0:
                continue
            writer.writerow(_linha_canonica_lote(item, loja_nome))


def salvar_produto_mestre(dados, loja=None):
    loja_nome = _resolver_loja_alvo(loja)
    path = arquivo_produtos_mestre(loja_nome)

    codigo = _txt(dados.get("codigo")) or gerar_codigo()
    barras = _txt(dados.get("barras"))
    descricao = _txt(dados.get("descricao") or dados.get("produto") or dados.get("nome"))
    marca = _txt(dados.get("marca"))
    fornecedor = _txt(dados.get("fornecedor"))

    if not descricao:
        return False, "Descrição do produto obrigatória."

    itens = []
    atualizado = False

    with open(path, encoding="utf-8") as f:
        for row in csv.reader(f):
            if not row:
                continue
            row_codigo = _txt(row[0]) if len(row) > 0 else ""
            row_barras = _txt(row[1]) if len(row) > 1 else ""

            if _codigo_equivalente(row_codigo, codigo) or (barras and row_barras == barras):
                itens.append(
                    [
                        codigo,
                        barras or row_barras,
                        descricao,
                        marca or (_txt(row[3]) if len(row) > 3 else ""),
                        fornecedor or (_txt(row[4]) if len(row) > 4 else ""),
                    ]
                )
                atualizado = True
            else:
                itens.append(
                    [
                        row_codigo,
                        row_barras,
                        _txt(row[2]) if len(row) > 2 else "",
                        _txt(row[3]) if len(row) > 3 else "",
                        _txt(row[4]) if len(row) > 4 else "",
                    ]
                )

    if not atualizado:
        itens.append([codigo, barras, descricao, marca, fornecedor])

    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(itens)

    return True, codigo


def listar_produtos_mestre(loja=None):
    alvo = _resolver_loja_alvo(loja)
    itens = []

    lojas = listar_lojas() if (alvo == "GERAL" and _pode_ver_todas_lojas()) else [alvo]

    for loja_nome in lojas:
        path = arquivo_produtos_mestre(loja_nome)
        with open(path, encoding="utf-8") as f:
            for row in csv.reader(f):
                if not row:
                    continue
                itens.append(
                    {
                        "codigo": _txt(row[0]) if len(row) > 0 else "",
                        "barras": _txt(row[1]) if len(row) > 1 else "",
                        "descricao": _txt(row[2]) if len(row) > 2 else "",
                        "marca": _txt(row[3]) if len(row) > 3 else "",
                        "fornecedor": _txt(row[4]) if len(row) > 4 else "",
                        "loja": loja_nome,
                    }
                )

    return itens


def registrar_movimentacao(
    tipo,
    produto,
    qtd,
    loja=None,
    motivo="",
    usuario=None,
    origem="",
    destino="",
    observacao="",
    fluxo="",
    aprovador="",
):
    p = produto or {}
    loja_nome = _resolver_loja_alvo(loja or p.get("loja"))
    mov_id = f"M{datetime.now().strftime('%Y%m%d%H%M%S%f')[-14:]}"

    linha = [
        mov_id,
        datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        _txt(tipo).lower() or "movimento",
        _txt(p.get("codigo")),
        _txt(p.get("barras")),
        _txt(p.get("descricao") or p.get("nome") or p.get("produto")),
        _txt(p.get("lote")),
        str(_to_int(qtd) or 0),
        _txt(motivo).lower(),
        loja_nome,
        _txt(p.get("validade")),
        _fmt_float(p.get("custo_unitario")),
        _fmt_float(p.get("valor_unitario")),
        _txt(usuario) or _txt(session.USUARIO_LOGADO),
        _txt(origem),
        _txt(destino),
        _txt(observacao),
        _txt(fluxo),
        _txt(aprovador),
    ]

    with open(arquivo_movimentacoes(loja_nome), "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(linha)

    return {
        "id": linha[0],
        "data_hora": linha[1],
        "tipo": linha[2],
        "codigo": linha[3],
        "barras": linha[4],
        "descricao": linha[5],
        "lote": linha[6],
        "qtd": int(linha[7]),
        "motivo": linha[8],
        "loja": linha[9],
        "validade": linha[10],
        "custo_unitario": float(linha[11] or 0.0),
        "valor_unitario": float(linha[12] or 0.0),
        "usuario": linha[13],
        "origem": linha[14],
        "destino": linha[15],
        "observacao": linha[16],
        "fluxo": linha[17],
        "aprovador": linha[18],
    }


def listar_movimentacoes(loja=None, codigo=None, tipo=None, limite=500):
    alvo = _resolver_loja_alvo(loja)
    codigo_txt = _txt(codigo)
    tipo_txt = _txt(tipo).lower()
    itens = []

    lojas = listar_lojas() if (alvo == "GERAL" and _pode_ver_todas_lojas()) else [alvo]

    for loja_nome in lojas:
        path = arquivo_movimentacoes(loja_nome)
        with open(path, encoding="utf-8") as f:
            for row in csv.reader(f):
                if len(row) < 10:
                    continue
                registro = {
                    "id": _txt(row[0]),
                    "data_hora": _txt(row[1]),
                    "tipo": _txt(row[2]).lower(),
                    "codigo": _txt(row[3]),
                    "barras": _txt(row[4]) if len(row) > 4 else "",
                    "descricao": _txt(row[5]) if len(row) > 5 else "",
                    "lote": _txt(row[6]) if len(row) > 6 else "",
                    "qtd": _to_int(row[7]) if len(row) > 7 else 0,
                    "motivo": _txt(row[8]) if len(row) > 8 else "",
                    "loja": _txt(row[9]) or loja_nome,
                    "validade": _txt(row[10]) if len(row) > 10 else "",
                    "custo_unitario": _to_float(row[11]) if len(row) > 11 else 0.0,
                    "valor_unitario": _to_float(row[12]) if len(row) > 12 else 0.0,
                    "usuario": _txt(row[13]) if len(row) > 13 else "",
                    "origem": _txt(row[14]) if len(row) > 14 else "",
                    "destino": _txt(row[15]) if len(row) > 15 else "",
                    "observacao": _txt(row[16]) if len(row) > 16 else "",
                    "fluxo": _txt(row[17]) if len(row) > 17 else "",
                    "aprovador": _txt(row[18]) if len(row) > 18 else "",
                }

                if codigo_txt and not _codigo_equivalente(registro["codigo"], codigo_txt):
                    continue
                if tipo_txt and registro["tipo"] != tipo_txt:
                    continue

                itens.append(registro)

    itens.sort(key=lambda x: _parse_data_hora(x.get("data_hora")), reverse=True)
    if limite and limite > 0:
        return itens[:limite]
    return itens


def registrar_entrada_lote(dados, loja=None, usuario=None, origem="entrada", observacao=""):
    loja_nome = _resolver_loja_alvo(loja)
    hoje = datetime.now().strftime("%d/%m/%Y")

    item = {
        "codigo": _txt(dados.get("codigo")) or gerar_codigo(),
        "barras": _txt(dados.get("barras")),
        "descricao": _txt(dados.get("descricao") or dados.get("produto") or dados.get("nome")),
        "lote": _txt(dados.get("lote")),
        "qtd": _txt(dados.get("qtd") or dados.get("quantidade")),
        "cadastro": _txt(dados.get("chegada") or dados.get("cadastro")) or hoje,
        "validade": _txt(dados.get("validade")),
        "loja": loja_nome,
        "foto": _txt(dados.get("foto")),
        "fornecedor": _txt(dados.get("fornecedor")),
        "marca": _txt(dados.get("marca")),
        "valor_unitario": _txt(dados.get("valor_unitario") or dados.get("valor") or "0"),
        "custo_unitario": _txt(dados.get("custo_unitario") or dados.get("custo") or "0"),
    }

    qtd_int = _to_int(item["qtd"])
    if not item["descricao"]:
        return False, "Descrição do produto obrigatória."
    if not item["lote"]:
        return False, "Lote obrigatório."
    if qtd_int is None or qtd_int <= 0:
        return False, "Quantidade inválida."
    if not validar_data(item["cadastro"]):
        return False, "Data de chegada inválida."
    if not validar_data(item["validade"]):
        return False, "Data de validade inválida."

    # Não permite cadastrar item já vencido.
    try:
        validade_dt = _parse_data(item["validade"])
        if validade_dt and validade_dt < datetime.now().date():
            return False, "Não é permitido cadastrar produto que já está vencido."
    except Exception:
        pass

    lotes = _carregar_lotes(loja_nome)
    idx_lote = -1
    for idx, it in enumerate(lotes):
        if (
            _codigo_equivalente(it.get("codigo"), item["codigo"])
            and _txt(it.get("lote")) == item["lote"]
            and _txt(it.get("validade")) == item["validade"]
        ):
            idx_lote = idx
            break

    if idx_lote >= 0:
        atual = lotes[idx_lote]
        qtd_atual = _to_int(atual.get("qtd")) or 0
        atual["qtd"] = str(qtd_atual + qtd_int)
        for chave in ("descricao", "barras", "foto", "fornecedor", "marca", "valor_unitario", "custo_unitario"):
            if _txt(item.get(chave)):
                atual[chave] = _txt(item.get(chave))
        atual["cadastro"] = item["cadastro"]
        item_final = dict(atual)
    else:
        lotes.append(item)
        item_final = dict(item)

    _salvar_lotes(loja_nome, lotes)
    salvar_produto_mestre(item_final, loja=loja_nome)
    registrar_movimentacao(
        tipo="entrada",
        produto=item_final,
        qtd=qtd_int,
        loja=loja_nome,
        motivo="entrada",
        usuario=usuario,
        origem=origem,
        observacao=observacao,
    )

    return True, {
        "codigo": item_final["codigo"],
        "descricao": item_final["descricao"],
        "lote": item_final["lote"],
        "qtd_lote": _to_int(item_final["qtd"]) or 0,
        "qtd_entrada": qtd_int,
        "loja": loja_nome,
    }


def editar_lote(codigo, novos_dados, loja=None):
    codigo_txt = _txt(codigo)
    if not codigo_txt:
        return False, "Código do produto inválido."

    loja_nome = _resolver_loja_alvo(loja)
    lotes = _carregar_lotes(loja_nome)
    if not lotes:
        return False, "Arquivo de produtos não encontrado."

    lote_ref = _txt(novos_dados.get("lote_ref") or novos_dados.get("lote_original"))
    validade_ref = _txt(novos_dados.get("validade_ref") or novos_dados.get("validade_original"))

    idx_alvo = -1
    for idx, item in enumerate(lotes):
        if not _codigo_equivalente(item.get("codigo"), codigo_txt):
            continue

        if lote_ref and _txt(item.get("lote")) != lote_ref:
            continue
        if validade_ref and _txt(item.get("validade")) != validade_ref:
            continue

        idx_alvo = idx
        break

    if idx_alvo < 0:
        return False, "Produto não encontrado."

    atual = dict(lotes[idx_alvo])
    dados = dict(atual)
    for chave, valor in (novos_dados or {}).items():
        if valor is None:
            continue
        if chave in ("qtd", "quantidade"):
            dados["qtd"] = _txt(valor)
        elif chave in ("chegada", "cadastro"):
            dados["cadastro"] = _txt(valor)
        elif chave in ("produto", "nome"):
            dados["descricao"] = _txt(valor)
        else:
            dados[chave] = _txt(valor)

    if not _txt(dados.get("descricao")):
        return False, "Descrição do produto obrigatória."
    if not _txt(dados.get("lote")):
        return False, "Lote obrigatório."

    qtd = _to_int(dados.get("qtd"))
    if qtd is None or qtd <= 0:
        return False, "Quantidade inválida."

    if not validar_data(_txt(dados.get("cadastro"))):
        return False, "Data de chegada inválida."
    if not validar_data(_txt(dados.get("validade"))):
        return False, "Data de validade inválida."

    codigo_novo = _txt(dados.get("codigo")) or codigo_txt

    for idx, it in enumerate(lotes):
        if idx == idx_alvo:
            continue
        if (
            _codigo_equivalente(it.get("codigo"), codigo_novo)
            and _txt(it.get("lote")) == _txt(dados.get("lote"))
            and _txt(it.get("validade")) == _txt(dados.get("validade"))
        ):
            return False, "Ja existe lote com codigo/validade/lote informado."

    dados["codigo"] = codigo_novo
    dados["loja"] = loja_nome
    dados["qtd"] = str(qtd)

    lotes[idx_alvo] = dados
    _salvar_lotes(loja_nome, lotes)
    salvar_produto_mestre(dados, loja=loja_nome)
    registrar_movimentacao(
        tipo="ajuste",
        produto=dados,
        qtd=0,
        loja=loja_nome,
        motivo="edicao",
        usuario=session.USUARIO_LOGADO,
        origem="editar_produto",
        observacao="Atualizacao cadastral de lote",
    )

    return True, dados


def excluir_lotes_codigo(codigo, loja=None):
    codigo_txt = _txt(codigo)
    if not codigo_txt:
        return 0, None

    loja_nome = _resolver_loja_alvo(loja)
    lotes = _carregar_lotes(loja_nome)

    mantidos = []
    removidos = []
    for it in lotes:
        if _codigo_equivalente(it.get("codigo"), codigo_txt):
            removidos.append(it)
        else:
            mantidos.append(it)

    if not removidos:
        return 0, None

    _salvar_lotes(loja_nome, mantidos)

    qtd_removida = sum((_to_int(i.get("qtd")) or 0) for i in removidos)
    item_ref = dict(removidos[0])
    registrar_movimentacao(
        tipo="exclusao",
        produto=item_ref,
        qtd=qtd_removida,
        loja=loja_nome,
        motivo="excluir",
        usuario=session.USUARIO_LOGADO,
        origem="excluir_produto",
        observacao="Exclusao de cadastro/lotes",
    )

    # Remove cadastro mestre se nao houver mais lote do codigo.
    path_master = arquivo_produtos_mestre(loja_nome)
    itens_master = []
    with open(path_master, encoding="utf-8") as f:
        for row in csv.reader(f):
            if not row:
                continue
            if _codigo_equivalente(_txt(row[0]), codigo_txt):
                continue
            itens_master.append(
                [
                    _txt(row[0]) if len(row) > 0 else "",
                    _txt(row[1]) if len(row) > 1 else "",
                    _txt(row[2]) if len(row) > 2 else "",
                    _txt(row[3]) if len(row) > 3 else "",
                    _txt(row[4]) if len(row) > 4 else "",
                ]
            )
    with open(path_master, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(itens_master)

    return len(removidos), item_ref


def listar_lotes(loja=None):
    alvo = _resolver_loja_alvo(loja)
    hoje = datetime.now().date()

    lojas = listar_lojas() if (alvo == "GERAL" and _pode_ver_todas_lojas()) else [alvo]
    itens = []

    for loja_nome in lojas:
        for item in _carregar_lotes(loja_nome):
            validade = _parse_data(item.get("validade"))
            if not validade:
                continue
            dias = (validade - hoje).days
            status, faixa = classificar_dias(dias)
            item_full = dict(item)
            item_full.update(
                {
                    "dias": dias,
                    "status": status,
                    "faixa": faixa,
                    "loja": _txt(item.get("loja")) or loja_nome,
                    "qtd_int": _to_int(item.get("qtd")) or 0,
                }
            )
            itens.append(item_full)

    return itens


def registrar_saida_fefo(
    codigo,
    motivo,
    qtd=None,
    loja=None,
    usuario=None,
    observacao="",
    fluxo="direto",
    aprovador="",
    lote_preferencial="",
):
    codigo_txt = _txt(codigo)
    if not codigo_txt:
        return False, "Código do produto inválido."

    loja_nome = _resolver_loja_alvo(loja)
    motivo_norm = _txt(motivo).lower()

    lotes = _carregar_lotes(loja_nome)
    candidatos = []
    for idx, it in enumerate(lotes):
        if _codigo_equivalente(it.get("codigo"), codigo_txt):
            qtd_lote = _to_int(it.get("qtd")) or 0
            if qtd_lote > 0:
                candidatos.append((idx, it))

    if not candidatos:
        return False, "Produto não encontrado."

    hoje = datetime.now().date()

    # Bloqueio automatico para evitar venda/ajuste com saldo vencido.
    if motivo_norm in ("venda", "ajuste"):
        for _, item in candidatos:
            data_val = _parse_data(item.get("validade"))
            if data_val and (data_val - hoje).days < 0:
                return False, "Item vencido: use motivo 'vencido' ou 'perda'."

    def ordem(x):
        _, item = x
        data_val = _parse_data(item.get("validade")) or datetime.max.date()
        data_cad = _parse_data(item.get("cadastro")) or datetime.max.date()
        return (
            data_val,
            data_cad,
            _txt(item.get("lote")),
            _txt(item.get("codigo")),
        )

    candidatos.sort(key=ordem)

    qtd_total = sum((_to_int(item.get("qtd")) or 0) for _, item in candidatos)
    qtd_req = _to_int(qtd)
    lote_pref = _txt(lote_preferencial)

    if qtd_req is None or qtd_req <= 0:
        qtd_req = _to_int(candidatos[0][1].get("qtd")) or qtd_total
        if lote_pref:
            for _, it in candidatos:
                if _txt(it.get("lote")) == lote_pref:
                    qtd_req = _to_int(it.get("qtd")) or qtd_total
                    break

    if qtd_req <= 0:
        return False, "Quantidade de baixa inválida."
    if qtd_req > qtd_total:
        return False, "Quantidade de baixa maior que o estoque atual."

    restante = qtd_req
    consumos = []

    for idx, item in candidatos:
        if restante <= 0:
            break

        qtd_lote = _to_int(item.get("qtd")) or 0
        consumir = min(restante, qtd_lote)
        if consumir <= 0:
            continue

        novo_qtd = qtd_lote - consumir
        lotes[idx]["qtd"] = str(novo_qtd)

        consumo = dict(item)
        consumo["qtd_consumida"] = consumir
        consumo["qtd_restante_lote"] = novo_qtd
        consumos.append(consumo)
        restante -= consumir

    _salvar_lotes(loja_nome, lotes)

    for c in consumos:
        registrar_movimentacao(
            tipo=motivo_norm or "saida",
            produto=c,
            qtd=c.get("qtd_consumida"),
            loja=loja_nome,
            motivo=motivo_norm,
            usuario=usuario,
            origem="fefo",
            observacao=observacao,
            fluxo=fluxo,
            aprovador=aprovador,
        )

    saldo_codigo = 0
    for it in _carregar_lotes(loja_nome):
        if _codigo_equivalente(it.get("codigo"), codigo_txt):
            saldo_codigo += _to_int(it.get("qtd")) or 0

    ref = consumos[0] if consumos else {}
    return True, {
        "codigo": _txt(ref.get("codigo")),
        "descricao": _txt(ref.get("descricao")),
        "motivo": motivo_norm,
        "qtd_baixa": qtd_req,
        "qtd_restante": saldo_codigo,
        "consumos": consumos,
    }


def resumo_saldo_risco(loja=None):
    itens = listar_lotes(loja=loja)

    resumo = {
        "total": len(itens),
        "produtos": len({str(i.get("codigo")) for i in itens if _txt(i.get("codigo"))}),
        "saldo_qtd": 0,
        "vencidos": 0,
        "ate_3": 0,
        "ate_7": 0,
        "ate_15": 0,
        "ate_30": 0,
        "ok": 0,
        "alerta": 0,
        "qtd_vencidos": 0,
        "qtd_ate_3": 0,
        "qtd_ate_7": 0,
        "qtd_ate_15": 0,
        "qtd_ate_30": 0,
        "qtd_ok": 0,
        "qtd_alerta": 0,
    }

    for it in itens:
        qtd = _to_int(it.get("qtd")) or 0
        resumo["saldo_qtd"] += qtd

        dias = int(it.get("dias", 0))
        status = _txt(it.get("status")).lower()
        faixa = _txt(it.get("faixa")).lower()

        if status == "vencido":
            resumo["vencidos"] += 1
            resumo["qtd_vencidos"] += qtd
            continue

        if dias <= 3:
            resumo["ate_3"] += 1
            resumo["qtd_ate_3"] += qtd

        if faixa == "7":
            resumo["ate_7"] += 1
            resumo["qtd_ate_7"] += qtd
        elif faixa == "15":
            resumo["ate_15"] += 1
            resumo["qtd_ate_15"] += qtd
        elif faixa == "30":
            resumo["ate_30"] += 1
            resumo["qtd_ate_30"] += qtd
        else:
            resumo["ok"] += 1
            resumo["qtd_ok"] += qtd

    resumo["alerta"] = resumo["ate_7"] + resumo["ate_15"] + resumo["ate_30"]
    resumo["qtd_alerta"] = resumo["qtd_ate_7"] + resumo["qtd_ate_15"] + resumo["qtd_ate_30"]
    return resumo


def transferir_estoque(
    codigo,
    qtd,
    loja_origem,
    loja_destino,
    usuario=None,
    observacao="",
):
    origem = _resolver_loja_alvo(loja_origem)
    destino = _resolver_loja_alvo(loja_destino)

    if not origem or not destino:
        return False, "Lojas de origem/destino inválidas."
    if origem == destino:
        return False, "A loja de destino deve ser diferente da origem."

    ok_saida, resp_saida = registrar_saida_fefo(
        codigo=codigo,
        motivo="transferencia",
        qtd=qtd,
        loja=origem,
        usuario=usuario,
        observacao=observacao,
        fluxo="transferencia",
    )
    if not ok_saida:
        return False, str(resp_saida)

    consumos = list(resp_saida.get("consumos") or [])
    if not consumos:
        return False, "Nenhum lote disponivel para transferencia."

    for c in consumos:
        registrar_entrada_lote(
            {
                "codigo": c.get("codigo"),
                "barras": c.get("barras"),
                "descricao": c.get("descricao"),
                "lote": c.get("lote"),
                "qtd": c.get("qtd_consumida"),
                "chegada": datetime.now().strftime("%d/%m/%Y"),
                "validade": c.get("validade"),
                "foto": c.get("foto"),
                "fornecedor": c.get("fornecedor"),
                "marca": c.get("marca"),
                "valor_unitario": c.get("valor_unitario"),
                "custo_unitario": c.get("custo_unitario"),
            },
            loja=destino,
            usuario=usuario,
            origem=f"transferencia_{origem}",
            observacao=observacao,
        )

        registrar_movimentacao(
            tipo="transferencia",
            produto=c,
            qtd=c.get("qtd_consumida"),
            loja=destino,
            motivo="transferencia",
            usuario=usuario,
            origem=origem,
            destino=destino,
            observacao=observacao,
            fluxo="transferencia",
        )

    return True, {
        "codigo": resp_saida.get("codigo"),
        "qtd_transferida": int(resp_saida.get("qtd_baixa", 0)),
        "origem": origem,
        "destino": destino,
        "qtd_restante_origem": int(resp_saida.get("qtd_restante", 0)),
    }
