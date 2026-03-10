import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from datetime import datetime

from core.config import *
from core import session
from core.appdata import get_loja_padrao
from core.branding import (
    get_app_name,
    get_branding,
    get_company_name,
    restaurar_padrao,
    salvar_personalizacao,
)
from core.lojas import (
    excluir_loja,
    listar_lojas,
    listar_lojas_detalhes,
    criar_loja,
    editar_loja,
    salvar_arquivo_midia,
)
from core.users import listar_usuarios, criar_usuario, excluir_usuario, obter_usuario, atualizar_usuario
from core.funcionarios import (
    listar_funcionarios,
    listar_funcionarios_geral,
    salvar_funcionario,
    editar_funcionario,
    excluir_funcionario,
    transferir_funcionario,
)
from core.penalidades import (
    listar_penalidades,
    salvar_penalidade,
    calcular_dias_suspensao,
    gerar_pdf_penalidade,
)
from core.permissoes import eh_admin, eh_gerente, pode_painel_master
from core.auditoria import listar_auditoria
from ui.senha import trocar_senha
from core.backup import criar_backup_manual, listar_backups, restaurar_backup
from core.monitor import status_lojas
from core.perdas import listar_perdas, resumo_perdas
from core.solicitacoes_baixa import listar_solicitacoes, aprovar_solicitacao, rejeitar_solicitacao
from ui.win98 import aplicar_estilo_ttk, botao, painel, renderizar_preview_imagem

try:
    from tkcalendar import DateEntry
except Exception:
    DateEntry = None


_refresh_lojas_callback = None


def _perfil_atual():
    return str(session.PERFIL_LOGADO or "").strip().lower()


def _is_admin():
    perfil = _perfil_atual()
    if not perfil:
        return True
    return eh_admin(perfil)


def _is_gerente():
    return eh_gerente(_perfil_atual())


def _loja_restrita():
    padrao = get_loja_padrao()
    return str(getattr(session, "LOJA_VINCULADA", None) or session.LOJA_ATUAL or padrao).strip() or padrao


def _lojas_permitidas():
    if _is_admin():
        return listar_lojas()
    return [_loja_restrita()]


def tela_admin(parent, aba_inicial=None):
    aplicar_estilo_ttk(parent)

    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=14, pady=12)

    perfil = _perfil_atual()
    if perfil and not pode_painel_master(perfil):
        tk.Label(
            frame,
            text="Acesso negado: perfil sem permissão para este painel.",
            fg=COR_DANGER,
            bg=COR_BG,
            font=("MS Sans Serif", 11, "bold"),
        ).pack(anchor="w", pady=(4, 0))
        return

    topo = tk.Frame(frame, bg=COR_BG)
    topo.pack(fill="x", pady=(0, 4))

    tk.Label(
        topo,
        text="Painel Administrativo" if _is_admin() else "Painel Gerencial",
        fg=COR_TXT,
        bg=COR_BG,
        font=("MS Sans Serif", 13, "bold"),
    ).pack(side="left")

    def abrir_trocar_senha():
        if not str(session.USUARIO_LOGADO or "").strip():
            messagebox.showwarning("Aviso", "Nenhum usuÃ¡rio logado.")
            return
        trocar_senha()

    botao(topo, "Trocar Senha", abrir_trocar_senha, width=14).pack(side="right")

    abas = ttk.Notebook(frame)
    abas.pack(fill="both", expand=True, pady=8)

    tab_pessoal = tk.Frame(abas, bg=COR_BG)
    tab_penalidades = tk.Frame(abas, bg=COR_BG)
    tab_aprovacoes = tk.Frame(abas, bg=COR_BG)
    abas.add(tab_pessoal, text="Colaboradores")
    abas.add(tab_penalidades, text="Penalidades")
    abas.add(tab_aprovacoes, text="Aprov. Baixas")
    painel_pessoal(tab_pessoal)
    painel_penalidades(tab_penalidades)
    painel_aprovacoes_baixa(tab_aprovacoes)

    mapa_abas = {
        "colaboradores": tab_pessoal,
        "penalidades": tab_penalidades,
        "aprovacoes": tab_aprovacoes,
    }

    if _is_admin():
        tab_lojas = tk.Frame(abas, bg=COR_BG)
        tab_monitor = tk.Frame(abas, bg=COR_BG)
        tab_auditoria = tk.Frame(abas, bg=COR_BG)
        tab_marca = tk.Frame(abas, bg=COR_BG)
        tab_saude = tk.Frame(abas, bg=COR_BG)

        # Cadastro unificado: usuário é definido no cadastro de colaborador.
        abas.insert(0, tab_lojas, text="Lojas")
        abas.add(tab_monitor, text="Monitor")
        abas.add(tab_auditoria, text="Auditoria")
        abas.add(tab_marca, text="Marca")
        abas.add(tab_saude, text="Saude")

        painel_lojas(tab_lojas)
        painel_monitor(tab_monitor)
        painel_auditoria(tab_auditoria)
        painel_marca(tab_marca)
        painel_saude(tab_saude)

        mapa_abas.update(
            {
                "lojas": tab_lojas,
                "monitor": tab_monitor,
                "auditoria": tab_auditoria,
                "marca": tab_marca,
                "saude": tab_saude,
            }
        )

    aba_norm = str(aba_inicial or "").strip().lower()
    if aba_norm in mapa_abas:
        try:
            abas.select(mapa_abas[aba_norm])
        except Exception:
            pass


def painel_saude(parent):
    from core.saude import verificar_saude

    for w in parent.winfo_children():
        w.destroy()

    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=14, pady=12)

    dados = verificar_saude()

    grid = painel(frame, padx=14, pady=12)
    grid.pack(anchor="w")

    def linha(txt, valor, ok=True):
        cor = COR_SUCCESS if ok else COR_DANGER
        f = tk.Frame(grid, bg=COR_CARD)
        f.pack(fill="x", pady=3)

        tk.Label(
            f,
            text=txt,
            fg=COR_TXT,
            bg=COR_CARD,
            width=28,
            anchor="w",
            font=FONTE_PADRAO,
        ).pack(side="left")

        tk.Label(
            f,
            text=valor,
            fg=cor,
            bg=COR_CARD,
            font=("MS Sans Serif", 9, "bold"),
        ).pack(side="left")

    linha("Pasta base", "OK" if dados["base_ok"] else "ERRO", dados["base_ok"])
    linha("Usuários cadastrados", f'{dados["usuarios_total"]}', dados["usuarios_total"] > 0)
    linha(
        "Lojas operacionais",
        f'{dados["lojas_ok"]}/{dados["total_lojas"]}',
        dados["lojas_erro"] == 0,
    )
    linha(
        "Backups",
        f'{dados["backup_ok"]}/{dados["backup_total"]}',
        dados["backup_ok"] == dados["backup_total"],
    )
    linha("Ultima verificacao", dados["ultima_verificacao"], True)

    backup_box = painel(frame, padx=14, pady=10)
    backup_box.pack(fill="x", pady=(8, 0))

    tk.Label(
        backup_box,
        text="Backup Manual e Restauracao",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 10, "bold"),
    ).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 6))

    tk.Label(
        backup_box,
        text="Loja",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=1, column=0, sticky="w", pady=3)

    var_loja = tk.StringVar(value=get_loja_padrao())
    combo_loja = ttk.Combobox(
        backup_box,
        textvariable=var_loja,
        state="readonly",
        width=22,
    )
    combo_loja.grid(row=1, column=1, sticky="w", padx=6, pady=3)

    tk.Label(
        backup_box,
        text="Arquivo Backup",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=2, column=0, sticky="w", pady=3)

    var_backup = tk.StringVar(value="")
    combo_backup = ttk.Combobox(
        backup_box,
        textvariable=var_backup,
        state="readonly",
        width=62,
    )
    combo_backup.grid(row=2, column=1, columnspan=3, sticky="w", padx=6, pady=3)

    backups_map = {}

    def atualizar_lojas_backup():
        lojas_disp = listar_lojas()
        atual = var_loja.get().strip()
        combo_loja["values"] = lojas_disp

        if atual in lojas_disp:
            var_loja.set(atual)
        elif lojas_disp:
            var_loja.set(lojas_disp[0])
        else:
            var_loja.set("")

    def atualizar_backups():
        loja = var_loja.get().strip()
        backups_map.clear()
        nomes = []
        if loja:
            for caminho in listar_backups(loja):
                nome = os.path.basename(caminho)
                nomes.append(nome)
                backups_map[nome] = caminho
        combo_backup["values"] = nomes
        if nomes:
            if var_backup.get().strip() not in nomes:
                var_backup.set(nomes[0])
        else:
            var_backup.set("")

    def backup_agora():
        loja = var_loja.get().strip()
        if not loja:
            messagebox.showwarning("Aviso", "Selecione uma loja.")
            return
        caminho = criar_backup_manual(loja)
        atualizar_backups()
        var_backup.set(os.path.basename(caminho))
        messagebox.showinfo("OK", f"Backup criado para {loja}.")

    def restaurar():
        loja = var_loja.get().strip()
        nome = var_backup.get().strip()
        if not loja or not nome:
            messagebox.showwarning("Aviso", "Selecione loja e arquivo de backup.")
            return

        caminho = backups_map.get(nome)
        if not caminho:
            messagebox.showerror("Erro", "Arquivo de backup selecionado não encontrado.")
            return

        if not messagebox.askyesno(
            "Confirmação",
            (
                f"Restaurar backup '{nome}' na loja {loja}?\n\n"
                "Essa ação vai sobrescrever os arquivos atuais da loja."
            ),
        ):
            return

        ok, resp = restaurar_backup(caminho, loja=loja)
        if not ok:
            messagebox.showerror("Erro", resp)
            return

        messagebox.showinfo("OK", f"Backup restaurado na loja {loja}.")

    btns = tk.Frame(backup_box, bg=COR_CARD)
    btns.grid(row=3, column=0, columnspan=4, sticky="w", pady=(8, 2))

    botao(btns, "Backup Agora", backup_agora, width=14).pack(side="left", padx=(0, 5))
    botao(btns, "Restaurar Selecionado", restaurar, width=18).pack(side="left", padx=(0, 5))
    botao(btns, "Atualizar Lista", atualizar_backups, width=14).pack(side="left")

    combo_loja.bind("<<ComboboxSelected>>", lambda _e: atualizar_backups())

    atualizar_lojas_backup()
    atualizar_backups()

    botao(frame, "Atualizar", lambda: painel_saude(parent), width=14).pack(anchor="w", pady=10)


