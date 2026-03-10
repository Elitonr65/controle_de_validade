import csv
import os
from datetime import datetime

from core.config import ALERTA_DIAS
from core.lojas import arquivo_produtos, listar_lojas
from core import session
from core.appdata import get_loja_padrao
from core.permissoes import eh_admin, pode_aprovar_baixa
from core.perdas import registrar_baixa, motivos_baixa
from core.auditoria import registrar_acao
from core.estoque import (
    editar_lote as _editar_lote,
    excluir_lotes_codigo as _excluir_lotes_codigo,
    listar_movimentacoes as _listar_movimentacoes,
    listar_produtos_mestre as _listar_produtos_mestre,
    registrar_entrada_lote,
    registrar_saida_fefo,
    resumo_saldo_risco as _resumo_saldo_risco,
    salvar_produto_mestre as _salvar_produto_mestre,
    transferir_estoque as _transferir_estoque,
)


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


def texto_status(dias, faixa):
    if faixa == "vencido":
        return f"Vencido ({abs(dias)}d)"
    if faixa == "7":
        return f"Até 7 dias ({dias}d)"
    if faixa == "15":
        return f"Até 15 dias ({dias}d)"
    if faixa == "30":
        return f"Até 30 dias ({dias}d)"
    return f"OK ({dias}d)"


def validar_data(valor):
    try:
        datetime.strptime(valor, "%d/%m/%Y")
        return True
    except ValueError:
        return False


def gerar_codigo():
    return f"P{datetime.now().strftime('%Y%m%d%H%M%S%f')[-12:]}"


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def _to_int(valor):
    txt = _txt(valor)
    return int(txt) if txt.isdigit() else None


def _to_float(valor):
    txt = _txt(valor).replace(",", ".")
    if not txt:
        return 0.0
    try:
        return float(txt)
    except ValueError:
        return 0.0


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


def _registrar_auditoria(acao, detalhes, loja_nome):
    try:
        registrar_acao("produtos", acao, detalhes, loja=loja_nome)
    except Exception:
        pass


def _pode_ver_todas_lojas():
    perfil = str(session.PERFIL_LOGADO or "").strip().lower()

    # Sem sessao autenticada (ex.: testes): nao restringe.
    if not perfil:
        return True

    return eh_admin(perfil)


def _loja_restrita_usuario():
    return getattr(session, "LOJA_VINCULADA", None) or session.LOJA_ATUAL or get_loja_padrao()


def _resolver_loja_alvo(loja):
    alvo = loja if loja is not None else session.LOJA_ATUAL

    if _pode_ver_todas_lojas():
        return alvo

    if alvo == "GERAL":
        return _loja_restrita_usuario()

    loja_base = _loja_restrita_usuario()
    if alvo and alvo != loja_base:
        return loja_base

    return alvo


def baixa_exige_aprovacao(motivo, perfil=None):
    motivo_norm = _txt(motivo).lower()
    perfil_norm = _txt(perfil if perfil is not None else session.PERFIL_LOGADO).lower()
    if not perfil_norm:
        return False
    # Usuário comum sempre precisa de aprovação para qualquer baixa.
    if perfil_norm not in ("gerente", "admin"):
        return True

    # Gerente/Admin podem baixar direto (sem aprovação).
    return False


def _normalizar_dados_dict(dados, loja_nome):
    hoje = datetime.now().strftime("%d/%m/%Y")

    codigo = _txt(dados.get("codigo")) or gerar_codigo()
    barras = _txt(dados.get("barras"))
    descricao = _txt(dados.get("descricao")) or _txt(dados.get("produto"))
    lote = _txt(dados.get("lote"))
    qtd = _txt(dados.get("qtd")) or _txt(dados.get("quantidade"))
    chegada = _txt(dados.get("chegada")) or _txt(dados.get("cadastro")) or hoje
    validade = _txt(dados.get("validade"))
    loja_reg = _txt(dados.get("loja")) or loja_nome
    foto = _txt(dados.get("foto"))
    fornecedor = _txt(dados.get("fornecedor"))
    marca = _txt(dados.get("marca"))
    valor_unitario = _txt(dados.get("valor_unitario") or dados.get("valor") or "0")
    custo_unitario = _txt(dados.get("custo_unitario") or dados.get("custo") or "0")

    return [
        codigo,
        descricao,
        barras,
        qtd,
        chegada,
        validade,
        lote,
        loja_reg,
        foto,
        fornecedor,
        marca,
        valor_unitario,
        custo_unitario,
    ]


