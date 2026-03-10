import csv
from datetime import datetime

from core import session
from core.appdata import get_loja_padrao
from core.auditoria import registrar_acao
from core.lojas import arquivo_plano_acao, listar_lojas
from core.permissoes import eh_admin


STATUS_VALIDOS = ("Aberto", "Em andamento", "Concluido")


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def _status_ok(status):
    txt = _txt(status).lower()
    mapa = {
        "aberto": "Aberto",
        "pendente": "Aberto",
        "open": "Aberto",
        "em andamento": "Em andamento",
        "andamento": "Em andamento",
        "concluido": "Concluido",
        "concluído": "Concluido",
        "finalizado": "Concluido",
        "fechado": "Concluido",
    }
    if txt in mapa:
        return mapa[txt]
    if status in STATUS_VALIDOS:
        return status
    return "Aberto"


def _parse_data(valor):
    txt = _txt(valor)
    if not txt:
        return datetime.max
    try:
        return datetime.strptime(txt, "%d/%m/%Y")
    except ValueError:
        return datetime.max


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


def _gerar_id():
    return f"PA{datetime.now().strftime('%y%m%d%H%M%S%f')[-10:]}"


def _ler_arquivo(loja_nome):
    itens = []
    with open(arquivo_plano_acao(loja_nome), encoding="utf-8") as f:
        for row in csv.reader(f):
            if len(row) < 8:
                continue

            itens.append(
                {
                    "id": _txt(row[0]),
                    "data_registro": _txt(row[1]),
                    "data_atualizacao": _txt(row[2]),
                    "codigo": _txt(row[3]),
                    "produto": _txt(row[4]),
                    "lote": _txt(row[5]),
                    "acao": _txt(row[6]),
                    "status": _status_ok(row[7]),
                    "responsavel": _txt(row[8]) if len(row) > 8 else "",
                    "prazo": _txt(row[9]) if len(row) > 9 else "",
                    "observacao": _txt(row[10]) if len(row) > 10 else "",
                    "usuario": _txt(row[11]) if len(row) > 11 else "",
                    "loja": loja_nome,
                }
            )

    return itens


def _gravar_arquivo(loja_nome, itens):
    with open(arquivo_plano_acao(loja_nome), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        for it in itens:
            w.writerow(
                [
                    _txt(it.get("id")),
                    _txt(it.get("data_registro")),
                    _txt(it.get("data_atualizacao")),
                    _txt(it.get("codigo")),
                    _txt(it.get("produto")),
                    _txt(it.get("lote")),
                    _txt(it.get("acao")),
                    _status_ok(it.get("status")),
                    _txt(it.get("responsavel")),
                    _txt(it.get("prazo")),
                    _txt(it.get("observacao")),
                    _txt(it.get("usuario")),
                ]
            )


def listar_planos(loja=None, incluir_concluidos=True):
    alvo = _resolver_loja_alvo(loja)
    itens = []

    if alvo == "GERAL" and _pode_ver_todas_lojas():
        for loja_nome in listar_lojas():
            itens.extend(_ler_arquivo(loja_nome))
    else:
        itens.extend(_ler_arquivo(alvo))

    if not incluir_concluidos:
        itens = [i for i in itens if _status_ok(i.get("status")) != "Concluido"]

    itens.sort(
        key=lambda x: (
            _parse_data(x.get("prazo")),
            _parse_data_hora(x.get("data_registro")),
        )
    )
    return itens


def upsert_plano_produto(
    produto,
    acao,
    prazo="",
    status="Aberto",
    responsavel="",
    observacao="",
    loja=None,
    usuario=None,
):
    p = produto or {}
    loja_nome = _resolver_loja_alvo(_txt(p.get("loja")) or loja)

    codigo = _txt(p.get("codigo"))
    lote = _txt(p.get("lote"))
    nome = _txt(p.get("nome") or p.get("descricao") or p.get("produto"))

    if not codigo:
        return False, "Código do produto obrigatório."

    itens = _ler_arquivo(loja_nome)
    agora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    alvo = None
    for it in itens:
        if _txt(it.get("codigo")) == codigo and _txt(it.get("lote")) == lote:
            alvo = it
            break

    if alvo:
        alvo["data_atualizacao"] = agora
        alvo["produto"] = nome or _txt(alvo.get("produto"))
        alvo["acao"] = _txt(acao) or _txt(alvo.get("acao"))
        alvo["status"] = _status_ok(status or alvo.get("status"))
        alvo["responsavel"] = _txt(responsavel)
        alvo["prazo"] = _txt(prazo)
        alvo["observacao"] = _txt(observacao)
        alvo["usuario"] = _txt(usuario) or _txt(session.USUARIO_LOGADO)
        pid = alvo["id"]
    else:
        pid = _gerar_id()
        itens.append(
            {
                "id": pid,
                "data_registro": agora,
                "data_atualizacao": agora,
                "codigo": codigo,
                "produto": nome,
                "lote": lote,
                "acao": _txt(acao),
                "status": _status_ok(status),
                "responsavel": _txt(responsavel),
                "prazo": _txt(prazo),
                "observacao": _txt(observacao),
                "usuario": _txt(usuario) or _txt(session.USUARIO_LOGADO),
                "loja": loja_nome,
            }
        )

    _gravar_arquivo(loja_nome, itens)

    try:
        registrar_acao(
            "produtos",
            "plano_acao",
            (
                f"id={pid} codigo={codigo} lote={lote} "
                f"status={_status_ok(status)} responsavel={_txt(responsavel)}"
            ),
            loja=loja_nome,
        )
    except Exception:
        pass

    return True, pid