def painel_usuarios(parent):
    global _refresh_lojas_callback

    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=14, pady=12)

    form = painel(frame, padx=12, pady=10)
    form.pack(anchor="w", pady=(0, 8))

    campos = {}

    def campo(txt, linha):
        tk.Label(
            form,
            text=txt,
            fg=COR_TXT,
            bg=COR_CARD,
            font=FONTE_PADRAO,
        ).grid(row=linha, column=0, sticky="w", pady=3)

        ent = tk.Entry(
            form,
            width=24,
            bg=COR_INPUT_BG,
            fg=COR_INPUT_FG,
            relief="sunken",
            bd=2,
        )
        ent.grid(row=linha, column=1, pady=3, padx=6, ipady=2)
        campos[txt] = ent

    campo("Usuário", 0)
    campo("Senha", 1)
    campo("Perfil (admin/user/gerente)", 2)

    tk.Label(
        form,
        text="Loja",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=3, column=0, sticky="w", pady=3)

    var_loja = tk.StringVar(value="")
    combo_loja = ttk.Combobox(
        form,
        textvariable=var_loja,
        state="readonly",
        width=22,
    )
    combo_loja.grid(row=3, column=1, pady=3, padx=6, sticky="w")

    def atualizar_lojas_combo():
        lojas = listar_lojas()
        valor_atual = var_loja.get()

        combo_loja["values"] = lojas

        if valor_atual in lojas:
            var_loja.set(valor_atual)
        elif lojas:
            var_loja.set(lojas[0])
        else:
            var_loja.set("")

    _refresh_lojas_callback = atualizar_lojas_combo
    atualizar_lojas_combo()

    botao(
        form,
        "Atualizar Lojas",
        atualizar_lojas_combo,
        width=14,
    ).grid(row=3, column=2, padx=(8, 0))

    tabela = ttk.Treeview(
        frame,
        columns=("user", "perfil", "loja"),
        show="headings",
        height=12,
    )
    tabela.heading("user", text="Usuário")
    tabela.heading("perfil", text="Perfil")
    tabela.heading("loja", text="Loja")
    tabela.pack(fill="both", expand=True, pady=6)

    def atualizar():
        tabela.delete(*tabela.get_children())

        for u in listar_usuarios():
            tabela.insert(
                "",
                "end",
                values=(
                    u["user"],
                    u["perfil"],
                    u["loja"],
                ),
            )

    def usuario_selecionado():
        sel = tabela.selection()
        if not sel:
            return None
        return tabela.item(sel[0])["values"][0]

    def salvar():
        user = campos["Usuário"].get().strip()
        senha = campos["Senha"].get().strip()
        perfil = campos["Perfil (admin/user/gerente)"].get().strip().lower()
        loja = var_loja.get().strip()

        if not all([user, senha, perfil, loja]):
            messagebox.showerror("Erro", "Preencha todos os campos.")
            return

        if perfil not in ("admin", "user", "gerente"):
            messagebox.showerror("Erro", "Perfil inválido. Use: admin, user ou gerente.")
            return

        if not listar_lojas():
            messagebox.showerror("Erro", "Cadastre uma loja antes de criar usuários.")
            return

        ok = criar_usuario(user, senha, perfil, loja)
        if not ok:
            messagebox.showerror("Erro", "Falha ao criar usuário. Verifique usuário e loja.")
            return

        campos["Usuário"].delete(0, tk.END)
        campos["Senha"].delete(0, tk.END)
        campos["Perfil (admin/user/gerente)"].delete(0, tk.END)
        campos["Perfil (admin/user/gerente)"].insert(0, "user")

        atualizar()
        messagebox.showinfo("OK", "Usuário criado.")

    def excluir():
        user = usuario_selecionado()
        if not user:
            messagebox.showwarning("Aviso", "Selecione um usuário.")
            return

        if not messagebox.askyesno("Confirmação", f"Excluir usuário {user}?"):
            return

        excluir_usuario(user)
        atualizar()

    botoes = tk.Frame(frame, bg=COR_BG)
    botoes.pack(anchor="w", pady=4)

    botao(botoes, "Salvar Usuário", salvar, width=15).pack(side="left", padx=(0, 5))
    botao(botoes, "Excluir", excluir, width=10).pack(side="left", padx=5)

    atualizar()


def painel_lojas(parent):
    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=14, pady=12)

    form = painel(frame, padx=12, pady=10)
    form.pack(anchor="w", pady=(0, 8))

    campos = {}

    def campo(rotulo, row, col, width=24):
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
        ent.grid(row=row, column=col + 1, padx=6, pady=3, ipady=2, sticky="w")
        campos[rotulo] = ent

    campo("Nome Loja", 0, 0, width=24)
    campo("CNPJ", 0, 2, width=22)
    campo("Endereco", 1, 0, width=24)
    campo("Cidade", 1, 2, width=22)
    campo("Telefone", 2, 0, width=24)
    loja_selecionada = {"nome": None}

    tabela = ttk.Treeview(
        frame,
        columns=("nome", "cidade", "telefone", "cnpj", "endereco"),
        show="headings",
        height=12,
    )
    tabela.heading("nome", text="Loja")
    tabela.heading("cidade", text="Cidade")
    tabela.heading("telefone", text="Telefone")
    tabela.heading("cnpj", text="CNPJ")
    tabela.heading("endereco", text="Endereco")

    tabela.column("nome", width=130, anchor="center")
    tabela.column("cidade", width=130, anchor="center")
    tabela.column("telefone", width=130, anchor="center")
    tabela.column("cnpj", width=150, anchor="center")
    tabela.column("endereco", width=250, anchor="w")

    tabela.pack(fill="both", expand=True, pady=6)

    def sincronizar_select_lojas():
        if _refresh_lojas_callback:
            _refresh_lojas_callback()

    def atualizar():
        tabela.delete(*tabela.get_children())
        for loja in listar_lojas_detalhes():
            tabela.insert(
                "",
                "end",
                values=(
                    loja["nome"],
                    loja["cidade"],
                    loja["telefone"],
                    loja["cnpj"],
                    loja["endereco"],
                ),
            )
        sincronizar_select_lojas()

    def limpar_form():
        for ent in campos.values():
            ent.delete(0, tk.END)
        loja_selecionada["nome"] = None

    def carregar_selecionada():
        sel = tabela.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione uma loja na tabela.")
            return

        dados = tabela.item(sel[0])["values"]
        if not dados:
            return

        nome, cidade, telefone, cnpj, endereco = dados
        loja_selecionada["nome"] = str(nome)

        campos["Nome Loja"].delete(0, tk.END)
        campos["Nome Loja"].insert(0, nome)

        campos["Endereco"].delete(0, tk.END)
        campos["Endereco"].insert(0, endereco)

        campos["Cidade"].delete(0, tk.END)
        campos["Cidade"].insert(0, cidade)

        campos["Telefone"].delete(0, tk.END)
        campos["Telefone"].insert(0, telefone)

        campos["CNPJ"].delete(0, tk.END)
        campos["CNPJ"].insert(0, cnpj)

    def salvar():
        nome = campos["Nome Loja"].get().strip()
        endereco = campos["Endereco"].get().strip()
        cidade = campos["Cidade"].get().strip()
        telefone = campos["Telefone"].get().strip()
        cnpj = campos["CNPJ"].get().strip()

        if not nome:
            messagebox.showwarning("Aviso", "Digite o nome da loja.")
            return

        ok = criar_loja(
            nome,
            endereco=endereco,
            cidade=cidade,
            telefone=telefone,
            cnpj=cnpj,
        )
        if not ok:
            messagebox.showerror("Erro", "Loja ja existe.")
            return

        limpar_form()
        atualizar()
        messagebox.showinfo("OK", "Loja criada. Agora ela aparece no seletor de usuários.")

    def editar():
        original = loja_selecionada["nome"]
        if not original:
            sel = tabela.selection()
            if sel:
                original = str(tabela.item(sel[0])["values"][0])

        if not original:
            messagebox.showwarning("Aviso", "Selecione e carregue uma loja para editar.")
            return

        nome_novo = campos["Nome Loja"].get().strip()
        endereco = campos["Endereco"].get().strip()
        cidade = campos["Cidade"].get().strip()
        telefone = campos["Telefone"].get().strip()
        cnpj = campos["CNPJ"].get().strip()

        if not nome_novo:
            messagebox.showwarning("Aviso", "Nome da loja é obrigatório.")
            return

        ok = editar_loja(
            original,
            nome_novo=nome_novo,
            endereco=endereco,
            cidade=cidade,
            telefone=telefone,
            cnpj=cnpj,
        )
        if not ok:
            messagebox.showerror(
                "Erro",
                "Não foi possível editar a loja.\nVerifique se o novo nome já existe.",
            )
            return

        limpar_form()
        atualizar()
        messagebox.showinfo("OK", "Loja atualizada com sucesso.")

    def excluir():
        sel = tabela.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione uma loja.")
            return

        loja = tabela.item(sel[0])["values"][0]

        if not messagebox.askyesno(
            "Confirmação",
            f"Excluir loja {loja}? Todos os dados serão apagados.",
        ):
            return

        ok = excluir_loja(loja)
        if not ok:
            messagebox.showwarning("Aviso", "Não foi possível excluir a loja. A loja padrão não pode ser removida.")
            return
        limpar_form()
        atualizar()

    botoes = tk.Frame(frame, bg=COR_BG)
    botoes.pack(anchor="w", pady=4)

    botao(botoes, "Criar Loja", salvar, width=12).pack(side="left", padx=(0, 5))
    botao(botoes, "Editar Loja", editar, width=12).pack(side="left", padx=(0, 5))
    botao(botoes, "Excluir Loja", excluir, width=12).pack(side="left")
    botao(botoes, "Carregar Seleção", carregar_selecionada, width=15).pack(side="left", padx=(5, 0))

    tabela.bind("<Double-1>", lambda _e: carregar_selecionada())

    atualizar()


def painel_marca(parent):
    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=14, pady=12)

    atual = get_branding()

    topo = painel(frame, padx=12, pady=10)
    topo.pack(fill="x", pady=(0, 8))

    tk.Label(
        topo,
        text="Personalizacao de Marca do Cliente",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 11, "bold"),
    ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))

    tk.Label(topo, text="Plataforma Base", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=1, column=0, sticky="w")
    tk.Label(topo, text=get_app_name(), fg=COR_SUBTXT, bg=COR_CARD, font=("MS Sans Serif", 9, "bold")).grid(
        row=1, column=1, sticky="w", padx=6
    )

    tk.Label(topo, text="Nome da Empresa (Cliente)", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(
        row=2, column=0, sticky="w", pady=3
    )
    var_nome = tk.StringVar(value=atual.get("custom_company_name", ""))
    ent_nome = tk.Entry(topo, textvariable=var_nome, width=36, bg=COR_INPUT_BG, fg=COR_INPUT_FG, relief="sunken", bd=2)
    ent_nome.grid(row=2, column=1, sticky="w", padx=6, pady=3)

    tk.Label(topo, text="Logo do Cliente", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=3, column=0, sticky="w", pady=3)
    var_logo = tk.StringVar(value=atual.get("custom_logo_path", ""))
    ent_logo = tk.Entry(topo, textvariable=var_logo, width=55, bg=COR_INPUT_BG, fg=COR_INPUT_FG, relief="sunken", bd=2)
    ent_logo.grid(row=3, column=1, sticky="w", padx=6, pady=3)

    area_preview = tk.Frame(topo, bg=COR_CARD, bd=2, relief="groove")
    area_preview.grid(row=1, column=2, rowspan=3, padx=(14, 0), sticky="n")

    tk.Label(
        area_preview,
        text="Preview da Logo",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 9, "bold"),
    ).pack(anchor="w", padx=6, pady=(4, 0))

    canvas_logo = tk.Canvas(
        area_preview,
        width=130,
        height=130,
        bg=COR_INPUT_BG,
        bd=2,
        relief="sunken",
        highlightthickness=1,
        highlightbackground=COR_BORDA,
    )
    canvas_logo.pack(padx=6, pady=6)
    ref_logo = {"img": None}

    lbl_preview_info = tk.Label(
        area_preview,
        text="",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
        wraplength=140,
        justify="left",
    )
    lbl_preview_info.pack(anchor="w", padx=6, pady=(0, 6))

    estado = {"logo_changed": False}

    def atualizar_preview():
        path_logo = var_logo.get().strip() or get_branding().get("logo_path", "")
        empresa_prev = var_nome.get().strip() or get_company_name()
        renderizar_preview_imagem(
            canvas_logo,
            ref_logo,
            path_logo,
            texto_vazio="Sem logo",
            modo="contain",
        )
        lbl_preview_info.config(text=f"Empresa: {empresa_prev}")

    def escolher_logo():
        path = filedialog.askopenfilename(
            title="Selecionar logo do cliente",
            filetypes=[("Imagens", "*.png;*.jpg;*.jpeg;*.bmp;*.gif;*.webp"), ("Todos os arquivos", "*.*")],
        )
        if not path:
            return
        var_logo.set(path)
        estado["logo_changed"] = True
        atualizar_preview()

    def salvar():
        nome = var_nome.get().strip()
        logo = var_logo.get().strip() if estado["logo_changed"] else None

        ok, msg = salvar_personalizacao(
            nome_empresa=nome,
            logo_origem=logo,
        )
        if not ok:
            messagebox.showerror("Erro", msg)
            return

        estado["logo_changed"] = False
        atualizado = get_branding()
        var_logo.set(atualizado.get("custom_logo_path", ""))
        atualizar_preview()
        messagebox.showinfo(
            "OK",
            "Marca salva com sucesso.\nUse 'Recarregar Tela' ou reinicie para aplicar em todas as janelas.",
        )

    def restaurar():
        if not messagebox.askyesno("Confirmação", "Deseja restaurar logo e nome padrão?"):
            return
        ok, msg = restaurar_padrao()
        if not ok:
            messagebox.showerror("Erro", msg)
            return
        var_nome.set("")
        var_logo.set("")
        estado["logo_changed"] = False
        atualizar_preview()
        messagebox.showinfo("OK", "Personalizacao restaurada para o padrao.")

    botoes = tk.Frame(topo, bg=COR_CARD)
    botoes.grid(row=5, column=0, columnspan=3, sticky="w", pady=(8, 0))
    botao(botoes, "Selecionar Logo", escolher_logo, width=14).pack(side="left", padx=(0, 6))
    botao(botoes, "Salvar Marca", salvar, width=14).pack(side="left", padx=(0, 6))
    botao(botoes, "Restaurar Padrao", restaurar, width=16).pack(side="left")

    var_nome.trace_add("write", lambda *_: atualizar_preview())

    dica = painel(frame, padx=10, pady=8)
    dica.pack(fill="x")
    tk.Label(
        dica,
        text=(
            "Essencia preservada: o sistema continua Notile Control (Powered by Notile Control), "
            "com personalizacao visual para cada cliente."
        ),
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
        wraplength=860,
        justify="left",
    ).pack(anchor="w")

    atualizar_preview()