def _normalizar_dados(dados, loja_nome):
    hoje = datetime.now().strftime("%d/%m/%Y")

    # Formato novo: [codigo, barras, descricao, lote, qtd, validade]
    if len(dados) == 6:
        codigo = _txt(dados[0]) or gerar_codigo()
        barras = _txt(dados[1])
        descricao = _txt(dados[2])
        lote = _txt(dados[3])
        qtd = _txt(dados[4])
        validade = _txt(dados[5])

        return [
            codigo,
            descricao,
            barras,
            qtd,
            hoje,
            validade,
            lote,
            loja_nome,
            "",
            "",
            "",
            "0",
            "0",
        ]

    # Formato legado completo: [codigo, descricao, barras, qtd, cadastro, validade, lote/fornecedor]
    if len(dados) == 7:
        codigo = _txt(dados[0]) or gerar_codigo()
        descricao = _txt(dados[1])
        barras = _txt(dados[2])
        qtd = _txt(dados[3])
        cadastro = _txt(dados[4]) or hoje
        validade = _txt(dados[5])
        lote = _txt(dados[6])

        return [
            codigo,
            descricao,
            barras,
            qtd,
            cadastro,
            validade,
            lote,
            loja_nome,
            "",
            "",
            "",
            "0",
            "0",
        ]

    # Formato simplificado antigo: [produto, lote, qtd, validade]
    if len(dados) == 4:
        descricao = _txt(dados[0])
        lote = _txt(dados[1])
        qtd = _txt(dados[2])
        validade = _txt(dados[3])

        return [
            gerar_codigo(),
            descricao,
            "",
            qtd,
            hoje,
            validade,
            lote,
            loja_nome,
            "",
            "",
            "",
            "0",
            "0",
        ]

    # Canonico estendido:
    # [codigo, descricao, barras, qtd, cadastro, validade, lote, loja, foto, fornecedor, marca, valor_unitario, custo_unitario]
    if len(dados) >= 13:
        codigo = _txt(dados[0]) or gerar_codigo()
        descricao = _txt(dados[1])
        barras = _txt(dados[2])
        qtd = _txt(dados[3])
        cadastro = _txt(dados[4]) or hoje
        validade = _txt(dados[5])
        lote = _txt(dados[6])
        loja_reg = _txt(dados[7]) or loja_nome
        foto = _txt(dados[8])
        fornecedor = _txt(dados[9])
        marca = _txt(dados[10])
        valor_unitario = _txt(dados[11] or "0")
        custo_unitario = _txt(dados[12] or "0")

        return [
            codigo,
            descricao,
            barras,
            qtd,
            cadastro,
            validade,
            lote,
            loja_reg,
            foto,
            fornecedor,
            marca,
            valor_unitario,
            custo_unitario,
        ]

    # Canonico com 12 colunas (sem custo_unitario)
    if len(dados) == 12:
        codigo = _txt(dados[0]) or gerar_codigo()
        descricao = _txt(dados[1])
        barras = _txt(dados[2])
        qtd = _txt(dados[3])
        cadastro = _txt(dados[4]) or hoje
        validade = _txt(dados[5])
        lote = _txt(dados[6])
        loja_reg = _txt(dados[7]) or loja_nome
        foto = _txt(dados[8])
        fornecedor = _txt(dados[9])
        marca = _txt(dados[10])
        valor_unitario = _txt(dados[11] or "0")

        return [
            codigo,
            descricao,
            barras,
            qtd,
            cadastro,
            validade,
            lote,
            loja_reg,
            foto,
            fornecedor,
            marca,
            valor_unitario,
            "0",
        ]

    # Canonico com 11 colunas (sem valor/custo)
    if len(dados) == 11:
        codigo = _txt(dados[0]) or gerar_codigo()
        descricao = _txt(dados[1])
        barras = _txt(dados[2])
        qtd = _txt(dados[3])
        cadastro = _txt(dados[4]) or hoje
        validade = _txt(dados[5])
        lote = _txt(dados[6])
        loja_reg = _txt(dados[7]) or loja_nome
        foto = _txt(dados[8])
        fornecedor = _txt(dados[9])
        marca = _txt(dados[10])

        return [
            codigo,
            descricao,
            barras,
            qtd,
            cadastro,
            validade,
            lote,
            loja_reg,
            foto,
            fornecedor,
            marca,
            "0",
            "0",
        ]

    # Canonico com 10 colunas (sem marca/valor/custo)
    if len(dados) == 10:
        codigo = _txt(dados[0]) or gerar_codigo()
        descricao = _txt(dados[1])
        barras = _txt(dados[2])
        qtd = _txt(dados[3])
        cadastro = _txt(dados[4]) or hoje
        validade = _txt(dados[5])
        lote = _txt(dados[6])
        loja_reg = _txt(dados[7]) or loja_nome
        foto = _txt(dados[8])
        fornecedor = _txt(dados[9])

        return [
            codigo,
            descricao,
            barras,
            qtd,
            cadastro,
            validade,
            lote,
            loja_reg,
            foto,
            fornecedor,
            "",
            "0",
            "0",
        ]

    # Canonico atual: [codigo, descricao, barras, qtd, cadastro, validade, lote, loja]
    if len(dados) >= 8:
        codigo = _txt(dados[0]) or gerar_codigo()
        descricao = _txt(dados[1])
        barras = _txt(dados[2])
        qtd = _txt(dados[3])
        cadastro = _txt(dados[4]) or hoje
        validade = _txt(dados[5])
        lote = _txt(dados[6])
        loja_reg = _txt(dados[7]) or loja_nome

        return [
            codigo,
            descricao,
            barras,
            qtd,
            cadastro,
            validade,
            lote,
            loja_reg,
            "",
            "",
            "",
            "0",
            "0",
        ]

    raise ValueError("Formato de produto inválido.")


