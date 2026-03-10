import tkinter as tk
from tkinter import ttk
import unicodedata

from core.config import COR_BG, COR_CARD, COR_INPUT_BG, COR_INPUT_FG, COR_SUBTXT, COR_TXT, FONTE_PADRAO
from ui.win98 import botao, painel


AJUDA_COMANDOS = [
    {
        "comando": "Cadastrar produto",
        "onde": "Menu > Produtos > Entrada",
        "perfis": "user, gerente, admin",
        "explicacao": "Cria um novo item de estoque com lote e validade.",
        "passos": [
            "Preencha código, barras, descrição, lote, quantidade, chegada e validade.",
            "Opcional: informe foto do produto.",
            "Clique em Salvar para registrar.",
        ],
        "dicas": "Use código único e mantenha o código de barras correto para o modo leitor.",
        "tags": "produto cadastro salvar item inserir lote validade estoque",
    },
    {
        "comando": "Editar produto",
        "onde": "Menu > Produtos > Entrada",
        "perfis": "user, gerente, admin",
        "explicacao": "Corrige dados de um produto já cadastrado.",
        "passos": [
            "Selecione o produto na tabela.",
            "Clique em Carregar Seleção.",
            "Altere os campos necessários e clique em Editar.",
        ],
        "dicas": "Não altere o código sem necessidade para evitar divergência de operação.",
        "tags": "editar alterar corrigir produto cadastro",
    },
    {
        "comando": "Excluir produto",
        "onde": "Menu > Produtos > Entrada",
        "perfis": "user, gerente, admin",
        "explicacao": "Remove o cadastro de um produto.",
        "passos": [
            "Selecione o produto na tabela.",
            "Clique em Excluir e confirme.",
        ],
        "dicas": "Use baixa quando for movimentação de estoque; exclusão é para erro de cadastro.",
        "tags": "excluir remover apagar produto",
    },
    {
        "comando": "Registrar baixa",
        "onde": "Menu > Produtos > Saída (Baixa)",
        "perfis": "user, gerente, admin",
        "explicacao": "Baixa quantidade de um produto por motivo operacional.",
        "passos": [
            "Selecione o produto na tabela ou no seletor Produto Selecionado.",
            "Escolha o motivo e a quantidade.",
            "Informe observação/foto quando necessário e clique em Registrar Baixa.",
        ],
        "dicas": "Perda, vencido e avaria podem exigir aprovação por nível de perfil.",
        "tags": "baixa perda avaria vencido venda ajuste estoque",
    },
    {
        "comando": "Solicitação de baixa para aprovação",
        "onde": "Menu > Produtos > Saída (Baixa)",
        "perfis": "user",
        "explicacao": "Cria solicitação pendente para perda/vencido/avaria.",
        "passos": [
            "Preencha os dados de baixa normalmente.",
            "Clique em Registrar Baixa.",
            "O sistema criará solicitação com ID para gerente/admin analisar.",
        ],
        "dicas": "Para perda/avaria, registre observação e foto de evidência.",
        "tags": "solicitacao aprovacao baixa perda user pendente",
    },
    {
        "comando": "Aprovar ou rejeitar baixa",
        "onde": "Menu > Painel Master > Aprov. Baixas",
        "perfis": "gerente, admin",
        "explicacao": "Processa solicitações pendentes de baixa.",
        "passos": [
            "Filtre por loja/status, se necessário.",
            "Selecione a solicitação na tabela.",
            "Use Aprovar ou Rejeitar.",
        ],
        "dicas": "Ao rejeitar, informe motivo claro para rastreabilidade.",
        "tags": "aprovar rejeitar solicitacao baixa gerente admin",
    },
    {
        "comando": "Plano de ação",
        "onde": "Menu > Produtos > Plano de Ação",
        "perfis": "user, gerente, admin",
        "explicacao": "Define ação para itens próximos do vencimento.",
        "passos": [
            "Use a lista de atenção (alerta/vencido) para selecionar um produto.",
            "Informe responsável, prazo, status e ação.",
            "Clique em Salvar Plano.",
        ],
        "dicas": "Status recomendados: Aberto, Em andamento, Concluído.",
        "tags": "plano acao responsavel prazo status aberto andamento concluido",
    },
    {
        "comando": "Leitura por código de barras",
        "onde": "Menu > Produtos > Entrada (campo Código de Barras)",
        "perfis": "user, gerente, admin",
        "explicacao": "Carrega o produto automaticamente ao ler o código.",
        "passos": [
            "Mantenha Modo Leitor ativo.",
            "Leia o código com scanner (ou digite e pressione Enter).",
            "Sistema seleciona o item correspondente.",
        ],
        "dicas": "Se não encontrar, confirme se o código de barras foi cadastrado.",
        "tags": "scanner leitor codigo barras enter",
    },
    {
        "comando": "Relatórios de produtos",
        "onde": "Menu > Relatórios > Produtos",
        "perfis": "user, gerente, admin",
        "explicacao": "Exibe a tabela do relatório e permite imprimir/salvar/exportar.",
        "passos": [
            "Escolha a loja.",
            "Confira a tabela exibida na aba Produtos.",
            "Use os botões: Atualizar Dados, Imprimir, Salvar PDF ou Exportar Excel.",
        ],
        "dicas": "Admin pode usar GERAL; perfis de loja veem somente a própria loja.",
        "tags": "relatorio produtos pdf excel imprimir",
    },
    {
        "comando": "Relatórios sensíveis (funcionários e perdas)",
        "onde": "Menu > Relatórios > Funcionários/Perdas",
        "perfis": "gerente, admin",
        "explicacao": "Gera relatórios de RH e perdas financeiras.",
        "passos": [
            "Acesse a aba Funcionários ou Perdas.",
            "Aplique período/filtros quando necessário.",
            "Use os botões: Atualizar Dados, Imprimir, Salvar PDF ou Exportar Excel.",
        ],
        "dicas": "Usuário comum não possui permissão para esses relatórios.",
        "tags": "relatorio funcionarios perdas sensivel gerente admin",
    },
    {
        "comando": "Alerta diário automático",
        "onde": "Menu > Relatórios > Alerta Diário",
        "perfis": "user, gerente, admin",
        "explicacao": "Gera resumo diário de risco por loja em HTML.",
        "passos": [
            "Acesse a aba Alerta Diário.",
            "Clique em Atualizar Diário para forçar nova geração.",
            "Use Visualizar HTML para abrir o resumo.",
        ],
        "dicas": "Resumo inclui total, vencidos e faixas 3/7/15/30 dias.",
        "tags": "alerta diario resumo loja html automatico",
    },
    {
        "comando": "Monitor com metas de perda",
        "onde": "Menu > Painel Master > Monitor",
        "perfis": "admin",
        "explicacao": "Acompanha risco por loja e semáforo de meta mensal.",
        "passos": [
            "Informe mês da meta (YYYY-MM).",
            "Selecione loja, digite meta e clique em Salvar Meta.",
            "Analise % da meta e semáforo na tabela.",
        ],
        "dicas": "Semáforo: Dentro, Atenção, Acima.",
        "tags": "monitor meta perda semaforo risco loja admin",
    },
    {
        "comando": "Colaboradores",
        "onde": "Menu > Painel Master > Colaboradores",
        "perfis": "gerente, admin",
        "explicacao": "Cadastro e manutenção de colaboradores por loja (com opção de acesso ao sistema).",
        "passos": [
            "Preencha dados e foto obrigatória.",
            "Opcional: selecione Perfil de Acesso e informe Usuário/Senha para criar login.",
            "Clique em Salvar.",
            "Para ajustar, use Carregar Seleção e depois Editar.",
        ],
        "dicas": "Gerente opera somente na loja vinculada.",
        "tags": "colaboradores pessoal funcionario cadastro editar loja",
    },
    {
        "comando": "Penalidades",
        "onde": "Menu > Painel Master > Penalidades",
        "perfis": "gerente, admin",
        "explicacao": "Aplica advertência ou suspensão com documento formal.",
        "passos": [
            "Selecione loja e colaborador.",
            "Defina tipo, motivo e período quando houver suspensão.",
            "Registre e use Imprimir para gerar documento.",
        ],
        "dicas": "A foto do colaborador é exibida na tela e não entra no PDF.",
        "tags": "penalidade advertencia suspensao imprimir documento",
    },
    {
        "comando": "Personalização de marca",
        "onde": "Menu > Painel Master > Marca",
        "perfis": "admin",
        "explicacao": "Define nome da empresa cliente e logo.",
        "passos": [
            "Informe nome da empresa.",
            "Selecione logo.",
            "Clique em Salvar Marca.",
        ],
        "dicas": "Ícone do aplicativo permanece o original da plataforma.",
        "tags": "marca logo empresa cliente personalizacao",
    },
]


