import os
from datetime import datetime

from core import session
import core.config as cfg
from core.appdata import get_loja_padrao
from core.lojas import listar_lojas
from core.monitor import status_lojas
from core.permissoes import eh_admin
from core.produtos import listar_prioridade


def _txt(valor):
    if valor is None:
        return ""
    return str(valor).strip()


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


def _pasta_alertas():
    pasta = os.path.join(cfg.BASE, "alertas_diarios")
    os.makedirs(pasta, exist_ok=True)
    return pasta


def _slug_loja(loja):
    txt = _txt(loja) or get_loja_padrao()
    return txt.replace(" ", "_")


def _arquivo_resumo(loja, data_ref):
    return os.path.join(_pasta_alertas(), f"resumo_{_slug_loja(loja)}_{data_ref}.html")


def _linhas_status(lojas):
    mapa = {d.get("loja"): d for d in status_lojas()}
    linhas = []
    for loja_nome in lojas:
        d = mapa.get(loja_nome, {})
        linhas.append(
            {
                "loja": loja_nome,
                "total": int(d.get("total", 0)),
                "vencidos": int(d.get("vencidos", 0)),
                "ate_3": int(d.get("ate_3", 0)),
                "ate_7": int(d.get("ate_7", 0)),
                "ate_15": int(d.get("ate_15", 0)),
                "ate_30": int(d.get("ate_30", 0)),
                "alerta": int(d.get("alerta", 0)),
            }
        )
    return linhas


def _html_resumo(loja_ref, data_hora, linhas, itens_criticos):
    rows = []
    for l in linhas:
        rows.append(
            "<tr>"
            f"<td>{l['loja']}</td>"
            f"<td>{l['total']}</td>"
            f"<td>{l['vencidos']}</td>"
            f"<td>{l['ate_3']}</td>"
            f"<td>{l['ate_7']}</td>"
            f"<td>{l['ate_15']}</td>"
            f"<td>{l['ate_30']}</td>"
            f"<td>{l['alerta']}</td>"
            "</tr>"
        )
    tabela = "\n".join(rows) if rows else "<tr><td colspan='8'>Sem dados</td></tr>"

    crit_rows = []
    for it in itens_criticos[:30]:
        crit_rows.append(
            "<tr>"
            f"<td>{_txt(it.get('loja'))}</td>"
            f"<td>{_txt(it.get('codigo'))}</td>"
            f"<td>{_txt(it.get('nome') or it.get('descricao'))}</td>"
            f"<td>{_txt(it.get('lote'))}</td>"
            f"<td>{_txt(it.get('dias'))}</td>"
            "</tr>"
        )
    crit_tbl = "\n".join(crit_rows) if crit_rows else "<tr><td colspan='5'>Sem itens críticos no dia</td></tr>"

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <title>Resumo Diário - {loja_ref}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 24px; color: #111; }}
    h1 {{ margin: 0 0 4px 0; font-size: 24px; }}
    .sub {{ margin: 0 0 16px 0; color: #555; font-size: 13px; }}
    table {{ border-collapse: collapse; width: 100%; margin-bottom: 16px; font-size: 12px; }}
    th, td {{ border: 1px solid #888; padding: 6px; }}
    th {{ background: #efefef; }}
  </style>
</head>
<body>
  <h1>Resumo Diário de Risco e Validade</h1>
  <p class="sub">Referência: {loja_ref} | Gerado em {data_hora}</p>
  <table>
    <thead>
      <tr>
        <th>Loja</th><th>Total</th><th>Vencidos</th><th>Até 3 dias</th><th>Até 7 dias</th><th>Até 15 dias</th><th>Até 30 dias</th><th>Em alerta</th>
      </tr>
    </thead>
    <tbody>{tabela}</tbody>
  </table>
  <h2>Itens mais críticos</h2>
  <table>
    <thead><tr><th>Loja</th><th>Código</th><th>Produto</th><th>Lote</th><th>Dias</th></tr></thead>
    <tbody>{crit_tbl}</tbody>
  </table>
</body>
</html>"""


def dados_resumo_diario(loja=None):
    alvo = _resolver_loja_alvo(loja)
    if alvo == "GERAL" and _pode_ver_todas_lojas():
        lojas_alvo = listar_lojas()
    else:
        lojas_alvo = [alvo]

    linhas = _linhas_status(lojas_alvo)
    criticos = []
    for loja_nome in lojas_alvo:
        for p in listar_prioridade(loja=loja_nome, limite=20):
            cp = dict(p)
            cp["loja"] = loja_nome
            criticos.append(cp)
    criticos.sort(key=lambda x: int(x.get("dias", 0)))
    return {
        "loja_ref": alvo,
        "linhas": linhas,
        "criticos": criticos,
        "gerado_em": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
    }


def gerar_resumo_diario(loja=None, data_ref=None, sobrescrever=True):
    data_tag = _txt(data_ref) or datetime.now().strftime("%Y%m%d")
    info = dados_resumo_diario(loja=loja)
    destino = _arquivo_resumo(info["loja_ref"], data_tag)
    if os.path.exists(destino) and not sobrescrever:
        return destino

    html = _html_resumo(
        info["loja_ref"],
        info["gerado_em"],
        info["linhas"],
        info["criticos"],
    )
    with open(destino, "w", encoding="utf-8") as f:
        f.write(html)
    return destino


def gerar_resumo_diario_auto(loja=None):
    data_tag = datetime.now().strftime("%Y%m%d")
    return gerar_resumo_diario(loja=loja, data_ref=data_tag, sobrescrever=False)


def ultimo_resumo_diario(loja=None):
    data_tag = datetime.now().strftime("%Y%m%d")
    info = dados_resumo_diario(loja=loja)
    path = _arquivo_resumo(info["loja_ref"], data_tag)
    return path if os.path.exists(path) else ""