def painel_monitor(parent):
    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=14, pady=12)

    resumo_top = painel(frame, padx=10, pady=8)
    resumo_top.pack(fill="x", pady=(0, 8))

    cards = {}

    def _card(parent_card, titulo, chave, cor_valor=COR_TXT):
        box = tk.Frame(parent_card, bg=COR_CARD, bd=2, relief="groove")
        box.pack(side="left", padx=(0, 8), pady=2)
        tk.Label(
            box,
            text=titulo,
            fg=COR_SUBTXT,
            bg=COR_CARD,
            font=("MS Sans Serif", 8),
        ).pack(anchor="w", padx=10, pady=(5, 0))
        lbl = tk.Label(
            box,
            text="0",
            fg=cor_valor,
            bg=COR_CARD,
            font=("MS Sans Serif", 11, "bold"),
        )
        lbl.pack(anchor="w", padx=10, pady=(1, 6))
        cards[chave] = lbl

    _card(resumo_top, "Lojas monitoradas", "lojas")
    _card(resumo_top, "Produtos", "produtos")
    _card(resumo_top, "Em alerta", "alerta", COR_WARNING)
    _card(resumo_top, "Vencidos", "vencidos", COR_DANGER)
    _card(resumo_top, "Perdas hoje", "perdas", COR_PRIMARY)

    controles = painel(frame, padx=10, pady=8)
    controles.pack(fill="x", pady=(0, 8))

    var_auto = tk.BooleanVar(value=True)
    var_intervalo = tk.StringVar(value="15")

    lbl_atualizado = tk.Label(
        controles,
        text="Ultima atualizacao: --:--:--",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    )
    lbl_atualizado.grid(row=0, column=0, padx=(0, 12), sticky="w")

    chk_auto = tk.Checkbutton(
        controles,
        text="Atualizacao automatica",
        variable=var_auto,
        bg=COR_CARD,
        fg=COR_TXT,
        activebackground=COR_CARD,
        font=FONTE_PADRAO,
        selectcolor=COR_INPUT_BG,
    )
    chk_auto.grid(row=0, column=1, sticky="w", padx=(0, 6))

    tk.Label(
        controles,
        text="Intervalo (s)",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=0, column=2, sticky="w")

    combo_intervalo = ttk.Combobox(
        controles,
        textvariable=var_intervalo,
        state="readonly",
        width=6,
        values=("10", "15", "30", "60"),
    )
    combo_intervalo.grid(row=0, column=3, padx=(6, 10), sticky="w")

    lbl_auto_status = tk.Label(
        controles,
        text="AUTO: ON",
        fg=COR_SUCCESS,
        bg=COR_CARD,
        font=("MS Sans Serif", 8, "bold"),
    )
    lbl_auto_status.grid(row=0, column=4, sticky="w")

    centro = tk.Frame(frame, bg=COR_BG)
    centro.pack(fill="both", expand=True)

    painel_tabela = painel(centro, padx=8, pady=8)
    painel_tabela.pack(side="left", fill="both", expand=True)

    tk.Label(
        painel_tabela,
        text="Status por loja",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 10, "bold"),
    ).pack(anchor="w", pady=(0, 4))

    cols = (
        "loja",
        "total",
        "ok",
        "vencidos",
        "ate_3",
        "ate_7",
        "ate_15",
        "ate_30",
        "alerta",
        "risco",
        "perdas_hoje",
        "nivel",
    )
    headers = {
        "loja": "Loja",
        "total": "Total",
        "ok": "OK",
        "vencidos": "Vencidos",
        "ate_3": "Até 3d",
        "ate_7": "Até 7d",
        "ate_15": "Até 15d",
        "ate_30": "Até 30d",
        "alerta": "Alerta",
        "risco": "Risco %",
        "perdas_hoje": "Perdas hoje (qtd)",
        "nivel": "Nivel",
    }
    widths = {
        "loja": 120,
        "total": 60,
        "ok": 55,
        "vencidos": 70,
        "ate_3": 65,
        "ate_7": 65,
        "ate_15": 65,
        "ate_30": 65,
        "alerta": 65,
        "risco": 70,
        "perdas_hoje": 120,
        "nivel": 95,
    }

    wrap_tabela = tk.Frame(painel_tabela, bg=COR_CARD)
    wrap_tabela.pack(fill="both", expand=True)
    wrap_tabela.grid_rowconfigure(0, weight=1)
    wrap_tabela.grid_columnconfigure(0, weight=1)

    tabela = ttk.Treeview(wrap_tabela, columns=cols, show="headings", height=14)
    for c in cols:
        tabela.heading(c, text=headers[c])
        tabela.column(c, anchor="center", width=widths[c], minwidth=50, stretch=False)

    tabela.tag_configure("critico", background="#F7D7D9")
    tabela.tag_configure("atencao", background="#FFF3CD")
    tabela.tag_configure("ok", background="#E1F3E1")

    tabela.grid(row=0, column=0, sticky="nsew")

    yscroll = ttk.Scrollbar(wrap_tabela, orient="vertical", command=tabela.yview)
    yscroll.grid(row=0, column=1, sticky="ns")

    xscroll = ttk.Scrollbar(wrap_tabela, orient="horizontal", command=tabela.xview)
    xscroll.grid(row=1, column=0, sticky="ew")

    tabela.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

    painel_lateral = painel(centro, padx=10, pady=8, width=320)
    painel_lateral.pack(side="left", fill="y", padx=(8, 0))
    painel_lateral.pack_propagate(False)

    tk.Label(
        painel_lateral,
        text="Top risco",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 10, "bold"),
    ).pack(anchor="w")

    lista_rank = tk.Listbox(
        painel_lateral,
        height=9,
        bg=COR_INPUT_BG,
        fg=COR_TXT,
        bd=2,
        relief="sunken",
        font=FONTE_PADRAO,
    )
    lista_rank.pack(fill="x", pady=(4, 8))

    resumo_ops = tk.Frame(painel_lateral, bg=COR_CARD, bd=1, relief="sunken")
    resumo_ops.pack(fill="x", pady=(0, 8))

    indicadores = {}

    def _indicador(rotulo, chave):
        ln = tk.Frame(resumo_ops, bg=COR_CARD)
        ln.pack(fill="x", padx=6, pady=2)
        tk.Label(
            ln,
            text=rotulo,
            fg=COR_SUBTXT,
            bg=COR_CARD,
            font=FONTE_PADRAO,
        ).pack(side="left")
        lbl = tk.Label(
            ln,
            text="-",
            fg=COR_TXT,
            bg=COR_CARD,
            font=("MS Sans Serif", 9, "bold"),
        )
        lbl.pack(side="right")
        indicadores[chave] = lbl

    _indicador("Loja mais critica", "critica")
    _indicador("Maior perda (qtd)", "maior_perda")
    _indicador("Maior alerta", "maior_alerta")
    _indicador("Media de risco", "media_risco")

    legenda = tk.Frame(painel_lateral, bg=COR_CARD)
    legenda.pack(fill="x")

    tk.Label(
        legenda,
        text="Legenda",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 9, "bold"),
    ).pack(anchor="w")

    def _legenda_item(cor, texto):
        ln = tk.Frame(legenda, bg=COR_CARD)
        ln.pack(anchor="w", pady=1)
        sw = tk.Label(ln, text="  ", bg=cor, relief="solid", bd=1, width=2)
        sw.pack(side="left", padx=(0, 5))
        tk.Label(ln, text=texto, fg=COR_SUBTXT, bg=COR_CARD, font=FONTE_PADRAO).pack(side="left")

    _legenda_item("#E1F3E1", "Controlado")
    _legenda_item("#FFF3CD", "Atenção")
    _legenda_item("#F7D7D9", "Crítico")

    job = {"id": None}

    def _cancelar_agendamento():
        jid = job.get("id")
        if jid:
            try:
                frame.after_cancel(jid)
            except Exception:
                pass
            job["id"] = None

    def _nivel_risco(total, vencidos, alerta):
        risco = ((vencidos + alerta) / total * 100.0) if total > 0 else 0.0
        if vencidos > 0 or risco >= 35:
            return risco, "Crítico", "critico"
        if risco >= 15:
            return risco, "Atenção", "atencao"
        return risco, "Controlado", "ok"

    def _dados_enriquecidos():
        hoje = datetime.now().strftime("%d/%m/%Y")
        dados = []
        for d in status_lojas():
            total = int(d.get("total", 0))
            venc = int(d.get("vencidos", 0))
            alerta = int(d.get("alerta", 0))
            ok = max(total - (venc + alerta), 0)
            risco, nivel, tag = _nivel_risco(total, venc, alerta)

            perdas_hoje = listar_perdas(
                loja=d.get("loja"),
                data_inicio=hoje,
                data_fim=hoje,
                incluir_venda=False,
            )
            resumo = resumo_perdas(perdas_hoje)

            dados.append(
                {
                    "loja": d.get("loja", ""),
                    "total": total,
                    "ok": ok,
                    "vencidos": venc,
                    "ate_3": int(d.get("ate_3", 0)),
                    "ate_7": int(d.get("ate_7", 0)),
                    "ate_15": int(d.get("ate_15", 0)),
                    "ate_30": int(d.get("ate_30", 0)),
                    "alerta": alerta,
                    "risco": risco,
                    "perdas_hoje": int(resumo.get("qtd_total", 0)),
                    "nivel": nivel,
                    "tag": tag,
                }
            )
        return dados

    def _selecionar_loja_no_grid(_event=None):
        sel = lista_rank.curselection()
        if not sel:
            return
        texto = str(lista_rank.get(sel[0]))
        loja = texto.split(" - ", 1)[0].strip()
        for iid in tabela.get_children():
            vals = tabela.item(iid, "values")
            if vals and str(vals[0]).strip() == loja:
                tabela.selection_set(iid)
                tabela.focus(iid)
                tabela.see(iid)
                return

    lista_rank.bind("<<ListboxSelect>>", _selecionar_loja_no_grid)

    def atualizar():
        tabela.delete(*tabela.get_children())
        lista_rank.delete(0, "end")

        dados = _dados_enriquecidos()
        total_lojas = len(dados)
        total_prod = sum(d["total"] for d in dados)
        total_alerta = sum(d["alerta"] for d in dados)
        total_venc = sum(d["vencidos"] for d in dados)
        total_perdas_hoje = sum(d["perdas_hoje"] for d in dados)

        cards["lojas"].config(text=str(total_lojas))
        cards["produtos"].config(text=str(total_prod))
        cards["alerta"].config(text=str(total_alerta))
        cards["vencidos"].config(text=str(total_venc))
        cards["perdas"].config(text=str(total_perdas_hoje))

        dados_ordenados = sorted(dados, key=lambda x: (-x["risco"], -x["vencidos"], x["loja"]))
        for d in dados_ordenados:
            tabela.insert(
                "",
                "end",
                values=(
                    d["loja"],
                    d["total"],
                    d["ok"],
                    d["vencidos"],
                    d["ate_3"],
                    d["ate_7"],
                    d["ate_15"],
                    d["ate_30"],
                    d["alerta"],
                    f"{d['risco']:.1f}%",
                    d["perdas_hoje"],
                    d["nivel"],
                ),
                tags=(d["tag"],),
            )

        top_risco = sorted(dados, key=lambda x: x["risco"], reverse=True)[:8]
        for d in top_risco:
            lista_rank.insert(
                tk.END,
                f"{d['loja']} - risco {d['risco']:.1f}% | vencidos {d['vencidos']} | alerta {d['alerta']}",
            )
        if not top_risco:
            lista_rank.insert(tk.END, "Sem dados de risco para exibir.")

        if dados:
            loja_critica = max(dados, key=lambda x: (x["risco"], x["vencidos"]))
            loja_perda = max(dados, key=lambda x: x["perdas_hoje"])
            loja_alerta = max(dados, key=lambda x: x["alerta"])
            media = sum(d["risco"] for d in dados) / len(dados)

            indicadores["critica"].config(text=f"{loja_critica['loja']} ({loja_critica['risco']:.1f}%)")
            indicadores["maior_perda"].config(text=f"{loja_perda['loja']} ({loja_perda['perdas_hoje']})")
            indicadores["maior_alerta"].config(text=f"{loja_alerta['loja']} ({loja_alerta['alerta']})")
            indicadores["media_risco"].config(text=f"{media:.1f}%")
        else:
            indicadores["critica"].config(text="-")
            indicadores["maior_perda"].config(text="-")
            indicadores["maior_alerta"].config(text="-")
            indicadores["media_risco"].config(text="-")

        lbl_atualizado.config(text=f"Ultima atualizacao: {datetime.now().strftime('%H:%M:%S')}")

    def _agendar():
        _cancelar_agendamento()
        if not var_auto.get() or not frame.winfo_exists():
            return
        try:
            segundos = int(var_intervalo.get())
        except Exception:
            segundos = 15
        segundos = max(segundos, 10)
        job["id"] = frame.after(segundos * 1000, _tick)

    def _tick():
        if not frame.winfo_exists():
            _cancelar_agendamento()
            return
        atualizar()
        _agendar()

    def _toggle_auto(*_args):
        lbl_auto_status.config(
            text="AUTO: ON" if var_auto.get() else "AUTO: OFF",
            fg=COR_SUCCESS if var_auto.get() else COR_DANGER,
        )
        _agendar()

    var_auto.trace_add("write", _toggle_auto)
    combo_intervalo.bind("<<ComboboxSelected>>", _toggle_auto)

    botoes = tk.Frame(frame, bg=COR_BG)
    botoes.pack(anchor="w", pady=(8, 0))
    botao(botoes, "Atualizar Monitor", lambda: (atualizar(), _agendar()), width=16).pack(side="left")

    def _on_destroy(event):
        if event.widget is frame:
            _cancelar_agendamento()

    frame.bind("<Destroy>", _on_destroy, add="+")

    _toggle_auto()
    atualizar()
    _agendar()


