import csv
from datetime import datetime

from core import session
from core.appdata import get_loja_padrao
from core.lojas import arquivo_perdas, listar_lojas
from core.permissoes import eh_admin


MOTIVOS_BAIXA = ("venda", "perda", "vencido", "avaria", "ajuste")
MOTIVOS_PERDA = ("perda", "vencido", "avaria")


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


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


def motivos_baixa():
    return MOTIVOS_BAIXA


def registrar_baixa(
    produto,
    qtd,
    motivo,
    loja=None,
    usuario=None,
    observacao="",
    foto_evidencia="",
    valor_unitario=None,
    fluxo="direto",
    aprovador="",
):
    loja_nome = _resolver_loja_alvo(loja)
    motivo_norm = _txt(motivo).lower() or "perda"
    if motivo_norm not in MOTIVOS_BAIXA:
        motivo_norm = "perda"

    p = produto or {}
    qtd_float = _to_float(qtd)
    vu = _to_float(valor_unitario if valor_unitario is not None else p.get("valor_unitario"))
    vt = qtd_float * vu

    linha = [
        datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        _txt(p.get("codigo")),
        _txt(p.get("descricao") or p.get("nome") or p.get("produto")),
        _txt(p.get("barras")),
        _txt(p.get("lote")),
        _txt(qtd),
        motivo_norm,
        loja_nome,
        _txt(usuario) or _txt(session.USUARIO_LOGADO),
        _txt(observacao),
        _txt(foto_evidencia),
        _fmt_float(vu),
        _fmt_float(vt),
        _txt(fluxo) or "direto",
        _txt(aprovador),
    ]

    with open(arquivo_perdas(loja_nome), "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(linha)

    return linha


def _listar_arquivo(loja_nome):
    itens = []

    with open(arquivo_perdas(loja_nome), encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 9:
                continue

            motivo = _txt(row[6]).lower()
            qtd = _txt(row[5])
            qtd_int = int(qtd) if qtd.isdigit() else 0
            observacao = _txt(row[9]) if len(row) > 9 else ""
            foto_evidencia = _txt(row[10]) if len(row) > 10 else ""
            valor_unitario = _to_float(row[11]) if len(row) > 11 else 0.0
            valor_total = _to_float(row[12]) if len(row) > 12 else 0.0
            fluxo = _txt(row[13]) if len(row) > 13 else ""
            aprovador = _txt(row[14]) if len(row) > 14 else ""

            itens.append(
                {
                    "data_hora": row[0],
                    "data": _txt(row[0])[:10],
                    "codigo": row[1],
                    "descricao": row[2],
                    "barras": row[3],
                    "lote": row[4],
                    "qtd": qtd,
                    "qtd_int": qtd_int,
                    "motivo": motivo,
                    "loja": row[7] or loja_nome,
                    "usuario": row[8],
                    "is_perda": motivo in MOTIVOS_PERDA,
                    "observacao": observacao,
                    "foto_evidencia": foto_evidencia,
                    "valor_unitario": valor_unitario,
                    "valor_total": valor_total,
                    "fluxo": fluxo,
                    "aprovador": aprovador,
                }
            )

    return itens


def listar_perdas(loja=None, data_inicio=None, data_fim=None, incluir_venda=False):
    alvo = _resolver_loja_alvo(loja)
    dt_ini = _parse_data(data_inicio)
    dt_fim = _parse_data(data_fim)

    itens = []
    if alvo == "GERAL" and _pode_ver_todas_lojas():
        for loja_nome in listar_lojas():
            itens.extend(_listar_arquivo(loja_nome))
    else:
        itens.extend(_listar_arquivo(alvo))

    filtrados = []
    for it in itens:
        if not incluir_venda and not it["is_perda"]:
            continue

        data_item = _parse_data(it["data"])
        if dt_ini and (not data_item or data_item < dt_ini):
            continue
        if dt_fim and (not data_item or data_item > dt_fim):
            continue

        filtrados.append(it)

    filtrados.sort(key=lambda x: _parse_data_hora(x["data_hora"]), reverse=True)
    return filtrados


def resumo_perdas(itens):
    resumo = {
        "eventos": 0,
        "qtd_total": 0,
        "perda": 0,
        "vencido": 0,
        "avaria": 0,
        "valor_total": 0.0,
    }

    for it in itens:
        resumo["eventos"] += 1
        resumo["qtd_total"] += it.get("qtd_int", 0)
        resumo["valor_total"] += _to_float(it.get("valor_total"))
        motivo = _txt(it.get("motivo")).lower()
        if motivo in ("perda", "vencido", "avaria"):
            resumo[motivo] += it.get("qtd_int", 0)

    return resumo
