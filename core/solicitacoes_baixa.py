import csv
from datetime import datetime

from core import session
from core.appdata import get_loja_padrao
from core.auditoria import registrar_acao
from core.lojas import arquivo_solicitacoes_baixa, listar_lojas
from core.perdas import motivos_baixa
from core.permissoes import eh_admin, eh_gerente


STATUS_VALIDOS = ("pendente", "aprovada", "rejeitada", "concluida")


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


def _fmt_float(valor):
    try:
        return f"{float(valor):.2f}"
    except Exception:
        return "0.00"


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


def _perfil():
    return _txt(session.PERFIL_LOGADO).lower()


def _pode_aprovar():
    p = _perfil()
    return eh_admin(p) or eh_gerente(p)


def _pode_ver_todas_lojas():
    p = _perfil()
    if not p:
        return True
    return eh_admin(p)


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


def _gerar_id():
    return f"SB{datetime.now().strftime('%y%m%d%H%M%S%f')[-10:]}"


def _status_ok(valor):
    txt = _txt(valor).lower()
    if txt in STATUS_VALIDOS:
        return txt
    return "pendente"


def _ler_arquivo(loja_nome):
    itens = []
    with open(arquivo_solicitacoes_baixa(loja_nome), encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 12:
                continue

            itens.append(
                {
                    "id": _txt(row[0]),
                    "data_hora": _txt(row[1]),
                    "status": _status_ok(row[2]),
                    "codigo": _txt(row[3]),
                    "descricao": _txt(row[4]),
                    "lote": _txt(row[5]),
                    "qtd": _txt(row[6]),
                    "motivo": _txt(row[7]).lower(),
                    "observacao": _txt(row[8]),
                    "foto_evidencia": _txt(row[9]),
                    "loja": _txt(row[10]) or loja_nome,
                    "solicitante": _txt(row[11]),
                    "aprovador": _txt(row[12]) if len(row) > 12 else "",
                    "data_decisao": _txt(row[13]) if len(row) > 13 else "",
                    "motivo_rejeicao": _txt(row[14]) if len(row) > 14 else "",
                    "valor_unitario": _to_float(row[15]) if len(row) > 15 else 0.0,
                    "valor_total": _to_float(row[16]) if len(row) > 16 else 0.0,
                    "data_conclusao": _txt(row[17]) if len(row) > 17 else "",
                }
            )
    return itens


def _gravar_arquivo(loja_nome, itens):
    with open(arquivo_solicitacoes_baixa(loja_nome), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        for it in itens:
            w.writerow(
                [
                    _txt(it.get("id")),
                    _txt(it.get("data_hora")),
                    _status_ok(it.get("status")),
                    _txt(it.get("codigo")),
                    _txt(it.get("descricao")),
                    _txt(it.get("lote")),
                    _txt(it.get("qtd")),
                    _txt(it.get("motivo")).lower(),
                    _txt(it.get("observacao")),
                    _txt(it.get("foto_evidencia")),
                    _txt(it.get("loja")) or loja_nome,
                    _txt(it.get("solicitante")),
                    _txt(it.get("aprovador")),
                    _txt(it.get("data_decisao")),
                    _txt(it.get("motivo_rejeicao")),
                    _fmt_float(it.get("valor_unitario")),
                    _fmt_float(it.get("valor_total")),
                    _txt(it.get("data_conclusao")),
                ]
            )


def solicitar_baixa(produto, qtd, motivo, loja=None, observacao="", foto_evidencia=""):
    loja_nome = _resolver_loja_alvo(loja)
    p = produto or {}
    motivo_norm = _txt(motivo).lower()
    if motivo_norm not in set(motivos_baixa()):
        return False, "Motivo de baixa inválido."

    qtd_int = _to_int(qtd)
    if not qtd_int or qtd_int <= 0:
        return False, "Quantidade de baixa inválida."

    if motivo_norm in ("perda", "avaria"):
        if not _txt(observacao):
            return False, "Informe a observacao da baixa para perda/avaria."
        if not _txt(foto_evidencia):
            return False, "Selecione a foto de evidencia para perda/avaria."

    codigo = _txt(p.get("codigo"))
    if not codigo:
        return False, "Produto sem codigo."

    valor_unitario = _to_float(p.get("valor_unitario"))
    valor_total = qtd_int * valor_unitario

    itens = _ler_arquivo(loja_nome)
    sid = _gerar_id()
    itens.append(
        {
            "id": sid,
            "data_hora": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
            "status": "pendente",
            "codigo": codigo,
            "descricao": _txt(p.get("descricao") or p.get("nome") or p.get("produto")),
            "lote": _txt(p.get("lote")),
            "qtd": str(qtd_int),
            "motivo": motivo_norm,
            "observacao": _txt(observacao),
            "foto_evidencia": _txt(foto_evidencia),
            "loja": loja_nome,
            "solicitante": _txt(session.USUARIO_LOGADO),
            "aprovador": "",
            "data_decisao": "",
            "motivo_rejeicao": "",
            "data_conclusao": "",
            "valor_unitario": valor_unitario,
            "valor_total": valor_total,
        }
    )
    _gravar_arquivo(loja_nome, itens)

    try:
        registrar_acao(
            "produtos",
            "solicitar_baixa",
            f"id={sid} codigo={codigo} motivo={motivo_norm} qtd={qtd_int}",
            loja=loja_nome,
        )
    except Exception:
        pass

    return True, sid


def listar_solicitacoes(loja=None, status=None, solicitante=None, limite=500):
    alvo = _resolver_loja_alvo(loja)
    itens = []

    if alvo == "GERAL" and _pode_ver_todas_lojas():
        for loja_nome in listar_lojas():
            itens.extend(_ler_arquivo(loja_nome))
    else:
        itens.extend(_ler_arquivo(alvo))

    status_txt = _txt(status).lower()
    solicitante_txt = _txt(solicitante).lower()

    filtrados = []
    for it in itens:
        if status_txt and _status_ok(it.get("status")) != status_txt:
            continue
        if solicitante_txt and _txt(it.get("solicitante")).lower() != solicitante_txt:
            continue
        filtrados.append(it)

    filtrados.sort(key=lambda x: _parse_data_hora(x.get("data_hora")), reverse=True)
    if limite and limite > 0:
        return filtrados[:limite]
    return filtrados


def _buscar_solicitacao(solic_id, loja=None):
    alvo = _resolver_loja_alvo(loja)
    lojas_busca = listar_lojas() if (alvo == "GERAL" and _pode_ver_todas_lojas()) else [alvo]

    sid = _txt(solic_id)
    for loja_nome in lojas_busca:
        itens = _ler_arquivo(loja_nome)
        for idx, it in enumerate(itens):
            if _txt(it.get("id")) == sid:
                return loja_nome, itens, idx, it
    return None, None, None, None


def aprovar_solicitacao(solic_id, loja=None, aprovador=None):
    if not _pode_aprovar():
        return False, "Somente gerente/admin podem aprovar solicitacoes."

    loja_nome, itens, idx, item = _buscar_solicitacao(solic_id, loja=loja)
    if not item:
        return False, "Solicitação não encontrada."

    if _status_ok(item.get("status")) != "pendente":
        return False, "Solicitação já foi processada."

    from core.produtos import baixa_produto

    ok, resp = baixa_produto(
        codigo=item.get("codigo"),
        motivo=item.get("motivo"),
        qtd_baixa=item.get("qtd"),
        loja=loja_nome,
        observacao=item.get("observacao"),
        foto_evidencia=item.get("foto_evidencia"),
        usuario=item.get("solicitante"),
        aprovador=_txt(aprovador) or _txt(session.USUARIO_LOGADO),
        fluxo="aprovacao",
        validar_evidencia=True,
        lote_preferencial=item.get("lote"),
    )
    if not ok:
        return False, str(resp)

    itens[idx]["status"] = "aprovada"
    itens[idx]["aprovador"] = _txt(aprovador) or _txt(session.USUARIO_LOGADO)
    itens[idx]["data_decisao"] = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    itens[idx]["motivo_rejeicao"] = ""
    itens[idx]["data_conclusao"] = ""
    _gravar_arquivo(loja_nome, itens)

    try:
        registrar_acao(
            "produtos",
            "aprovar_baixa",
            f"id={_txt(item.get('id'))} codigo={_txt(item.get('codigo'))}",
            loja=loja_nome,
        )
    except Exception:
        pass

    return True, resp


def rejeitar_solicitacao(solic_id, motivo_rejeicao="", loja=None, aprovador=None):
    if not _pode_aprovar():
        return False, "Somente gerente/admin podem rejeitar solicitacoes."

    loja_nome, itens, idx, item = _buscar_solicitacao(solic_id, loja=loja)
    if not item:
        return False, "Solicitação não encontrada."

    if _status_ok(item.get("status")) != "pendente":
        return False, "Solicitação já foi processada."

    itens[idx]["status"] = "rejeitada"
    itens[idx]["aprovador"] = _txt(aprovador) or _txt(session.USUARIO_LOGADO)
    itens[idx]["data_decisao"] = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    itens[idx]["motivo_rejeicao"] = _txt(motivo_rejeicao)
    itens[idx]["data_conclusao"] = ""
    _gravar_arquivo(loja_nome, itens)

    try:
        registrar_acao(
            "produtos",
            "rejeitar_baixa",
            (
                f"id={_txt(item.get('id'))} codigo={_txt(item.get('codigo'))} "
                f"motivo={_txt(motivo_rejeicao)}"
            ),
            loja=loja_nome,
        )
    except Exception:
        pass

    return True, "OK"


def concluir_solicitacao(solic_id, loja=None, solicitante=None):
    loja_nome, itens, idx, item = _buscar_solicitacao(solic_id, loja=loja)
    if not item:
        return False, "Solicita\u00e7\u00e3o n\u00e3o encontrada."

    if _status_ok(item.get("status")) != "aprovada":
        return False, "Somente solicita\u00e7\u00f5es aprovadas podem ser conclu\u00eddas."

    solicitante_txt = _txt(solicitante) or _txt(session.USUARIO_LOGADO)
    if solicitante_txt and _txt(item.get("solicitante")).lower() != solicitante_txt.lower():
        return False, "Somente o solicitante pode concluir esta baixa."

    itens[idx]["status"] = "concluida"
    itens[idx]["data_conclusao"] = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    _gravar_arquivo(loja_nome, itens)

    try:
        registrar_acao(
            "produtos",
            "concluir_baixa",
            f"id={_txt(item.get('id'))} codigo={_txt(item.get('codigo'))}",
            loja=loja_nome,
        )
    except Exception:
        pass

    return True, "OK"
