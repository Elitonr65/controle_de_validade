import os
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

from core import session
from core.appdata import get_loja_padrao
from core.config import *
from core.lojas import listar_lojas, salvar_arquivo_midia
from core.perdas import motivos_baixa
from core.permissoes import eh_admin
from core.produtos import (
    baixa_exige_aprovacao,
    baixa_produto,
    buscar_produto_por_barras,
    editar_produto,
    excluir_produto,
    listar_produtos,
    salvar_produto,
    texto_status,
)
from core.solicitacoes_baixa import solicitar_baixa, listar_solicitacoes, concluir_solicitacao
from core.plano_acao import STATUS_VALIDOS as STATUS_PLANO, listar_planos, upsert_plano_produto
from ui.win98 import aplicar_estilo_ttk, botao, painel, renderizar_preview_imagem

try:
    from tkcalendar import DateEntry
except Exception:
    DateEntry = None


def _perfil_atual():
    return str(session.PERFIL_LOGADO or "").strip().lower()


def _is_admin():
    perfil = _perfil_atual()
    if not perfil:
        return True
    return eh_admin(perfil)


def _loja_restrita():
    padrao = get_loja_padrao()
    return str(getattr(session, "LOJA_VINCULADA", None) or session.LOJA_ATUAL or padrao).strip() or padrao


def _campo_data(parent, width=16):
    if DateEntry:
        return DateEntry(
            parent,
            date_pattern="dd/mm/yyyy",
            width=width,
            background=COR_INPUT_BG,
            foreground=COR_INPUT_FG,
            borderwidth=2,
        )

    return tk.Entry(
        parent,
        width=width,
        bg=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    )


def _set_data_texto(widget, valor):
    try:
        if DateEntry and hasattr(widget, "set_date"):
            widget.set_date(datetime.strptime(str(valor), "%d/%m/%Y"))
            return
    except Exception:
        pass

    try:
        widget.delete(0, "end")
        widget.insert(0, str(valor))
    except Exception:
        pass


def _set_data_hoje(widget):
    hoje = datetime.now().strftime("%d/%m/%Y")
    _set_data_texto(widget, hoje)


def _data_valida(txt):
    try:
        datetime.strptime(str(txt).strip(), "%d/%m/%Y")
        return True
    except Exception:
        return False