def painel_auditoria(parent):
    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=14, pady=12)

    form = painel(frame, padx=12, pady=10)
    form.pack(fill="x", pady=(0, 8))

    def _data_valida(txt):
        if not txt:
            return True
        try:
            datetime.strptime(txt, "%d/%m/%Y")
            return True
        except ValueError:
            return False

    def _set_data(widget, valor):
        try:
            widget.set_date(valor)
            return
        except Exception:
            pass
        widget.delete(0, "end")
        widget.insert(0, valor.strftime("%d/%m/%Y"))

    tk.Label(
        form,
        text="Loja",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=0, column=0, sticky="w", pady=3)

    var_loja = tk.StringVar(value="GERAL")
    combo_loja = ttk.Combobox(
        form,
        textvariable=var_loja,
        state="readonly",
        width=18,
    )
    combo_loja.grid(row=0, column=1, padx=6, pady=3, sticky="w")

    tk.Label(
        form,
        text="Data Inicial",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=0, column=2, sticky="w", pady=3)

    ent_ini = _campo_data(form)
    ent_ini.grid(row=0, column=3, padx=6, pady=3, ipady=2, sticky="w")

    tk.Label(
        form,
        text="Data Final",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=0, column=4, sticky="w", pady=3)

    ent_fim = _campo_data(form)
    ent_fim.grid(row=0, column=5, padx=6, pady=3, ipady=2, sticky="w")

    tk.Label(
        form,
        text="Usuário",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=1, column=0, sticky="w", pady=3)

    ent_usuario = tk.Entry(
        form,
        width=20,
        bg=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    )
    ent_usuario.grid(row=1, column=1, padx=6, pady=3, ipady=2, sticky="w")

    tk.Label(
        form,
        text="Módulo",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=1, column=2, sticky="w", pady=3)

    var_modulo = tk.StringVar(value="")
    combo_modulo = ttk.Combobox(
        form,
        textvariable=var_modulo,
        values=("", "produtos", "funcionarios", "usuarios", "lojas", "sistema"),
        state="readonly",
        width=18,
    )
    combo_modulo.grid(row=1, column=3, padx=6, pady=3, sticky="w")

    tk.Label(
        form,
        text="Ação",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=1, column=4, sticky="w", pady=3)

    var_acao = tk.StringVar(value="")
    combo_acao = ttk.Combobox(
        form,
        textvariable=var_acao,
        values=(
            "",
            "salvar",
            "editar",
            "excluir",
            "baixa",
            "transferir_saida",
            "transferir_entrada",
        ),
        state="readonly",
        width=20,
    )
    combo_acao.grid(row=1, column=5, padx=6, pady=3, sticky="w")

    tk.Label(
        form,
        text="Busca",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=2, column=0, sticky="w", pady=3)

    ent_busca = tk.Entry(
        form,
        width=72,
        bg=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    )
    ent_busca.grid(row=2, column=1, columnspan=5, padx=6, pady=3, ipady=2, sticky="w")

    tabela = ttk.Treeview(
        frame,
        columns=("data_hora", "loja", "usuario", "modulo", "acao", "detalhes"),
        show="headings",
        height=13,
    )
    tabela.heading("data_hora", text="Data/Hora")
    tabela.heading("loja", text="Loja")
    tabela.heading("usuario", text="Usuário")
    tabela.heading("modulo", text="Módulo")
    tabela.heading("acao", text="Ação")
    tabela.heading("detalhes", text="Detalhes")

    tabela.column("data_hora", width=130, anchor="center")
    tabela.column("loja", width=90, anchor="center")
    tabela.column("usuario", width=110, anchor="center")
    tabela.column("modulo", width=110, anchor="center")
    tabela.column("acao", width=130, anchor="center")
    tabela.column("detalhes", width=420, anchor="w")
    tabela.pack(fill="both", expand=True, pady=6)

    lbl_total = tk.Label(
        frame,
        text="Registros: 0",
        fg=COR_TXT,
        bg=COR_BG,
        font=("MS Sans Serif", 9, "bold"),
    )
    lbl_total.pack(anchor="w")

    def atualizar_lojas():
        atual = var_loja.get().strip()
        lojas = ["GERAL"] + listar_lojas()
        combo_loja["values"] = lojas

        if atual in lojas:
            var_loja.set(atual)
        elif lojas:
            var_loja.set(lojas[0])
        else:
            var_loja.set("GERAL")

    def limpar_filtros():
        ent_usuario.delete(0, "end")
        ent_busca.delete(0, "end")
        var_modulo.set("")
        var_acao.set("")
        var_loja.set("GERAL")
        hoje = datetime.now()
        primeiro_dia = hoje.replace(day=1)
        _set_data(ent_ini, primeiro_dia)
        _set_data(ent_fim, hoje)
        atualizar()

    def atualizar():
        dt_ini = ent_ini.get().strip()
        dt_fim = ent_fim.get().strip()

        if not _data_valida(dt_ini):
            messagebox.showwarning("Aviso", "Data inicial inválida. Use DD/MM/AAAA.")
            return

        if not _data_valida(dt_fim):
            messagebox.showwarning("Aviso", "Data final inválida. Use DD/MM/AAAA.")
            return

        itens = listar_auditoria(
            loja=var_loja.get().strip() or "GERAL",
            data_inicio=dt_ini or None,
            data_fim=dt_fim or None,
            limite=1500,
        )

        usuario_f = ent_usuario.get().strip().lower()
        modulo_f = var_modulo.get().strip().lower()
        acao_f = var_acao.get().strip().lower()
        busca_f = ent_busca.get().strip().lower()

        tabela.delete(*tabela.get_children())
        total = 0

        for it in itens:
            usuario = str(it.get("usuario", "")).strip()
            modulo = str(it.get("modulo", "")).strip()
            acao = str(it.get("acao", "")).strip()
            detalhes = str(it.get("detalhes", "")).strip()
            loja = str(it.get("loja", "")).strip()
            data_hora = str(it.get("data_hora", "")).strip()

            if usuario_f and usuario_f not in usuario.lower():
                continue
            if modulo_f and modulo_f != modulo.lower():
                continue
            if acao_f and acao_f != acao.lower():
                continue

            texto = f"{data_hora} {loja} {usuario} {modulo} {acao} {detalhes}".lower()
            if busca_f and busca_f not in texto:
                continue

            tabela.insert(
                "",
                "end",
                values=(data_hora, loja, usuario, modulo, acao, detalhes),
            )
            total += 1

        lbl_total.config(text=f"Registros: {total}")

    botoes = tk.Frame(frame, bg=COR_BG)
    botoes.pack(anchor="w", pady=4)

    botao(botoes, "Atualizar", atualizar, width=12).pack(side="left", padx=(0, 5))
    botao(botoes, "Limpar Filtros", limpar_filtros, width=14).pack(side="left", padx=(0, 5))
    botao(botoes, "Atualizar Lojas", atualizar_lojas, width=14).pack(side="left")

    atualizar_lojas()
    limpar_filtros()


