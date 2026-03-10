# ui/dashboard.py

import importlib
import os
import time
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, ttk

from core.config import *
from core import session
from core.alertas import parar_monitoramento
from core.branding import get_branding, get_window_title
from core.dashboard import calcular_dashboard_detalhado
from core.router import abrir_login
from core.permissoes import pode, pode_painel_master
from core.produtos import listar_movimentacoes, listar_produtos, listar_produtos_geral
from core.plano_acao import listar_planos
from core.solicitacoes_baixa import listar_solicitacoes
from core.lojas import listar_lojas
from ui.senha import trocar_senha
from ui.win98 import (
    botao,
    painel,
    aplicar_estilo_ttk,
    centralizar_janela,
    maximizar_janela,
    aplicar_icone_janela,
    renderizar_preview_imagem,
)

lbls = {}
canvas = None
lista_critica = None
lista_plano_acao = None
lista_produtos_catalogo = None
lista_top_criticos = None
lista_planos_pendentes = None
lista_movimentacoes = None
lista_rank = {}
prioridade_meta = {}
produtos_meta = {}
atualizar_preview_prioridade = None
atualizar_preview_produtos = None
pisca = False
lbl_sino = None
LOJA_FILTRO_DASH = "GERAL"
janela_notifs = None
lista_notifs = None
notificacoes_cache = []
_notificacoes_ts = 0.0
lbl_atualizado_dash = None
lbl_resumo_dash = None
lbl_status_pend = None
lbl_status_alertas = None
lbl_status_atual = None
lbl_resumo_baixas = None
lbl_resumo_perdas = None
lbl_resumo_entradas = None
lbl_filtro_dash = None
FILTRO_FAIXA_DASH = "Todos"


def _dias_texto(valor):
    try:
        dias = abs(int(valor))
    except Exception:
        dias = 0
    return f"{dias} dia" if dias == 1 else f"{dias} dias"


def _texto_urgencia(item):
    faixa = str(item.get("faixa") or "").strip().lower()
    try:
        dias = int(item.get("dias", 0))
    except Exception:
        dias = 0

    if abs(dias) > 3650:
        return "Verificar validade (data inconsistente)"

    if faixa == "vencido" or dias < 0:
        return f"Vencido ha {_dias_texto(dias)}"
    if dias == 0:
        return "Vence hoje"
    if faixa == "7":
        return f"Vence em {_dias_texto(dias)} (faixa até 7 dias)"
    if faixa == "15":
        return f"Vence em {_dias_texto(dias)} (faixa até 15 dias)"
    if faixa == "30":
        return f"Vence em {_dias_texto(dias)} (faixa até 30 dias)"
    return f"Vence em {_dias_texto(dias)}"


def _texto_situacao(item):
    status = str(item.get("status") or "").strip().lower()
    try:
        dias = int(item.get("dias", 0))
    except Exception:
        dias = 0

    if status in ("alerta", "vencido"):
        return _texto_urgencia(item)
    if dias == 0:
        return "Vence hoje"
    if dias < 0:
        return f"Vencido ha {_dias_texto(dias)}"
    return f"Valido por mais {_dias_texto(dias)}"


def _qtd_int(valor):
    txt = str(valor or "").strip()
    return int(txt) if txt.isdigit() else None


def _encurtar_texto(texto, max_len=18):
    txt = str(texto or "").strip()
    if len(txt) <= max_len:
        return txt
    return txt[: max_len - 3].rstrip() + "..."


def _acao_recomendada(item):
    faixa = str(item.get("faixa") or "").strip().lower()
    qtd = _qtd_int(item.get("qtd"))

    if faixa == "vencido":
        return ("Retirar da gôndola e registrar baixa (vencido).", "Hoje")

    if faixa == "7":
        if qtd is not None and qtd >= 20:
            return ("Criar promoção e destaque de exposição para giro rápido.", "Hoje")
        if qtd is not None and qtd >= 5:
            return ("Promoção-relâmpago e reposicionamento (ponta de gôndola/ilha).", "0-1 dia")
        return ("Acompanhar diariamente e planejar ação de giro.", "Hoje")

    if faixa == "15":
        return ("Planejar ação preventiva (promoção leve) e acompanhar.", "Até 7 dias")

    if faixa == "30":
        return ("Campanha preventiva e monitoramento semanal.", "Até 15 dias")

    return ("Sem ação necessária.", "-")


def _detalhe_catalogo_por_valores(vals):
    if not vals:
        return ""
    codigo = vals[0] if len(vals) > 0 else "-"
    barras = vals[2] if len(vals) > 2 else "-"
    lote = vals[3] if len(vals) > 3 else "-"
    qtd = vals[4] if len(vals) > 4 else "-"
    chegada = vals[5] if len(vals) > 5 else "-"
    validade = vals[6] if len(vals) > 6 else "-"
    return (
        f"Código: {codigo}\n"
        f"Barras: {barras}\n"
        f"Lote: {lote}\n"
        f"Chegada: {chegada} | Validade: {validade}\n"
        f"Estoque: {qtd}"
    )