def salvar_produto(dados, loja=None):
    loja_nome = _resolver_loja_alvo(loja)

    if isinstance(dados, dict):
        dados_norm = _normalizar_dados_dict(dados, loja_nome)
    else:
        dados_norm = _normalizar_dados(dados, loja_nome)

    ok_entrada, resp_entrada = registrar_entrada_lote(
        {
            "codigo": dados_norm[0],
            "descricao": dados_norm[1],
            "barras": dados_norm[2],
            "qtd": dados_norm[3],
            "chegada": dados_norm[4],
            "validade": dados_norm[5],
            "lote": dados_norm[6],
            "loja": loja_nome,
            "foto": dados_norm[8],
            "fornecedor": dados_norm[9],
            "marca": dados_norm[10],
            "valor_unitario": dados_norm[11],
            "custo_unitario": dados_norm[12],
        },
        loja=loja_nome,
        usuario=session.USUARIO_LOGADO,
        origem="cadastro_produto",
    )
    if not ok_entrada:
        raise ValueError(str(resp_entrada))

    _registrar_auditoria(
        "salvar",
        (
            f"codigo={dados_norm[0]} descricao={dados_norm[1]} qtd_entrada={dados_norm[3]} "
            f"fornecedor={dados_norm[9]} marca={dados_norm[10]} "
            f"valor_unitario={dados_norm[11]} custo_unitario={dados_norm[12]}"
        ),
        loja_nome,
    )

    try:
        from core.historico_precos import registrar_preco

        valor = _to_float(dados_norm[11])
        custo = _to_float(dados_norm[12])
        margem_pct = ((valor - custo) / valor * 100.0) if valor > 0 else 0.0
        registrar_preco(
            {
                "codigo": dados_norm[0],
                "descricao": dados_norm[1],
                "lote": dados_norm[6],
                "valor_unitario": dados_norm[11],
                "custo_unitario": dados_norm[12],
                "loja": loja_nome,
            },
            loja=loja_nome,
            acao="salvar",
            usuario=session.USUARIO_LOGADO,
        )
        _registrar_auditoria(
            "preco_margem",
            (
                f"codigo={dados_norm[0]} valor_unitario={dados_norm[11]} "
                f"custo_unitario={dados_norm[12]} margem_pct={margem_pct:.2f}"
            ),
            loja_nome,
        )
    except Exception:
        pass

    return dados_norm[0]