def _norm(txt):
    bruto = str(txt or "").strip().lower()
    return "".join(
        ch for ch in unicodedata.normalize("NFD", bruto)
        if unicodedata.category(ch) != "Mn"
    )


SECOES_DESTINO = {
    "home": "Dashboard",
    "produtos": "Produtos",
    "relatorios": "Relatórios",
    "admin": "Painel Master",
    "sobre": "Sobre",
    "help": "Help",
}

ADMIN_ABAS = {
    "lojas": "Lojas",
    "colaboradores": "Colaboradores",
    "penalidades": "Penalidades",
    "aprovacoes": "Aprov. Baixas",
    "monitor": "Monitor",
    "auditoria": "Auditoria",
    "marca": "Marca",
    "saude": "Saude",
}


def _destino_label(secao, sub):
    base = SECOES_DESTINO.get(secao, "Não mapeado")
    if sub:
        return f"{base} > {ADMIN_ABAS.get(sub, str(sub).title())}"
    return base


def _resolver_destino(item):
    secao = _norm((item or {}).get('secao'))
    sub = _norm((item or {}).get('subsecao'))
    if secao in SECOES_DESTINO:
        return secao, sub

    onde = _norm((item or {}).get('onde'))
    if 'painel master' in onde or 'painel gerencial' in onde:
        if 'marca' in onde:
            return 'admin', 'marca'
        if 'penalidad' in onde:
            return 'admin', 'penalidades'
        if 'colaborador' in onde or 'pessoal' in onde:
            return 'admin', 'colaboradores'
        if 'aprov' in onde or 'baixa' in onde:
            return 'admin', 'aprovacoes'
        if 'monitor' in onde:
            return 'admin', 'monitor'
        if 'auditoria' in onde:
            return 'admin', 'auditoria'
        if 'lojas' in onde:
            return 'admin', 'lojas'
        if 'saude' in onde:
            return 'admin', 'saude'
        return 'admin', ''
    if 'relatorios' in onde:
        return 'relatorios', ''
    if 'produtos' in onde:
        return 'produtos', ''
    if 'dashboard' in onde:
        return 'home', ''
    if 'sobre' in onde:
        return 'sobre', ''
    if 'help' in onde or 'manual' in onde:
        return 'help', ''
    return '', ''


