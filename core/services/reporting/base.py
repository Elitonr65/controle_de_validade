from core import session
from core.appdata import get_loja_padrao
from core.funcionarios import listar_funcionarios
from core.lojas import listar_lojas, listar_lojas_detalhes
from core.perdas import listar_perdas
from core.produtos import listar_produtos, texto_status


def detalhes_lojas():
    return {d["nome"]: d for d in listar_lojas_detalhes()}


def produtos_contexto_relatorio():
    alvo = session.LOJA_ATUAL or get_loja_padrao()
    return listar_produtos(alvo)


def funcionarios_contexto_relatorio():
    alvo = session.LOJA_ATUAL or get_loja_padrao()
    if alvo == "GERAL":
        todos = []
        for loja in listar_lojas():
            todos.extend(listar_funcionarios(loja))
        return todos
    return listar_funcionarios(alvo)


def perdas_contexto_relatorio(data_inicio=None, data_fim=None):
    alvo = session.LOJA_ATUAL or get_loja_padrao()
    return listar_perdas(
        loja=alvo,
        data_inicio=data_inicio,
        data_fim=data_fim,
        incluir_venda=False,
    )


def agrupar_por_loja(itens):
    grupos = {}
    for item in itens:
        loja = str(item.get("loja") or session.LOJA_ATUAL or get_loja_padrao())
        grupos.setdefault(loja, []).append(item)
    return {k: grupos[k] for k in sorted(grupos.keys())}


def validar_arquivo_produtos(produtos=None, messagebox=None):
    itens = produtos if produtos is not None else produtos_contexto_relatorio()
    if not itens:
        if messagebox:
            messagebox.showwarning("Aviso", "Nenhum produto cadastrado para a loja selecionada.")
        return False
    return True


def validar_arquivo_funcionarios(funcs=None, messagebox=None):
    itens = funcs if funcs is not None else funcionarios_contexto_relatorio()
    if not itens:
        if messagebox:
            messagebox.showwarning("Aviso", "Nenhum funcionário cadastrado para a loja selecionada.")
        return False
    return True


def validar_arquivo_perdas(perdas=None, messagebox=None):
    itens = perdas if perdas is not None else perdas_contexto_relatorio()
    if not itens:
        if messagebox:
            messagebox.showwarning("Aviso", "Nenhuma perda registrada no período/loja selecionados.")
        return False
    return True


def linhas_tabela(produtos):
    # Mantém simples para o foco de validade/risco: sem custo/valor.
    linhas = [[
        "Código",
        "Código de Barras",
        "Descrição",
        "Lote",
        "Qtd",
        "Chegada",
        "Validade",
        "Status",
    ]]

    for p in produtos:
        status_txt = ""
        try:
            dias = int(p.get("dias")) if p.get("dias") is not None else None
        except Exception:
            dias = None
        faixa = str(p.get("faixa") or "").strip()
        if dias is not None and faixa:
            status_txt = texto_status(dias, faixa)
        else:
            status_txt = str(p.get("status") or "").strip()

        linhas.append(
            [
                p.get("codigo", ""),
                p.get("barras", ""),
                p.get("descricao", ""),
                p.get("lote", ""),
                p.get("qtd", ""),
                p.get("chegada") or p.get("cadastro") or "",
                p.get("validade", ""),
                status_txt,
            ]
        )
    return linhas


def linhas_tabela_funcionarios(funcs):
    linhas = [[
        "ID",
        "Nome",
        "Cargo",
        "Telefone",
        "CPF",
        "Admissão",
        "Status",
        "Loja",
    ]]

    for f in funcs:
        linhas.append(
            [
                f["id"],
                f["nome"],
                f["cargo"],
                f["telefone"],
                f["cpf"],
                f["admissao"],
                f["status"],
                f.get("loja", ""),
            ]
        )
    return linhas


def linhas_tabela_perdas(itens):
    linhas = [[
        "Data/Hora",
        "Código",
        "Descrição",
        "Lote",
        "Qtd",
        "Motivo",
        "Valor Unitário",
        "Valor Total",
        "Observação",
        "Usuário",
        "Loja",
    ]]

    for it in itens:
        linhas.append(
            [
                it.get("data_hora", ""),
                it.get("codigo", ""),
                it.get("descricao", ""),
                it.get("lote", ""),
                it.get("qtd", ""),
                it.get("motivo", ""),
                f"{float(it.get('valor_unitario', 0.0)):.2f}",
                f"{float(it.get('valor_total', 0.0)):.2f}",
                it.get("observacao", ""),
                it.get("usuario", ""),
                it.get("loja", ""),
            ]
        )
    return linhas


def titulo_relatorio():
    loja = session.LOJA_ATUAL or get_loja_padrao()
    modo = "GERAL" if loja == "GERAL" else "POR LOJA"
    return f"Relatório de Produtos - {modo}"


def titulo_relatorio_funcionarios():
    loja = session.LOJA_ATUAL or get_loja_padrao()
    modo = "GERAL" if loja == "GERAL" else "POR LOJA"
    return f"Relatório de Funcionários - {modo}"


def titulo_relatorio_perdas(data_inicio=None, data_fim=None):
    loja = session.LOJA_ATUAL or get_loja_padrao()
    modo = "GERAL" if loja == "GERAL" else "POR LOJA"
    ini = str(data_inicio or "").strip() or "--"
    fim = str(data_fim or "").strip() or "--"
    return f"Relatório de Perdas - {modo} | Período: {ini} a {fim}"


def sheet_nome(nome):
    inval = "[]:*?/\\"
    txt = str(nome or "Loja").strip()
    for ch in inval:
        txt = txt.replace(ch, "-")
    if not txt:
        txt = "Loja"
    return txt[:31]