def editar_produto(codigo, novos_dados, loja=None):
    codigo_alvo = _txt(codigo)
    if not codigo_alvo:
        return False, "Código do produto inválido."

    loja_nome = _resolver_loja_alvo(loja)
    ok_edit, resp_edit = _editar_lote(codigo_alvo, novos_dados or {}, loja=loja_nome)
    if not ok_edit:
        return False, str(resp_edit)

    dados = dict(resp_edit)
    codigo_novo = _txt(dados.get("codigo")) or codigo_alvo

    _registrar_auditoria(
        "editar",
        (
            f"codigo={codigo_alvo} codigo_novo={codigo_novo} descricao={_txt(dados.get('descricao'))} "
            f"qtd={_txt(dados.get('qtd'))} valor_unitario={_txt(dados.get('valor_unitario'))} "
            f"custo_unitario={_txt(dados.get('custo_unitario'))}"
        ),
        loja_nome,
    )

    try:
        from core.historico_precos import registrar_preco

        valor = _to_float(_txt(dados.get("valor_unitario")) or "0")
        custo = _to_float(_txt(dados.get("custo_unitario")) or "0")
        margem_pct = ((valor - custo) / valor * 100.0) if valor > 0 else 0.0
        registrar_preco(
            {
                "codigo": codigo_novo,
                "descricao": _txt(dados.get("descricao")),
                "lote": _txt(dados.get("lote")),
                "valor_unitario": _txt(dados.get("valor_unitario")) or "0",
                "custo_unitario": _txt(dados.get("custo_unitario")) or "0",
                "loja": loja_nome,
            },
            loja=loja_nome,
            acao="editar",
            usuario=session.USUARIO_LOGADO,
        )
        _registrar_auditoria(
            "preco_margem",
            (
                f"codigo={codigo_novo} valor_unitario={valor:.2f} "
                f"custo_unitario={custo:.2f} margem_pct={margem_pct:.2f}"
            ),
            loja_nome,
        )
    except Exception:
        pass

    return True, codigo_novo