def abrir_sistema():
    branding = get_branding()
    titulo_app = get_window_title()
    titulo_barra = branding.get("app_name", APP_NOME)
    empresa = str(branding.get("company_name") or "").strip()
    if empresa and empresa.lower() != str(titulo_barra).strip().lower():
        combinado = f"{titulo_barra} - {empresa}"
        if len(combinado) <= 36:
            titulo_barra = combinado

    app = tk.Toplevel()
    app.title(titulo_app)
    app.geometry("1220x760")
    app.configure(bg=COR_BG)
    app.protocol("WM_DELETE_WINDOW", lambda: sair(app))
    aplicar_estilo_ttk(app)
    centralizar_janela(app, 1220, 760)
    maximizar_janela(app)

    aplicar_icone_janela(app)

    root = tk.Frame(app, bg=COR_BG)
    root.pack(fill="both", expand=True, padx=8, pady=8)

    sidebar = painel(root, bg=COR_MENU, width=210)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)

    content = tk.Frame(root, bg=COR_BG)
    content.pack(side="right", fill="both", expand=True, padx=(8, 0))

    secao_atual = {"nome": "home"}

    def recarregar_tela(_event=None):
        try:
            trocar(secao_atual["nome"], force_reload=True)
        except Exception:
            pass

    def _abrir_pagina(modulo, funcao, force_reload=False, recarregar=None):
        if force_reload and recarregar:
            for nome_mod in recarregar:
                try:
                    mod_extra = importlib.import_module(nome_mod)
                    importlib.reload(mod_extra)
                except Exception:
                    # Em modo recarga, falha de um modulo auxiliar nao deve
                    # impedir a abertura da tela principal.
                    pass

        mod = importlib.import_module(modulo)
        if force_reload:
            mod = importlib.reload(mod)
        return getattr(mod, funcao)

    def trocar(nome, force_reload=False, subtab=None):
        for w in content.winfo_children():
            w.destroy()

        try:
            if nome == "home" and not pode(session.PERFIL_LOGADO, "dashboard"):
                raise PermissionError("Perfil sem acesso ao dashboard.")

            if nome == "produtos" and not pode(session.PERFIL_LOGADO, "produtos"):
                raise PermissionError("Perfil sem acesso a produtos.")

            if nome == "relatorios" and not pode(session.PERFIL_LOGADO, "relatorios"):
                raise PermissionError("Perfil sem acesso a relatórios.")

            if nome == "admin" and not pode_painel_master(session.PERFIL_LOGADO):
                raise PermissionError("Somente administrador e gerente podem acessar este painel.")

            secao_atual["nome"] = nome

            if nome == "home":
                if force_reload:
                    try:
                        mod_dash = importlib.reload(importlib.import_module("core.dashboard"))
                        globals()["calcular_dashboard_detalhado"] = getattr(
                            mod_dash,
                            "calcular_dashboard_detalhado",
                        )
                    except Exception:
                        pass

                    try:
                        mod_prod = importlib.reload(importlib.import_module("core.produtos"))
                        globals()["listar_produtos"] = getattr(mod_prod, "listar_produtos")
                        globals()["listar_produtos_geral"] = getattr(mod_prod, "listar_produtos_geral")
                    except Exception:
                        pass

                dashboard(content, abrir_secao=trocar)
            elif nome == "produtos":
                tela_produtos = _abrir_pagina(
                    "ui.pages.page_produtos",
                    "tela_produtos",
                    force_reload=force_reload,
                    recarregar=[
                        "core.produtos",
                    ],
                )
                tela_produtos(content)
            elif nome == "relatorios":
                tela_relatorios = _abrir_pagina(
                    "ui.pages.page_relatorios",
                    "tela_relatorios",
                    force_reload=force_reload,
                    recarregar=[
                        "core.relatorios",
                        "core.dashboard",
                        "core.perdas",
                    ],
                )
                tela_relatorios(content)
            elif nome == "admin":
                tela_admin = _abrir_pagina(
                    "ui.pages.page_admin",
                    "tela_admin",
                    force_reload=force_reload,
                    recarregar=[
                        "core.lojas",
                        "core.users",
                        "core.funcionarios",
                        "core.penalidades",
                        "core.auditoria",
                        "core.backup",
                        "core.monitor",
                    ],
                )
                tela_admin(content, aba_inicial=subtab)
            elif nome == "sobre":
                tela_sobre = _abrir_pagina(
                    "ui.pages.page_sobre",
                    "tela_sobre",
                    force_reload=force_reload,
                    recarregar=[
                        "core.branding",
                        "core.config",
                    ],
                )
                tela_sobre(content)
            elif nome == "help":
                tela_help = _abrir_pagina(
                    "ui.pages.page_help",
                    "tela_help",
                    force_reload=force_reload,
                    recarregar=[
                        "core.permissoes",
                    ],
                )
                tela_help(content, abrir_secao=lambda destino, sub=None: trocar(destino, subtab=sub))
        except Exception as e:
            messagebox.showerror(
                "Erro",
                f"Falha ao abrir a seção '{nome}'.\n\nDetalhes: {e}",
            )

    tk.Label(
        sidebar,
        text=branding.get("app_name", APP_NOME),
        fg=COR_TXT,
        bg=COR_MENU,
        font=("MS Sans Serif", 11, "bold"),
    ).pack(pady=(10, 2))

    empresa = str(branding.get("company_name") or "").strip()
    if empresa and empresa.lower() != str(branding.get("app_name", "")).strip().lower():
        tk.Label(
            sidebar,
            text=empresa,
            fg=COR_SUBTXT,
            bg=COR_MENU,
            font=("MS Sans Serif", 8),
            wraplength=180,
            justify="center",
        ).pack(pady=(0, 6))
    else:
        tk.Frame(sidebar, bg=COR_MENU, height=4).pack()

    tk.Frame(sidebar, bg=COR_BORDA, height=2).pack(fill="x", padx=6, pady=(0, 6))

    def item_menu(txt, cmd):
        botao(
            sidebar,
            txt,
            cmd,
            anchor="w",
            width=24,
        ).pack(fill="x", padx=6, pady=2)

    item_menu("Dashboard", lambda: trocar("home"))
    item_menu("Produtos", lambda: trocar("produtos"))

    if pode(session.PERFIL_LOGADO, "relatorios"):
        item_menu("Relatórios", lambda: trocar("relatorios"))

    if pode_painel_master(session.PERFIL_LOGADO):
        item_menu("Painel Master", lambda: trocar("admin"))

    def abrir_trocar_senha():
        if not str(session.USUARIO_LOGADO or "").strip():
            messagebox.showwarning("Aviso", "Nenhum usuÃ¡rio logado.")
            return
        trocar_senha()

    item_menu("Trocar Senha", abrir_trocar_senha)
    item_menu("Sobre", lambda: trocar("sobre"))
    item_menu("Help", lambda: trocar("help"))

    tk.Frame(sidebar, bg=COR_MENU).pack(expand=True, fill="both")
    item_menu("Recarregar Tela", recarregar_tela)
    item_menu("Sair", lambda: sair(app))

    # F5 pode variar conforme foco/teclado. Mantemos multiplos bindings.
    app.bind("<F5>", recarregar_tela)
    app.bind("<KeyPress-F5>", recarregar_tela)
    app.bind("<Control-r>", recarregar_tela)
    app.bind("<Control-R>", recarregar_tela)
    app.bind_all("<F5>", recarregar_tela, add="+")
    app.bind_all("<Control-r>", recarregar_tela, add="+")
    app.bind_all("<Control-R>", recarregar_tela, add="+")
    trocar("home")


def _produtos_contexto():
    loja_ctx = LOJA_FILTRO_DASH if session.PERFIL_LOGADO == "admin" else session.LOJA_ATUAL

    if loja_ctx == "GERAL":
        return listar_produtos_geral()
    return listar_produtos(loja_ctx)


def _notificacoes_contexto():
    loja_ctx = LOJA_FILTRO_DASH if session.PERFIL_LOGADO == "admin" else session.LOJA_ATUAL
    geral = loja_ctx == "GERAL"

    itens = [p for p in _produtos_contexto() if p["status"] in ("alerta", "vencido")]
    itens.sort(key=lambda p: p["dias"])

    saida = []
    for p in itens:
        prefixo = f"[{p['loja']}] " if geral else ""
        detalhe = _texto_urgencia(p)
        saida.append(f"{prefixo}{p['nome']} | Lote {p.get('lote', '-')} | {detalhe}")

    return saida


def _render_notificacoes():
    if not janela_notifs or not janela_notifs.winfo_exists() or not lista_notifs:
        return

    lista_notifs.delete(0, tk.END)

    if not notificacoes_cache:
        lista_notifs.insert(tk.END, "Sem notificacoes no momento.")
        return

    for n in notificacoes_cache:
        lista_notifs.insert(tk.END, n)


def _atualizar_notificacoes(force=False, intervalo=8.0):
    global notificacoes_cache, _notificacoes_ts
    agora = time.time()
    if force or (agora - _notificacoes_ts) >= intervalo:
        notificacoes_cache = _notificacoes_contexto()
        _notificacoes_ts = agora


def abrir_notificacoes():
    global janela_notifs, lista_notifs

    if janela_notifs and janela_notifs.winfo_exists():
        _atualizar_notificacoes(force=True)
        _render_notificacoes()
        janela_notifs.deiconify()
        janela_notifs.lift()
        janela_notifs.focus_force()
        return

    janela_notifs = tk.Toplevel()
    janela_notifs.title("Notificacoes")
    janela_notifs.geometry("660x420")
    janela_notifs.configure(bg=COR_BG)
    centralizar_janela(janela_notifs, 660, 420)
    aplicar_icone_janela(janela_notifs)

    frame = painel(janela_notifs, bg=COR_CARD, padx=10, pady=10)
    frame.pack(fill="both", expand=True, padx=10, pady=10)

    tk.Label(
        frame,
        text="Central de Notificacoes",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 11, "bold"),
    ).pack(anchor="w", pady=(0, 6))

    lista = tk.Listbox(
        frame,
        bg=COR_INPUT_BG,
        fg=COR_TXT,
        bd=2,
        relief="sunken",
        highlightthickness=1,
        highlightbackground=COR_BORDA,
        font=FONTE_PADRAO,
    )
    lista.pack(fill="both", expand=True)
    lista_notifs = lista

    def fechar():
        global janela_notifs, lista_notifs
        if janela_notifs and janela_notifs.winfo_exists():
            janela_notifs.destroy()
        janela_notifs = None
        lista_notifs = None

    btns = tk.Frame(frame, bg=COR_CARD)
    btns.pack(anchor="e", pady=(8, 0))
    botao(btns, "Fechar", fechar, width=12).pack(side="left")

    janela_notifs.protocol("WM_DELETE_WINDOW", fechar)
    _atualizar_notificacoes(force=True)
    _render_notificacoes()


