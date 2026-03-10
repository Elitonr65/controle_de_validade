import csv
from datetime import datetime

from core import session
from core.appdata import get_loja_padrao
from core.lojas import arquivo_historico_precos, listar_lojas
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


def registrar_preco(produto, loja=None, acao="salvar", usuario=None):
    p = produto or {}
    loja_nome = _resolver_loja_alvo(loja or p.get("loja"))

    valor = _to_float(p.get("valor_unitario"))
    custo = _to_float(p.get("custo_unitario"))
    margem_abs = valor - custo
    margem_pct = (margem_abs / valor * 100.0) if valor > 0 else 0.0

    linha = [
        datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        _txt(p.get("codigo")),
        _txt(p.get("descricao") or p.get("nome") or p.get("produto")),
        _txt(p.get("lote")),
        _fmt_float(valor),
        _fmt_float(custo),
        _fmt_float(margem_abs),
        _fmt_float(margem_pct),
        _txt(acao) or "salvar",
        _txt(usuario) or _txt(session.USUARIO_LOGADO),
    ]

    with open(arquivo_historico_precos(loja_nome), "a", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(linha)

    return linha


def _listar_arquivo(loja_nome):
    itens = []
    with open(arquivo_historico_precos(loja_nome), encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 8:
                continue
            valor = _to_float(row[4]) if len(row) > 4 else 0.0
            custo = _to_float(row[5]) if len(row) > 5 else 0.0
            margem_abs = _to_float(row[6]) if len(row) > 6 else (valor - custo)
            margem_pct = _to_float(row[7]) if len(row) > 7 else ((margem_abs / valor * 100.0) if valor > 0 else 0.0)
            itens.append(
                {
                    "data_hora": _txt(row[0]),
                    "codigo": _txt(row[1]),
                    "descricao": _txt(row[2]),
                    "lote": _txt(row[3]),
                    "valor_unitario": valor,
                    "custo_unitario": custo,
                    "margem_abs": margem_abs,
                    "margem_pct": margem_pct,
                    "acao": _txt(row[8]) if len(row) > 8 else "",
                    "usuario": _txt(row[9]) if len(row) > 9 else "",
                    "loja": loja_nome,
                }
            )
    return itens


def listar_historico_precos(loja=None, codigo=None, limite=300):
    alvo = _resolver_loja_alvo(loja)
    codigo_txt = _txt(codigo)
    itens = []

    if alvo == "GERAL" and _pode_ver_todas_lojas():
        for loja_nome in listar_lojas():
            itens.extend(_listar_arquivo(loja_nome))
    else:
        itens.extend(_listar_arquivo(alvo))

    if codigo_txt:
        itens = [i for i in itens if _txt(i.get("codigo")) == codigo_txt]

    itens.sort(key=lambda x: _parse_data_hora(x.get("data_hora")), reverse=True)
    if limite and limite > 0:
        return itens[:limite]
    return itens


def resumo_margem_produto(codigo, loja=None):
    itens = listar_historico_precos(loja=loja, codigo=codigo, limite=0)
    if not itens:
        return {
            "codigo": _txt(codigo),
            "registros": 0,
            "valor_atual": 0.0,
            "custo_atual": 0.0,
            "margem_atual_pct": 0.0,
            "margem_media_pct": 0.0,
        }

    atual = itens[0]
    media = sum(i["margem_pct"] for i in itens) / len(itens)
    return {
        "codigo": _txt(codigo),
        "registros": len(itens),
        "valor_atual": float(atual.get("valor_unitario", 0.0)),
        "custo_atual": float(atual.get("custo_unitario", 0.0)),
        "margem_atual_pct": float(atual.get("margem_pct", 0.0)),
        "margem_media_pct": float(media),
    }