def _parse_row(row, loja_nome, lojas_existentes):
    if len(row) < 6:
        return None

    row = [_txt(v) for v in row]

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

    # Canonico estendido (13 colunas)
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

    # Canonico estendido antigo (12 colunas, sem custo)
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

    # Canonico com 11 colunas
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

    # Canonico com 10 colunas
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

    # Canonico novo (9 colunas)
    elif len(row) >= 9:
        codigo = row[0]
        descricao = row[1]
        barras = row[2]
        qtd = row[3]
        cadastro = row[4]
        validade = row[5]
        lote = row[6]
        loja_item = row[7] or loja_nome
        foto = row[8]

    # Canonico atual (8 colunas)
    elif len(row) >= 8:
        codigo = row[0]
        descricao = row[1]
        barras = row[2]
        qtd = row[3]
        cadastro = row[4]
        validade = row[5]
        lote = row[6]
        loja_item = row[7] or loja_nome

    # Formatos legados com 7 colunas
    elif len(row) == 7:
        # Detecta formato simplificado antigo:
        # [codigo, produto, lote, qtd, cadastro, validade, loja]
        if row[6] == loja_nome or row[6] in lojas_existentes:
            codigo = row[0]
            descricao = row[1]
            barras = ""
            qtd = row[3]
            cadastro = row[4]
            validade = row[5]
            lote = row[2]
            loja_item = row[6] or loja_nome
        else:
            # Formato legado:
            # [codigo, descricao, barras, qtd, cadastro, validade, lote/fornecedor]
            codigo = row[0]
            descricao = row[1]
            barras = row[2]
            qtd = row[3]
            cadastro = row[4]
            validade = row[5]
            lote = row[6]

    # Formato minimo legado:
    # [codigo, descricao, qtd, cadastro, validade, lote]
    else:
        codigo = row[0]
        descricao = row[1]
        barras = ""
        qtd = row[2]
        cadastro = row[3]
        validade = row[4]
        lote = row[5]

    if not validar_data(validade):
        return None

    return {
        "codigo": codigo or gerar_codigo(),
        "descricao": descricao,
        "nome": descricao,
        "produto": descricao,
        "barras": barras,
        "lote": lote,
        "qtd": qtd,
        "cadastro": cadastro,
        "chegada": cadastro,
        "validade": validade,
        "loja": loja_item,
        "foto": foto,
        "fornecedor": fornecedor,
        "marca": marca,
        "valor_unitario": valor_unitario or "0",
        "custo_unitario": custo_unitario or "0",
    }


def carregar_produtos(tabela, filtro="", loja=None):
    tabela.delete(*tabela.get_children())

    loja_nome = _resolver_loja_alvo(loja)
    arquivo = arquivo_produtos(loja_nome)
    if not os.path.exists(arquivo):
        return

    filtro = filtro.lower()
    hoje = datetime.now().date()
    lojas_existentes = set(listar_lojas())

    with open(arquivo, encoding="utf-8") as f:
        for row in csv.reader(f):
            item = _parse_row(row, loja_nome, lojas_existentes)
            if not item:
                continue

            try:
                validade = datetime.strptime(item["validade"], "%d/%m/%Y").date()
            except ValueError:
                continue

            dias = (validade - hoje).days
            _, faixa = classificar_dias(dias)
            status_txt = texto_status(dias, faixa)

            texto = " ".join(
                [
                    item["codigo"],
                    item["descricao"],
                    item["barras"],
                    item["lote"],
                    item.get("fornecedor", ""),
                    item.get("marca", ""),
                    item.get("valor_unitario", ""),
                    item.get("custo_unitario", ""),
                    item["qtd"],
                    item["chegada"],
                    item["validade"],
                    status_txt,
                ]
            ).lower()
            if filtro and filtro not in texto:
                continue

            tabela.insert(
                "",
                "end",
                values=(
                    item["codigo"],
                    item["barras"],
                    item["descricao"],
                    item["lote"],
                    item["qtd"],
                    item["chegada"],
                    item["validade"],
                    status_txt,
                    item.get("foto", ""),
                    item.get("fornecedor", ""),
                    item.get("marca", ""),
                    item.get("valor_unitario", "0"),
                    item.get("custo_unitario", "0"),
                ),
            )


def _listar_arquivo(arquivo, loja_nome):
    produtos = []
    if not os.path.exists(arquivo):
        return produtos

    hoje = datetime.now().date()
    lojas_existentes = set(listar_lojas())

    with open(arquivo, encoding="utf-8") as f:
        for row in csv.reader(f):
            item = _parse_row(row, loja_nome, lojas_existentes)
            if not item:
                continue

            try:
                validade = datetime.strptime(item["validade"], "%d/%m/%Y").date()
            except ValueError:
                continue

            dias = (validade - hoje).days
            status, faixa = classificar_dias(dias)

            item.update(
                {
                    "dias": dias,
                    "status": status,
                    "faixa": faixa,
                    "loja": item["loja"] or loja_nome,
                }
            )
            produtos.append(item)

    return produtos