def dashboard(parent, abrir_secao=None):
    global lbls, canvas, lista_critica, lista_plano_acao, lista_produtos_catalogo, lista_rank, lbl_sino, LOJA_FILTRO_DASH
    global prioridade_meta, produtos_meta, atualizar_preview_prioridade, atualizar_preview_produtos
    global lista_top_criticos, lista_planos_pendentes, lista_movimentacoes
    global lbl_atualizado_dash, lbl_resumo_dash
    global lbl_status_pend, lbl_status_alertas, lbl_status_atual
    global lbl_resumo_baixas, lbl_resumo_perdas, lbl_resumo_entradas
    branding = get_branding()
    titulo_app = get_window_title()
    titulo_barra = branding.get("app_name", APP_NOME)
    empresa = str(branding.get("company_name") or "").strip()
    if empresa and empresa.lower() != str(titulo_barra).strip().lower():
        combinado = f"{titulo_barra} - {empresa}"
        if len(combinado) <= 36:
            titulo_barra = combinado

    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True)

    def _navegar(destino, subtab=None):
        if callable(abrir_secao):
            try:
                abrir_secao(destino, subtab=subtab)
            except TypeError:
                abrir_secao(destino)

    barra = tk.Frame(frame, bg=COR_PRIMARY, bd=2, relief="raised")
    barra.pack(fill="x", pady=(0, 8))

    tk.Label(
        barra,
        text=titulo_barra,
        fg="#FFFFFF",
        bg=COR_PRIMARY,
        font=("MS Sans Serif", 10, "bold"),
    ).pack(side="left", padx=8, pady=4)

    if session.PERFIL_LOGADO == "admin":
        lojas = ["GERAL"] + listar_lojas()
        inicial = LOJA_FILTRO_DASH if LOJA_FILTRO_DASH in lojas else "GERAL"
        var = tk.StringVar(value=inicial)

        def trocar_loja(_):
            global LOJA_FILTRO_DASH
            LOJA_FILTRO_DASH = var.get()
            if LOJA_FILTRO_DASH != "GERAL":
                session.set_loja(LOJA_FILTRO_DASH)
            atualizar()

        menu = tk.OptionMenu(barra, var, *lojas, command=trocar_loja)
        menu.config(
            bg=COR_BTN,
            fg=COR_TXT,
            relief="raised",
            bd=2,
            font=FONTE_PADRAO,
            highlightthickness=1,
            highlightbackground=COR_BORDA,
            activebackground=COR_CARD,
            activeforeground=COR_TXT,
        )
        menu["menu"].config(bg=COR_BTN, fg=COR_TXT, font=FONTE_PADRAO)
        menu.pack(side="right", padx=6, pady=3)
        LOJA_FILTRO_DASH = inicial
        if inicial != "GERAL":
            session.set_loja(inicial)
    else:
        LOJA_FILTRO_DASH = session.LOJA_ATUAL

    lbl_sino = tk.Label(
        barra,
        text="Alertas: 0",
        fg="#FFFFFF",
        bg=COR_PRIMARY,
        font=("MS Sans Serif", 9, "bold"),
        cursor="hand2",
    )
    lbl_sino.pack(side="right", padx=8)
    lbl_sino.bind("<Button-1>", lambda _e: abrir_notificacoes())

    topo_kpis = tk.Frame(frame, bg=COR_BG)
    topo_kpis.pack(fill="x", pady=(0, 8))

    status_box = painel(topo_kpis, bg=COR_CARD, padx=8, pady=6, width=220, height=138)
    status_box.pack(side="left", padx=(0, 6))
    status_box.pack_propagate(False)

    tk.Label(
        status_box,
        text="Status rápido",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 9, "bold"),
    ).pack(anchor="w")

    lbl_status_pend = tk.Label(
        status_box,
        text="Pendências aprovação: 0",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
    )
    lbl_status_pend.pack(anchor="w", pady=(4, 0))

    lbl_status_alertas = tk.Label(
        status_box,
        text="Alertas ativos: 0",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
    )
    lbl_status_alertas.pack(anchor="w")

    lbl_status_atual = tk.Label(
        status_box,
        text="Atualizado: --:--:--",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
    )
    lbl_status_atual.pack(anchor="w")

    cards = tk.Frame(topo_kpis, bg=COR_BG)
    cards.pack(side="left", expand=True)

    linha1 = tk.Frame(cards, bg=COR_BG)
    linha1.pack(anchor="center", pady=(0, 2))
    linha2 = tk.Frame(cards, bg=COR_BG)
    linha2.pack(anchor="center", pady=(0, 2))

    resumo_box_top = painel(topo_kpis, bg=COR_CARD, padx=8, pady=6, width=220, height=138)
    resumo_box_top.pack(side="right", padx=(6, 0))
    resumo_box_top.pack_propagate(False)

    tk.Label(
        resumo_box_top,
        text="Resumo do dia",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 9, "bold"),
    ).pack(anchor="w")

    lbl_resumo_baixas = tk.Label(
        resumo_box_top,
        text="Baixas hoje: 0",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
    )
    lbl_resumo_baixas.pack(anchor="w", pady=(4, 0))

    lbl_resumo_perdas = tk.Label(
        resumo_box_top,
        text="Perdas/vencidos: 0",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
    )
    lbl_resumo_perdas.pack(anchor="w")

    lbl_resumo_entradas = tk.Label(
        resumo_box_top,
        text="Entradas hoje: 0",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
    )
    lbl_resumo_entradas.pack(anchor="w")

    def card(parent, nome, cor_valor=COR_TXT):
        f = painel(parent, bg=COR_CARD, width=134, height=72)
        f.pack(side="left", padx=6, pady=2)
        f.pack_propagate(False)

        tk.Label(
            f,
            text=nome,
            fg=COR_SUBTXT,
            bg=COR_CARD,
            font=("MS Sans Serif", 8, "bold"),
        ).pack(anchor="center", pady=(6, 0))

        tk.Frame(f, bg=COR_BORDA, height=1).pack(fill="x", padx=8, pady=(3, 6))

        lbl = tk.Label(
            f,
            text="0",
            fg=cor_valor,
            bg=COR_CARD,
            font=("MS Sans Serif", 13, "bold"),
        )
        if nome in ("Loja", "Usuário"):
            lbl.config(font=("MS Sans Serif", 8, "bold"), wraplength=120, justify="center")
        lbl.pack(anchor="center")
        lbls[nome] = lbl

    card(linha1, "Produtos")
    card(linha1, "Alertas", COR_WARNING)
    card(linha1, "Vencidos", COR_DANGER)
    card(linha1, "Até 3d", "#A00000")
    card(linha1, "Até 7d", "#CC3300")

    card(linha2, "Até 15d", COR_WARNING)
    card(linha2, "Até 30d", "#999900")
    card(linha2, "OK", COR_SUCCESS)
    card(linha2, "Loja")
    card(linha2, "Usuário")

    faixa_ops = painel(frame, padx=8, pady=6, bg=COR_CARD)
    faixa_ops.pack(fill="x", pady=(0, 8))

    lbl_atualizado_dash = tk.Label(
        faixa_ops,
        text="Última atualização: --:--:--",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    )
    lbl_atualizado_dash.pack(side="left", padx=(6, 10))

    botao(faixa_ops, "Atualizar Agora", lambda: atualizar(), width=14).pack(side="left", padx=(0, 8))
    botao(faixa_ops, "Registrar Baixa", lambda: _navegar("produtos"), width=14).pack(side="left", padx=(0, 6))
    if pode(session.PERFIL_LOGADO, "relatorios"):
        botao(faixa_ops, "Relatório", lambda: _navegar("relatorios"), width=12).pack(side="left", padx=(0, 8))

    tk.Label(
        faixa_ops,
        text="Filtro:",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).pack(side="left", padx=(6, 2))

    var_filtro = tk.StringVar(value=FILTRO_FAIXA_DASH)

    def _aplicar_filtro(_=None):
        global FILTRO_FAIXA_DASH
        FILTRO_FAIXA_DASH = var_filtro.get() or "Todos"
        if lbl_filtro_dash:
            lbl_filtro_dash.config(text=f"Filtro: {FILTRO_FAIXA_DASH}")
        atualizar()

    filtro_menu = ttk.Combobox(
        faixa_ops,
        textvariable=var_filtro,
        values=("Todos", "Vencidos", "Até 3d", "Até 7d", "Até 15d", "Até 30d"),
        state="readonly",
        width=10,
    )
    filtro_menu.pack(side="left", padx=(0, 8))
    filtro_menu.bind("<<ComboboxSelected>>", _aplicar_filtro)

    lbl_filtro_dash = tk.Label(
        faixa_ops,
        text=f"Filtro: {FILTRO_FAIXA_DASH}",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
    )
    lbl_filtro_dash.pack(side="left", padx=(6, 0))

    tk.Label(
        faixa_ops,
        text="Dica: use F5 para recarregar a tela.",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
    ).pack(side="right", padx=6)

    corpo = tk.Frame(frame, bg=COR_BG)
    corpo.pack(fill="both", expand=True)

    graf = painel(corpo, padx=12, pady=12, bg=COR_CARD, width=380)
    graf.pack(side="left", padx=(0, 6), fill="y")
    graf.pack_propagate(False)

    tk.Label(
        graf,
        text="Visao Geral",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 10, "bold"),
    ).pack(anchor="w")

    canvas_local = tk.Canvas(
        graf,
        width=340,
        height=235,
        bg=COR_INPUT_BG,
        highlightthickness=1,
        highlightbackground=COR_BORDA,
    )
    canvas_local.pack(pady=(10, 8))

    canvas = canvas_local

    resumo_box = tk.Frame(
        graf,
        bg=COR_INPUT_BG,
        bd=2,
        relief="sunken",
        highlightthickness=1,
        highlightbackground=COR_BORDA,
    )
    resumo_box.pack(fill="x", pady=(4, 0))

    lbl_resumo_dash = tk.Label(
        resumo_box,
        text="Resumo operacional: sem dados.",
        fg=COR_SUBTXT,
        bg=COR_INPUT_BG,
        justify="left",
        anchor="w",
        wraplength=340,
        font=("MS Sans Serif", 8),
    )
    lbl_resumo_dash.pack(fill="x", padx=6, pady=6)

    mini_tabs = ttk.Notebook(graf)
    mini_tabs.pack(fill="both", expand=True, pady=(8, 0))

    tab_crit = tk.Frame(mini_tabs, bg=COR_CARD)
    tab_planos = tk.Frame(mini_tabs, bg=COR_CARD)
    tab_mov = tk.Frame(mini_tabs, bg=COR_CARD)
    mini_tabs.add(tab_crit, text="Críticos")
    mini_tabs.add(tab_planos, text="Planos")
    mini_tabs.add(tab_mov, text="Movimentos")

    def _lista_tab(parent):
        box = tk.Frame(parent, bg=COR_CARD)
        box.pack(fill="both", expand=True, padx=6, pady=6)
        lista = tk.Listbox(
            box,
            bg=COR_INPUT_BG,
            fg=COR_TXT,
            font=("MS Sans Serif", 8),
            bd=2,
            relief="sunken",
        )
        scroll = ttk.Scrollbar(box, orient="vertical", command=lista.yview)
        lista.configure(yscrollcommand=scroll.set)
        lista.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        return lista

    lista_top_criticos = _lista_tab(tab_crit)
    lista_planos_pendentes = _lista_tab(tab_planos)
    lista_movimentacoes = _lista_tab(tab_mov)

    crit = painel_prioridade(corpo)
    lista_critica = crit["tabela"]
    lista_plano_acao = crit["tabela_plano"]
    lista_produtos_catalogo = crit["tabela_produtos"]
    atualizar_preview_prioridade = crit["atualizar_preview"]
    atualizar_preview_produtos = crit["atualizar_preview_produtos"]
    prioridade_meta = {}
    produtos_meta = {}

    def selecionar_prioridade(_event=None):
        if not lista_critica:
            return

        sel = lista_critica.selection()
        if not sel:
            if atualizar_preview_prioridade:
                atualizar_preview_prioridade("", nome="Sem item selecionado", detalhe="")
            return

        item = prioridade_meta.get(sel[0], {})
        if atualizar_preview_prioridade:
            atualizar_preview_prioridade(
                item.get("foto", ""),
                nome=item.get("nome", ""),
                detalhe=item.get("detalhe", ""),
            )

    lista_critica.bind("<<TreeviewSelect>>", selecionar_prioridade)

    def selecionar_produto_catalogo(_event=None):
        if not lista_produtos_catalogo:
            return

        sel = lista_produtos_catalogo.selection()
        if not sel:
            if atualizar_preview_produtos:
                atualizar_preview_produtos("", nome="Sem item selecionado", detalhe="")
            return

        item = produtos_meta.get(sel[0], {})
        detalhe = item.get("detalhe", "")
        if not detalhe:
            vals = lista_produtos_catalogo.item(sel[0]).get("values", [])
            detalhe = _detalhe_catalogo_por_valores(vals)
        if atualizar_preview_produtos:
            atualizar_preview_produtos(
                item.get("foto", ""),
                nome=item.get("nome", ""),
                detalhe=detalhe,
            )

    if lista_produtos_catalogo:
        lista_produtos_catalogo.bind("<<TreeviewSelect>>", selecionar_produto_catalogo)

    rank = painel_risco(corpo)
    lista_rank = rank["labels"]

    atualizar()
    piscar_alerta(frame)


