from datetime import datetime
from tkinter import filedialog, messagebox

from core.services.reporting import base as _base
from core.services.reporting import excel as _excel
from core.services.reporting import pdf as _pdf
from core.branding import get_app_name, get_company_name, get_logo_path
from core import session
from core.permissoes import pode, pode_relatorios_sensiveis


def _bloquear_sem_permissao_relatorios():
    perfil = str(session.PERFIL_LOGADO or "").strip().lower()

    # Permite uso por testes/rotinas internas sem sessao autenticada.
    if not perfil:
        return False

    if not pode(perfil, "relatorios"):
        messagebox.showwarning(
            "Acesso negado",
            "Perfil sem permissão para gerar relatórios.",
        )
        return True

    return False


def _bloquear_sem_permissao_relatorios_sensiveis():
    perfil = str(session.PERFIL_LOGADO or "").strip().lower()

    # Permite uso por testes/rotinas internas sem sessao autenticada.
    if not perfil:
        return False

    if not pode_relatorios_sensiveis(perfil):
        messagebox.showwarning(
            "Acesso negado",
            "Somente gerente e admin podem gerar relatórios de funcionários e perdas.",
        )
        return True

    return False


def _detalhes_lojas():
    return _base.detalhes_lojas()


def _produtos_contexto_relatorio():
    return _base.produtos_contexto_relatorio()


def _funcionarios_contexto_relatorio():
    return _base.funcionarios_contexto_relatorio()


def _perdas_contexto_relatorio(data_inicio=None, data_fim=None):
    return _base.perdas_contexto_relatorio(data_inicio=data_inicio, data_fim=data_fim)


def _agrupar_por_loja(produtos):
    return _base.agrupar_por_loja(produtos)


def _validar_arquivo_produtos(produtos=None):
    return _base.validar_arquivo_produtos(produtos=produtos, messagebox=messagebox)


def _validar_arquivo_funcionarios(funcs=None):
    return _base.validar_arquivo_funcionarios(funcs=funcs, messagebox=messagebox)


def _validar_arquivo_perdas(perdas=None):
    return _base.validar_arquivo_perdas(perdas=perdas, messagebox=messagebox)


def _linhas_tabela(produtos):
    return _base.linhas_tabela(produtos)


def _linhas_tabela_funcionarios(funcs):
    return _base.linhas_tabela_funcionarios(funcs)


def _linhas_tabela_perdas(itens):
    return _base.linhas_tabela_perdas(itens)


def _titulo_relatorio():
    return _base.titulo_relatorio()


def _titulo_relatorio_funcionarios():
    return _base.titulo_relatorio_funcionarios()


def _titulo_relatorio_perdas(data_inicio=None, data_fim=None):
    return _base.titulo_relatorio_perdas(data_inicio=data_inicio, data_fim=data_fim)


def _sheet_nome(nome):
    return _base.sheet_nome(nome)


def gerar_pdf():
    if _bloquear_sem_permissao_relatorios():
        return

    produtos = _produtos_contexto_relatorio()
    if not _validar_arquivo_produtos(produtos):
        return

    try:
        _pdf.verificar_dependencia_reportlab()
    except ModuleNotFoundError:
        messagebox.showerror(
            "Dependência ausente",
            "Biblioteca 'reportlab' não encontrada.\nInstale para gerar PDF.",
        )
        return

    destino = filedialog.asksaveasfilename(
        initialfile="relatorio.pdf",
        defaultextension=".pdf",
    )
    if not destino:
        return

    _pdf.gerar_pdf_produtos(
        destino=destino,
        produtos=produtos,
        meta_lojas=_detalhes_lojas(),
        titulo=_titulo_relatorio(),
        subtitulo=f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        logo_path=get_logo_path(),
        app_name=get_app_name(),
        company_name=get_company_name(),
    )
    messagebox.showinfo("OK", "PDF gerado!")


def exportar_excel():
    if _bloquear_sem_permissao_relatorios():
        return

    produtos = _produtos_contexto_relatorio()
    if not _validar_arquivo_produtos(produtos):
        return

    try:
        _excel.verificar_dependencia_openpyxl()
    except ModuleNotFoundError:
        messagebox.showerror(
            "Dependência ausente",
            "Biblioteca 'openpyxl' não encontrada.\nInstale para exportar Excel.",
        )
        return

    destino = filedialog.asksaveasfilename(defaultextension=".xlsx")
    if not destino:
        return

    _excel.exportar_excel_produtos(
        destino=destino,
        produtos=produtos,
        meta_lojas=_detalhes_lojas(),
        app_name=get_app_name(),
        company_name=get_company_name(),
    )
    messagebox.showinfo("OK", "Excel gerado!")