def painel_aprovacoes_baixa(parent):
    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=14, pady=12)

    filtros = painel(frame, padx=12, pady=10)
    filtros.pack(fill="x", pady=(0, 8))

    tk.Label(filtros, text="Loja", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=0, column=0, sticky="w", pady=3)
    var_loja = tk.StringVar(value="")
    combo_loja = ttk.Combobox(filtros, textvariable=var_loja, state="readonly", width=18)
    combo_loja.grid(row=0, column=1, sticky="w", padx=6, pady=3)

    tk.Label(filtros, text="Status", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=0, column=2, sticky="w", pady=3)
    var_status = tk.StringVar(value="pendente")
    combo_status = ttk.Combobox(
        filtros,
        textvariable=var_status,
        state="readonly",
        width=14,
        values=("", "pendente", "aprovada", "rejeitada", "concluida"),
    )
    combo_status.grid(row=0, column=3, sticky="w", padx=6, pady=3)

    tk.Label(filtros, text="Solicitante", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=0, column=4, sticky="w", pady=3)
    ent_solicitante = tk.Entry(filtros, width=18, bg=COR_INPUT_BG, fg=COR_INPUT_FG, relief="sunken", bd=2)
    ent_solicitante.grid(row=0, column=5, sticky="w", padx=6, pady=3, ipady=2)

    tk.Label(filtros, text="Código", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=1, column=0, sticky="w", pady=3)
    ent_codigo = tk.Entry(filtros, width=14, bg=COR_INPUT_BG, fg=COR_INPUT_FG, relief="sunken", bd=2)
    ent_codigo.grid(row=1, column=1, sticky="w", padx=6, pady=3, ipady=2)

    tk.Label(filtros, text="Descrição", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=1, column=2, sticky="w", pady=3)
    ent_desc = tk.Entry(filtros, width=36, bg=COR_INPUT_BG, fg=COR_INPUT_FG, relief="sunken", bd=2)
    ent_desc.grid(row=1, column=3, columnspan=3, sticky="w", padx=6, pady=3, ipady=2)

    corpo = tk.Frame(frame, bg=COR_BG)
    corpo.pack(fill="both", expand=True)

    box_tabela = painel(corpo, padx=8, pady=8)
    box_tabela.pack(side="left", fill="both", expand=True)

    tabela = ttk.Treeview(
        box_tabela,
        columns=("id", "data_hora", "status", "loja", "codigo", "descricao", "lote", "qtd", "motivo", "solicitante"),
        show="headings",
        height=14,
    )
    tabela.heading("id", text="ID")
    tabela.heading("data_hora", text="Data/Hora")
    tabela.heading("status", text="Status")
    tabela.heading("loja", text="Loja")
    tabela.heading("codigo", text="Código")
    tabela.heading("descricao", text="Descrição")
    tabela.heading("lote", text="Lote")
    tabela.heading("qtd", text="Qtd")
    tabela.heading("motivo", text="Motivo")
    tabela.heading("solicitante", text="Solicitante")
    # Valor total removido para manter foco em validade (sem precificacao).

    tabela.column("id", width=92, anchor="center")
    tabela.column("data_hora", width=130, anchor="center")
    tabela.column("status", width=80, anchor="center")
    tabela.column("loja", width=90, anchor="center")
    tabela.column("codigo", width=90, anchor="center")
    tabela.column("descricao", width=180, anchor="w")
    tabela.column("lote", width=90, anchor="center")
    tabela.column("qtd", width=60, anchor="center")
    tabela.column("motivo", width=90, anchor="center")
    tabela.column("solicitante", width=90, anchor="center")
    # Coluna de valor removida.

    tabela.tag_configure("pendente", background="#FFF3CD")
    tabela.tag_configure("aprovada", background="#E1F3E1")
    tabela.tag_configure("rejeitada", background="#F7D7D9")

    y = ttk.Scrollbar(box_tabela, orient="vertical", command=tabela.yview)
    x = ttk.Scrollbar(box_tabela, orient="horizontal", command=tabela.xview)
    tabela.configure(yscrollcommand=y.set, xscrollcommand=x.set)
    tabela.grid(row=0, column=0, sticky="nsew")
    y.grid(row=0, column=1, sticky="ns")
    x.grid(row=1, column=0, sticky="ew")
    box_tabela.grid_rowconfigure(0, weight=1)
    box_tabela.grid_columnconfigure(0, weight=1)

    lateral = painel(corpo, padx=10, pady=8, width=320)
    lateral.pack(side="left", fill="y", padx=(8, 0))
    lateral.pack_propagate(False)

    tk.Label(
        lateral,
        text="Detalhes da solicitação",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 10, "bold"),
    ).pack(anchor="w", padx=4)
    lbl_info = tk.Label(
        lateral,
        text="Selecione uma solicitação pendente para aprovar/rejeitar.",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
        justify="left",
        wraplength=290,
        anchor="w",
    )
    lbl_info.pack(fill="x", pady=(4, 8), padx=4)

    canvas_preview = tk.Canvas(
        lateral,
        width=150,
        height=150,
        bg=COR_INPUT_BG,
        relief="sunken",
        bd=2,
        highlightthickness=1,
        highlightbackground=COR_BORDA,
    )
    canvas_preview.pack(anchor="w", padx=4)

    lbl_foto = tk.Label(
        lateral,
        text="Foto de evidencia: sem imagem",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
        justify="left",
        wraplength=290,
        anchor="w",
    )
    lbl_foto.pack(fill="x", pady=(4, 8), padx=4)

    estado = {"registros": {}, "preview_ref": {"img": None}, "foto_path": ""}

    def _set_preview(path=None):
        if path is not None:
            estado["foto_path"] = str(path or "").strip()
        status = renderizar_preview_imagem(canvas_preview, estado["preview_ref"], estado["foto_path"], modo="cover")
        if status == "carregada":
            lbl_foto.config(text=f"Foto de evidencia: {estado['foto_path']}")
        elif status == "nao_encontrada":
            lbl_foto.config(text="Foto de evidência: arquivo não encontrado")
        else:
            lbl_foto.config(text="Foto de evidencia: sem imagem")

    canvas_preview.bind("<Configure>", lambda _e: _set_preview(None))

    def _loja_filtro():
        if _is_admin():
            return var_loja.get().strip() or "GERAL"
        return _loja_restrita()

    def atualizar_lojas():
        if _is_admin():
            lojas = ["GERAL"] + _lojas_permitidas()
            atual = var_loja.get().strip()
            combo_loja["values"] = lojas
            if atual in lojas:
                var_loja.set(atual)
            else:
                var_loja.set("GERAL")
            combo_loja.configure(state="readonly")
            return

        fixa = _loja_restrita()
        combo_loja["values"] = [fixa]
        var_loja.set(fixa)
        combo_loja.configure(state="disabled")

    def atualizar_tabela():
        tabela.delete(*tabela.get_children())
        estado["registros"].clear()
        lbl_info.config(text="Selecione uma solicitação pendente para aprovar/rejeitar.")
        _set_preview("")

        loja = _loja_filtro()
        status = var_status.get().strip().lower() or None
        solicitante = ent_solicitante.get().strip() or None
        codigo_f = ent_codigo.get().strip().lower()
        desc_f = ent_desc.get().strip().lower()

        itens = listar_solicitacoes(loja=loja, status=status, solicitante=solicitante, limite=1200)
        for it in itens:
            codigo = str(it.get("codigo") or "")
            descricao = str(it.get("descricao") or "")
            if codigo_f and codigo_f not in codigo.lower():
                continue
            if desc_f and desc_f not in descricao.lower():
                continue

            tag = str(it.get("status") or "pendente").strip().lower()
            iid = tabela.insert(
                "",
                "end",
                values=(
                    it.get("id", ""),
                    it.get("data_hora", ""),
                    it.get("status", ""),
                    it.get("loja", ""),
                    codigo,
                    descricao,
                    it.get("lote", ""),
                    it.get("qtd", ""),
                    it.get("motivo", ""),
                    it.get("solicitante", ""),
                ),
                tags=(tag,),
            )
            estado["registros"][iid] = it

    def _selecionado():
        sel = tabela.selection()
        if not sel:
            return None
        return estado["registros"].get(sel[0])

    def ao_selecionar(_event=None):
        item = _selecionado()
        if not item:
            return
        txt = (
            f"ID: {item.get('id', '-')}\n"
            f"Status: {item.get('status', '-')}\n"
            f"Loja: {item.get('loja', '-')}\n"
            f"Solicitante: {item.get('solicitante', '-')}\n"
            f"Motivo: {item.get('motivo', '-')}\n"
            f"Obs: {item.get('observacao', '-')}\n"
            f"Rejeicao: {item.get('motivo_rejeicao', '-')}"
        )
        lbl_info.config(text=txt)
        _set_preview(item.get("foto_evidencia", ""))

    def aprovar():
        item = _selecionado()
        if not item:
            messagebox.showwarning("Aviso", "Selecione uma solicitacao.")
            return
        if str(item.get("status", "")).lower() != "pendente":
            messagebox.showwarning("Aviso", "Somente solicitacoes pendentes podem ser aprovadas.")
            return
        ok, resp = aprovar_solicitacao(
            item.get("id"),
            loja=item.get("loja"),
            aprovador=session.USUARIO_LOGADO,
        )
        if not ok:
            messagebox.showerror("Erro", str(resp))
            return
        atualizar_tabela()
        messagebox.showinfo("OK", "Solicitação aprovada e baixa aplicada.")

    def rejeitar():
        item = _selecionado()
        if not item:
            messagebox.showwarning("Aviso", "Selecione uma solicitacao.")
            return
        if str(item.get("status", "")).lower() != "pendente":
            messagebox.showwarning("Aviso", "Somente solicitacoes pendentes podem ser rejeitadas.")
            return
        motivo = simpledialog.askstring("Rejeitar solicitacao", "Motivo da rejeicao:", parent=frame.winfo_toplevel())
        if motivo is None:
            return
        ok, resp = rejeitar_solicitacao(
            item.get("id"),
            motivo_rejeicao=str(motivo or "").strip(),
            loja=item.get("loja"),
            aprovador=session.USUARIO_LOGADO,
        )
        if not ok:
            messagebox.showerror("Erro", str(resp))
            return
        atualizar_tabela()
        messagebox.showinfo("OK", "Solicitação rejeitada.")

    def abrir_foto():
        path = estado.get("foto_path", "")
        if not path:
            messagebox.showwarning("Aviso", "Não há foto de evidência nesta solicitação.")
            return
        if not os.path.exists(path):
            messagebox.showerror("Erro", "Arquivo de foto não encontrado.")
            return
        try:
            os.startfile(path)
        except Exception as e:
            messagebox.showerror("Erro", f"Não foi possível abrir a foto.\n{e}")

    botoes = tk.Frame(frame, bg=COR_BG)
    botoes.pack(anchor="w", pady=6)
    botao(botoes, "Aprovar", aprovar, width=12).pack(side="left", padx=(0, 6))
    botao(botoes, "Rejeitar", rejeitar, width=12).pack(side="left", padx=(0, 6))
    botao(botoes, "Abrir Foto", abrir_foto, width=12).pack(side="left", padx=(0, 6))
    botao(botoes, "Atualizar", atualizar_tabela, width=12).pack(side="left")

    combo_loja.bind("<<ComboboxSelected>>", lambda _e: atualizar_tabela())
    combo_status.bind("<<ComboboxSelected>>", lambda _e: atualizar_tabela())
    tabela.bind("<<TreeviewSelect>>", ao_selecionar)

    atualizar_lojas()
    atualizar_tabela()


def _campo_data(parent):
    if DateEntry:
        return DateEntry(
            parent,
            width=18,
            date_pattern="dd/mm/yyyy",
            background=COR_PRIMARY,
            foreground="#FFFFFF",
            borderwidth=2,
        )

    ent = tk.Entry(
        parent,
        width=22,
        bg=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
        insertbackground=COR_INPUT_FG,
    )
    ent.insert(0, datetime.now().strftime("%d/%m/%Y"))
    return ent


def _set_data_hoje(widget):
    hoje = datetime.now().strftime("%d/%m/%Y")

    try:
        widget.set_date(datetime.now())
        return
    except Exception:
        pass

    widget.delete(0, "end")
    widget.insert(0, hoje)


def _set_data_texto(widget, valor):
    txt = str(valor or "").strip()
    if not txt:
        return

    try:
        data = datetime.strptime(txt, "%d/%m/%Y")
    except ValueError:
        data = None

    if data is not None:
        try:
            widget.set_date(data)
            return
        except Exception:
            pass

    widget.delete(0, "end")
    widget.insert(0, txt)