def painel_prioridade(parent):
    f = painel(parent, bg=COR_CARD, padx=10, pady=10)
    f.pack(side="left", fill="both", expand=True, padx=4)

    abas = ttk.Notebook(f)
    abas.pack(fill="both", expand=True)

    aba_prioridade = tk.Frame(abas, bg=COR_CARD)
    aba_plano = tk.Frame(abas, bg=COR_CARD)
    aba_catalogo = tk.Frame(abas, bg=COR_CARD)
    abas.add(aba_prioridade, text="Prioridade")
    abas.add(aba_plano, text="Plano de Ação")
    abas.add(aba_catalogo, text="Produtos")

    # Aba Prioridade
    conteudo = tk.Frame(aba_prioridade, bg=COR_CARD)
    conteudo.pack(fill="both", expand=True, pady=6, padx=4)

    bloco = tk.Frame(conteudo, bg=COR_CARD)
    bloco.pack(side="left", fill="both", expand=True)

    cols = ("produto", "lote", "dias", "estoque", "situacao")
    tabela = ttk.Treeview(bloco, columns=cols, show="headings", height=14)
    tabela.heading("produto", text="Produto")
    tabela.heading("lote", text="Lote")
    tabela.heading("dias", text="Dias")
    tabela.heading("estoque", text="Estoque")
    tabela.heading("situacao", text="Situação")

    tabela.column("produto", width=180, anchor="w")
    tabela.column("lote", width=95, anchor="center")
    tabela.column("dias", width=60, anchor="center")
    tabela.column("estoque", width=70, anchor="center")
    tabela.column("situacao", width=150, anchor="w")
    tabela.tag_configure("vencido", background="#F7D7D9")
    tabela.tag_configure("alerta", background="#FFF3CD")

    yscroll = ttk.Scrollbar(bloco, orient="vertical", command=tabela.yview)
    tabela.configure(yscrollcommand=yscroll.set)

    tabela.pack(side="left", fill="both", expand=True)
    yscroll.pack(side="right", fill="y")

    preview_size = 140
    preview_ref = {"img": None}
    preview_meta = {"path": "", "nome": "Sem item selecionado", "detalhe": ""}

    preview = tk.Frame(conteudo, bg=COR_CARD, width=220, height=300)
    preview.pack(side="right", padx=(8, 0), anchor="n")
    preview.pack_propagate(False)

    tk.Label(
        preview,
        text="Foto do Produto",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).pack(anchor="w")

    canvas_foto = tk.Canvas(
        preview,
        width=preview_size,
        height=preview_size,
        bg=COR_INPUT_BG,
        relief="sunken",
        bd=2,
        highlightthickness=1,
        highlightbackground=COR_BORDA,
    )
    canvas_foto.pack(pady=(4, 6))

    lbl_nome = tk.Label(
        preview,
        text="Sem item selecionado",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
        justify="left",
        wraplength=190,
        anchor="w",
    )
    lbl_nome.pack(fill="x")

    tk.Label(
        preview,
        text="Detalhes",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8, "bold"),
    ).pack(anchor="w", pady=(6, 0))

    detalhe_box = tk.Frame(
        preview,
        bg=COR_INPUT_BG,
        bd=2,
        relief="sunken",
        highlightthickness=1,
        highlightbackground=COR_BORDA,
        height=210,
    )
    detalhe_box.pack(fill="x", pady=(4, 0))
    detalhe_box.pack_propagate(False)

    detalhe_txt_prioridade = tk.Text(
        detalhe_box,
        height=12,
        wrap="word",
        fg=COR_TXT,
        bg=COR_INPUT_BG,
        font=("MS Sans Serif", 9),
        bd=0,
        highlightthickness=0,
        padx=4,
        pady=2,
    )
    detalhe_scroll = ttk.Scrollbar(detalhe_box, orient="vertical", command=detalhe_txt_prioridade.yview)
    detalhe_txt_prioridade.configure(yscrollcommand=detalhe_scroll.set)
    detalhe_txt_prioridade.pack(side="left", fill="both", expand=True, padx=(6, 2), pady=6)
    detalhe_scroll.pack(side="right", fill="y", padx=(0, 4), pady=6)
    detalhe_txt_prioridade.config(state="disabled")

    def atualizar_preview(caminho=None, nome=None, detalhe=None):
        if caminho is not None:
            preview_meta["path"] = str(caminho or "").strip()
        if nome is not None:
            preview_meta["nome"] = str(nome or "").strip() or "Sem item selecionado"
        if detalhe is not None:
            preview_meta["detalhe"] = str(detalhe or "").strip()

        lbl_nome.config(text=preview_meta["nome"])
        detalhe_txt_prioridade.config(state="normal")
        detalhe_txt_prioridade.delete("1.0", tk.END)
        detalhe_txt_prioridade.insert("1.0", preview_meta["detalhe"])
        detalhe_txt_prioridade.config(state="disabled")
        renderizar_preview_imagem(
            canvas_foto,
            preview_ref,
            preview_meta.get("path", ""),
            modo="cover",
        )

    canvas_foto.bind("<Configure>", lambda _e: atualizar_preview(None, None))

    # Aba Plano de Ação
    tk.Label(
        aba_plano,
        text="Ações sugeridas para itens próximos do vencimento",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 9, "bold"),
    ).pack(anchor="w", pady=(6, 4), padx=4)

    bloco_plano = tk.Frame(aba_plano, bg=COR_CARD)
    bloco_plano.pack(fill="both", expand=True, padx=4, pady=(0, 6))

    cols_plano = ("produto", "lote", "situacao", "acao", "prazo")
    tabela_plano = ttk.Treeview(bloco_plano, columns=cols_plano, show="headings", height=14)
    tabela_plano.heading("produto", text="Produto")
    tabela_plano.heading("lote", text="Lote")
    tabela_plano.heading("situacao", text="Situação")
    tabela_plano.heading("acao", text="Plano de Ação")
    tabela_plano.heading("prazo", text="Prazo")

    tabela_plano.column("produto", width=170, anchor="w")
    tabela_plano.column("lote", width=90, anchor="center")
    tabela_plano.column("situacao", width=210, anchor="w")
    tabela_plano.column("acao", width=320, anchor="w")
    tabela_plano.column("prazo", width=90, anchor="center")

    yscroll_plano = ttk.Scrollbar(bloco_plano, orient="vertical", command=tabela_plano.yview)
    tabela_plano.configure(yscrollcommand=yscroll_plano.set)

    tabela_plano.pack(side="left", fill="both", expand=True)
    yscroll_plano.pack(side="right", fill="y")

    # Aba Catalogo de Produtos (todos itens do contexto: geral/loja)
    tk.Label(
        aba_catalogo,
        text="Produtos cadastrados por loja (com foto ao selecionar)",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 9, "bold"),
    ).pack(anchor="w", pady=(6, 4), padx=4)

    conteudo_catalogo = tk.Frame(aba_catalogo, bg=COR_CARD)
    conteudo_catalogo.pack(fill="both", expand=True, padx=4, pady=(0, 6))
    conteudo_catalogo.grid_columnconfigure(0, weight=1)
    conteudo_catalogo.grid_columnconfigure(1, weight=0)
    conteudo_catalogo.grid_rowconfigure(0, weight=1)

    bloco_catalogo = tk.Frame(conteudo_catalogo, bg=COR_CARD)
    bloco_catalogo.grid(row=0, column=0, sticky="nsew")

    cols_catalogo = ("codigo", "produto", "barras", "lote", "qtd", "chegada", "validade", "dias", "situacao", "loja")
    tabela_produtos = ttk.Treeview(bloco_catalogo, columns=cols_catalogo, show="headings", height=14)
    tabela_produtos.heading("codigo", text="Código")
    tabela_produtos.heading("produto", text="Produto")
    tabela_produtos.heading("barras", text="Cod.Barras")
    tabela_produtos.heading("lote", text="Lote")
    tabela_produtos.heading("qtd", text="Qtd")
    tabela_produtos.heading("chegada", text="Chegada")
    tabela_produtos.heading("validade", text="Validade")
    tabela_produtos.heading("dias", text="Dias")
    tabela_produtos.heading("situacao", text="Situação")
    tabela_produtos.heading("loja", text="Loja")

    tabela_produtos.column("codigo", width=90, minwidth=70, anchor="center", stretch=False)
    tabela_produtos.column("produto", width=200, minwidth=140, anchor="w", stretch=False)
    tabela_produtos.column("barras", width=150, minwidth=110, anchor="center", stretch=False)
    tabela_produtos.column("lote", width=110, minwidth=90, anchor="center", stretch=False)
    tabela_produtos.column("qtd", width=60, minwidth=50, anchor="center", stretch=False)
    tabela_produtos.column("chegada", width=95, minwidth=80, anchor="center", stretch=False)
    tabela_produtos.column("validade", width=95, minwidth=80, anchor="center", stretch=False)
    tabela_produtos.column("dias", width=60, minwidth=50, anchor="center", stretch=False)
    tabela_produtos.column("situacao", width=150, minwidth=120, anchor="w", stretch=False)
    tabela_produtos.column("loja", width=60, minwidth=55, anchor="center", stretch=False)
    tabela_produtos.tag_configure("vencido", background="#F7D7D9")
    tabela_produtos.tag_configure("alerta", background="#FFF3CD")

    yscroll_catalogo = ttk.Scrollbar(bloco_catalogo, orient="vertical", command=tabela_produtos.yview)
    xscroll_catalogo = ttk.Scrollbar(bloco_catalogo, orient="horizontal", command=tabela_produtos.xview)
    tabela_produtos.configure(yscrollcommand=yscroll_catalogo.set, xscrollcommand=xscroll_catalogo.set)

    bloco_catalogo.grid_rowconfigure(0, weight=1)
    bloco_catalogo.grid_rowconfigure(1, weight=0)
    bloco_catalogo.grid_columnconfigure(0, weight=1)
    tabela_produtos.grid(row=0, column=0, sticky="nsew")
    yscroll_catalogo.grid(row=0, column=1, sticky="ns")
    xscroll_catalogo.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 0))

    def ajustar_colunas_catalogo(_event=None):
        # Ajusta proporcionalmente para evitar barra horizontal.
        try:
            largura_total = int(bloco_catalogo.winfo_width())
        except Exception:
            return

        if largura_total <= 120:
            return

        # Reserva margem para bordas/scroll vertical.
        try:
            scroll_w = int(yscroll_catalogo.winfo_width() or 0)
        except Exception:
            scroll_w = 0
        util = max(300, largura_total - (scroll_w + 16))
        proporcoes = {
            "codigo": 0.09,
            "produto": 0.18,
            "barras": 0.14,
            "lote": 0.09,
            "qtd": 0.06,
            "chegada": 0.09,
            "validade": 0.09,
            "dias": 0.05,
            "situacao": 0.14,
            "loja": 0.07,
        }
        minimos = {
            "codigo": 70,
            "produto": 140,
            "barras": 110,
            "lote": 90,
            "qtd": 50,
            "chegada": 80,
            "validade": 80,
            "dias": 50,
            "situacao": 120,
            "loja": 55,
        }

        restantes = util
        chaves = list(proporcoes.keys())
        for idx, chave in enumerate(chaves):
            if idx < len(chaves) - 1:
                largura = max(minimos[chave], int(util * proporcoes[chave]))
                tabela_produtos.column(chave, width=largura)
                restantes -= largura
            else:
                largura = max(minimos[chave], restantes)
                tabela_produtos.column(chave, width=largura)

    bloco_catalogo.bind("<Configure>", ajustar_colunas_catalogo)
    bloco_catalogo.after(80, ajustar_colunas_catalogo)

    preview_catalogo_size = 140
    preview_catalogo_ref = {"img": None}
    preview_catalogo_meta = {"path": "", "nome": "Sem item selecionado", "detalhe": ""}

    preview_catalogo = tk.Frame(conteudo_catalogo, bg=COR_CARD, width=220, height=320)
    preview_catalogo.grid(row=0, column=1, sticky="n", padx=(8, 0))
    preview_catalogo.grid_propagate(False)

    tk.Label(
        preview_catalogo,
        text="Foto do Produto",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).pack(anchor="w")

    canvas_catalogo = tk.Canvas(
        preview_catalogo,
        width=preview_catalogo_size,
        height=preview_catalogo_size,
        bg=COR_INPUT_BG,
        relief="sunken",
        bd=2,
        highlightthickness=1,
        highlightbackground=COR_BORDA,
    )
    canvas_catalogo.pack(pady=(4, 6))

    lbl_catalogo = tk.Label(
        preview_catalogo,
        text="Sem item selecionado",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8, "bold"),
        justify="left",
        wraplength=210,
        anchor="w",
    )
    lbl_catalogo.pack(fill="x")

    tk.Label(
        preview_catalogo,
        text="Detalhes",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8, "bold"),
    ).pack(anchor="w", pady=(6, 0))

    detalhe_box2 = tk.Frame(
        preview_catalogo,
        bg=COR_INPUT_BG,
        bd=2,
        relief="sunken",
        highlightthickness=1,
        highlightbackground=COR_BORDA,
        height=170,
    )
    detalhe_box2.pack(fill="x", pady=(4, 0))
    detalhe_box2.pack_propagate(False)

    detalhe_txt_catalogo = tk.Text(
        detalhe_box2,
        height=10,
        wrap="word",
        fg=COR_TXT,
        bg=COR_INPUT_BG,
        font=("MS Sans Serif", 9),
        bd=0,
        highlightthickness=0,
        padx=4,
        pady=2,
    )
    detalhe_scroll = ttk.Scrollbar(detalhe_box2, orient="vertical", command=detalhe_txt_catalogo.yview)
    detalhe_txt_catalogo.configure(yscrollcommand=detalhe_scroll.set)
    detalhe_txt_catalogo.pack(side="left", fill="both", expand=True, padx=(6, 2), pady=6)
    detalhe_scroll.pack(side="right", fill="y", padx=(0, 4), pady=6)
    detalhe_txt_catalogo.config(state="disabled")

    def atualizar_preview_produtos_local(caminho=None, nome=None, detalhe=None):
        if caminho is not None:
            preview_catalogo_meta["path"] = str(caminho or "").strip()
        if nome is not None:
            preview_catalogo_meta["nome"] = str(nome or "").strip() or "Sem item selecionado"
        if detalhe is not None:
            preview_catalogo_meta["detalhe"] = str(detalhe or "").strip()

        lbl_catalogo.config(text=preview_catalogo_meta["nome"])
        detalhe_txt_catalogo.config(state="normal")
        detalhe_txt_catalogo.delete("1.0", tk.END)
        detalhe_txt_catalogo.insert("1.0", preview_catalogo_meta["detalhe"])
        detalhe_txt_catalogo.config(state="disabled")
        renderizar_preview_imagem(
            canvas_catalogo,
            preview_catalogo_ref,
            preview_catalogo_meta.get("path", ""),
            modo="cover",
        )

    canvas_catalogo.bind("<Configure>", lambda _e: atualizar_preview_produtos_local(None, None))

    atualizar_preview("", nome="", detalhe="")
    atualizar_preview_produtos_local("", nome="", detalhe="")
    return {
        "frame": f,
        "tabela": tabela,
        "tabela_plano": tabela_plano,
        "tabela_produtos": tabela_produtos,
        "atualizar_preview": atualizar_preview,
        "atualizar_preview_produtos": atualizar_preview_produtos_local,
    }


