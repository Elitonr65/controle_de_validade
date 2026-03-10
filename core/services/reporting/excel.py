from datetime import datetime

from . import base
from core.perdas import resumo_perdas


def _novo_workbook():
    from openpyxl import Workbook

    return Workbook()


def verificar_dependencia_openpyxl():
    from openpyxl import Workbook  # noqa: F401


def _preencher_planilha(ws, loja_nome, detalhes, produtos, app_name="Notile Control", company_name="Notile Control"):
    ws.append(["Relatorio", f"{company_name} | Plataforma {app_name}"])
    ws.append(["Loja", loja_nome])
    ws.append(["Endereco", detalhes.get("endereco") or "-"])
    ws.append(["Cidade", detalhes.get("cidade") or "-"])
    ws.append(["Telefone", detalhes.get("telefone") or "-"])
    ws.append(["CNPJ", detalhes.get("cnpj") or "-"])
    ws.append(["Gerado em", datetime.now().strftime("%d/%m/%Y %H:%M")])
    ws.append([])
    for linha in base.linhas_tabela(produtos):
        ws.append(linha)


def _preencher_planilha_funcionarios(
    ws,
    loja_nome,
    detalhes,
    funcs,
    app_name="Notile Control",
    company_name="Notile Control",
):
    ws.append(["Relatorio", f"Funcionarios - {company_name} | Plataforma {app_name}"])
    ws.append(["Loja", loja_nome])
    ws.append(["Endereco", detalhes.get("endereco") or "-"])
    ws.append(["Cidade", detalhes.get("cidade") or "-"])
    ws.append(["Telefone", detalhes.get("telefone") or "-"])
    ws.append(["CNPJ", detalhes.get("cnpj") or "-"])
    ws.append(["Gerado em", datetime.now().strftime("%d/%m/%Y %H:%M")])
    ws.append([])
    for linha in base.linhas_tabela_funcionarios(funcs):
        ws.append(linha)


def _preencher_planilha_perdas(
    ws,
    loja_nome,
    detalhes,
    itens,
    data_inicio=None,
    data_fim=None,
    app_name="Notile Control",
    company_name="Notile Control",
):
    ws.append(["Relatorio", f"Perdas - {company_name} | Plataforma {app_name}"])
    ws.append(["Loja", loja_nome])
    ws.append(["Endereco", detalhes.get("endereco") or "-"])
    ws.append(["Cidade", detalhes.get("cidade") or "-"])
    ws.append(["Telefone", detalhes.get("telefone") or "-"])
    ws.append(["CNPJ", detalhes.get("cnpj") or "-"])
    ws.append(["Período Início", str(data_inicio or "-")])
    ws.append(["Período Fim", str(data_fim or "-")])
    ws.append(["Gerado em", datetime.now().strftime("%d/%m/%Y %H:%M")])
    ws.append([])

    resumo = resumo_perdas(itens)
    ws.append(["Eventos", resumo["eventos"]])
    ws.append(["Qtd Total", resumo["qtd_total"]])
    ws.append(["Valor Total (R$)", f"{float(resumo['valor_total']):.2f}"])
    ws.append(["Qtd Motivo Perda", resumo["perda"]])
    ws.append(["Qtd Motivo Vencido", resumo["vencido"]])
    ws.append(["Qtd Motivo Avaria", resumo["avaria"]])
    ws.append([])

    for linha in base.linhas_tabela_perdas(itens):
        ws.append(linha)


def exportar_excel_produtos(destino, produtos, meta_lojas, app_name="Notile Control", company_name="Notile Control"):
    wb = _novo_workbook()
    grupos = base.agrupar_por_loja(produtos)

    ws_padrao = wb.active
    wb.remove(ws_padrao)

    for loja_nome in grupos.keys():
        ws = wb.create_sheet(title=base.sheet_nome(loja_nome))
        detalhes = meta_lojas.get(loja_nome, {"endereco": "", "cidade": "", "telefone": "", "cnpj": ""})
        _preencher_planilha(
            ws,
            loja_nome,
            detalhes,
            grupos[loja_nome],
            app_name=app_name,
            company_name=company_name,
        )

    wb.save(destino)


def exportar_excel_funcionarios(destino, funcs, meta_lojas, app_name="Notile Control", company_name="Notile Control"):
    wb = _novo_workbook()
    grupos = base.agrupar_por_loja(funcs)

    ws_padrao = wb.active
    wb.remove(ws_padrao)

    for loja_nome in grupos.keys():
        ws = wb.create_sheet(title=base.sheet_nome(loja_nome))
        detalhes = meta_lojas.get(loja_nome, {"endereco": "", "cidade": "", "telefone": "", "cnpj": ""})
        _preencher_planilha_funcionarios(
            ws,
            loja_nome,
            detalhes,
            grupos[loja_nome],
            app_name=app_name,
            company_name=company_name,
        )

    wb.save(destino)


def exportar_excel_perdas(
    destino,
    perdas,
    meta_lojas,
    data_inicio=None,
    data_fim=None,
    app_name="Notile Control",
    company_name="Notile Control",
):
    wb = _novo_workbook()
    grupos = base.agrupar_por_loja(perdas)

    ws_padrao = wb.active
    wb.remove(ws_padrao)

    for loja_nome in grupos.keys():
        ws = wb.create_sheet(title=base.sheet_nome(loja_nome))
        detalhes = meta_lojas.get(loja_nome, {"endereco": "", "cidade": "", "telefone": "", "cnpj": ""})
        _preencher_planilha_perdas(
            ws,
            loja_nome,
            detalhes,
            grupos[loja_nome],
            data_inicio=data_inicio,
            data_fim=data_fim,
            app_name=app_name,
            company_name=company_name,
        )

    wb.save(destino)