def painel_penalidades(parent):
    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=14, pady=12)

    form = painel(frame, padx=12, pady=10)
    form.pack(fill="x", pady=(0, 8))

    estado = {
        "funcionarios": {},
        "registros": {},
    }

    def _tipo_core():
        tipo_txt = var_tipo.get().strip().lower()
        tipo_txt = (
            tipo_txt.replace("ã", "a")
            .replace("á", "a")
            .replace("â", "a")
            .replace("é", "e")
            .replace("ê", "e")
            .replace("í", "i")
            .replace("ó", "o")
            .replace("ô", "o")
            .replace("õ", "o")
            .replace("ú", "u")
            .replace("ç", "c")
        )
        return "suspensao" if tipo_txt == "suspensao" else "advertencia"

    def _gerente_padrao():
        nome = str(session.USUARIO_LOGADO or "").strip()
        if not nome or nome.lower() in ("admin", "administrador"):
            return "Gerente Responsavel"
        return nome

    tk.Label(
        form,
        text="Loja",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=0, column=0, sticky="w", pady=3)

    var_loja = tk.StringVar(value="")
    combo_loja = ttk.Combobox(
        form,
        textvariable=var_loja,
        state="readonly",
        width=20,
    )
    combo_loja.grid(row=0, column=1, padx=6, pady=3, sticky="w")

    tk.Label(
        form,
        text="Colaborador",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=0, column=2, sticky="w", pady=3)

    var_funcionario = tk.StringVar(value="")
    combo_funcionario = ttk.Combobox(
        form,
        textvariable=var_funcionario,
        state="readonly",
        width=42,
    )
    combo_funcionario.grid(row=0, column=3, columnspan=3, padx=6, pady=3, sticky="w")

    var_nome = tk.StringVar(value="")
    var_cargo = tk.StringVar(value="")
    var_cpf = tk.StringVar(value="")
    var_telefone = tk.StringVar(value="")
    preview_ref = {"img": None}
    preview_path = {"path": ""}
    preview_path = {"path": ""}

    def campo_leitura(rotulo, row, col, var, width=24):
        tk.Label(
            form,
            text=rotulo,
            fg=COR_TXT,
            bg=COR_CARD,
            font=FONTE_PADRAO,
        ).grid(row=row, column=col, sticky="w", pady=3)

        ent = tk.Entry(
            form,
            textvariable=var,
            state="readonly",
            width=width,
            readonlybackground=COR_INPUT_BG,
            fg=COR_INPUT_FG,
            relief="sunken",
            bd=2,
        )
        ent.grid(row=row, column=col + 1, padx=6, pady=3, ipady=2, sticky="w")
        return ent

    campo_leitura("Nome", 1, 0, var_nome, width=26)
    campo_leitura("Cargo", 1, 2, var_cargo, width=24)
    campo_leitura("CPF", 2, 0, var_cpf, width=20)
    campo_leitura("Telefone", 2, 2, var_telefone, width=20)

    form.grid_columnconfigure(6, weight=1)

    preview_size = 170
    preview_box = tk.Frame(
        form,
        bg=COR_CARD,
        bd=2,
        relief="raised",
        width=250,
        height=210,
    )
    preview_box.grid(row=0, column=6, rowspan=6, padx=(12, 6), pady=2, sticky="nsew")
    preview_box.grid_propagate(False)

    tk.Label(
        preview_box,
        text="Foto do Colaborador",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 9, "bold"),
    ).pack(anchor="w", padx=8, pady=(6, 2))

    canvas_preview = tk.Canvas(
        preview_box,
        width=preview_size,
        height=preview_size,
        bg=COR_INPUT_BG,
        relief="sunken",
        bd=2,
        highlightthickness=1,
        highlightbackground=COR_BORDA,
    )
    canvas_preview.pack(padx=8, pady=(2, 6))

    lbl_nome_preview = tk.Label(
        preview_box,
        text="Sem colaborador selecionado",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8, "bold"),
        justify="left",
        wraplength=230,
        anchor="w",
    )
    lbl_nome_preview.pack(fill="x", padx=8)

    lbl_status_preview = tk.Label(
        preview_box,
        text="Status da foto: sem imagem",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
        justify="left",
        wraplength=230,
        anchor="w",
    )
    lbl_status_preview.pack(fill="x", padx=8, pady=(2, 4))

    foto_atual = {"path": ""}

    def atualizar_preview_colaborador(caminho=None):
        if caminho is not None:
            foto_atual["path"] = str(caminho or "").strip()

        nome_atual = var_nome.get().strip() or "Sem colaborador selecionado"
        cargo_atual = var_cargo.get().strip()
        if cargo_atual:
            nome_atual = f"{nome_atual} ({cargo_atual})"
        lbl_nome_preview.config(text=nome_atual)

        status = renderizar_preview_imagem(
            canvas_preview,
            preview_ref,
            foto_atual.get("path", ""),
            modo="contain",
        )
        if status == "carregada":
            lbl_status_preview.config(text="Status da foto: carregada")
        elif status == "nao_encontrada":
            lbl_status_preview.config(text="Status da foto: arquivo não encontrado")
        elif status == "sem_imagem":
            lbl_status_preview.config(text="Status da foto: sem imagem")
        else:
            lbl_status_preview.config(text="Status da foto: visualização indisponível")

    canvas_preview.bind("<Configure>", lambda _e: atualizar_preview_colaborador(None))

    tk.Label(
        form,
        text="Tipo",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=3, column=0, sticky="w", pady=3)

    var_tipo = tk.StringVar(value="Advertência")
    combo_tipo = ttk.Combobox(
        form,
        textvariable=var_tipo,
        values=("Advertência", "Suspensão"),
        state="readonly",
        width=16,
    )
    combo_tipo.grid(row=3, column=1, padx=6, pady=3, sticky="w")

    tk.Label(
        form,
        text="Início Suspensão",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=3, column=2, sticky="w", pady=3)

    ent_inicio = _campo_data(form)
    ent_inicio.grid(row=3, column=3, padx=6, pady=3, ipady=2, sticky="w")

    tk.Label(
        form,
        text="Fim Suspensão",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=3, column=4, sticky="w", pady=3)

    ent_fim = _campo_data(form)
    ent_fim.grid(row=3, column=5, padx=6, pady=3, ipady=2, sticky="w")

    tk.Label(
        form,
        text="Dias",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=4, column=0, sticky="w", pady=3)

    var_dias = tk.StringVar(value="0")
    tk.Entry(
        form,
        textvariable=var_dias,
        state="readonly",
        width=10,
        readonlybackground=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    ).grid(row=4, column=1, padx=6, pady=3, ipady=2, sticky="w")

    tk.Label(
        form,
        text="Gerente",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=4, column=2, sticky="w", pady=3)

    ent_gerente = tk.Entry(
        form,
        width=24,
        bg=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    )
    ent_gerente.grid(row=4, column=3, padx=6, pady=3, ipady=2, sticky="w")

    tk.Label(
        form,
        text="Testemunha 1",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=4, column=4, sticky="w", pady=3)

    ent_test_1 = tk.Entry(
        form,
        width=20,
        bg=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    )
    ent_test_1.grid(row=4, column=5, padx=6, pady=3, ipady=2, sticky="w")

    tk.Label(
        form,
        text="Testemunha 2",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=5, column=0, sticky="w", pady=3)

    ent_test_2 = tk.Entry(
        form,
        width=20,
        bg=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    )
    ent_test_2.grid(row=5, column=1, padx=6, pady=3, ipady=2, sticky="w")

    tk.Label(
        form,
        text="Motivo",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=5, column=2, sticky="w", pady=3)

    ent_motivo = tk.Entry(
        form,
        width=58,
        bg=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    )
    ent_motivo.grid(row=5, column=3, columnspan=3, padx=6, pady=3, ipady=2, sticky="w")

    tabela = ttk.Treeview(
        frame,
        columns=("id", "data", "tipo", "funcionario", "loja", "inicio", "fim", "dias", "motivo"),
        show="headings",
        height=11,
    )
    tabela.heading("id", text="ID")
    tabela.heading("data", text="Data")
    tabela.heading("tipo", text="Tipo")
    tabela.heading("funcionario", text="Colaborador")
    tabela.heading("loja", text="Loja")
    tabela.heading("inicio", text="Início")
    tabela.heading("fim", text="Fim")
    tabela.heading("dias", text="Dias")
    tabela.heading("motivo", text="Motivo")

    tabela.column("id", width=95, anchor="center")
    tabela.column("data", width=120, anchor="center")
    tabela.column("tipo", width=95, anchor="center")
    tabela.column("funcionario", width=180, anchor="w")
    tabela.column("loja", width=100, anchor="center")
    tabela.column("inicio", width=100, anchor="center")
    tabela.column("fim", width=100, anchor="center")
    tabela.column("dias", width=60, anchor="center")
    tabela.column("motivo", width=350, anchor="w")
    tabela.pack(fill="both", expand=True, pady=6)

    def funcionario_selecionado():
        return estado["funcionarios"].get(var_funcionario.get().strip())

    def loja_ctx():
        if _is_gerente():
            return _loja_restrita()
        return var_loja.get().strip()

    def atualizar_dias():
        if _tipo_core() != "suspensao":
            var_dias.set("0")
            return
        dias = calcular_dias_suspensao(ent_inicio.get().strip(), ent_fim.get().strip())
        var_dias.set(str(dias or ""))

    def atualizar_campos_funcionario():
        func = funcionario_selecionado()
        if not func:
            var_nome.set("")
            var_cargo.set("")
            var_cpf.set("")
            var_telefone.set("")
            atualizar_preview_colaborador("")
            return

        var_nome.set(str(func.get("nome", "")))
        var_cargo.set(str(func.get("cargo", "")))
        var_cpf.set(str(func.get("cpf", "")))
        var_telefone.set(str(func.get("telefone", "")))
        atualizar_preview_colaborador(func.get("foto", ""))

    def atualizar_tabela():
        tabela.delete(*tabela.get_children())
        estado["registros"].clear()

        loja = loja_ctx()
        if not loja:
            return

        itens = listar_penalidades(loja if loja else "GERAL")
        for item in itens:
            iid = tabela.insert(
                "",
                "end",
                values=(
                    item.get("id", ""),
                    item.get("data_registro", ""),
                    "Suspensão" if item.get("tipo") == "suspensao" else "Advertência",
                    item.get("funcionario_nome", ""),
                    item.get("loja", ""),
                    item.get("inicio_suspensao", ""),
                    item.get("fim_suspensao", ""),
                    item.get("dias_suspensao", ""),
                    item.get("motivo", ""),
                ),
            )
            estado["registros"][iid] = item

    def atualizar_lojas():
        lojas_base = _lojas_permitidas()
        lojas = (["GERAL"] + lojas_base) if _is_admin() else lojas_base
        atual = var_loja.get().strip()

        combo_loja["values"] = lojas
        if atual in lojas:
            var_loja.set(atual)
        elif _loja_restrita() in lojas:
            var_loja.set(_loja_restrita())
        elif session.LOJA_ATUAL in lojas:
            var_loja.set(session.LOJA_ATUAL)
        elif lojas:
            var_loja.set(lojas[0])
        else:
            var_loja.set("")

    def atualizar_funcionarios():
        loja = loja_ctx()
        atual = var_funcionario.get().strip()

        estado["funcionarios"].clear()

        if not loja:
            combo_funcionario["values"] = []
            var_funcionario.set("")
            atualizar_campos_funcionario()
            return

        if loja == "GERAL" and _is_admin():
            itens = listar_funcionarios_geral()
        else:
            itens = listar_funcionarios(loja)

        opcoes = []
        for f in itens:
            loja_func = str(f.get("loja") or loja)
            chave = f"{f.get('id', '')} - {f.get('nome', '')} ({loja_func})"
            opcoes.append(chave)
            estado["funcionarios"][chave] = f

        combo_funcionario["values"] = opcoes

        if atual in opcoes:
            var_funcionario.set(atual)
        elif opcoes:
            var_funcionario.set(opcoes[0])
        else:
            var_funcionario.set("")

        atualizar_campos_funcionario()

    def limpar_form():
        var_tipo.set("Advertência")
        ent_motivo.delete(0, "end")
        _set_data_hoje(ent_inicio)
        _set_data_hoje(ent_fim)
        var_dias.set("0")
        ent_gerente.delete(0, "end")
        ent_gerente.insert(0, _gerente_padrao())
        ent_test_1.delete(0, "end")
        ent_test_2.delete(0, "end")
        atualizar_preview_colaborador(funcionario_selecionado().get("foto", "") if funcionario_selecionado() else "")

    def salvar():
        func = funcionario_selecionado()
        if not func:
            messagebox.showwarning("Aviso", "Selecione um colaborador.")
            return

        tipo = _tipo_core()
        loja_func = str(func.get("loja") or loja_ctx())
        if _is_gerente() and loja_func != _loja_restrita():
            messagebox.showerror("Erro", "Gerente pode aplicar penalidades apenas na propria loja.")
            return
        motivo = ent_motivo.get().strip()

        dados = {
            "funcionario_id": func.get("id", ""),
            "funcionario_nome": func.get("nome", ""),
            "funcionario_cargo": func.get("cargo", ""),
            "funcionario_cpf": func.get("cpf", ""),
            "funcionario_telefone": func.get("telefone", ""),
            "loja": loja_func,
            "tipo": tipo,
            "motivo": motivo,
            "inicio_suspensao": ent_inicio.get().strip(),
            "fim_suspensao": ent_fim.get().strip(),
            "dias_suspensao": var_dias.get().strip(),
            "gerente_responsavel": ent_gerente.get().strip(),
            "testemunha_1": ent_test_1.get().strip(),
            "testemunha_2": ent_test_2.get().strip(),
        }

        ok, resp = salvar_penalidade(dados, loja=loja_func)
        if not ok:
            messagebox.showerror("Erro", resp)
            return

        if loja_ctx() == "GERAL":
            var_loja.set(loja_func)
            atualizar_funcionarios()

        limpar_form()
        atualizar_tabela()
        messagebox.showinfo("OK", f"Penalidade registrada ({resp}).")

    def carregar_selecao():
        sel = tabela.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um registro na tabela.")
            return

        item = estado["registros"].get(sel[0])
        if not item:
            return

        if _is_admin():
            var_loja.set(str(item.get("loja") or ""))
        else:
            var_loja.set(_loja_restrita())
        atualizar_funcionarios()

        alvo_id = str(item.get("funcionario_id") or "")
        alvo_loja = str(item.get("loja") or "")
        for chave, func in estado["funcionarios"].items():
            if str(func.get("id")) == alvo_id and str(func.get("loja")) == alvo_loja:
                var_funcionario.set(chave)
                break

        atualizar_campos_funcionario()

        var_tipo.set("Suspensão" if item.get("tipo") == "suspensao" else "Advertência")
        ent_motivo.delete(0, "end")
        ent_motivo.insert(0, str(item.get("motivo") or ""))

        if item.get("inicio_suspensao"):
            _set_data_texto(ent_inicio, item.get("inicio_suspensao"))
        else:
            _set_data_hoje(ent_inicio)

        if item.get("fim_suspensao"):
            _set_data_texto(ent_fim, item.get("fim_suspensao"))
        else:
            _set_data_hoje(ent_fim)

        var_dias.set(str(item.get("dias_suspensao") or "0"))

        ent_gerente.delete(0, "end")
        ent_gerente.insert(0, str(item.get("gerente_responsavel") or ""))

        ent_test_1.delete(0, "end")
        ent_test_1.insert(0, str(item.get("testemunha_1") or ""))

        ent_test_2.delete(0, "end")
        ent_test_2.insert(0, str(item.get("testemunha_2") or ""))

    def imprimir():
        sel = tabela.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um registro para imprimir.")
            return

        item = estado["registros"].get(sel[0])
        if not item:
            messagebox.showwarning("Aviso", "Registro não encontrado.")
            return

        ok, resp = gerar_pdf_penalidade(item)
        if ok:
            messagebox.showinfo("OK", "Documento gerado com sucesso.")
            return

        if str(resp) != "cancelado":
            messagebox.showerror("Erro", str(resp))

    def trocar_tipo(_event=None):
        atualizar_dias()

    def trocar_loja(_event=None):
        atualizar_funcionarios()
        atualizar_tabela()

    _set_data_hoje(ent_inicio)
    _set_data_hoje(ent_fim)
    ent_gerente.insert(0, _gerente_padrao())

    combo_tipo.bind("<<ComboboxSelected>>", trocar_tipo)
    combo_loja.bind("<<ComboboxSelected>>", trocar_loja)
    combo_funcionario.bind("<<ComboboxSelected>>", lambda _e: atualizar_campos_funcionario())
    ent_inicio.bind("<<DateEntrySelected>>", lambda _e: atualizar_dias())
    ent_fim.bind("<<DateEntrySelected>>", lambda _e: atualizar_dias())
    ent_inicio.bind("<FocusOut>", lambda _e: atualizar_dias())
    ent_fim.bind("<FocusOut>", lambda _e: atualizar_dias())

    botoes = tk.Frame(frame, bg=COR_BG)
    botoes.pack(anchor="w", pady=4)

    botao(botoes, "Registrar", salvar, width=12).pack(side="left", padx=(0, 5))
    botao(botoes, "Carregar Seleção", carregar_selecao, width=15).pack(side="left", padx=(0, 5))
    botao(botoes, "Imprimir", imprimir, width=12).pack(side="left", padx=(0, 5))
    botao(botoes, "Atualizar", atualizar_tabela, width=12).pack(side="left")

    atualizar_lojas()
    atualizar_funcionarios()
    atualizar_preview_colaborador(funcionario_selecionado().get("foto", "") if funcionario_selecionado() else "")
    atualizar_tabela()
    atualizar_dias()