def painel_risco(parent):
    # Painel compacto: deve permanecer visível mesmo quando o painel central cresce.
    f = painel(parent, bg=COR_CARD, padx=10, pady=10, width=260)
    f.pack(side="left", fill="y", expand=False, padx=(4, 0))
    f.pack_propagate(False)

    tk.Label(
        f,
        text="Resumo de Risco",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 10, "bold"),
    ).pack(anchor="w")

    bloco = tk.Frame(
        f,
        bg=COR_INPUT_BG,
        bd=2,
        relief="sunken",
        highlightthickness=1,
        highlightbackground=COR_BORDA,
    )
    bloco.pack(fill="both", expand=True, pady=6)

    labels = {}

    def linha(texto, chave, cor):
        row = tk.Frame(bloco, bg=COR_INPUT_BG)
        row.pack(fill="x", padx=8, pady=5)

        tk.Frame(row, bg=cor, width=10, height=10, bd=1, relief="solid").pack(side="left", padx=(0, 8), pady=2)

        tk.Label(
            row,
            text=texto,
            fg=COR_TXT,
            bg=COR_INPUT_BG,
            font=FONTE_PADRAO,
        ).pack(side="left")

        lbl_val = tk.Label(
            row,
            text="0",
            fg=COR_TXT,
            bg=COR_INPUT_BG,
            font=("MS Sans Serif", 10, "bold"),
        )
        lbl_val.pack(side="right")
        labels[chave] = lbl_val

    linha("Vencidos", "vencidos", COR_DANGER)
    linha("Até 3 dias", "ate_3", "#A00000")
    linha("Até 7 dias", "ate_7", "#CC3300")
    linha("Até 15 dias", "ate_15", COR_WARNING)
    linha("Até 30 dias", "ate_30", "#999900")
    linha("Sem risco", "ok", COR_SUCCESS)

    total_row = tk.Frame(bloco, bg=COR_INPUT_BG)
    total_row.pack(fill="x", padx=8, pady=(10, 6))
    tk.Frame(total_row, bg=COR_BORDA, height=1).pack(fill="x")

    rodape = tk.Frame(bloco, bg=COR_INPUT_BG)
    rodape.pack(fill="x", padx=8, pady=(6, 8))
    tk.Label(
        rodape,
        text="Total em alerta",
        fg=COR_SUBTXT,
        bg=COR_INPUT_BG,
        font=FONTE_PADRAO,
    ).pack(side="left")

    lbl_alerta = tk.Label(
        rodape,
        text="0",
        fg=COR_DANGER,
        bg=COR_INPUT_BG,
        font=("MS Sans Serif", 11, "bold"),
    )
    lbl_alerta.pack(side="right")
    labels["alerta"] = lbl_alerta

    extras = tk.Frame(bloco, bg=COR_INPUT_BG)
    extras.pack(fill="x", padx=8, pady=(0, 8))

    ln1 = tk.Frame(extras, bg=COR_INPUT_BG)
    ln1.pack(fill="x")
    tk.Label(ln1, text="Críticos (venc+3d)", fg=COR_SUBTXT, bg=COR_INPUT_BG, font=FONTE_PADRAO).pack(side="left")
    lbl_crit = tk.Label(ln1, text="0", fg=COR_DANGER, bg=COR_INPUT_BG, font=("MS Sans Serif", 10, "bold"))
    lbl_crit.pack(side="right")
    labels["criticos"] = lbl_crit

    ln2 = tk.Frame(extras, bg=COR_INPUT_BG)
    ln2.pack(fill="x", pady=(2, 0))
    tk.Label(ln2, text="% em alerta", fg=COR_SUBTXT, bg=COR_INPUT_BG, font=FONTE_PADRAO).pack(side="left")
    lbl_pct = tk.Label(ln2, text="0.0%", fg=COR_TXT, bg=COR_INPUT_BG, font=("MS Sans Serif", 10, "bold"))
    lbl_pct.pack(side="right")
    labels["pct_alerta"] = lbl_pct

    return {"frame": f, "labels": labels}