def listar_produtos(loja=None):
    alvo = _resolver_loja_alvo(loja)
    if alvo == "GERAL":
        return listar_produtos_geral()

    arquivo = arquivo_produtos(alvo)
    loja_nome = alvo if alvo else get_loja_padrao()
    return _listar_arquivo(arquivo, loja_nome)


def listar_produtos_geral():
    if not _pode_ver_todas_lojas():
        loja_base = _loja_restrita_usuario()
        return _listar_arquivo(arquivo_produtos(loja_base), loja_base)

    todos = []
    for loja_nome in listar_lojas():
        todos.extend(_listar_arquivo(arquivo_produtos(loja_nome), loja_nome))
    return todos


def listar_prioridade(loja=None, limite=50):
    itens = [p for p in listar_produtos(loja) if p["status"] in ("alerta", "vencido")]
    itens.sort(key=lambda p: p["dias"])
    return itens[:limite]


def buscar_produto_por_barras(codigo_barras, loja=None):
    barras = _txt(codigo_barras)
    if not barras:
        return None

    for p in listar_produtos(loja=loja):
        if _txt(p.get("barras")) == barras:
            return p

    # fallback: quando leitor vier com codigo interno
    for p in listar_produtos(loja=loja):
        if _codigo_equivalente(_txt(p.get("codigo")), barras):
            return p

    return None


def previsao_risco(loja=None):
    itens = listar_produtos(loja=loja)
    resumo = {
        "ate_3": 0,
        "ate_7": 0,
        "ate_15": 0,
        "itens_ate_3": [],
        "itens_ate_7": [],
        "itens_ate_15": [],
    }

    for p in itens:
        try:
            dias = int(p.get("dias", 0))
        except Exception:
            continue

        if dias < 0:
            continue
        if dias <= 15:
            resumo["itens_ate_15"].append(p)
            resumo["ate_15"] += 1
        if dias <= 7:
            resumo["itens_ate_7"].append(p)
            resumo["ate_7"] += 1
        if dias <= 3:
            resumo["itens_ate_3"].append(p)
            resumo["ate_3"] += 1

    resumo["itens_ate_3"].sort(key=lambda x: int(x.get("dias", 0)))
    resumo["itens_ate_7"].sort(key=lambda x: int(x.get("dias", 0)))
    resumo["itens_ate_15"].sort(key=lambda x: int(x.get("dias", 0)))
    return resumo


def excluir_produto(codigo, loja=None):
    codigo_alvo = _txt(codigo)
    if not codigo_alvo:
        return False

    loja_nome = _resolver_loja_alvo(loja)
    removidos, item_removido = _excluir_lotes_codigo(codigo_alvo, loja=loja_nome)

    if removidos > 0:
        detalhes = f"codigo={codigo_alvo}"
        if item_removido:
            detalhes = (
                f"codigo={item_removido['codigo']} descricao={item_removido['descricao']} "
                f"qtd={item_removido['qtd']}"
            )
        _registrar_auditoria("excluir", detalhes, loja_nome)

    return removidos > 0


