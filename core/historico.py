from datetime import datetime

from core.auditoria import listar_auditoria
from core.perdas import listar_perdas
from core.plano_acao import listar_planos
from core.solicitacoes_baixa import listar_solicitacoes


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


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


def listar_historico_produto(codigo, loja=None, limite=300):
    codigo_txt = _txt(codigo)
    if not codigo_txt:
        return []

    eventos = []

    try:
        for a in listar_auditoria(loja=loja, limite=0):
            if _txt(a.get("modulo")).lower() != "produtos":
                continue
            detalhes = _txt(a.get("detalhes"))
            if f"codigo={codigo_txt}" not in detalhes:
                continue
            eventos.append(
                {
                    "data_hora": _txt(a.get("data_hora")),
                    "tipo": "Auditoria",
                    "acao": _txt(a.get("acao")),
                    "usuario": _txt(a.get("usuario")),
                    "loja": _txt(a.get("loja")),
                    "detalhes": detalhes,
                }
            )
    except Exception:
        pass

    try:
        for p in listar_perdas(loja=loja, incluir_venda=True):
            if _txt(p.get("codigo")) != codigo_txt:
                continue
            eventos.append(
                {
                    "data_hora": _txt(p.get("data_hora")),
                    "tipo": "Baixa",
                    "acao": _txt(p.get("motivo")) or "baixa",
                    "usuario": _txt(p.get("usuario")),
                    "loja": _txt(p.get("loja")),
                    "detalhes": (
                        f"qtd={_txt(p.get('qtd'))} valor_total={_txt(p.get('valor_total'))} "
                        f"fluxo={_txt(p.get('fluxo'))}"
                    ),
                }
            )
    except Exception:
        pass

    try:
        for s in listar_solicitacoes(loja=loja, limite=0):
            if _txt(s.get("codigo")) != codigo_txt:
                continue
            eventos.append(
                {
                    "data_hora": _txt(s.get("data_hora")),
                    "tipo": "Solicitação",
                    "acao": _txt(s.get("status")),
                    "usuario": _txt(s.get("solicitante")),
                    "loja": _txt(s.get("loja")),
                    "detalhes": (
                        f"qtd={_txt(s.get('qtd'))} motivo={_txt(s.get('motivo'))} "
                        f"aprovador={_txt(s.get('aprovador'))}"
                    ),
                }
            )
    except Exception:
        pass

    try:
        for pa in listar_planos(loja=loja):
            if _txt(pa.get("codigo")) != codigo_txt:
                continue
            eventos.append(
                {
                    "data_hora": _txt(pa.get("data_atualizacao") or pa.get("data_registro")),
                    "tipo": "Plano de Ação",
                    "acao": _txt(pa.get("status")),
                    "usuario": _txt(pa.get("usuario")),
                    "loja": _txt(pa.get("loja")),
                    "detalhes": (
                        f"responsavel={_txt(pa.get('responsavel'))} prazo={_txt(pa.get('prazo'))} "
                        f"acao={_txt(pa.get('acao'))}"
                    ),
                }
            )
    except Exception:
        pass

    eventos.sort(key=lambda x: _parse_data_hora(x.get("data_hora")), reverse=True)

    if limite and limite > 0:
        return eventos[:limite]
    return eventos