def tela_produtos(parent):
    aplicar_estilo_ttk(parent)

    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=14, pady=12)

    tk.Label(
        frame,
        text="Cadastro de Itens de Validade",
        fg=COR_TXT,
        bg=COR_BG,
        font=("MS Sans Serif", 15, "bold"),
    ).pack(anchor="w", pady=(0, 8))

    form = painel(frame, padx=14, pady=12)
    form.pack(fill="x", pady=(0, 8))

    estado = {
        "img_ref": None,
        "foto_atual": "",
    }

    def campo(rotulo, row, col, width=22):
        tk.Label(
            form,
            text=rotulo,
            fg=COR_TXT,
            bg=COR_CARD,
            font=FONTE_PADRAO,
        ).grid(row=row, column=col, sticky="w", pady=3)

        ent = tk.Entry(
            form,
            width=width,
            bg=COR_INPUT_BG,
            fg=COR_INPUT_FG,
            relief="sunken",
            bd=2,
        )
        ent.grid(row=row, column=col + 1, sticky="w", padx=6, pady=3, ipady=2)
        return ent

    ent_codigo = campo("Código", 0, 0, width=18)
    ent_barras = campo("Código de Barras", 0, 2, width=18)
    var_modo_leitor = tk.BooleanVar(value=True)
    chk_leitor = tk.Checkbutton(
        form,
        text="Modo Leitor",
        variable=var_modo_leitor,
        bg=COR_CARD,
        fg=COR_TXT,
        activebackground=COR_CARD,
        font=FONTE_PADRAO,
        selectcolor=COR_INPUT_BG,
    )
    chk_leitor.grid(row=0, column=5, sticky="w", padx=(8, 0), pady=3)
    ent_descricao = campo("Descrição do Produto", 1, 0, width=44)
    ent_marca = campo("Marca", 1, 2, width=18)
    ent_lote = campo("Lote", 2, 0, width=18)
    ent_qtd = campo("Quantidade", 2, 2, width=10)

    tk.Label(
        form,
        text="Data de Chegada",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=3, column=0, sticky="w", pady=3)
    ent_chegada = _campo_data(form, width=14)
    ent_chegada.grid(row=3, column=1, sticky="w", padx=6, pady=3, ipady=2)
    _set_data_hoje(ent_chegada)

    tk.Label(
        form,
        text="Validade",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=3, column=2, sticky="w", pady=3)
    ent_validade = _campo_data(form, width=14)
    ent_validade.grid(row=3, column=3, sticky="w", padx=6, pady=3, ipady=2)
    _set_data_hoje(ent_validade)

    tk.Label(
        form,
        text="Loja",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=4, column=0, sticky="w", pady=3)
    var_loja = tk.StringVar(value="")
    combo_loja = ttk.Combobox(
        form,
        textvariable=var_loja,
        state="readonly",
        width=20,
    )
    combo_loja.grid(row=4, column=1, sticky="w", padx=6, pady=3)

    tk.Label(
        form,
        text="Foto Produto (Opcional)",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=4, column=2, sticky="w", pady=3)
    var_foto = tk.StringVar(value="")
    ent_foto = tk.Entry(
        form,
        textvariable=var_foto,
        width=24,
        bg=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    )
    ent_foto.grid(row=4, column=3, sticky="w", padx=6, pady=3, ipady=2)

    preview_box = tk.Frame(form, bg=COR_CARD)
    preview_box.grid(row=0, column=4, rowspan=5, padx=(14, 4), sticky="n")

    tk.Label(
        preview_box,
        text="Foto do Produto",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).pack(anchor="w")

    preview_size = 140
    canvas_preview = tk.Canvas(
        preview_box,
        width=preview_size,
        height=preview_size,
        bg=COR_INPUT_BG,
        relief="sunken",
        bd=2,
        highlightthickness=0,
    )
    canvas_preview.pack(pady=(4, 0))

    def atualizar_preview_foto(caminho=None):
        if caminho is not None:
            estado["foto_atual"] = str(caminho or "").strip()

        renderizar_preview_imagem(
            canvas_preview,
            estado,
            estado.get("foto_atual", ""),
            modo="cover",
        )

    canvas_preview.bind("<Configure>", lambda _e: atualizar_preview_foto(None))

    def selecionar_foto():
        caminho = filedialog.askopenfilename(
            title="Selecionar foto do produto",
            filetypes=[
                ("Imagens", "*.png;*.jpg;*.jpeg;*.bmp;*.gif;*.webp"),
                ("Todos os arquivos", "*.*"),
            ],
        )
        if caminho:
            var_foto.set(caminho)
            atualizar_preview_foto(caminho)

    botao(form, "Selecionar", selecionar_foto, width=10).grid(row=4, column=5, padx=(4, 0), pady=3)

    operacoes = painel(frame, padx=8, pady=8)
    operacoes.pack(fill="x", pady=(0, 8))

    abas_operacoes = ttk.Notebook(operacoes)
    abas_operacoes.pack(fill="x")

    tab_cadastro = tk.Frame(abas_operacoes, bg=COR_CARD)
    tab_baixa = tk.Frame(abas_operacoes, bg=COR_CARD)
    tab_solic = tk.Frame(abas_operacoes, bg=COR_CARD)
    tab_plano = tk.Frame(abas_operacoes, bg=COR_CARD)
    abas_operacoes.add(tab_cadastro, text="Entrada")
    abas_operacoes.add(tab_baixa, text="Saída (Baixa)")
    abas_operacoes.add(tab_solic, text="Solicitações")
    abas_operacoes.add(tab_plano, text="Plano de Ação")

    botoes_cadastro = tk.Frame(tab_cadastro, bg=COR_CARD)
    botoes_cadastro.pack(anchor="w", padx=8, pady=8)

    tk.Label(
        tab_cadastro,
        text="Entrada de estoque: preencha os dados do lote e clique em Salvar.",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).pack(anchor="w", padx=8, pady=(0, 8))

    var_motivo = tk.StringVar(value=motivos_baixa()[0])
    var_qtd_baixa = tk.StringVar(value="")
    var_contexto_baixa = tk.StringVar(value="")
    var_obs_baixa = tk.StringVar(value="")
    var_foto_baixa = tk.StringVar(value="")

    var_plano_contexto = tk.StringVar(value="Selecione um produto para montar o plano de acao.")
    var_plano_responsavel = tk.StringVar(value="")
    var_plano_prazo = tk.StringVar(value=datetime.now().strftime("%d/%m/%Y"))
    var_plano_status = tk.StringVar(value="Aberto")
    var_plano_acao = tk.StringVar(value="")
    var_plano_obs = tk.StringVar(value="")
    var_previsao = tk.StringVar(value="Previsão de risco: até 3d 0 | até 7d 0 | até 15d 0")
    plano_selecionado = {"produto": {}}

    baixa_form = tk.Frame(tab_baixa, bg=COR_CARD)
    baixa_form.pack(fill="x", padx=8, pady=8)

    tk.Label(
        baixa_form,
        text="Produto Selecionado:",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=0, column=0, sticky="w", pady=3)

    combo_prod_baixa = ttk.Combobox(
        baixa_form,
        textvariable=var_contexto_baixa,
        state="readonly",
        width=72,
    )
    combo_prod_baixa.grid(row=0, column=1, columnspan=4, sticky="w", padx=6, pady=3)

    tk.Label(
        baixa_form,
        text="Dica: você pode selecionar na tabela ou escolher aqui.",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
    ).grid(row=0, column=5, sticky="w", padx=(8, 0), pady=3)

    tk.Label(
        baixa_form,
        text="Motivo Baixa:",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=1, column=0, sticky="w", pady=3)

    combo_motivo = ttk.Combobox(
        baixa_form,
        textvariable=var_motivo,
        values=motivos_baixa(),
        state="readonly",
        width=18,
    )
    combo_motivo.grid(row=1, column=1, sticky="w", padx=6, pady=3)

    tk.Label(
        baixa_form,
        text="Qtd Baixa:",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=1, column=2, sticky="w", pady=3, padx=(10, 0))

    ent_qtd_baixa = tk.Entry(
        baixa_form,
        textvariable=var_qtd_baixa,
        width=10,
        bg=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    )
    ent_qtd_baixa.grid(row=1, column=3, sticky="w", padx=6, pady=3, ipady=2)

    botoes_baixa = tk.Frame(baixa_form, bg=COR_CARD)
    botoes_baixa.grid(row=1, column=4, sticky="w", padx=(10, 0))

    tk.Label(
        baixa_form,
        text="Observação:",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=2, column=0, sticky="w", pady=3)
    ent_obs_baixa = tk.Entry(
        baixa_form,
        textvariable=var_obs_baixa,
        width=72,
        bg=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    )
    ent_obs_baixa.grid(row=2, column=1, columnspan=4, sticky="w", padx=6, pady=3, ipady=2)

    lbl_foto_baixa = tk.Label(
        baixa_form,
        text="Foto Evidência:",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    )
    lbl_foto_baixa.grid(row=3, column=0, sticky="w", pady=3)
    ent_foto_baixa = tk.Entry(
        baixa_form,
        textvariable=var_foto_baixa,
        width=56,
        bg=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    )
    ent_foto_baixa.grid(row=3, column=1, columnspan=3, sticky="w", padx=6, pady=3, ipady=2)

    def selecionar_foto_baixa():
        caminho = filedialog.askopenfilename(
            title="Selecionar foto de evidencia",
            filetypes=[
                ("Imagens", "*.png;*.jpg;*.jpeg;*.bmp;*.gif;*.webp"),
                ("Todos os arquivos", "*.*"),
            ],
        )
        if caminho:
            var_foto_baixa.set(caminho)

    btn_foto_baixa = botao(baixa_form, "Selecionar", selecionar_foto_baixa, width=10)
    btn_foto_baixa.grid(row=3, column=4, sticky="w", padx=(10, 0))

    lbl_dica_evid = tk.Label(
        baixa_form,
        text="Obrigatório apenas para PERDA/AVARIA quando exigir aprovação.",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
    )
    lbl_dica_evid.grid(row=3, column=5, sticky="w", padx=(8, 0), pady=3)

    def atualizar_visibilidade_evidencia(_event=None):
        motivo_norm = var_motivo.get().strip().lower()
        perfil = _perfil_atual()
        precisa = (motivo_norm in ("perda", "avaria")) and (perfil not in ("gerente", "admin"))

        if precisa:
            lbl_foto_baixa.grid()
            ent_foto_baixa.grid()
            btn_foto_baixa.grid()
            lbl_dica_evid.grid()
        else:
            lbl_foto_baixa.grid_remove()
            ent_foto_baixa.grid_remove()
            btn_foto_baixa.grid_remove()
            lbl_dica_evid.grid_remove()
            var_foto_baixa.set("")

    # Por padrão, não polui a tela com foto se não for necessária.
    lbl_foto_baixa.grid_remove()
    ent_foto_baixa.grid_remove()
    btn_foto_baixa.grid_remove()
    lbl_dica_evid.grid_remove()

    # Solicitações de baixa (acompanhamento do usuário)
    sol_frame = tk.Frame(tab_solic, bg=COR_CARD)
    sol_frame.pack(fill="both", expand=True, padx=8, pady=8)

    filtros_sol = tk.Frame(sol_frame, bg=COR_CARD)
    filtros_sol.pack(fill="x", pady=(0, 6))

    tk.Label(
        filtros_sol,
        text="Status:",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).pack(side="left")

    var_status_sol = tk.StringVar(value="Todos")
    combo_status_sol = ttk.Combobox(
        filtros_sol,
        textvariable=var_status_sol,
        state="readonly",
        width=14,
        values=("Todos", "pendente", "aprovada", "rejeitada", "concluida"),
    )
    combo_status_sol.pack(side="left", padx=(6, 12))

    lbl_sol_user = tk.Label(
        filtros_sol,
        text=f"Solicitante: {session.USUARIO_LOGADO or '-'}",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
    )
    lbl_sol_user.pack(side="left")

    btns_sol_top = tk.Frame(filtros_sol, bg=COR_CARD)
    btns_sol_top.pack(side="right")

    btn_atualizar_sol = botao(btns_sol_top, "Atualizar", lambda: None, width=12)
    btn_atualizar_sol.pack(side="left")

    box_sol = painel(sol_frame, padx=6, pady=6)
    box_sol.pack(fill="both", expand=True)

    cols_sol = (
        "id",
        "data",
        "status",
        "produto",
        "lote",
        "qtd",
        "motivo",
        "loja",
        "aprovador",
        "decisao",
    )
    tabela_sol = ttk.Treeview(box_sol, columns=cols_sol, show="headings", height=8)
    tabela_sol.heading("id", text="ID")
    tabela_sol.heading("data", text="Data/Hora")
    tabela_sol.heading("status", text="Status")
    tabela_sol.heading("produto", text="Produto")
    tabela_sol.heading("lote", text="Lote")
    tabela_sol.heading("qtd", text="Qtd")
    tabela_sol.heading("motivo", text="Motivo")
    tabela_sol.heading("loja", text="Loja")
    tabela_sol.heading("aprovador", text="Aprovador")
    tabela_sol.heading("decisao", text="Decisão")

    tabela_sol.column("id", width=90, anchor="center")
    tabela_sol.column("data", width=110, anchor="center")
    tabela_sol.column("status", width=90, anchor="center")
    tabela_sol.column("produto", width=200, anchor="w")
    tabela_sol.column("lote", width=80, anchor="center")
    tabela_sol.column("qtd", width=50, anchor="center")
    tabela_sol.column("motivo", width=90, anchor="center")
    tabela_sol.column("loja", width=120, anchor="center")
    tabela_sol.column("aprovador", width=110, anchor="center")
    tabela_sol.column("decisao", width=110, anchor="center")

    y_sol = ttk.Scrollbar(box_sol, orient="vertical", command=tabela_sol.yview)
    tabela_sol.configure(yscrollcommand=y_sol.set)
    tabela_sol.pack(side="left", fill="both", expand=True)
    y_sol.pack(side="right", fill="y")

    detalhe_sol_box = tk.Frame(sol_frame, bg=COR_CARD)
    detalhe_sol_box.pack(fill="x", pady=(6, 0))

    tk.Label(
        detalhe_sol_box,
        text="Detalhes da solicitação",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 9, "bold"),
    ).pack(anchor="w")

    detalhe_sol = tk.Text(
        detalhe_sol_box,
        height=4,
        wrap="word",
        bg=COR_INPUT_BG,
        fg=COR_TXT,
        relief="sunken",
        bd=2,
        font=("MS Sans Serif", 8),
        padx=6,
        pady=4,
    )
    detalhe_sol.pack(fill="x", pady=(4, 0))
    detalhe_sol.config(state="disabled")

    btns_sol = tk.Frame(sol_frame, bg=COR_CARD)
    btns_sol.pack(anchor="w", pady=(6, 0))

    btn_concluir = botao(btns_sol, "Concluir Baixa", lambda: None, width=14)
    btn_concluir.pack(side="left", padx=(0, 6))
    btn_concluir.configure(state="disabled")
    sol_estado = {"registros": {}}

    # Plano de acao
    plano_form = tk.Frame(tab_plano, bg=COR_CARD)
    plano_form.pack(fill="x", padx=8, pady=8)

    tk.Label(plano_form, text="Produto:", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=0, column=0, sticky="w", pady=3)
    ent_plano_ctx = tk.Entry(
        plano_form,
        textvariable=var_plano_contexto,
        width=74,
        state="readonly",
        readonlybackground=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    )
    ent_plano_ctx.grid(row=0, column=1, columnspan=5, sticky="w", padx=6, pady=3, ipady=2)

    tk.Label(plano_form, text="Responsável:", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=1, column=0, sticky="w", pady=3)
    ent_plano_resp = tk.Entry(plano_form, textvariable=var_plano_responsavel, width=22, bg=COR_INPUT_BG, fg=COR_INPUT_FG, relief="sunken", bd=2)
    ent_plano_resp.grid(row=1, column=1, sticky="w", padx=6, pady=3, ipady=2)

    tk.Label(plano_form, text="Prazo:", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=1, column=2, sticky="w", padx=(10, 0), pady=3)
    ent_plano_prazo = _campo_data(plano_form, width=12)
    ent_plano_prazo.grid(row=1, column=3, sticky="w", padx=6, pady=3, ipady=2)
    _set_data_texto(ent_plano_prazo, datetime.now().strftime("%d/%m/%Y"))

    tk.Label(plano_form, text="Status:", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=1, column=4, sticky="w", pady=3)
    combo_plano_status = ttk.Combobox(
        plano_form,
        textvariable=var_plano_status,
        values=STATUS_PLANO,
        state="readonly",
        width=14,
    )
    combo_plano_status.grid(row=1, column=5, sticky="w", padx=6, pady=3)

    tk.Label(plano_form, text="Ação:", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=2, column=0, sticky="w", pady=3)
    ent_plano_acao = tk.Entry(plano_form, textvariable=var_plano_acao, width=74, bg=COR_INPUT_BG, fg=COR_INPUT_FG, relief="sunken", bd=2)
    ent_plano_acao.grid(row=2, column=1, columnspan=5, sticky="w", padx=6, pady=3, ipady=2)

    tk.Label(plano_form, text="Observação:", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=3, column=0, sticky="w", pady=3)
    ent_plano_obs = tk.Entry(plano_form, textvariable=var_plano_obs, width=74, bg=COR_INPUT_BG, fg=COR_INPUT_FG, relief="sunken", bd=2)
    ent_plano_obs.grid(row=3, column=1, columnspan=5, sticky="w", padx=6, pady=3, ipady=2)

    tk.Label(
        plano_form,
        textvariable=var_previsao,
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8, "bold"),
    ).grid(row=4, column=0, columnspan=6, sticky="w", pady=(4, 0))

    # Lista de produtos que precisam de atencao (alerta/vencido)
    tk.Label(
        tab_plano,
        text="Produtos que precisam de atenção (alerta/vencido)",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 9, "bold"),
    ).pack(anchor="w", padx=8, pady=(4, 0))

    atencao_wrap = tk.Frame(tab_plano, bg=COR_CARD)
    atencao_wrap.pack(fill="x", padx=8, pady=(4, 8))

    tabela_atencao = ttk.Treeview(
        atencao_wrap,
        columns=("codigo", "produto", "lote", "qtd", "dias", "situacao"),
        show="headings",
        height=6,
    )
    tabela_atencao.heading("codigo", text="Código")
    tabela_atencao.heading("produto", text="Produto")
    tabela_atencao.heading("lote", text="Lote")
    tabela_atencao.heading("qtd", text="Qtd")
    tabela_atencao.heading("dias", text="Dias")
    tabela_atencao.heading("situacao", text="Situação")

    tabela_atencao.column("codigo", width=90, anchor="center")
    tabela_atencao.column("produto", width=260, anchor="w")
    tabela_atencao.column("lote", width=130, anchor="center")
    tabela_atencao.column("qtd", width=70, anchor="center")
    tabela_atencao.column("dias", width=70, anchor="center")
    tabela_atencao.column("situacao", width=200, anchor="w")
    tabela_atencao.tag_configure("vencido", background="#F7D7D9")
    tabela_atencao.tag_configure("alerta", background="#FFF3CD")

    y_att = ttk.Scrollbar(atencao_wrap, orient="vertical", command=tabela_atencao.yview)
    tabela_atencao.configure(yscrollcommand=y_att.set)
    tabela_atencao.pack(side="left", fill="x", expand=True)
    y_att.pack(side="right", fill="y")

    atencao_meta = {}

    plano_btns = tk.Frame(tab_plano, bg=COR_CARD)
    plano_btns.pack(fill="x", padx=8, pady=(0, 6))

    plano_table_wrap = tk.Frame(tab_plano, bg=COR_CARD)
    plano_table_wrap.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    tabela_planos = ttk.Treeview(
        plano_table_wrap,
        columns=("id", "codigo", "produto", "responsavel", "prazo", "status", "acao", "loja"),
        show="headings",
        height=7,
    )
    tabela_planos.heading("id", text="ID")
    tabela_planos.heading("codigo", text="Código")
    tabela_planos.heading("produto", text="Produto")
    tabela_planos.heading("responsavel", text="Responsavel")
    tabela_planos.heading("prazo", text="Prazo")
    tabela_planos.heading("status", text="Status")
    tabela_planos.heading("acao", text="Ação")
    tabela_planos.heading("loja", text="Loja")
    tabela_planos.column("id", width=90, anchor="center")
    tabela_planos.column("codigo", width=80, anchor="center")
    tabela_planos.column("produto", width=190, anchor="w")
    tabela_planos.column("responsavel", width=140, anchor="w")
    tabela_planos.column("prazo", width=90, anchor="center")
    tabela_planos.column("status", width=110, anchor="center")
    tabela_planos.column("acao", width=260, anchor="w")
    tabela_planos.column("loja", width=80, anchor="center")

    y_plano = ttk.Scrollbar(plano_table_wrap, orient="vertical", command=tabela_planos.yview)
    tabela_planos.configure(yscrollcommand=y_plano.set)
    tabela_planos.pack(side="left", fill="both", expand=True)
    y_plano.pack(side="right", fill="y")

    var_filtro = tk.StringVar(value="")

    def criar_filtro(parent):
        filtro = tk.Frame(parent, bg=COR_CARD)
        filtro.pack(fill="x", padx=8, pady=(0, 6))

        tk.Label(
            filtro,
            text="Filtro:",
            fg=COR_TXT,
            bg=COR_CARD,
            font=FONTE_PADRAO,
        ).pack(side="left")
        ent = tk.Entry(
            filtro,
            textvariable=var_filtro,
            width=32,
            bg=COR_INPUT_BG,
            fg=COR_INPUT_FG,
            relief="sunken",
            bd=2,
        )
        ent.pack(side="left", padx=6, ipady=2)
        botao(filtro, "Aplicar", lambda: aplicar_filtro(), width=10).pack(side="left", padx=(6, 0))
        return ent

    def criar_tabela_produtos(parent, height=11):
        box = painel(parent, padx=8, pady=8)
        box.pack(fill="both", expand=True, padx=8, pady=(4, 8))

        tabela = ttk.Treeview(
            box,
            columns=(
                "codigo",
                "barras",
                "descricao",
                "lote",
                "qtd",
                "chegada",
                "validade",
                "status",
                "foto",
                "fornecedor",
                "marca",
                "valor_unitario",
                "custo_unitario",
            ),
            show="headings",
            height=height,
        )

        tabela.heading("codigo", text="Código")
        tabela.heading("barras", text="Cod.Barras")
        tabela.heading("descricao", text="Descrição")
        tabela.heading("lote", text="Lote")
        tabela.heading("qtd", text="Qtd")
        tabela.heading("chegada", text="Chegada")
        tabela.heading("validade", text="Validade")
        tabela.heading("status", text="Status")
        tabela.heading("foto", text="")
        tabela.heading("fornecedor", text="")
        tabela.heading("marca", text="")
        tabela.heading("valor_unitario", text="")
        tabela.heading("custo_unitario", text="")

        tabela.column("codigo", width=120, anchor="center")
        tabela.column("barras", width=120, anchor="center")
        tabela.column("descricao", width=220, anchor="w")
        tabela.column("lote", width=120, anchor="center")
        tabela.column("qtd", width=90, anchor="center")
        tabela.column("chegada", width=120, anchor="center")
        tabela.column("validade", width=120, anchor="center")
        tabela.column("status", width=150, anchor="center")
        tabela.column("foto", width=0, minwidth=0, stretch=False)
        tabela.column("fornecedor", width=0, minwidth=0, stretch=False)
        tabela.column("marca", width=0, minwidth=0, stretch=False)
        tabela.column("valor_unitario", width=0, minwidth=0, stretch=False)
        tabela.column("custo_unitario", width=0, minwidth=0, stretch=False)

        scroll_y = ttk.Scrollbar(box, orient="vertical", command=tabela.yview)
        scroll_x = ttk.Scrollbar(box, orient="horizontal", command=tabela.xview)
        tabela.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        tabela.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")

        box.grid_columnconfigure(0, weight=1)
        box.grid_rowconfigure(0, weight=1)
        return tabela

    ent_filtro = criar_filtro(tab_cadastro)
    tabela_entrada = criar_tabela_produtos(tab_cadastro, height=10)

    criar_filtro(tab_baixa)
    tabela_baixa = criar_tabela_produtos(tab_baixa, height=10)
    tabela_baixa_state = {"carregada": False}

    def lojas_permitidas():
        if _is_admin():
            return listar_lojas()
        return [_loja_restrita()]

    def loja_ctx():
        if _is_admin():
            return var_loja.get().strip() or get_loja_padrao()
        return _loja_restrita()

    def atualizar_lojas():
        lojas = lojas_permitidas()
        atual = var_loja.get().strip()
        combo_loja["values"] = lojas

        if _is_admin():
            if atual in lojas:
                var_loja.set(atual)
            elif session.LOJA_ATUAL in lojas:
                var_loja.set(session.LOJA_ATUAL)
            elif lojas:
                var_loja.set(lojas[0])
            else:
                var_loja.set(get_loja_padrao())
            combo_loja.configure(state="readonly")
        else:
            fixa = _loja_restrita()
            var_loja.set(fixa)
            combo_loja.configure(state="disabled")

    tabelas = (tabela_entrada, tabela_baixa)
    _sync = {"ativo": False}

    def _tabela_ativa():
        try:
            aba = abas_operacoes.select()
            if aba == str(tab_baixa):
                return tabela_baixa
        except Exception:
            pass
        return tabela_entrada

    def _tabela_com_selecao():
        atual_tab = _tabela_ativa()
        if atual_tab.selection():
            return atual_tab
        outra = tabela_baixa if atual_tab is tabela_entrada else tabela_entrada
        if outra.selection():
            return outra
        return atual_tab

    def _sincronizar_selecao(codigo, origem=None):
        if _sync["ativo"]:
            return
        _sync["ativo"] = True
        try:
            for tab in tabelas:
                if origem is not None and tab is origem:
                    continue
                for iid in tab.get_children():
                    vals = tab.item(iid).get("values", [])
                    if vals and str(vals[0]).strip() == codigo:
                        tab.selection_set(iid)
                        tab.focus(iid)
                        tab.see(iid)
                        break
        finally:
            _sync["ativo"] = False

    cache_itens = {"loja": None, "itens": []}

    def _carregar_itens(force=False):
        loja = loja_ctx()
        if force or cache_itens["loja"] != loja:
            cache_itens["itens"] = listar_produtos(loja=loja)
            cache_itens["loja"] = loja
        return list(cache_itens["itens"])

    def _previsao_risco_itens(itens):
        resumo = {"ate_3": 0, "ate_7": 0, "ate_15": 0}
        for p in itens:
            try:
                dias = int(p.get("dias", 0))
            except Exception:
                continue
            if dias < 0:
                continue
            if dias <= 15:
                resumo["ate_15"] += 1
            if dias <= 7:
                resumo["ate_7"] += 1
            if dias <= 3:
                resumo["ate_3"] += 1
        return resumo

    def _render_tabela(tabela, itens, filtro_txt=""):
        tabela.delete(*tabela.get_children())
        filtro = str(filtro_txt or "").strip().lower()

        for item in itens:
            codigo = str(item.get("codigo") or "").strip()
            descricao = str(item.get("descricao") or item.get("nome") or "").strip()
            barras = str(item.get("barras") or "").strip()
            lote = str(item.get("lote") or "").strip()
            qtd = str(item.get("qtd") or "").strip()
            chegada = str(item.get("chegada") or item.get("cadastro") or "").strip()
            validade = str(item.get("validade") or "").strip()
            fornecedor = str(item.get("fornecedor") or "").strip()
            marca = str(item.get("marca") or "").strip()
            valor_unitario = str(item.get("valor_unitario") or "0").strip()
            custo_unitario = str(item.get("custo_unitario") or "0").strip()
            foto = str(item.get("foto") or "").strip()

            try:
                dias = int(item.get("dias", 0))
            except Exception:
                dias = 0
            faixa = str(item.get("faixa") or "").strip() or "ok"
            status_txt = texto_status(dias, faixa)

            if filtro:
                texto = " ".join(
                    [
                        codigo,
                        descricao,
                        barras,
                        lote,
                        fornecedor,
                        marca,
                        valor_unitario,
                        custo_unitario,
                        qtd,
                        chegada,
                        validade,
                        status_txt,
                    ]
                ).lower()
                if filtro not in texto:
                    continue

            tabela.insert(
                "",
                "end",
                values=(
                    codigo,
                    barras,
                    descricao,
                    lote,
                    qtd,
                    chegada,
                    validade,
                    status_txt,
                    foto,
                    fornecedor,
                    marca,
                    valor_unitario,
                    custo_unitario,
                ),
            )

    def codigo_alvo():
        tabela = _tabela_com_selecao()
        sel = tabela.selection()
        if sel:
            valores = tabela.item(sel[0]).get("values", [])
            if valores:
                return str(valores[0]).strip()
        return ent_codigo.get().strip()

    baixa_opcoes = {"mapa": {}}

    def _fmt_item_baixa(codigo, descricao, lote, qtd):
        c = str(codigo or "").strip()
        d = str(descricao or "").strip()
        l = str(lote or "").strip()
        q = str(qtd or "").strip()
        return f"{c} | {d} | Lote {l} | Estoque {q}"

    def atualizar_lista_baixa(preservar=True, itens=None):
        atual = var_contexto_baixa.get().strip()
        baixa_opcoes["mapa"].clear()

        itens = list(itens or _carregar_itens())

        def _ordem(p):
            try:
                return int(p.get("dias", 999999))
            except Exception:
                return 999999

        itens.sort(key=lambda p: (_ordem(p), str(p.get("descricao") or p.get("nome") or "").lower()))

        valores = []
        for p in itens:
            codigo = str(p.get("codigo") or "").strip()
            descricao = str(p.get("descricao") or p.get("nome") or "").strip()
            lote = str(p.get("lote") or "").strip()
            qtd = str(p.get("qtd") or "").strip()
            if not codigo or not descricao:
                continue

            label = _fmt_item_baixa(codigo, descricao, lote, qtd)
            valores.append(label)
            baixa_opcoes["mapa"][label] = dict(p)

        combo_prod_baixa["values"] = valores

        if preservar and atual in valores:
            var_contexto_baixa.set(atual)
        elif atual and atual not in valores:
            var_contexto_baixa.set("")

    def produto_baixa_selecionado():
        sel_txt = var_contexto_baixa.get().strip()
        if sel_txt:
            p = baixa_opcoes["mapa"].get(sel_txt)
            if p:
                return p
        return {}

    def ao_selecionar_prod_baixa(_event=None):
        p = produto_baixa_selecionado()
        if not p:
            return

        if not var_qtd_baixa.get().strip():
            var_qtd_baixa.set(str(p.get("qtd") or ""))

        foto = str(p.get("foto") or "").strip()
        if foto:
            var_foto.set(foto)
            atualizar_preview_foto(foto)

    def atualizar_contexto_baixa(vals=None):
        if not vals:
            var_contexto_baixa.set("")
            var_qtd_baixa.set("")
            return

        codigo = str(vals[0]) if len(vals) > 0 else ""
        descricao = str(vals[2]) if len(vals) > 2 else ""
        lote = str(vals[3]) if len(vals) > 3 else ""
        qtd = str(vals[4]) if len(vals) > 4 else ""

        var_contexto_baixa.set(_fmt_item_baixa(codigo, descricao, lote, qtd))
        if not var_qtd_baixa.get().strip():
            var_qtd_baixa.set(qtd)

    def produto_da_linha(vals=None):
        base = vals
        if base is None:
            tabela_sel = _tabela_com_selecao()
            sel = tabela_sel.selection()
            if not sel:
                return {}
            base = tabela_sel.item(sel[0]).get("values", [])

        if not base:
            return {}

        return {
            "codigo": str(base[0]) if len(base) > 0 else "",
            "barras": str(base[1]) if len(base) > 1 else "",
            "descricao": str(base[2]) if len(base) > 2 else "",
            "lote": str(base[3]) if len(base) > 3 else "",
            "qtd": str(base[4]) if len(base) > 4 else "",
            "chegada": str(base[5]) if len(base) > 5 else "",
            "validade": str(base[6]) if len(base) > 6 else "",
            "status_txt": str(base[7]) if len(base) > 7 else "",
            "foto": str(base[8]) if len(base) > 8 else "",
            "marca": str(base[10]) if len(base) > 10 else "",
            "valor_unitario": str(base[11]) if len(base) > 11 else "0",
            "custo_unitario": str(base[12]) if len(base) > 12 else "0",
            "loja": loja_ctx(),
        }

    def atualizar_contextos_plano(vals=None):
        p = produto_da_linha(vals)
        if not p:
            var_plano_contexto.set("Selecione um produto para montar o plano de ação.")
            plano_selecionado["produto"] = {}
            return

        plano_selecionado["produto"] = dict(p)
        ctx = f"{p.get('codigo')} | {p.get('descricao')} | Lote {p.get('lote')} | Estoque {p.get('qtd')}"
        var_plano_contexto.set(ctx)

    def validar_formulario():
        codigo = ent_codigo.get().strip()
        barras = ent_barras.get().strip()
        descricao = ent_descricao.get().strip()
        marca = ent_marca.get().strip()
        lote = ent_lote.get().strip()
        qtd = ent_qtd.get().strip()
        chegada = ent_chegada.get().strip()
        validade = ent_validade.get().strip()

        if not descricao:
            return False, "Descrição do produto obrigatória."
        if not lote:
            return False, "Lote obrigatório."
        if not qtd.isdigit() or int(qtd) <= 0:
            return False, "Quantidade inválida."
        if not _data_valida(chegada):
            return False, "Data de chegada inválida."
        if not _data_valida(validade):
            return False, "Data de validade inválida."

        # Nao permite cadastrar produto ja vencido.
        try:
            dt_val = datetime.strptime(validade, "%d/%m/%Y").date()
            if dt_val < datetime.now().date():
                return False, "Não é permitido cadastrar produto que já está vencido."
        except Exception:
            pass

        return True, {
            "codigo": codigo,
            "barras": barras,
            "descricao": descricao,
            "marca": marca,
            "lote": lote,
            "qtd": qtd,
            "chegada": chegada,
            "validade": validade,
            "foto": var_foto.get().strip(),
        }

    def limpar_form():
        ent_codigo.delete(0, "end")
        ent_barras.delete(0, "end")
        ent_descricao.delete(0, "end")
        ent_marca.delete(0, "end")
        ent_lote.delete(0, "end")
        ent_qtd.delete(0, "end")
        ent_foto.delete(0, "end")
        _set_data_hoje(ent_chegada)
        _set_data_hoje(ent_validade)
        atualizar_preview_foto("")
        atualizar_contexto_baixa(None)
        atualizar_contextos_plano(None)
        var_obs_baixa.set("")
        var_foto_baixa.set("")

    def atualizar_tabela(itens=None):
        itens = list(itens or _carregar_itens())
        filtro_txt = var_filtro.get().strip()
        _render_tabela(tabela_entrada, itens, filtro_txt)
        if tabela_baixa_state["carregada"] or _tabela_ativa() is tabela_baixa:
            _render_tabela(tabela_baixa, itens, filtro_txt)
            tabela_baixa_state["carregada"] = True

    def _set_detalhe_sol(texto):
        detalhe_sol.config(state="normal")
        detalhe_sol.delete("1.0", "end")
        detalhe_sol.insert("1.0", texto)
        detalhe_sol.config(state="disabled")

    def _selecionado_sol():
        sel = tabela_sol.selection()
        if not sel:
            return None
        return sol_estado["registros"].get(sel[0])

    def atualizar_solicitacoes():
        tabela_sol.delete(*tabela_sol.get_children())
        sol_estado["registros"].clear()
        btn_concluir.configure(state="disabled")
        _set_detalhe_sol("Selecione uma solicitação para ver os detalhes.")

        status = var_status_sol.get().strip().lower()
        if status in ("", "todos"):
            status = None

        solicitante = str(session.USUARIO_LOGADO or "").strip()
        if not solicitante:
            return

        try:
            itens = listar_solicitacoes(
                loja=loja_ctx(),
                status=status,
                solicitante=solicitante,
                limite=200,
            )
        except Exception as e:
            _set_detalhe_sol(f"Erro ao carregar solicitações.\n{e}")
            return

        for it in itens:
            iid = tabela_sol.insert(
                "",
                "end",
                values=(
                    it.get("id", ""),
                    it.get("data_hora", ""),
                    it.get("status", ""),
                    it.get("descricao", ""),
                    it.get("lote", ""),
                    it.get("qtd", ""),
                    it.get("motivo", ""),
                    it.get("loja", ""),
                    it.get("aprovador", ""),
                    it.get("data_decisao", ""),
                ),
            )
            sol_estado["registros"][iid] = it

        if not itens:
            _set_detalhe_sol("Nenhuma solicitação encontrada.")

    def ao_selecionar_sol(_event=None):
        item = _selecionado_sol()
        if not item:
            btn_concluir.configure(state="disabled")
            return
        status = str(item.get("status", "")).lower()
        txt = (
            f"ID: {item.get('id', '-')}\n"
            f"Status: {item.get('status', '-')}\n"
            f"Produto: {item.get('descricao', '-')}\n"
            f"Lote: {item.get('lote', '-')}\n"
            f"Qtd: {item.get('qtd', '-')}\n"
            f"Aprovador: {item.get('aprovador', '-')}\n"
            f"Decisão: {item.get('data_decisao', '-')}\n"
            f"Rejeição: {item.get('motivo_rejeicao', '-')}\n"
            f"Observação: {item.get('observacao', '-')}\n"
            f"Conclusão: {item.get('data_conclusao', '-')}"
        )
        _set_detalhe_sol(txt)
        btn_concluir.configure(state=("normal" if status == "aprovada" else "disabled"))

    def concluir_baixa():
        item = _selecionado_sol()
        if not item:
            messagebox.showwarning("Aviso", "Selecione uma solicitação aprovada.")
            return
        if str(item.get("status", "")).lower() != "aprovada":
            messagebox.showwarning("Aviso", "Somente solicitações aprovadas podem ser concluídas.")
            return
        ok, resp = concluir_solicitacao(
            item.get("id"),
            loja=item.get("loja"),
            solicitante=session.USUARIO_LOGADO,
        )
        if not ok:
            messagebox.showerror("Erro", str(resp))
            return
        atualizar_solicitacoes()
        messagebox.showinfo("OK", "Baixa concluída com sucesso.")

    def atualizar_tudo():
        itens = _carregar_itens(force=True)
        atualizar_tabela(itens)
        frame.after(10, lambda: atualizar_lista_baixa(itens=itens))
        frame.after(20, lambda: atualizar_produtos_atencao(itens=itens))
        frame.after(30, lambda: atualizar_planos(itens))

    def aplicar_filtro():
        atualizar_tabela(_carregar_itens())

    def carregar_selecao(src_tabela=None):
        tabela_sel = src_tabela or _tabela_com_selecao()
        sel = tabela_sel.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um produto na tabela.")
            return

        vals = tabela_sel.item(sel[0]).get("values", [])
        if not vals:
            return

        ent_codigo.delete(0, "end")
        ent_codigo.insert(0, str(vals[0]))

        ent_barras.delete(0, "end")
        ent_barras.insert(0, str(vals[1]))

        ent_descricao.delete(0, "end")
        ent_descricao.insert(0, str(vals[2]))

        ent_marca.delete(0, "end")
        ent_marca.insert(0, str(vals[10]) if len(vals) > 10 else "")

        ent_lote.delete(0, "end")
        ent_lote.insert(0, str(vals[3]))

        ent_qtd.delete(0, "end")
        ent_qtd.insert(0, str(vals[4]))

        _set_data_texto(ent_chegada, vals[5])
        _set_data_texto(ent_validade, vals[6])

        foto = str(vals[8]) if len(vals) > 8 else ""
        var_foto.set(foto)
        atualizar_preview_foto(foto)
        atualizar_contexto_baixa(vals)
        atualizar_contextos_plano(vals)
        codigo_sel = str(vals[0]) if len(vals) > 0 else ""
        if codigo_sel:
            _sincronizar_selecao(codigo_sel, origem=tabela_sel)

    def ao_selecionar(src_tabela=None):
        tabela_sel = src_tabela or _tabela_com_selecao()
        sel = tabela_sel.selection()
        if not sel:
            return
        vals = tabela_sel.item(sel[0]).get("values", [])
        if len(vals) > 8:
            foto = str(vals[8] or "")
            var_foto.set(foto)
            atualizar_preview_foto(foto)
        atualizar_contexto_baixa(vals)
        atualizar_contextos_plano(vals)
        codigo_sel = str(vals[0]) if len(vals) > 0 else ""
        if codigo_sel:
            _sincronizar_selecao(codigo_sel, origem=tabela_sel)

    def leitura_codigo_barras(_event=None):
        if not var_modo_leitor.get():
            return

        valor = ent_barras.get().strip()
        if not valor:
            return

        item = buscar_produto_por_barras(valor, loja=loja_ctx())
        if not item:
            ent_codigo.delete(0, "end")
            ent_codigo.insert(0, valor)
            ent_descricao.focus_set()
            return

        var_filtro.set(valor)
        atualizar_tabela()

        codigo_item = str(item.get("codigo", "")).strip()
        for iid in tabela_entrada.get_children():
            vals = tabela_entrada.item(iid).get("values", [])
            if vals and str(vals[0]).strip() == codigo_item:
                tabela_entrada.selection_set(iid)
                tabela_entrada.focus(iid)
                tabela_entrada.see(iid)
                carregar_selecao(tabela_entrada)
                break

    def salvar():
        loja = loja_ctx()
        ok, dados_ou_msg = validar_formulario()
        if not ok:
            messagebox.showerror("Erro", dados_ou_msg)
            return

        dados = dict(dados_ou_msg)
        foto_origem = str(dados.get("foto") or "").strip()
        if foto_origem:
            foto_salva = salvar_arquivo_midia(
                foto_origem,
                loja=loja,
                categoria="produtos",
                prefixo=dados.get("descricao") or dados.get("codigo") or "produto",
            )
            if not foto_salva:
                messagebox.showerror("Erro", "Não foi possível salvar a foto do produto.")
                return
            dados["foto"] = foto_salva
            var_foto.set(foto_salva)
            atualizar_preview_foto(foto_salva)

        codigo = salvar_produto(dados, loja=loja)
        atualizar_tudo()
        messagebox.showinfo("OK", f"Produto salvo. Código: {codigo}")

    def editar():
        loja = loja_ctx()
        codigo = codigo_alvo()
        if not codigo:
            messagebox.showwarning("Aviso", "Selecione e carregue um produto para editar.")
            return

        ok, dados_ou_msg = validar_formulario()
        if not ok:
            messagebox.showerror("Erro", dados_ou_msg)
            return

        dados = dict(dados_ou_msg)
        foto_origem = str(dados.get("foto") or "").strip()
        if foto_origem:
            foto_salva = salvar_arquivo_midia(
                foto_origem,
                loja=loja,
                categoria="produtos",
                prefixo=dados.get("descricao") or codigo,
            )
            if not foto_salva:
                messagebox.showerror("Erro", "Não foi possível salvar a foto do produto.")
                return
            dados["foto"] = foto_salva
            var_foto.set(foto_salva)
            atualizar_preview_foto(foto_salva)

        ok_ed, resp = editar_produto(codigo, dados, loja=loja)
        if not ok_ed:
            messagebox.showerror("Erro", str(resp))
            return

        atualizar_tudo()
        messagebox.showinfo("OK", "Produto atualizado.")

    def excluir():
        loja = loja_ctx()
        codigo = codigo_alvo()
        if not codigo:
            messagebox.showwarning("Aviso", "Selecione um produto para excluir.")
            return

        if not messagebox.askyesno("Confirmação", f"Excluir produto {codigo}?"):
            return

        ok_exc = excluir_produto(codigo, loja=loja)
        if not ok_exc:
            messagebox.showerror("Erro", "Produto não encontrado.")
            return

        limpar_form()
        atualizar_tudo()
        messagebox.showinfo("OK", "Produto excluido.")

    def baixa():
        loja = loja_ctx()

        qtd_txt = var_qtd_baixa.get().strip()
        qtd_baixa = qtd_txt if qtd_txt else None
        motivo = var_motivo.get().strip().lower()
        observacao = var_obs_baixa.get().strip()
        foto_evidencia = var_foto_baixa.get().strip()

        produto = produto_baixa_selecionado() or produto_da_linha()
        codigo = str((produto or {}).get("codigo") or "").strip()
        if not codigo:
            messagebox.showwarning("Aviso", "Selecione um produto no campo 'Produto Selecionado'.")
            return

        if foto_evidencia:
            foto_salva = salvar_arquivo_midia(
                foto_evidencia,
                loja=loja,
                categoria="baixas",
                prefixo=f"{produto.get('codigo')}_{motivo}",
            )
            if not foto_salva:
                messagebox.showerror("Erro", "Não foi possível salvar a foto de evidência.")
                return
            foto_evidencia = foto_salva
            var_foto_baixa.set(foto_salva)

        if baixa_exige_aprovacao(motivo, _perfil_atual()):
            ok_sol, resp_sol = solicitar_baixa(
                produto=produto,
                qtd=qtd_baixa or produto.get("qtd"),
                motivo=motivo,
                loja=loja,
                observacao=observacao,
                foto_evidencia=foto_evidencia,
            )
            if not ok_sol:
                messagebox.showerror("Erro", str(resp_sol))
                return
            atualizar_tudo()
            var_obs_baixa.set("")
            var_foto_baixa.set("")
            messagebox.showinfo("Solicitação criada", f"Baixa enviada para aprovação.\nID: {resp_sol}")
            return

        # Mantem o codigo como texto para nao perder zeros a esquerda.
        ok_bx, resp = baixa_produto(
            codigo,
            motivo,
            qtd_baixa=qtd_baixa,
            loja=loja,
            usuario=session.USUARIO_LOGADO,
            observacao=observacao,
            foto_evidencia=foto_evidencia,
            aprovador=session.USUARIO_LOGADO if _perfil_atual() in ("gerente", "admin") else "",
            fluxo="direto",
            lote_preferencial=str(produto.get("lote") or ""),
        )
        if not ok_bx:
            messagebox.showerror("Erro", str(resp))
            return

        limpar_form()
        atualizar_tudo()
        restante = resp.get("qtd_restante", 0) if isinstance(resp, dict) else 0
        messagebox.showinfo("OK", f"Baixa registrada com sucesso. Restante: {restante}")

    def atualizar_planos(itens=None):
        tabela_planos.delete(*tabela_planos.get_children())
        for it in listar_planos(loja=loja_ctx(), incluir_concluidos=True):
            tabela_planos.insert(
                "",
                "end",
                values=(
                    it.get("id"),
                    it.get("codigo"),
                    it.get("produto"),
                    it.get("responsavel"),
                    it.get("prazo"),
                    it.get("status"),
                    it.get("acao"),
                    it.get("loja"),
                ),
            )
        prev = _previsao_risco_itens(list(itens or _carregar_itens()))
        var_previsao.set(
            f"Previsão de risco: até 3d {prev.get('ate_3', 0)} | até 7d {prev.get('ate_7', 0)} | até 15d {prev.get('ate_15', 0)}"
        )

    def _situacao_atencao(p):
        faixa = str(p.get("faixa") or "").strip().lower()
        try:
            dias = int(p.get("dias", 0))
        except Exception:
            dias = 0

        if faixa == "vencido" or dias < 0:
            return f"Vencido ({abs(dias)}d)"
        if dias == 0:
            return "Vence hoje"
        if faixa == "7":
            return f"Até 7 dias ({dias}d)"
        if faixa == "15":
            return f"Até 15 dias ({dias}d)"
        if faixa == "30":
            return f"Até 30 dias ({dias}d)"
        return f"OK ({dias}d)"

    def _sugerir_acao_padrao(p):
        faixa = str(p.get("faixa") or "").strip().lower()
        if faixa == "vencido":
            return "Retirar da gôndola e registrar baixa (vencido)."
        if faixa == "7":
            return "Criar promoção e destaque de exposição para giro rápido."
        if faixa == "15":
            return "Planejar ação preventiva (promoção leve) e acompanhar."
        if faixa == "30":
            return "Monitorar e revisar semanalmente."
        return "Sem ação necessária."

    def atualizar_produtos_atencao(itens=None):
        tabela_atencao.delete(*tabela_atencao.get_children())
        atencao_meta.clear()

        itens_base = list(itens or _carregar_itens())
        itens = [p for p in itens_base if str(p.get("status") or "").lower() in ("alerta", "vencido")]
        itens.sort(key=lambda p: int(p.get("dias", 999999)) if str(p.get("dias", "")).lstrip("-").isdigit() else 999999)
        itens = itens[:200]
        if not itens:
            iid = tabela_atencao.insert("", "end", values=("-", "Sem itens em alerta", "-", "-", "-", "-"))
            atencao_meta[iid] = {}
            return

        for p in itens:
            codigo = str(p.get("codigo") or "").strip()
            nome = str(p.get("descricao") or p.get("nome") or "").strip()
            lote = str(p.get("lote") or "-").strip()
            qtd = str(p.get("qtd") or "").strip()
            dias = str(p.get("dias") if p.get("dias") is not None else "")
            situacao = _situacao_atencao(p)
            tag = "vencido" if str(p.get("status") or "").lower() == "vencido" else "alerta"

            iid = tabela_atencao.insert(
                "",
                "end",
                values=(codigo, nome, lote, qtd, dias, situacao),
                tags=(tag,),
            )
            atencao_meta[iid] = dict(p)

    def selecionar_atencao(_event=None):
        sel = tabela_atencao.selection()
        if not sel:
            return
        item = atencao_meta.get(sel[0]) or {}
        if not item:
            return

        plano_selecionado["produto"] = dict(item)
        ctx = f"{item.get('codigo')} | {item.get('descricao') or item.get('nome')} | Lote {item.get('lote')} | Estoque {item.get('qtd')}"
        var_plano_contexto.set(ctx)

        if not var_plano_acao.get().strip():
            var_plano_acao.set(_sugerir_acao_padrao(item))

    def carregar_plano_selecao():
        sel = tabela_planos.selection()
        if not sel:
            return
        vals = tabela_planos.item(sel[0]).get("values", [])
        if not vals:
            return
        var_plano_acao.set(str(vals[6]) if len(vals) > 6 else "")
        var_plano_responsavel.set(str(vals[3]) if len(vals) > 3 else "")
        var_plano_status.set(str(vals[5]) if len(vals) > 5 else "Aberto")
        _set_data_texto(ent_plano_prazo, str(vals[4]) if len(vals) > 4 else datetime.now().strftime("%d/%m/%Y"))

    def salvar_plano():
        p = dict(plano_selecionado.get("produto") or {}) or produto_da_linha()
        if not p:
            messagebox.showwarning("Aviso", "Selecione um produto na lista de atenção ou na tabela.")
            return

        acao_txt = var_plano_acao.get().strip()
        if not acao_txt:
            messagebox.showwarning("Aviso", "Informe a acao do plano.")
            return

        prazo = ent_plano_prazo.get().strip()
        if prazo and not _data_valida(prazo):
            messagebox.showwarning("Aviso", "Prazo inválido.")
            return

        ok, resp = upsert_plano_produto(
            produto=p,
            acao=acao_txt,
            prazo=prazo,
            status=var_plano_status.get().strip(),
            responsavel=var_plano_responsavel.get().strip(),
            observacao=var_plano_obs.get().strip(),
            loja=loja_ctx(),
            usuario=session.USUARIO_LOGADO,
        )
        if not ok:
            messagebox.showerror("Erro", str(resp))
            return

        atualizar_planos()
        var_plano_obs.set("")
        messagebox.showinfo("OK", f"Plano salvo com sucesso.\nID: {resp}")

    def concluir_plano():
        sel = tabela_planos.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um plano para concluir.")
            return
        vals = tabela_planos.item(sel[0]).get("values", [])
        if not vals:
            return
        codigo = str(vals[1]) if len(vals) > 1 else ""
        produto = str(vals[2]) if len(vals) > 2 else ""
        lote = ""
        for p in listar_planos(loja=loja_ctx(), incluir_concluidos=True):
            if str(p.get("id")) == str(vals[0]):
                lote = str(p.get("lote") or "")
                break
        ok, resp = upsert_plano_produto(
            produto={"codigo": codigo, "descricao": produto, "lote": lote, "loja": loja_ctx()},
            acao=str(vals[6]) if len(vals) > 6 else var_plano_acao.get().strip(),
            prazo=str(vals[4]) if len(vals) > 4 else ent_plano_prazo.get().strip(),
            status="Concluido",
            responsavel=str(vals[3]) if len(vals) > 3 else var_plano_responsavel.get().strip(),
            observacao=var_plano_obs.get().strip(),
            loja=loja_ctx(),
            usuario=session.USUARIO_LOGADO,
        )
        if not ok:
            messagebox.showerror("Erro", str(resp))
            return
        atualizar_planos()
        messagebox.showinfo("OK", "Plano marcado como concluido.")

    botao(botoes_cadastro, "Salvar", salvar, width=10).pack(side="left", padx=(0, 5))
    botao(botoes_cadastro, "Excluir", excluir, width=10).pack(side="left", padx=(0, 5))
    botao(botoes_cadastro, "Limpar", limpar_form, width=10).pack(side="left", padx=(0, 5))
    botao(botoes_cadastro, "Atualizar", atualizar_tudo, width=10).pack(side="left", padx=(0, 5))
    botao(botoes_cadastro, "Carregar Seleção", carregar_selecao, width=14).pack(side="left", padx=(0, 5))
    botao(botoes_cadastro, "Editar", editar, width=10).pack(side="left")

    botao(botoes_baixa, "Registrar Baixa", baixa, width=14).pack(side="left", padx=(0, 5))
    botao(botoes_baixa, "Carregar Seleção", carregar_selecao, width=14).pack(side="left", padx=(0, 5))
    botao(botoes_baixa, "Atualizar", atualizar_tudo, width=10).pack(side="left")

    botao(plano_btns, "Salvar Plano", salvar_plano, width=14).pack(side="left", padx=(0, 5))
    botao(plano_btns, "Concluir Plano", concluir_plano, width=14).pack(side="left", padx=(0, 5))
    botao(plano_btns, "Carregar Seleção", carregar_plano_selecao, width=14).pack(side="left", padx=(0, 5))
    botao(plano_btns, "Atualizar", atualizar_tudo, width=10).pack(side="left")

    def _ao_trocar_aba(_event=None):
        atualizar_tabela(_carregar_itens())
        try:
            if abas_operacoes.select() == str(tab_solic):
                frame.after(10, atualizar_solicitacoes)
        except Exception:
            pass

    combo_loja.bind(
        "<<ComboboxSelected>>",
        lambda _e: atualizar_tudo(),
    )
    abas_operacoes.bind("<<NotebookTabChanged>>", _ao_trocar_aba)
    combo_status_sol.bind("<<ComboboxSelected>>", lambda _e: atualizar_solicitacoes())
    tabela_sol.bind("<<TreeviewSelect>>", ao_selecionar_sol)
    btn_atualizar_sol.configure(command=atualizar_solicitacoes)
    btn_concluir.configure(command=concluir_baixa)
    combo_prod_baixa.bind("<<ComboboxSelected>>", ao_selecionar_prod_baixa)
    combo_motivo.bind("<<ComboboxSelected>>", atualizar_visibilidade_evidencia)
    tabela_entrada.bind("<<TreeviewSelect>>", lambda _e: ao_selecionar(tabela_entrada))
    tabela_baixa.bind("<<TreeviewSelect>>", lambda _e: ao_selecionar(tabela_baixa))
    tabela_entrada.bind("<Double-1>", lambda _e: carregar_selecao(tabela_entrada))
    tabela_baixa.bind("<Double-1>", lambda _e: carregar_selecao(tabela_baixa))
    ent_barras.bind("<Return>", leitura_codigo_barras)
    tabela_atencao.bind("<<TreeviewSelect>>", selecionar_atencao)

    atualizar_lojas()
    atualizar_preview_foto("")
    atualizar_visibilidade_evidencia()
    frame.after(50, atualizar_tudo)