def atualizar():
    global prioridade_meta, produtos_meta, FILTRO_FAIXA_DASH

    loja_ctx = LOJA_FILTRO_DASH if session.PERFIL_LOGADO == "admin" else session.LOJA_ATUAL
    dados = calcular_dashboard_detalhado(loja_ctx)

    lbls["Produtos"].config(text=dados.get("produtos", 0))
    lbls["Alertas"].config(text=dados["alerta"])
    lbls["Vencidos"].config(text=dados["vencidos"])
    lbls["Até 3d"].config(text=dados["ate_3"])
    lbls["Até 7d"].config(text=dados["ate_7"])
    lbls["Até 15d"].config(text=dados["ate_15"])
    lbls["Até 30d"].config(text=dados["ate_30"])
    lbls["OK"].config(text=dados["ok"])
    loja_display = str(loja_ctx or "-").replace("_", " ")
    usuario_display = str(session.USUARIO_LOGADO or "-")
    lbls["Loja"].config(text=loja_display)
    lbls["Usuário"].config(text=usuario_display)

    desenhar_grafico(dados)

    # Status rápido / resumo do dia
    try:
        pendentes = len(listar_solicitacoes(loja=loja_ctx, status="pendente"))
    except Exception:
        pendentes = 0

    alertas_total = int(dados.get("alerta", 0)) + int(dados.get("vencidos", 0))

    if lbl_status_pend:
        lbl_status_pend.config(text=f"Pendências aprovação: {pendentes}")
    if lbl_status_alertas:
        lbl_status_alertas.config(text=f"Alertas ativos: {alertas_total}")
    if lbl_status_atual:
        lbl_status_atual.config(text=f"Atualizado: {datetime.now().strftime('%H:%M:%S')}")

    hoje_txt = datetime.now().strftime("%d/%m/%Y")
    baixas_hoje = 0
    perdas_hoje = 0
    entradas_hoje = 0
    try:
        movs = listar_movimentacoes(loja=loja_ctx, limite=120)
    except Exception:
        movs = []

    for m in movs:
        data_hora = str(m.get("data_hora", ""))
        if not data_hora.startswith(hoje_txt):
            continue
        tipo = str(m.get("tipo", "")).lower()
        if tipo == "entrada":
            entradas_hoje += 1
        else:
            baixas_hoje += 1
        if tipo in ("perda", "vencido", "avaria"):
            perdas_hoje += 1

    if lbl_resumo_baixas:
        lbl_resumo_baixas.config(text=f"Baixas hoje: {baixas_hoje}")
    if lbl_resumo_perdas:
        lbl_resumo_perdas.config(text=f"Perdas/vencidos: {perdas_hoje}")
    if lbl_resumo_entradas:
        lbl_resumo_entradas.config(text=f"Entradas hoje: {entradas_hoje}")

    prioridade_meta = {}
    produtos_meta = {}

    if lista_critica:
        lista_critica.delete(*lista_critica.get_children())
    if lista_plano_acao:
        lista_plano_acao.delete(*lista_plano_acao.get_children())
    if lista_produtos_catalogo:
        lista_produtos_catalogo.delete(*lista_produtos_catalogo.get_children())

    geral = loja_ctx == "GERAL"
    itens_contexto = _produtos_contexto()
    filtro = str(FILTRO_FAIXA_DASH or "Todos")
    if filtro and filtro != "Todos":
        filtro_norm = filtro.lower()
        def _match(p):
            status = str(p.get("status", "")).lower()
            dias = int(p.get("dias", 0) or 0)
            if filtro_norm == "vencidos":
                return status == "vencido" or dias < 0
            if "3" in filtro_norm:
                return dias <= 3
            if "7" in filtro_norm:
                return dias <= 7
            if "15" in filtro_norm:
                return dias <= 15
            if "30" in filtro_norm:
                return dias <= 30
            return True
        itens_contexto = [p for p in itens_contexto if _match(p)]

    def _ord_dias(item):
        try:
            return int(item.get("dias", 999999))
        except Exception:
            return 999999

    itens = [p for p in itens_contexto if p["status"] in ("alerta", "vencido")]
    itens.sort(key=_ord_dias)

    # Evita duplicidade visual quando houver registros repetidos do mesmo lote.
    vistos = set()
    itens_unicos = []
    for p in itens:
        chave = (
            str(p.get("loja", "")).strip(),
            str(p.get("codigo", "")).strip(),
            str(p.get("lote", "")).strip(),
            str(p.get("validade", "")).strip(),
        )
        if chave in vistos:
            continue
        vistos.add(chave)
        itens_unicos.append(p)

    if lista_top_criticos:
        lista_top_criticos.delete(0, tk.END)
        if itens_unicos:
            for p in itens_unicos[:8]:
                prefixo = f"[{p['loja']}] " if geral else ""
                lista_top_criticos.insert(
                    tk.END,
                    f"{prefixo}{p.get('nome', '')} | {_texto_urgencia(p)}",
                )
        else:
            lista_top_criticos.insert(tk.END, "Sem itens críticos.")

    if lista_planos_pendentes:
        lista_planos_pendentes.delete(0, tk.END)
        try:
            planos = listar_planos(loja=loja_ctx, incluir_concluidos=False)
        except Exception:
            planos = []
        if planos:
            for pl in planos[:8]:
                prazo = pl.get("prazo") or "-"
                resp = pl.get("responsavel") or "-"
                lista_planos_pendentes.insert(
                    tk.END,
                    f"{prazo} | {pl.get('produto','-')} | {resp}",
                )
        else:
            lista_planos_pendentes.insert(tk.END, "Sem planos pendentes.")

    if lista_movimentacoes:
        lista_movimentacoes.delete(0, tk.END)
        if movs:
            for mv in movs[:10]:
                hora = str(mv.get("data_hora", "")).split(" ")[-1]
                tipo = str(mv.get("tipo", "-")).upper()
                desc = mv.get("descricao") or mv.get("codigo") or "-"
                lista_movimentacoes.insert(
                    tk.END,
                    f"{hora} | {tipo} | {desc}",
                )
        else:
            lista_movimentacoes.insert(tk.END, "Sem movimentações.")

    for p in itens_unicos[:200]:
        prefixo = f"[{p['loja']}] " if geral else ""
        urgencia = _texto_urgencia(p)
        acao, prazo = _acao_recomendada(p)
        dias_txt = str(p.get("dias", ""))
        qtd_txt = str(_qtd_int(p.get("qtd")) if _qtd_int(p.get("qtd")) is not None else p.get("qtd", "-"))
        tag = "vencido" if str(p.get("status")).lower() == "vencido" else "alerta"

        detalhe = (
            f"Código: {p.get('codigo', '-')}\n"
            f"Validade: {p.get('validade', '-')} | Estoque: {qtd_txt}\n"
            f"Ação: {acao}\n"
            f"Prazo: {prazo}"
        )

        if lista_critica:
            iid = lista_critica.insert(
                "",
                "end",
                values=(
                    f"{prefixo}{p['nome']}",
                    p.get("lote", "-"),
                    dias_txt,
                    qtd_txt,
                    urgencia,
                ),
                tags=(tag,),
            )
            prioridade_meta[iid] = {
                "nome": f"{prefixo}{p['nome']}",
                "foto": p.get("foto", ""),
                "detalhe": detalhe,
            }
        if lista_plano_acao:
            lista_plano_acao.insert(
                "",
                "end",
                values=(
                    f"{prefixo}{p['nome']}",
                    p.get("lote", "-"),
                    urgencia,
                    acao,
                    prazo,
                ),
                tags=(tag,),
            )

    if lista_critica and not itens_unicos:
        iid = lista_critica.insert("", "end", values=("Sem itens críticos", "-", "-", "-", "-"))
        prioridade_meta[iid] = {"nome": "Sem itens críticos", "foto": "", "detalhe": ""}
    if lista_plano_acao and not itens_unicos:
        lista_plano_acao.insert("", "end", values=("Sem ações pendentes", "-", "-", "-", "-"))

    itens_catalogo = sorted(
        itens_contexto,
        key=lambda p: (
            str(p.get("loja", "")).lower(),
            _ord_dias(p),
            str(p.get("nome", "")).lower(),
        ),
    )

    if lista_produtos_catalogo:
        if not itens_catalogo:
            iid = lista_produtos_catalogo.insert(
                "",
                "end",
                values=("-", "Sem produtos cadastrados", "-", "-", "-", "-", "-", "-", "-", "-"),
            )
            produtos_meta[iid] = {"nome": "Sem produtos cadastrados", "foto": "", "detalhe": ""}
        else:
            for p in itens_catalogo[:1200]:
                dias_txt = str(p.get("dias", ""))
                tag = "vencido" if str(p.get("status")).lower() == "vencido" else ("alerta" if str(p.get("status")).lower() == "alerta" else "")
                detalhe = (
                    f"Código: {p.get('codigo', '-')}\n"
                    f"Barras: {p.get('barras', '-')}\n"
                    f"Chegada: {p.get('chegada', '-')} | Validade: {p.get('validade', '-')}\n"
                    f"Estoque: {p.get('qtd', '-')}"
                )
                iid = lista_produtos_catalogo.insert(
                    "",
                    "end",
                    values=(
                        p.get("codigo", ""),
                        p.get("nome", ""),
                        p.get("barras", ""),
                        p.get("lote", "-"),
                        p.get("qtd", ""),
                        p.get("chegada", ""),
                        p.get("validade", ""),
                        dias_txt,
                        _texto_situacao(p),
                        p.get("loja", ""),
                    ),
                    tags=((tag,) if tag else ()),
                )
                produtos_meta[iid] = {
                    "nome": f"{p.get('nome', '')} | Lote {p.get('lote', '-')} | Loja {p.get('loja', '-')}",
                    "foto": p.get("foto", ""),
                    "detalhe": detalhe,
                }

    if atualizar_preview_prioridade:
        primeiro = None
        if lista_critica:
            filhos = lista_critica.get_children()
            if filhos:
                primeiro = prioridade_meta.get(filhos[0], {})
                lista_critica.selection_set(filhos[0])
                lista_critica.focus(filhos[0])

        atualizar_preview_prioridade(
            (primeiro or {}).get("foto", ""),
            nome=(primeiro or {}).get("nome", ""),
            detalhe=(primeiro or {}).get("detalhe", ""),
        )

    if atualizar_preview_produtos:
        primeiro_catalogo = None
        if lista_produtos_catalogo:
            filhos = lista_produtos_catalogo.get_children()
            if filhos:
                primeiro_catalogo = produtos_meta.get(filhos[0], {})
                lista_produtos_catalogo.selection_set(filhos[0])
                lista_produtos_catalogo.focus(filhos[0])

        detalhe_catalogo = (primeiro_catalogo or {}).get("detalhe", "")
        if not detalhe_catalogo and lista_produtos_catalogo and lista_produtos_catalogo.get_children():
            vals = lista_produtos_catalogo.item(lista_produtos_catalogo.get_children()[0]).get("values", [])
            detalhe_catalogo = _detalhe_catalogo_por_valores(vals)

        atualizar_preview_produtos(
            (primeiro_catalogo or {}).get("foto", ""),
            nome=(primeiro_catalogo or {}).get("nome", ""),
            detalhe=detalhe_catalogo,
        )

    if isinstance(lista_rank, dict):
        criticos = int(dados["vencidos"]) + int(dados["ate_3"])
        pct_alerta = (float(dados["alerta"]) / float(dados["total"]) * 100.0) if float(dados["total"]) > 0 else 0.0
        mapa = {
            "vencidos": dados["vencidos"],
            "ate_3": dados["ate_3"],
            "ate_7": dados["ate_7"],
            "ate_15": dados["ate_15"],
            "ate_30": dados["ate_30"],
            "ok": dados["ok"],
            "alerta": dados["alerta"],
            "criticos": criticos,
            "pct_alerta": f"{pct_alerta:.1f}%",
        }
        for chave, valor in mapa.items():
            lbl = lista_rank.get(chave)
            if lbl:
                lbl.config(text=str(valor))

    if lbl_atualizado_dash:
        try:
            lbl_atualizado_dash.config(text=f"Última atualização: {datetime.now().strftime('%H:%M:%S')}")
        except Exception:
            pass

    if lbl_resumo_dash:
        if itens_unicos:
            topo = itens_unicos[0]
            acao_topo, prazo_topo = _acao_recomendada(topo)
            resumo_txt = (
                f"Produtos: {dados.get('produtos', 0)} | Críticos: {len(itens_unicos)}\n"
                f"Prioridade: {topo.get('nome', '-')} | {_texto_urgencia(topo)}\n"
                f"Ação recomendada: {acao_topo}\n"
                f"Prazo: {prazo_topo}"
            )
        else:
            resumo_txt = (
                f"Produtos: {dados.get('produtos', 0)} | Críticos: 0\n"
                "Sem itens críticos no momento.\nOperação dentro do controle."
            )
        lbl_resumo_dash.config(text=resumo_txt)