def gerar_pdf_funcionarios():
    if _bloquear_sem_permissao_relatorios():
        return
    if _bloquear_sem_permissao_relatorios_sensiveis():
        return

    funcs = _funcionarios_contexto_relatorio()
    if not _validar_arquivo_funcionarios(funcs):
        return

    try:
        _pdf.verificar_dependencia_reportlab()
    except ModuleNotFoundError:
        messagebox.showerror(
            "Dependência ausente",
            "Biblioteca 'reportlab' não encontrada.\nInstale para gerar PDF.",
        )
        return

    destino = filedialog.asksaveasfilename(
        initialfile="relatorio_funcionarios.pdf",
        defaultextension=".pdf",
    )
    if not destino:
        return

    _pdf.gerar_pdf_funcionarios(
        destino=destino,
        funcs=funcs,
        meta_lojas=_detalhes_lojas(),
        titulo=_titulo_relatorio_funcionarios(),
        subtitulo=f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        logo_path=get_logo_path(),
        app_name=get_app_name(),
        company_name=get_company_name(),
    )
    messagebox.showinfo("OK", "PDF de funcionários gerado!")


def exportar_excel_funcionarios():
    if _bloquear_sem_permissao_relatorios():
        return
    if _bloquear_sem_permissao_relatorios_sensiveis():
        return

    funcs = _funcionarios_contexto_relatorio()
    if not _validar_arquivo_funcionarios(funcs):
        return

    try:
        _excel.verificar_dependencia_openpyxl()
    except ModuleNotFoundError:
        messagebox.showerror(
            "Dependência ausente",
            "Biblioteca 'openpyxl' não encontrada.\nInstale para exportar Excel.",
        )
        return

    destino = filedialog.asksaveasfilename(
        initialfile="relatorio_funcionarios.xlsx",
        defaultextension=".xlsx",
    )
    if not destino:
        return

    _excel.exportar_excel_funcionarios(
        destino=destino,
        funcs=funcs,
        meta_lojas=_detalhes_lojas(),
        app_name=get_app_name(),
        company_name=get_company_name(),
    )
    messagebox.showinfo("OK", "Excel de funcionários gerado!")


def gerar_pdf_perdas(data_inicio=None, data_fim=None):
    if _bloquear_sem_permissao_relatorios():
        return
    if _bloquear_sem_permissao_relatorios_sensiveis():
        return

    perdas = _perdas_contexto_relatorio(data_inicio=data_inicio, data_fim=data_fim)
    if not _validar_arquivo_perdas(perdas):
        return

    try:
        _pdf.verificar_dependencia_reportlab()
    except ModuleNotFoundError:
        messagebox.showerror(
            "Dependência ausente",
            "Biblioteca 'reportlab' não encontrada.\nInstale para gerar PDF.",
        )
        return

    destino = filedialog.asksaveasfilename(
        initialfile="relatorio_perdas.pdf",
        defaultextension=".pdf",
    )
    if not destino:
        return

    _pdf.gerar_pdf_perdas(
        destino=destino,
        perdas=perdas,
        meta_lojas=_detalhes_lojas(),
        titulo=_titulo_relatorio_perdas(data_inicio=data_inicio, data_fim=data_fim),
        subtitulo=f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        logo_path=get_logo_path(),
        app_name=get_app_name(),
        company_name=get_company_name(),
    )
    messagebox.showinfo("OK", "PDF de perdas gerado!")


def exportar_excel_perdas(data_inicio=None, data_fim=None):
    if _bloquear_sem_permissao_relatorios():
        return
    if _bloquear_sem_permissao_relatorios_sensiveis():
        return

    perdas = _perdas_contexto_relatorio(data_inicio=data_inicio, data_fim=data_fim)
    if not _validar_arquivo_perdas(perdas):
        return

    try:
        _excel.verificar_dependencia_openpyxl()
    except ModuleNotFoundError:
        messagebox.showerror(
            "Dependência ausente",
            "Biblioteca 'openpyxl' não encontrada.\nInstale para exportar Excel.",
        )
        return

    destino = filedialog.asksaveasfilename(
        initialfile="relatorio_perdas.xlsx",
        defaultextension=".xlsx",
    )
    if not destino:
        return

    _excel.exportar_excel_perdas(
        destino=destino,
        perdas=perdas,
        meta_lojas=_detalhes_lojas(),
        data_inicio=data_inicio,
        data_fim=data_fim,
        app_name=get_app_name(),
        company_name=get_company_name(),
    )
    messagebox.showinfo("OK", "Excel de perdas gerado!")


def gerar_pdf_geral():
    messagebox.showinfo("Info", "Em construção")


def gerar_ranking_lojas():
    messagebox.showinfo("Info", "Em construção")


def gerar_alerta_diario_auto(loja=None):
    if _bloquear_sem_permissao_relatorios():
        return ""
    from core.alerta_diario import gerar_resumo_diario_auto

    try:
        return gerar_resumo_diario_auto(loja=loja)
    except Exception:
        return ""


def gerar_alerta_diario_hoje(loja=None):
    if _bloquear_sem_permissao_relatorios():
        return ""
    from core.alerta_diario import gerar_resumo_diario

    try:
        return gerar_resumo_diario(loja=loja, sobrescrever=True)
    except Exception:
        return ""


def dados_alerta_diario(loja=None):
    if _bloquear_sem_permissao_relatorios():
        return {}
    from core.alerta_diario import dados_resumo_diario

    try:
        return dados_resumo_diario(loja=loja)
    except Exception:
        return {}