def _texto_detalhes(item):
    passos = "\n".join([f"- {p}" for p in item.get("passos", [])])
    secao, sub = _resolver_destino(item)
    destino = _destino_label(secao, sub)
    return (
        f"COMANDO: {item.get('comando', '')}\n"
        f"ONDE: {item.get('onde', '')}\n"
        f"PERFIS: {item.get('perfis', '')}\n\n"
        f"ABRIR SEÇÃO: {destino}\n\n"
        f"COMO FUNCIONA\n{item.get('explicacao', '')}\n\n"
        f"PASSO A PASSO\n{passos}\n\n"
        f"DICA\n{item.get('dicas', '')}\n"
    )


def tela_help(parent, abrir_secao=None):
    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=16, pady=12)

    topo = painel(frame, padx=12, pady=10)
    topo.pack(fill="x", pady=(0, 8))

    tk.Label(
        topo,
        text="Help / Manual do Sistema",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 12, "bold"),
    ).grid(row=0, column=0, columnspan=4, sticky="w")

    tk.Label(
        topo,
        text="Pesquise por comando, ação ou módulo (ex.: baixa, penalidade, relatório).",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).grid(row=1, column=0, columnspan=4, sticky="w", pady=(2, 8))

    tk.Label(topo, text="Buscar:", fg=COR_TXT, bg=COR_CARD, font=FONTE_PADRAO).grid(row=2, column=0, sticky="w")
    ent_busca = tk.Entry(topo, width=48, bg=COR_INPUT_BG, fg=COR_INPUT_FG, relief="sunken", bd=2)
    ent_busca.grid(row=2, column=1, sticky="w", padx=(6, 8), ipady=2)

    lbl_total = tk.Label(topo, text="", fg=COR_SUBTXT, bg=COR_CARD, font=FONTE_PADRAO)
    lbl_total.grid(row=2, column=2, sticky="w")

    corpo = tk.Frame(frame, bg=COR_BG)
    corpo.pack(fill="both", expand=True)

    esquerda = painel(corpo, padx=8, pady=8, width=350)
    esquerda.pack(side="left", fill="y", padx=(0, 8))
    esquerda.pack_propagate(False)

    direita = painel(corpo, padx=8, pady=8)
    direita.pack(side="left", fill="both", expand=True)

    tk.Label(esquerda, text="Comandos encontrados", fg=COR_TXT, bg=COR_CARD, font=("MS Sans Serif", 10, "bold")).pack(anchor="w")

    box_lista = tk.Frame(esquerda, bg=COR_CARD)
    box_lista.pack(fill="both", expand=True, pady=(6, 6))

    lista = tk.Listbox(
        box_lista,
        bg=COR_INPUT_BG,
        fg=COR_TXT,
        bd=2,
        relief="sunken",
        font=FONTE_PADRAO,
        activestyle="dotbox",
    )
    y_lista = ttk.Scrollbar(box_lista, orient="vertical", command=lista.yview)
    lista.configure(yscrollcommand=y_lista.set)
    lista.pack(side="left", fill="both", expand=True)
    y_lista.pack(side="right", fill="y")

    btns_lista = tk.Frame(esquerda, bg=COR_CARD)
    btns_lista.pack(fill="x")
    botao(btns_lista, "Limpar Busca", lambda: _limpar_busca(), width=13).pack(side="left")
    btn_abrir = botao(btns_lista, "Abrir Seção", lambda: _abrir_secao_atual(), width=13)
    btn_abrir.pack(side="left", padx=(6, 0))

    lbl_destino = tk.Label(esquerda, text="Destino: -", fg=COR_SUBTXT, bg=COR_CARD, font=FONTE_PADRAO)
    lbl_destino.pack(anchor="w", pady=(6, 0))

    tk.Label(direita, text="Detalhes do comando", fg=COR_TXT, bg=COR_CARD, font=("MS Sans Serif", 10, "bold")).pack(anchor="w")

    box_texto = tk.Frame(direita, bg=COR_CARD)
    box_texto.pack(fill="both", expand=True, pady=(6, 0))

    txt = tk.Text(
        box_texto,
        wrap="word",
        bg=COR_INPUT_BG,
        fg=COR_TXT,
        relief="sunken",
        bd=2,
        font=("MS Sans Serif", 9),
        padx=8,
        pady=8,
    )
    y_txt = ttk.Scrollbar(box_texto, orient="vertical", command=txt.yview)
    txt.configure(yscrollcommand=y_txt.set)
    txt.pack(side="left", fill="both", expand=True)
    y_txt.pack(side="right", fill="y")

    estado = {"itens": []}

    def _filtrar():
        consulta = _norm(ent_busca.get())
        tokens = [t for t in consulta.split() if t]
        filtrados = []

        for item in AJUDA_COMANDOS:
            base = " ".join(
                [
                    _norm(item.get("comando")),
                    _norm(item.get("onde")),
                    _norm(item.get("perfis")),
                    _norm(item.get("explicacao")),
                    _norm(item.get("dicas")),
                    _norm(item.get("tags")),
                    " ".join([_norm(x) for x in item.get("passos", [])]),
                ]
            )
            if all(tkq in base for tkq in tokens):
                filtrados.append(item)

        estado["itens"] = filtrados
        lista.delete(0, "end")
        for item in filtrados:
            lista.insert("end", item.get("comando", ""))

        lbl_total.config(text=f"{len(filtrados)} comando(s)")

        if filtrados:
            lista.selection_clear(0, "end")
            lista.selection_set(0)
            lista.see(0)
            _mostrar_detalhe(0)
        else:
            _mostrar_texto("Nenhum comando encontrado para esta busca.")

    def _mostrar_texto(texto):
        txt.configure(state="normal")
        txt.delete("1.0", "end")
        txt.insert("1.0", texto)
        txt.configure(state="disabled")

    def _mostrar_detalhe(indice):
        if indice is None:
            return
        if indice < 0 or indice >= len(estado["itens"]):
            return
        item = estado["itens"][indice]
        _mostrar_texto(_texto_detalhes(item))
        _atualizar_destino(item)

    def _atualizar_destino(item):
        secao, sub = _resolver_destino(item)
        nome = _destino_label(secao, sub)
        lbl_destino.config(text=f"Destino: {nome}")
        if callable(abrir_secao) and secao:
            btn_abrir.configure(state="normal")
        else:
            btn_abrir.configure(state="disabled")

    def _on_select(_event=None):
        sel = lista.curselection()
        if not sel:
            return
        _mostrar_detalhe(sel[0])

    def _abrir_secao_atual():
        if not callable(abrir_secao):
            return
        sel = lista.curselection()
        if not sel:
            return
        idx = sel[0]
        if idx < 0 or idx >= len(estado["itens"]):
            return
        item = estado["itens"][idx]
        secao, sub = _resolver_destino(item)
        if not secao:
            return
        try:
            abrir_secao(secao, sub)
        except TypeError:
            abrir_secao(secao)

    def _abrir_secao_evento(_event=None):
        _on_select()
        _abrir_secao_atual()
        return "break"

    def _limpar_busca():
        ent_busca.delete(0, "end")
        _filtrar()
        ent_busca.focus_set()

    menu_ctx = tk.Menu(lista, tearoff=0)
    menu_ctx.add_command(label="Abrir seção", command=_abrir_secao_atual)

    def _menu_contexto(_event=None):
        if _event is None:
            return

        try:
            idx = lista.nearest(_event.y)
            if idx is not None and idx >= 0:
                lista.selection_clear(0, "end")
                lista.selection_set(idx)
                lista.activate(idx)
                _mostrar_detalhe(idx)
        except Exception:
            pass

        pode_abrir = False
        if callable(abrir_secao):
            sel = lista.curselection()
            if sel:
                i = sel[0]
                if 0 <= i < len(estado["itens"]):
                    item = estado["itens"][i]
                    secao, _sub = _resolver_destino(item)
                    pode_abrir = bool(secao)

        menu_ctx.entryconfigure(0, state=("normal" if pode_abrir else "disabled"))

        try:
            menu_ctx.tk_popup(_event.x_root, _event.y_root)
        finally:
            menu_ctx.grab_release()

    ent_busca.bind("<KeyRelease>", lambda _e: _filtrar())
    ent_busca.bind("<Return>", lambda _e: _filtrar())
    lista.bind("<<ListboxSelect>>", _on_select)
    lista.bind("<Double-Button-1>", _abrir_secao_evento)
    lista.bind("<Return>", _abrir_secao_evento)
    lista.bind("<KP_Enter>", _abrir_secao_evento)
    lista.bind("<Button-3>", _menu_contexto)
    lista.bind("<Button-2>", _menu_contexto)

    if not callable(abrir_secao):
        btn_abrir.configure(state="disabled")

    _filtrar()