def baixa_produto(
    codigo,
    motivo,
    qtd_baixa=None,
    loja=None,
    observacao="",
    foto_evidencia="",
    usuario=None,
    aprovador="",
    fluxo="direto",
    validar_evidencia=False,
    lote_preferencial="",
):
    codigo_alvo = _txt(codigo)
    if not codigo_alvo:
        return False, "Código do produto inválido."

    loja_nome = _resolver_loja_alvo(loja)
    motivo_norm = _txt(motivo).lower()
    motivos_validos = set(motivos_baixa())

    if motivo_norm not in motivos_validos:
        return False, "Motivo de baixa inválido."

    # Perdas (perda/vencido/avaria) exigem aprovacao de gerente/admin.
    if baixa_exige_aprovacao(motivo_norm, session.PERFIL_LOGADO) and _txt(fluxo).lower() != "aprovacao":
        return False, "Baixa exige aprovação de gerente/admin."

    obs_txt = _txt(observacao)
    foto_txt = _txt(foto_evidencia)
    if validar_evidencia and motivo_norm in ("perda", "avaria"):
        if not obs_txt:
            return False, "Informe a observação da baixa para perda/avaria."
        if not foto_txt:
            return False, "Selecione a foto de evidência para perda/avaria."

    ok_saida, resp_saida = registrar_saida_fefo(
        codigo=codigo_alvo,
        motivo=motivo_norm,
        qtd=qtd_baixa,
        loja=loja_nome,
        usuario=usuario,
        observacao=obs_txt,
        fluxo=fluxo,
        aprovador=aprovador,
        lote_preferencial=lote_preferencial,
    )
    if not ok_saida:
        return False, str(resp_saida)

    consumos = list(resp_saida.get("consumos") or [])
    if not consumos:
        return False, "Produto não encontrado."

    qtd_restante = int(resp_saida.get("qtd_restante", 0))
    qtd_total_baixa = int(resp_saida.get("qtd_baixa", 0))

    try:
        for item_baixa in consumos:
            registrar_baixa(
                item_baixa,
                item_baixa.get("qtd_consumida", 0),
                motivo_norm,
                loja=loja_nome,
                usuario=usuario,
                observacao=obs_txt,
                foto_evidencia=foto_txt,
                valor_unitario=item_baixa.get("valor_unitario", "0"),
                fluxo=fluxo,
                aprovador=aprovador,
            )
    except Exception:
        pass

    lotes_txt = ", ".join(
        [
            f"{_txt(it.get('lote'))}:{int(it.get('qtd_consumida', 0))}"
            for it in consumos
        ]
    )
    item_ref = consumos[0]

    _registrar_auditoria(
        "baixa",
        (
            f"codigo={item_ref.get('codigo')} descricao={item_ref.get('descricao')} "
            f"motivo={motivo_norm} qtd_baixa={qtd_total_baixa} restante={qtd_restante} "
            f"lotes={lotes_txt} "
            f"fluxo={_txt(fluxo) or 'direto'}"
        ),
        loja_nome,
    )

    return True, {
        "codigo": item_ref.get("codigo"),
        "descricao": item_ref.get("descricao"),
        "motivo": motivo_norm,
        "qtd_baixa": qtd_total_baixa,
        "qtd_restante": qtd_restante,
        "consumos": consumos,
    }


def salvar_produto_mestre(dados, loja=None):
    loja_nome = _resolver_loja_alvo(loja)
    ok, resp = _salvar_produto_mestre(dados or {}, loja=loja_nome)
    if not ok:
        return False, str(resp)
    _registrar_auditoria(
        "salvar_mestre",
        f"codigo={_txt(resp)} descricao={_txt((dados or {}).get('descricao'))}",
        loja_nome,
    )
    return True, resp


def listar_produtos_mestre(loja=None):
    return _listar_produtos_mestre(_resolver_loja_alvo(loja))


def listar_movimentacoes(loja=None, codigo=None, tipo=None, limite=500):
    return _listar_movimentacoes(
        loja=_resolver_loja_alvo(loja),
        codigo=codigo,
        tipo=tipo,
        limite=limite,
    )


def resumo_estoque_validades(loja=None):
    return _resumo_saldo_risco(_resolver_loja_alvo(loja))


def transferir_estoque(codigo, qtd, loja_destino, loja_origem=None, observacao=""):
    origem = _resolver_loja_alvo(loja_origem)
    destino = _resolver_loja_alvo(loja_destino)
    ok, resp = _transferir_estoque(
        codigo=codigo,
        qtd=qtd,
        loja_origem=origem,
        loja_destino=destino,
        usuario=session.USUARIO_LOGADO,
        observacao=observacao,
    )
    if not ok:
        return False, str(resp)

    _registrar_auditoria(
        "transferencia",
        (
            f"codigo={_txt(codigo)} qtd={_txt(qtd)} "
            f"origem={origem} destino={destino}"
        ),
        origem,
    )
    return True, resp


def limpar_campos(campos):
    for c in campos:
        c.delete(0, "end")