def desenhar_grafico(dados):
    if not canvas:
        return

    canvas.delete("all")

    dados_plot = [
        ("Venc", dados["vencidos"], COR_DANGER),
        ("7d", dados["ate_7"], "#CC3300"),
        ("15d", dados["ate_15"], COR_WARNING),
        ("30d", dados["ate_30"], "#999900"),
        ("OK", dados["ok"], COR_SUCCESS),
    ]

    # Area util do grafico (dinamica)
    w = max(int(canvas.winfo_width() or 0), 300)
    h = max(int(canvas.winfo_height() or 0), 200)

    left = 56
    top = 18
    right = w - 16
    bottom = h - 56
    altura = max(bottom - top, 10)
    largura = max(right - left, 10)

    # Painel do grafico (moldura + fundo)
    canvas.create_rectangle(
        left - 14,
        top - 10,
        right + 6,
        bottom + 16,
        fill=COR_CARD,
        outline=COR_BORDA,
        width=1,
    )
    canvas.create_rectangle(
        left,
        top,
        right,
        bottom,
        fill="#F7F7F7",
        outline="",
    )

    maxv = max(max(v for _, v, _ in dados_plot), 1)

    # Linhas guia para leitura rapida
    passos = 4
    for i in range(passos + 1):
        y = top + int((altura / passos) * i)
        ref = int(round(maxv * (1 - i / passos)))
        canvas.create_line(left, y, right, y, fill="#D3D3D3", dash=(2, 2))
        canvas.create_text(
            left - 18,
            y,
            text=str(ref),
            font=("MS Sans Serif", 7),
            anchor="e",
            fill=COR_SUBTXT,
        )

    n = len(dados_plot)
    gap = max(10, int(largura * 0.05))
    bar_w = max(26, int((largura - gap * (n + 1)) / n))

    x = left + gap
    for rotulo, val, cor in dados_plot:
        x1 = x
        x2 = x1 + bar_w
        h_bar = int((val / maxv) * altura)
        y1 = bottom - h_bar

        # sombra suave
        canvas.create_rectangle(x1 + 2, y1 + 2, x2 + 2, bottom + 2, fill="#B7B7B7", outline="")
        # barra principal
        canvas.create_rectangle(x1, y1, x2, bottom, fill=cor, outline="#505050")
        canvas.create_line(x1 + 1, y1 + 1, x2 - 1, y1 + 1, fill="#FFFFFF")

        label_y = min(bottom + 20, h - 8)
        canvas.create_text((x1 + x2) // 2, label_y, text=rotulo, font=("MS Sans Serif", 8))

        if val > 0:
            if h_bar >= 24:
                canvas.create_text(
                    (x1 + x2) // 2,
                    (y1 + bottom) // 2,
                    text=str(val),
                    font=("MS Sans Serif", 8, "bold"),
                    fill="#FFFFFF",
                )
            else:
                canvas.create_text(
                    (x1 + x2) // 2,
                    y1 - 8,
                    text=str(val),
                    font=("MS Sans Serif", 8, "bold"),
                    fill=COR_TXT,
                )

        x = x2 + gap

    canvas.create_line(left, bottom, right, bottom, fill=COR_BORDA)
    canvas.create_line(left, top, left, bottom, fill=COR_BORDA)


def piscar_alerta(root):
    global pisca, notificacoes_cache

    _atualizar_notificacoes(force=False, intervalo=8.0)
    total = len(notificacoes_cache)

    if total:
        pisca = not pisca
        lbl_sino.config(
            text=f"Alertas: {total}",
            fg="#FFFF00" if pisca else "#FFFFFF",
        )
    else:
        lbl_sino.config(text="Alertas: 0", fg="#FFFFFF")

    _render_notificacoes()
    root.after(800, lambda: piscar_alerta(root))


def sair(app):
    if not messagebox.askyesno("Sair", "Deseja sair do sistema?"):
        return

    global janela_notifs, lista_notifs
    if janela_notifs and janela_notifs.winfo_exists():
        janela_notifs.destroy()
    janela_notifs = None
    lista_notifs = None

    try:
        app.unbind_all("<F5>")
        app.unbind_all("<Control-r>")
        app.unbind_all("<Control-R>")
    except Exception:
        pass

    parar_monitoramento()
    session.limpar_sessao()
    app.destroy()
    abrir_login()
