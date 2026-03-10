# ui/pages/page_relatorios.py

import tempfile
import webbrowser
from datetime import datetime
from html import escape
import tkinter as tk
from tkinter import messagebox, ttk

from core import session
from core.appdata import get_loja_padrao
from core.config import *
from core.dashboard import calcular_dashboard_detalhado
from core.lojas import listar_lojas
from core.permissoes import pode, pode_relatorios_sensiveis
import core.relatorios as relatorios
from ui.win98 import botao, painel


def _montar_html_impressao(titulo, subtitulo, headers, rows):
    head = "".join(f"<th>{escape(str(h))}</th>" for h in headers)
    body = []
    for r in rows:
        cols = "".join(f"<td>{escape(str(c))}</td>" for c in r)
        body.append(f"<tr>{cols}</tr>")

    linhas = "\n".join(body) if body else "<tr><td colspan='99'>Sem dados</td></tr>"

    return f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <title>{escape(titulo)}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 20px; color: #111; }}
    h1 {{ margin: 0 0 6px 0; font-size: 22px; }}
    .sub {{ margin: 0 0 14px 0; color: #444; font-size: 13px; }}
    table {{ border-collapse: collapse; width: 100%; font-size: 12px; }}
    th, td {{ border: 1px solid #777; padding: 5px 6px; text-align: left; }}
    th {{ background: #efefef; }}
  </style>
</head>
<body>
  <h1>{escape(titulo)}</h1>
  <p class="sub">{escape(subtitulo)}</p>
  <table>
    <thead><tr>{head}</tr></thead>
    <tbody>
      {linhas}
    </tbody>
  </table>
  <script>
    window.onload = function() {{
      setTimeout(function() {{ window.print(); }}, 300);
    }};
  </script>
</body>
</html>"""


def _imprimir_relatorio(titulo, subtitulo, headers, rows):
    try:
        html = _montar_html_impressao(titulo, subtitulo, headers, rows)
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".html", encoding="utf-8") as f:
            f.write(html)
            caminho = f.name
        webbrowser.open(f"file://{caminho}")
    except Exception as e:
        messagebox.showerror("Erro", f"Não foi possível abrir a impressão.\n{e}")


def _criar_tabela(parent, cols, headings, col_cfg):
    wrap = tk.Frame(parent, bg=COR_CARD)
    wrap.pack(fill="both", expand=True)
    wrap.grid_rowconfigure(0, weight=1)
    wrap.grid_columnconfigure(0, weight=1)

    tabela = ttk.Treeview(wrap, columns=cols, show="headings", height=16)
    for cid, titulo in zip(cols, headings):
        tabela.heading(cid, text=str(titulo))
        cfg = col_cfg.get(cid, {})
        tabela.column(
            cid,
            width=int(cfg.get("width", 100)),
            anchor=str(cfg.get("anchor", "w")),
            stretch=bool(cfg.get("stretch", True)),
        )

    yscroll = ttk.Scrollbar(wrap, orient="vertical", command=tabela.yview)
    xscroll = ttk.Scrollbar(wrap, orient="horizontal", command=tabela.xview)
    tabela.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

    tabela.grid(row=0, column=0, sticky="nsew")
    yscroll.grid(row=0, column=1, sticky="ns")
    xscroll.grid(row=1, column=0, sticky="ew")

    return tabela


def tela_relatorios(parent):
    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=16, pady=12)

    perfil = str(session.PERFIL_LOGADO or "").strip().lower()
    pode_sensivel = pode_relatorios_sensiveis(perfil)
    if perfil and not pode(perfil, "relatorios"):
        tk.Label(
            frame,
            text="Acesso negado: perfil sem permissão para relatórios.",
            fg=COR_DANGER,
            bg=COR_BG,
            font=("MS Sans Serif", 11, "bold"),
        ).pack(anchor="w", pady=(4, 0))
        return

    tk.Label(
        frame,
        text="Central de Relatórios",
        fg=COR_TXT,
        bg=COR_BG,
        font=("MS Sans Serif", 13, "bold"),
    ).pack(anchor="w")

    resumo = painel(frame, padx=14, pady=10)
    resumo.pack(fill="x", pady=(8, 8))

    if pode(perfil, "admin"):
        lojas = ["GERAL"] + listar_lojas()
    else:
        lojas = [session.LOJA_ATUAL] if session.LOJA_ATUAL else []

    loja_padrao = session.LOJA_ATUAL or get_loja_padrao()
    inicial = loja_padrao if loja_padrao in lojas else (lojas[0] if lojas else loja_padrao)
    var_loja = tk.StringVar(value=inicial)

    tk.Label(resumo, text="Loja:", bg=COR_CARD, fg=COR_TXT, font=FONTE_PADRAO).grid(row=0, column=0, sticky="w")

    combo_loja = None
    if lojas and pode(perfil, "admin"):
        combo_loja = ttk.Combobox(resumo, textvariable=var_loja, state="readonly", values=lojas, width=20)
        combo_loja.grid(row=0, column=1, sticky="w", padx=(6, 16))
    else:
        tk.Label(
            resumo,
            text=inicial or "-",
            bg=COR_CARD,
            fg=COR_TXT,
            font=("MS Sans Serif", 10, "bold"),
        ).grid(row=0, column=1, sticky="w", padx=(6, 16))

    lbl_total = tk.Label(resumo, text="0", bg=COR_CARD, fg=COR_TXT, font=("MS Sans Serif", 10, "bold"))
    lbl_venc = tk.Label(resumo, text="0", bg=COR_CARD, fg=COR_TXT, font=("MS Sans Serif", 10, "bold"))
    lbl_7 = tk.Label(resumo, text="0", bg=COR_CARD, fg=COR_TXT, font=("MS Sans Serif", 10, "bold"))
    lbl_15 = tk.Label(resumo, text="0", bg=COR_CARD, fg=COR_TXT, font=("MS Sans Serif", 10, "bold"))
    lbl_30 = tk.Label(resumo, text="0", bg=COR_CARD, fg=COR_TXT, font=("MS Sans Serif", 10, "bold"))

    indicadores = [
        ("Total", lbl_total),
        ("Vencidos", lbl_venc),
        ("7 dias", lbl_7),
        ("15 dias", lbl_15),
        ("30 dias", lbl_30),
    ]
    for idx, (txt, lbl) in enumerate(indicadores):
        c = 2 + idx * 2
        tk.Label(resumo, text=f"{txt}:", bg=COR_CARD, fg=COR_SUBTXT, font=FONTE_PADRAO).grid(row=0, column=c, sticky="w")
        lbl.grid(row=0, column=c + 1, sticky="w", padx=(4, 12))

    def _loja_alvo():
        if pode(perfil, "admin"):
            return var_loja.get().strip() or "GERAL"
        return session.LOJA_ATUAL or get_loja_padrao()

    def atualizar_resumo():
        if not lojas:
            for l in (lbl_total, lbl_venc, lbl_7, lbl_15, lbl_30):
                l.config(text="0")
            return

        alvo = _loja_alvo()
        session.set_loja(alvo)
        dados = calcular_dashboard_detalhado(session.LOJA_ATUAL)
        lbl_total.config(text=str(dados.get("total", 0)))
        lbl_venc.config(text=str(dados.get("vencidos", 0)))
        lbl_7.config(text=str(dados.get("ate_7", 0)))
        lbl_15.config(text=str(dados.get("ate_15", 0)))
        lbl_30.config(text=str(dados.get("ate_30", 0)))

        # Gera automaticamente o resumo diário em background (não trava se falhar).
        try:
            relatorios.gerar_alerta_diario_auto(loja=alvo)
        except Exception:
            pass

    abas = ttk.Notebook(frame)
    abas.pack(fill="both", expand=True, pady=(0, 0))

    tab_prod = tk.Frame(abas, bg=COR_BG)
    tab_diario = tk.Frame(abas, bg=COR_BG)
    abas.add(tab_prod, text="Produtos")
    abas.add(tab_diario, text="Alerta Diário")

    # Produtos
    bloco_prod = painel(tab_prod, padx=12, pady=10)
    bloco_prod.pack(fill="both", expand=True, pady=8)

    tk.Label(
        bloco_prod,
        text="Produtos cadastrados (por loja)",
        bg=COR_CARD,
        fg=COR_TXT,
        font=("MS Sans Serif", 9, "bold"),
    ).pack(anchor="w", pady=(0, 6))

    cols_prod = ("loja", "codigo", "barras", "descricao", "lote", "qtd", "chegada", "validade", "status")
    tabela_prod = _criar_tabela(
        bloco_prod,
        cols_prod,
        ("Loja", "Código", "Código de Barras", "Descrição", "Lote", "Qtd", "Chegada", "Validade", "Status"),
        {
            "loja": {"width": 120, "anchor": "w", "stretch": False},
            "codigo": {"width": 90, "anchor": "center", "stretch": False},
            "barras": {"width": 130, "anchor": "center", "stretch": False},
            "descricao": {"width": 260, "anchor": "w", "stretch": True},
            "lote": {"width": 120, "anchor": "center", "stretch": False},
            "qtd": {"width": 60, "anchor": "center", "stretch": False},
            "chegada": {"width": 100, "anchor": "center", "stretch": False},
            "validade": {"width": 100, "anchor": "center", "stretch": False},
            "status": {"width": 140, "anchor": "center", "stretch": False},
        },
    )

    estado_prod = {"headers": [], "rows": []}

    def atualizar_produtos():
        itens = relatorios._produtos_contexto_relatorio()
        # Na tela, nao exibimos popups quando nao houver dados; apenas mostramos tabela vazia.
        if not itens:
            tabela_prod.delete(*tabela_prod.get_children())
            estado_prod["headers"] = []
            estado_prod["rows"] = []
            return

        linhas = relatorios._linhas_tabela(itens)
        headers = ["Loja"] + linhas[0]
        rows = []
        for p, ln in zip(itens, linhas[1:]):
            rows.append([p.get("loja") or session.LOJA_ATUAL or get_loja_padrao()] + list(ln))

        # Só mostra a coluna de loja quando estiver em modo geral.
        if session.LOJA_ATUAL == "GERAL":
            tabela_prod.column("loja", width=120, minwidth=80, stretch=False)
        else:
            tabela_prod.column("loja", width=0, minwidth=0, stretch=False)

        tabela_prod.delete(*tabela_prod.get_children())
        for r in rows:
            tabela_prod.insert("", "end", values=tuple(r))

        estado_prod["headers"] = headers
        estado_prod["rows"] = rows

    btns_prod = tk.Frame(bloco_prod, bg=COR_CARD)
    btns_prod.pack(anchor="w", pady=(8, 0))
    botao(btns_prod, "Atualizar Dados", lambda: (atualizar_resumo(), atualizar_produtos()), width=16).pack(side="left", padx=(0, 8))
    botao(
        btns_prod,
        "Imprimir",
        lambda: _imprimir_relatorio(
            relatorios._titulo_relatorio(),
            f"Loja: {_loja_alvo()} | Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            estado_prod.get("headers") or [],
            estado_prod.get("rows") or [],
        ),
        width=12,
    ).pack(side="left", padx=(0, 8))
    botao(btns_prod, "Salvar PDF", relatorios.gerar_pdf, width=14).pack(side="left", padx=(0, 8))
    botao(btns_prod, "Exportar Excel", relatorios.exportar_excel, width=14).pack(side="left")

    # Sensíveis (gerente/admin)
    if pode_sensivel:
        tab_func = tk.Frame(abas, bg=COR_BG)
        tab_perdas = tk.Frame(abas, bg=COR_BG)
        abas.add(tab_func, text="Funcionários")
        abas.add(tab_perdas, text="Perdas")

        # Funcionários
        bloco_func = painel(tab_func, padx=12, pady=10)
        bloco_func.pack(fill="both", expand=True, pady=8)
        tk.Label(
            bloco_func,
            text="Funcionários cadastrados (por loja)",
            bg=COR_CARD,
            fg=COR_TXT,
            font=("MS Sans Serif", 9, "bold"),
        ).pack(anchor="w", pady=(0, 6))

        cols_func = ("loja", "id", "nome", "cargo", "telefone", "cpf", "admissao", "status")
        tabela_func = _criar_tabela(
            bloco_func,
            cols_func,
            ("Loja", "ID", "Nome", "Cargo", "Telefone", "CPF", "Admissão", "Status"),
            {
                "loja": {"width": 120, "anchor": "w", "stretch": False},
                "id": {"width": 100, "anchor": "center", "stretch": False},
                "nome": {"width": 200, "anchor": "w", "stretch": True},
                "cargo": {"width": 160, "anchor": "w", "stretch": False},
                "telefone": {"width": 120, "anchor": "center", "stretch": False},
                "cpf": {"width": 120, "anchor": "center", "stretch": False},
                "admissao": {"width": 100, "anchor": "center", "stretch": False},
                "status": {"width": 90, "anchor": "center", "stretch": False},
            },
        )

        estado_func = {"headers": [], "rows": []}

        def atualizar_funcionarios():
            itens = relatorios._funcionarios_contexto_relatorio()
            if not itens:
                tabela_func.delete(*tabela_func.get_children())
                estado_func["headers"] = []
                estado_func["rows"] = []
                return

            linhas = relatorios._linhas_tabela_funcionarios(itens)
            headers = ["Loja"] + linhas[0][:-1]  # remove loja do fim, já exibimos no início
            rows = []
            for f, ln in zip(itens, linhas[1:]):
                # ln já inclui loja no fim; descartamos para não duplicar
                ln = list(ln)
                if ln:
                    ln = ln[:-1]
                rows.append([f.get("loja") or session.LOJA_ATUAL or get_loja_padrao()] + ln)

            if session.LOJA_ATUAL == "GERAL":
                tabela_func.column("loja", width=120, minwidth=80, stretch=False)
            else:
                tabela_func.column("loja", width=0, minwidth=0, stretch=False)

            tabela_func.delete(*tabela_func.get_children())
            for r in rows:
                tabela_func.insert("", "end", values=tuple(r))

            estado_func["headers"] = headers
            estado_func["rows"] = rows

        btns_func = tk.Frame(bloco_func, bg=COR_CARD)
        btns_func.pack(anchor="w", pady=(8, 0))
        botao(btns_func, "Atualizar Dados", lambda: (atualizar_resumo(), atualizar_funcionarios()), width=16).pack(side="left", padx=(0, 8))
        botao(
            btns_func,
            "Imprimir",
            lambda: _imprimir_relatorio(
                relatorios._titulo_relatorio_funcionarios(),
                f"Loja: {_loja_alvo()} | Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}",
                estado_func.get("headers") or [],
                estado_func.get("rows") or [],
            ),
            width=12,
        ).pack(side="left", padx=(0, 8))
        botao(btns_func, "Salvar PDF", relatorios.gerar_pdf_funcionarios, width=14).pack(side="left", padx=(0, 8))
        botao(btns_func, "Exportar Excel", relatorios.exportar_excel_funcionarios, width=14).pack(side="left")

        # Perdas
        bloco_perdas = painel(tab_perdas, padx=12, pady=10)
        bloco_perdas.pack(fill="both", expand=True, pady=8)

        filtro = tk.Frame(bloco_perdas, bg=COR_CARD)
        filtro.pack(fill="x", pady=(0, 8))

        tk.Label(
            filtro,
            text="Período (DD/MM/AAAA):",
            bg=COR_CARD,
            fg=COR_TXT,
            font=FONTE_PADRAO,
        ).pack(side="left")

        hoje = datetime.now().strftime("%d/%m/%Y")
        inicio_mes = datetime.now().replace(day=1).strftime("%d/%m/%Y")

        var_ini = tk.StringVar(value=inicio_mes)
        var_fim = tk.StringVar(value=hoje)

        ent_ini = tk.Entry(filtro, textvariable=var_ini, width=12, bg=COR_INPUT_BG, fg=COR_INPUT_FG, relief="sunken", bd=2)
        ent_ini.pack(side="left", padx=(8, 4), ipady=2)
        tk.Label(filtro, text="até", bg=COR_CARD, fg=COR_TXT, font=FONTE_PADRAO).pack(side="left", padx=(4, 4))
        ent_fim = tk.Entry(filtro, textvariable=var_fim, width=12, bg=COR_INPUT_BG, fg=COR_INPUT_FG, relief="sunken", bd=2)
        ent_fim.pack(side="left", padx=(0, 8), ipady=2)

        cols_perdas = ("loja", "data", "codigo", "descricao", "lote", "qtd", "motivo", "valor_total", "usuario", "obs")
        tabela_perdas = _criar_tabela(
            bloco_perdas,
            cols_perdas,
            ("Loja", "Data/Hora", "Código", "Descrição", "Lote", "Qtd", "Motivo", "Valor Total", "Usuário", "Observação"),
            {
                "loja": {"width": 120, "anchor": "w", "stretch": False},
                "data": {"width": 130, "anchor": "center", "stretch": False},
                "codigo": {"width": 90, "anchor": "center", "stretch": False},
                "descricao": {"width": 240, "anchor": "w", "stretch": True},
                "lote": {"width": 120, "anchor": "center", "stretch": False},
                "qtd": {"width": 60, "anchor": "center", "stretch": False},
                "motivo": {"width": 90, "anchor": "center", "stretch": False},
                "valor_total": {"width": 90, "anchor": "e", "stretch": False},
                "usuario": {"width": 110, "anchor": "center", "stretch": False},
                "obs": {"width": 220, "anchor": "w", "stretch": True},
            },
        )

        estado_perdas = {"headers": [], "rows": [], "data_inicio": inicio_mes, "data_fim": hoje}

        def atualizar_perdas():
            ini = var_ini.get().strip()
            fim = var_fim.get().strip()
            estado_perdas["data_inicio"] = ini
            estado_perdas["data_fim"] = fim

            itens = relatorios._perdas_contexto_relatorio(data_inicio=ini, data_fim=fim)
            if not itens:
                tabela_perdas.delete(*tabela_perdas.get_children())
                estado_perdas["headers"] = []
                estado_perdas["rows"] = []
                return

            # Constrói linhas focando no essencial, mas mantém loja/observação.
            rows = []
            for it in itens:
                rows.append(
                    [
                        it.get("loja") or session.LOJA_ATUAL or get_loja_padrao(),
                        it.get("data_hora", ""),
                        it.get("codigo", ""),
                        it.get("descricao", ""),
                        it.get("lote", ""),
                        it.get("qtd", ""),
                        it.get("motivo", ""),
                        f"{float(it.get('valor_total', 0.0)):.2f}",
                        it.get("usuario", ""),
                        it.get("observacao", ""),
                    ]
                )

            if session.LOJA_ATUAL == "GERAL":
                tabela_perdas.column("loja", width=120, minwidth=80, stretch=False)
            else:
                tabela_perdas.column("loja", width=0, minwidth=0, stretch=False)

            tabela_perdas.delete(*tabela_perdas.get_children())
            for r in rows:
                tabela_perdas.insert("", "end", values=tuple(r))

            estado_perdas["headers"] = ["Loja", "Data/Hora", "Código", "Descrição", "Lote", "Qtd", "Motivo", "Valor Total", "Usuário", "Observação"]
            estado_perdas["rows"] = rows

        btns_perdas = tk.Frame(bloco_perdas, bg=COR_CARD)
        btns_perdas.pack(anchor="w", pady=(8, 0))
        botao(btns_perdas, "Atualizar Dados", lambda: (atualizar_resumo(), atualizar_perdas()), width=16).pack(side="left", padx=(0, 8))
        botao(
            btns_perdas,
            "Imprimir",
            lambda: _imprimir_relatorio(
                relatorios._titulo_relatorio_perdas(estado_perdas.get("data_inicio"), estado_perdas.get("data_fim")),
                f"Loja: {_loja_alvo()} | Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}",
                estado_perdas.get("headers") or [],
                estado_perdas.get("rows") or [],
            ),
            width=12,
        ).pack(side="left", padx=(0, 8))
        botao(
            btns_perdas,
            "Salvar PDF",
            lambda: relatorios.gerar_pdf_perdas(data_inicio=estado_perdas.get("data_inicio"), data_fim=estado_perdas.get("data_fim")),
            width=14,
        ).pack(side="left", padx=(0, 8))
        botao(
            btns_perdas,
            "Exportar Excel",
            lambda: relatorios.exportar_excel_perdas(data_inicio=estado_perdas.get("data_inicio"), data_fim=estado_perdas.get("data_fim")),
            width=14,
        ).pack(side="left")

    # Alerta Diário (mantém em HTML para impressão rápida)
    bloco_diario = painel(tab_diario, padx=12, pady=10)
    bloco_diario.pack(fill="both", expand=True, pady=8)

    tk.Label(
        bloco_diario,
        text="Resumo diário automático por loja (HTML)",
        bg=COR_CARD,
        fg=COR_TXT,
        font=("MS Sans Serif", 9, "bold"),
    ).pack(anchor="w", pady=(0, 6))

    lbl_diario_gerado = tk.Label(
        bloco_diario,
        text="Gerado em: -",
        bg=COR_CARD,
        fg=COR_SUBTXT,
        font=FONTE_PADRAO,
    )
    lbl_diario_gerado.pack(anchor="w", pady=(0, 2))

    lbl_diario_arquivo = tk.Label(
        bloco_diario,
        text="Arquivo: -",
        bg=COR_CARD,
        fg=COR_SUBTXT,
        font=FONTE_PADRAO,
        wraplength=980,
        justify="left",
    )
    lbl_diario_arquivo.pack(anchor="w", pady=(0, 6))

    frame_diario_tab = tk.Frame(bloco_diario, bg=COR_CARD)
    frame_diario_tab.pack(fill="both", expand=True)
    frame_diario_tab.grid_rowconfigure(0, weight=1)
    frame_diario_tab.grid_columnconfigure(0, weight=1)

    tabela_diario = ttk.Treeview(
        frame_diario_tab,
        columns=("loja", "total", "vencidos", "ate_3", "ate_7", "ate_15", "ate_30", "alerta"),
        show="headings",
        height=10,
    )
    tabela_diario.heading("loja", text="Loja")
    tabela_diario.heading("total", text="Total")
    tabela_diario.heading("vencidos", text="Vencidos")
    tabela_diario.heading("ate_3", text="Até 3d")
    tabela_diario.heading("ate_7", text="Até 7d")
    tabela_diario.heading("ate_15", text="Até 15d")
    tabela_diario.heading("ate_30", text="Até 30d")
    tabela_diario.heading("alerta", text="Alerta")

    tabela_diario.column("loja", width=160, anchor="w")
    tabela_diario.column("total", width=80, anchor="center")
    tabela_diario.column("vencidos", width=90, anchor="center")
    tabela_diario.column("ate_3", width=80, anchor="center")
    tabela_diario.column("ate_7", width=80, anchor="center")
    tabela_diario.column("ate_15", width=80, anchor="center")
    tabela_diario.column("ate_30", width=80, anchor="center")
    tabela_diario.column("alerta", width=80, anchor="center")

    y_diario = ttk.Scrollbar(frame_diario_tab, orient="vertical", command=tabela_diario.yview)
    tabela_diario.configure(yscrollcommand=y_diario.set)
    tabela_diario.grid(row=0, column=0, sticky="nsew")
    y_diario.grid(row=0, column=1, sticky="ns")

    estado_diario = {"path": ""}

    def atualizar_diario(auto=True):
        alvo = _loja_alvo()
        if auto:
            path = relatorios.gerar_alerta_diario_auto(loja=alvo)
        else:
            path = relatorios.gerar_alerta_diario_hoje(loja=alvo)

        info = relatorios.dados_alerta_diario(loja=alvo) or {}
        estado_diario["path"] = path or estado_diario.get("path", "")
        lbl_diario_gerado.config(text=f"Gerado em: {info.get('gerado_em', '-')}")
        lbl_diario_arquivo.config(text=f"Arquivo: {estado_diario['path'] or '-'}")

        tabela_diario.delete(*tabela_diario.get_children())
        linhas = info.get("linhas", [])
        if not linhas:
            tabela_diario.insert("", "end", values=(alvo, 0, 0, 0, 0, 0, 0, 0))
            return

        for ln in linhas:
            tabela_diario.insert(
                "",
                "end",
                values=(
                    ln.get("loja", ""),
                    ln.get("total", 0),
                    ln.get("vencidos", 0),
                    ln.get("ate_3", 0),
                    ln.get("ate_7", 0),
                    ln.get("ate_15", 0),
                    ln.get("ate_30", 0),
                    ln.get("alerta", 0),
                ),
            )

    def visualizar_diario():
        path = estado_diario.get("path", "")
        if not path:
            atualizar_diario(auto=True)
            path = estado_diario.get("path", "")
        if not path:
            messagebox.showwarning("Aviso", "Não foi possível gerar o resumo diário.")
            return
        webbrowser.open(f"file://{path}")

    botoes_diario = tk.Frame(bloco_diario, bg=COR_CARD)
    botoes_diario.pack(anchor="w", pady=(8, 0))
    botao(botoes_diario, "Atualizar Diário", lambda: atualizar_diario(auto=False), width=16).pack(side="left", padx=(0, 8))
    botao(botoes_diario, "Visualizar HTML", visualizar_diario, width=16).pack(side="left")

    def atualizar_tudo():
        atualizar_resumo()
        atualizar_diario(auto=True)
        atualizar_produtos()
        if pode_sensivel:
            atualizar_funcionarios()
            atualizar_perdas()

    if combo_loja is not None:
        combo_loja.bind("<<ComboboxSelected>>", lambda _e: atualizar_tudo())

    session.set_loja(inicial or get_loja_padrao())
    atualizar_tudo()