def painel_pessoal(parent):
    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=14, pady=12)

    form = painel(frame, padx=12, pady=10)
    form.pack(fill="x", pady=(0, 8))

    campos = {}
    selecionado = {"id": None, "loja_origem": None, "usuario": "", "perfil": ""}

    def campo(rotulo, row, col, width=24):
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
        ent.grid(row=row, column=col + 1, padx=6, pady=3, ipady=2, sticky="w")
        campos[rotulo] = ent

    campo("Nome", 0, 0, width=28)
    campo("Cargo", 0, 2, width=24)
    campo("Telefone", 1, 0, width=20)
    campo("CPF", 1, 2, width=20)

    tk.Label(
        form,
        text="Admissao",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=2, column=0, sticky="w", pady=3)

    ent_admissao = _campo_data(form)
    ent_admissao.grid(row=2, column=1, padx=6, pady=3, ipady=2, sticky="w")
    _set_data_hoje(ent_admissao)

    tk.Label(
        form,
        text="Status",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=2, column=2, sticky="w", pady=3)

    var_status = tk.StringVar(value="Ativo")
    combo_status = ttk.Combobox(
        form,
        textvariable=var_status,
        values=("Ativo", "Inativo"),
        state="readonly",
        width=18,
    )
    combo_status.grid(row=2, column=3, padx=6, pady=3, sticky="w")

    tk.Label(
        form,
        text="Loja",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=3, column=0, sticky="w", pady=3)

    var_loja = tk.StringVar(value="")
    combo_loja = ttk.Combobox(
        form,
        textvariable=var_loja,
        state="readonly",
        width=22,
    )
    combo_loja.grid(row=3, column=1, padx=6, pady=3, sticky="w")

    tk.Label(
        form,
        text="Foto (Obrigatoria)",
        fg=COR_TXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=3, column=2, sticky="w", pady=3)

    var_foto = tk.StringVar(value="")
    foto_box = tk.Frame(form, bg=COR_CARD)
    foto_box.grid(row=3, column=3, padx=6, pady=3, sticky="w")

    ent_foto = tk.Entry(
        foto_box,
        textvariable=var_foto,
        width=18,
        state="readonly",
        readonlybackground=COR_INPUT_BG,
        fg=COR_INPUT_FG,
        relief="sunken",
        bd=2,
    )
    ent_foto.pack(side="left", padx=(0, 4), ipady=2)

    def selecionar_foto():
        caminho = filedialog.askopenfilename(
            title="Selecionar foto do colaborador",
            filetypes=[
                ("Imagens", "*.png;*.jpg;*.jpeg;*.bmp;*.gif;*.webp"),
                ("Todos os arquivos", "*.*"),
            ],
        )
        if caminho:
            var_foto.set(caminho)
            atualizar_preview_foto(caminho)

    botao(foto_box, "Selecionar", selecionar_foto, width=10).pack(side="left")

    # Cadastro unificado: define (opcionalmente) o acesso ao sistema no mesmo cadastro.
    perfil_opcoes = ("Sem acesso", "user", "gerente", "admin") if _is_admin() else ("Sem acesso", "user")
    var_perfil = tk.StringVar(value="Sem acesso")
    var_usuario = tk.StringVar(value="")
    var_senha = tk.StringVar(value="")

    lbl_perfil = tk.Label(form, text="Perfil de Acesso", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO)
    lbl_perfil.grid(row=4, column=0, sticky="w", pady=3)
    combo_perfil = ttk.Combobox(form, textvariable=var_perfil, values=perfil_opcoes, state="readonly", width=18)
    combo_perfil.grid(row=4, column=1, padx=6, pady=3, sticky="w")

    lbl_usuario = tk.Label(form, text="Usuário (login)", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO)
    lbl_usuario.grid(row=4, column=2, sticky="w", pady=3)
    ent_usuario = tk.Entry(form, textvariable=var_usuario, width=20, bg=COR_INPUT_BG, fg=COR_INPUT_FG, relief="sunken", bd=2)
    ent_usuario.grid(row=4, column=3, padx=6, pady=3, ipady=2, sticky="w")

    lbl_senha = tk.Label(form, text="Senha", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO)
    lbl_senha.grid(row=5, column=0, sticky="w", pady=3)
    ent_senha = tk.Entry(form, textvariable=var_senha, width=20, show="*", bg=COR_INPUT_BG, fg=COR_INPUT_FG, relief="sunken", bd=2)
    ent_senha.grid(row=5, column=1, padx=6, pady=3, ipady=2, sticky="w")

    lbl_dica_acesso = tk.Label(
        form,
        text="Dica: senha é obrigatória ao criar o usuário; ao editar, deixe em branco para manter.",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 8),
    )
    lbl_dica_acesso.grid(row=5, column=2, columnspan=2, sticky="w", padx=(0, 6), pady=3)

    def _perfil_norm(txt):
        t = str(txt or "").strip().lower()
        if t in ("sem acesso", "sem_acesso", "sem", "nao", "não", "nenhum", "-"):
            return ""
        return t

    def _slug_login(nome):
        base = str(nome or "").strip().lower().replace(" ", "_")
        base = "".join(ch for ch in base if ch.isalnum() or ch in ("_", "-", "."))
        return base[:24]

    def _atualizar_campos_acesso(_event=None):
        tem = bool(_perfil_norm(var_perfil.get()))
        if tem:
            lbl_usuario.grid()
            ent_usuario.grid()
            lbl_senha.grid()
            ent_senha.grid()
            lbl_dica_acesso.grid()
        else:
            lbl_usuario.grid_remove()
            ent_usuario.grid_remove()
            lbl_senha.grid_remove()
            ent_senha.grid_remove()
            lbl_dica_acesso.grid_remove()
            var_usuario.set("")
            var_senha.set("")

    combo_perfil.bind("<<ComboboxSelected>>", _atualizar_campos_acesso)
    _atualizar_campos_acesso()

    preview_ref = {"img": None}
    preview_path = {"path": ""}

    preview_box = tk.Frame(form, bg=COR_CARD)
    preview_box.grid(row=0, column=4, rowspan=6, padx=(12, 6), pady=2, sticky="n")

    tk.Label(
        preview_box,
        text="Foto do Colaborador",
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
            preview_path["path"] = str(caminho or "").strip()

        renderizar_preview_imagem(
            canvas_preview,
            preview_ref,
            preview_path.get("path", ""),
            modo="contain",
        )

    canvas_preview.bind("<Configure>", lambda _e: atualizar_preview_foto(None))

    tabela = ttk.Treeview(
        frame,
        columns=("id", "nome", "cargo", "telefone", "cpf", "admissao", "status", "loja", "perfil", "usuario", "foto"),
        show="headings",
        height=13,
    )

    tabela.heading("id", text="ID")
    tabela.heading("nome", text="Nome")
    tabela.heading("cargo", text="Cargo")
    tabela.heading("telefone", text="Telefone")
    tabela.heading("cpf", text="CPF")
    tabela.heading("admissao", text="Admissao")
    tabela.heading("status", text="Status")
    tabela.heading("loja", text="Loja")
    tabela.heading("perfil", text="Perfil")
    tabela.heading("usuario", text="Usuário")
    tabela.heading("foto", text="")

    tabela.column("id", width=100, anchor="center")
    tabela.column("nome", width=160, anchor="w")
    tabela.column("cargo", width=140, anchor="w")
    tabela.column("telefone", width=120, anchor="center")
    tabela.column("cpf", width=120, anchor="center")
    tabela.column("admissao", width=100, anchor="center")
    tabela.column("status", width=80, anchor="center")
    tabela.column("loja", width=110, anchor="center")
    tabela.column("perfil", width=90, anchor="center")
    tabela.column("usuario", width=130, anchor="center")
    tabela.column("foto", width=0, minwidth=0, stretch=False)

    tabela.pack(fill="both", expand=True, pady=6)

    def atualizar_lojas_combo():
        lojas = _lojas_permitidas()
        atual = var_loja.get()
        opcoes = (["GERAL"] + lojas) if _is_admin() else lojas

        combo_loja["values"] = opcoes

        if atual in opcoes:
            var_loja.set(atual)
        elif _loja_restrita() in opcoes:
            var_loja.set(_loja_restrita())
        elif session.LOJA_ATUAL in lojas:
            var_loja.set(session.LOJA_ATUAL)
        elif opcoes:
            var_loja.set(opcoes[0])
        else:
            var_loja.set("")

    def loja_ctx():
        if _is_gerente():
            return _loja_restrita()
        return var_loja.get().strip()

    def limpar_form():
        for k, e in campos.items():
            e.delete(0, tk.END)
        _set_data_hoje(ent_admissao)
        var_status.set("Ativo")
        var_foto.set("")
        var_perfil.set("Sem acesso")
        var_usuario.set("")
        var_senha.set("")
        _atualizar_campos_acesso()
        atualizar_preview_foto("")
        selecionado["id"] = None
        selecionado["loja_origem"] = None
        selecionado["usuario"] = ""
        selecionado["perfil"] = ""

    def atualizar():
        tabela.delete(*tabela.get_children())

        loja = loja_ctx()
        if not loja:
            return

        itens = listar_funcionarios_geral() if loja == "GERAL" else listar_funcionarios(loja)
        for f in itens:
            tabela.insert(
                "",
                "end",
                values=(
                    f["id"],
                    f["nome"],
                    f["cargo"],
                    f["telefone"],
                    f["cpf"],
                    f["admissao"],
                    f["status"],
                    f["loja"],
                    f.get("perfil", ""),
                    f.get("usuario", ""),
                    f.get("foto", ""),
                ),
            )

    def carregar_selecionado():
        sel = tabela.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um funcionário.")
            return

        vals = tabela.item(sel[0])["values"]
        if not vals:
            return

        selecionado["id"] = vals[0]
        selecionado["loja_origem"] = vals[7] if len(vals) > 7 else loja_ctx()

        campos["Nome"].delete(0, tk.END)
        campos["Nome"].insert(0, vals[1])

        campos["Cargo"].delete(0, tk.END)
        campos["Cargo"].insert(0, vals[2])

        campos["Telefone"].delete(0, tk.END)
        campos["Telefone"].insert(0, vals[3])

        campos["CPF"].delete(0, tk.END)
        campos["CPF"].insert(0, vals[4])

        ent_admissao.delete(0, tk.END)
        ent_admissao.insert(0, vals[5])

        var_status.set(vals[6] or "Ativo")

        perfil_sel = str(vals[8]).strip() if len(vals) > 8 else ""
        usuario_sel = str(vals[9]).strip() if len(vals) > 9 else ""
        selecionado["perfil"] = perfil_sel
        selecionado["usuario"] = usuario_sel

        var_perfil.set(perfil_sel or "Sem acesso")
        var_usuario.set(usuario_sel)
        var_senha.set("")
        _atualizar_campos_acesso()

        var_foto.set(vals[10] if len(vals) > 10 else "")
        atualizar_preview_foto(var_foto.get())
        if _is_admin():
            var_loja.set(vals[7] or loja_ctx())
        else:
            var_loja.set(_loja_restrita())

    def atualizar_preview_selecao(_event=None):
        sel = tabela.selection()
        if not sel:
            atualizar_preview_foto("")
            return

        vals = tabela.item(sel[0])["values"]
        if not vals:
            atualizar_preview_foto("")
            return

        foto = vals[10] if len(vals) > 10 else ""
        atualizar_preview_foto(foto)

    def salvar():
        loja = loja_ctx()
        if not loja or loja == "GERAL":
            messagebox.showwarning("Aviso", "Selecione uma loja específica para cadastrar funcionário.")
            return

        nome = campos["Nome"].get().strip()
        cpf = campos["CPF"].get().strip()
        foto_origem = var_foto.get().strip()
        if not foto_origem:
            messagebox.showwarning("Aviso", "Selecione a foto obrigatória do colaborador.")
            return

        foto_salva = salvar_arquivo_midia(
            foto_origem,
            loja=loja,
            categoria="funcionarios",
            prefixo=(nome or cpf or "colaborador"),
        )
        if not foto_salva:
            messagebox.showerror("Erro", "Não foi possível salvar a foto do colaborador.")
            return

        perfil_acesso = _perfil_norm(var_perfil.get())
        usuario_login = var_usuario.get().strip()
        senha_login = var_senha.get().strip()
        usuario_criado = False

        if perfil_acesso:
            if not _is_admin() and perfil_acesso in ("admin", "gerente"):
                messagebox.showerror("Erro", "Somente o admin pode cadastrar perfis gerente/admin.")
                return

            if not usuario_login:
                usuario_login = _slug_login(nome)
                var_usuario.set(usuario_login)

            if not usuario_login:
                messagebox.showerror("Erro", "Informe o usuário (login).")
                return

            if not senha_login:
                messagebox.showerror("Erro", "Informe a senha para criar o usuário.")
                return

            if obter_usuario(usuario_login):
                messagebox.showerror("Erro", f"O usuário '{usuario_login}' já existe. Use Editar para vincular/atualizar.")
                return

            ok_user = criar_usuario(usuario_login, senha_login, perfil_acesso, loja)
            if not ok_user:
                messagebox.showerror("Erro", "Falha ao criar usuário. Verifique login/perfil/loja.")
                return
            usuario_criado = True

            if str(var_status.get()).strip().lower() != "ativo":
                atualizar_usuario(usuario_login, ativo=False)

        ok, resp = salvar_funcionario(
            {
                "nome": nome,
                "cargo": campos["Cargo"].get().strip(),
                "telefone": campos["Telefone"].get().strip(),
                "cpf": cpf,
                "admissao": ent_admissao.get().strip(),
                "status": var_status.get().strip(),
                "foto": foto_salva,
                "usuario": usuario_login if perfil_acesso else "",
                "perfil": perfil_acesso if perfil_acesso else "",
            },
            loja=loja,
        )
        if not ok:
            if usuario_criado:
                try:
                    excluir_usuario(usuario_login)
                except Exception:
                    pass
            messagebox.showerror("Erro", resp)
            return

        limpar_form()
        atualizar()
        if perfil_acesso:
            messagebox.showinfo("OK", f"Colaborador cadastrado ({resp}).\nAcesso criado: {usuario_login} ({perfil_acesso}).")
        else:
            messagebox.showinfo("OK", f"Colaborador cadastrado ({resp}).")

    def editar():
        loja = loja_ctx()
        if not loja:
            return
        if loja == "GERAL":
            messagebox.showwarning("Aviso", "Selecione uma loja específica para editar funcionário.")
            return

        fid = selecionado["id"]
        origem = selecionado.get("loja_origem")
        sel = tabela.selection()
        if not fid:
            if sel:
                fid = tabela.item(sel[0])["values"][0]
                if not origem:
                    origem = tabela.item(sel[0])["values"][7]

        if not fid:
            messagebox.showwarning("Aviso", "Selecione e carregue um funcionário para editar.")
            return

        origem = origem or loja
        if _is_gerente() and origem != _loja_restrita():
            messagebox.showerror("Erro", "Gerente pode editar apenas colaboradores da propria loja.")
            return

        nome_novo = campos["Nome"].get().strip()
        cpf_novo = campos["CPF"].get().strip()
        foto_origem = var_foto.get().strip()
        if not foto_origem:
            messagebox.showwarning("Aviso", "Selecione a foto obrigatória do colaborador.")
            return

        foto_salva = salvar_arquivo_midia(
            foto_origem,
            loja=loja,
            categoria="funcionarios",
            prefixo=(nome_novo or cpf_novo or fid),
        )
        if not foto_salva:
            messagebox.showerror("Erro", "Não foi possível salvar a foto do colaborador.")
            return

        perfil_acesso = _perfil_norm(var_perfil.get())
        usuario_login = var_usuario.get().strip()
        senha_login = var_senha.get().strip()
        usuario_anterior = str(selecionado.get("usuario") or "").strip()
        perfil_anterior = str(selecionado.get("perfil") or "").strip()
        if sel and (not usuario_anterior or not perfil_anterior):
            try:
                vals_sel = tabela.item(sel[0])["values"]
            except Exception:
                vals_sel = []
            if vals_sel:
                if not perfil_anterior and len(vals_sel) > 8:
                    perfil_anterior = str(vals_sel[8]).strip()
                if not usuario_anterior and len(vals_sel) > 9:
                    usuario_anterior = str(vals_sel[9]).strip()
        remover_usuario = False
        usuario_criado = False

        if usuario_anterior and usuario_login and usuario_login != usuario_anterior:
            messagebox.showwarning("Aviso", "Para segurança, o login do usuário não pode ser alterado. Crie um novo colaborador se necessário.")
            return

        # Remoção de acesso: agenda exclusão do usuário após salvar o colaborador.
        if usuario_anterior and not perfil_acesso:
            if messagebox.askyesno("Remover acesso", f"Remover o acesso ao sistema do usuário '{usuario_anterior}'?"):
                remover_usuario = True
                usuario_login = ""
            else:
                perfil_acesso = _perfil_norm(perfil_anterior)
                usuario_login = usuario_anterior
                var_perfil.set(perfil_anterior or "Sem acesso")
                var_usuario.set(usuario_anterior)
                var_senha.set("")
                _atualizar_campos_acesso()

        if perfil_acesso:
            if not _is_admin() and perfil_acesso in ("admin", "gerente"):
                messagebox.showerror("Erro", "Somente o admin pode cadastrar perfis gerente/admin.")
                return

            if not usuario_login:
                usuario_login = usuario_anterior or _slug_login(nome_novo)
                var_usuario.set(usuario_login)

            if not usuario_login:
                messagebox.showerror("Erro", "Informe o usuário (login).")
                return

            existe = obter_usuario(usuario_login)
            ativo = str(var_status.get()).strip().lower() == "ativo"

            if existe:
                ok_u, msg_u = atualizar_usuario(
                    usuario_login,
                    senha=senha_login if senha_login else None,
                    perfil=perfil_acesso,
                    loja=loja,
                    ativo=ativo,
                )
                if not ok_u:
                    messagebox.showerror("Erro", str(msg_u))
                    return
            else:
                if not senha_login:
                    messagebox.showerror("Erro", "Informe a senha para criar o usuário.")
                    return
                ok_user = criar_usuario(usuario_login, senha_login, perfil_acesso, loja)
                if not ok_user:
                    messagebox.showerror("Erro", "Falha ao criar usuário. Verifique login/perfil/loja.")
                    return
                usuario_criado = True
                if not ativo:
                    atualizar_usuario(usuario_login, ativo=False)

        novos_dados = {
            "nome": nome_novo,
            "cargo": campos["Cargo"].get().strip(),
            "telefone": campos["Telefone"].get().strip(),
            "cpf": cpf_novo,
            "admissao": ent_admissao.get().strip(),
            "status": var_status.get().strip(),
            "foto": foto_salva,
            "usuario": usuario_login if perfil_acesso else "",
            "perfil": perfil_acesso if perfil_acesso else "",
        }

        if origem != loja and cpf_novo:
            if any(f["cpf"] == cpf_novo for f in listar_funcionarios(loja)):
                messagebox.showerror("Erro", "CPF já utilizado por outro funcionário na loja de destino.")
                return

        if origem != loja:
            ok_t, resp_t = transferir_funcionario(fid, origem, loja)
            if not ok_t:
                messagebox.showerror("Erro", resp_t)
                return

        ok, resp = editar_funcionario(
            fid,
            novos_dados,
            loja=loja,
        )
        if not ok:
            if usuario_criado:
                try:
                    excluir_usuario(usuario_login)
                except Exception:
                    pass
            messagebox.showerror("Erro", resp)
            return

        if remover_usuario and usuario_anterior:
            try:
                excluir_usuario(usuario_anterior)
            except Exception:
                pass

        limpar_form()
        atualizar()
        if origem != loja:
            messagebox.showinfo("OK", f"Colaborador atualizado e movido para {loja}.")
        else:
            messagebox.showinfo("OK", "Colaborador atualizado.")

    def excluir():
        sel = tabela.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um funcionário.")
            return

        vals = tabela.item(sel[0])["values"]
        fid = vals[0]
        loja_linha = str(vals[7]) if len(vals) > 7 else ""
        usuario_login = str(vals[9]).strip() if len(vals) > 9 else ""
        if not messagebox.askyesno("Confirmação", f"Excluir funcionário {fid}?"):
            return

        excluir_usuario_sist = False
        if usuario_login:
            excluir_usuario_sist = messagebox.askyesno(
                "Acesso ao sistema",
                f"Também excluir o usuário '{usuario_login}'?",
            )

        loja_exclusao = selecionado.get("loja_origem") or loja_linha or loja_ctx()
        if loja_exclusao == "GERAL":
            messagebox.showwarning("Aviso", "Selecione uma loja valida para excluir.")
            return
        if _is_gerente() and loja_exclusao != _loja_restrita():
            messagebox.showerror("Erro", "Gerente pode excluir apenas colaboradores da propria loja.")
            return

        if excluir_funcionario(fid, loja=loja_exclusao):
            if excluir_usuario_sist:
                try:
                    excluir_usuario(usuario_login)
                except Exception:
                    pass
            limpar_form()
            atualizar()

    def trocar_loja(_event=None):
        if selecionado["id"]:
            return
        atualizar()

    atualizar_lojas_combo()
    combo_loja.bind("<<ComboboxSelected>>", trocar_loja)
    tabela.bind("<<TreeviewSelect>>", atualizar_preview_selecao)

    botoes = tk.Frame(frame, bg=COR_BG)
    botoes.pack(anchor="w", pady=4)

    botao(botoes, "Salvar", salvar, width=12).pack(side="left", padx=(0, 5))
    botao(botoes, "Editar", editar, width=12).pack(side="left", padx=(0, 5))
    botao(botoes, "Excluir", excluir, width=12).pack(side="left", padx=(0, 5))
    botao(botoes, "Carregar Seleção", carregar_selecionado, width=15).pack(side="left")

    tabela.bind("<Double-1>", lambda _e: carregar_selecionado())
    atualizar_preview_foto("")
    atualizar()


