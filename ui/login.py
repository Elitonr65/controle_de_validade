import tkinter as tk
from tkinter import messagebox
import os

from core.config import *
from core.auth import verificar_login
from core.branding import get_footer_text, get_logo_path, get_window_title
from ui.win98 import botao, entrada, painel, centralizar_janela, renderizar_preview_imagem, aplicar_icone_janela


def tela_login():
    titulo_base = get_window_title()
    logo_path = get_logo_path()

    win = tk.Toplevel()
    win.title(f"{titulo_base} - Login")
    win.geometry("400x460")
    win.configure(bg=COR_BG)
    win.resizable(False, False)
    centralizar_janela(win, 400, 460)

    aplicar_icone_janela(win)

    win.grab_set()
    win.focus_force()

    barra = tk.Frame(win, bg=COR_PRIMARY, bd=2, relief="raised")
    barra.pack(fill="x", padx=8, pady=(8, 0))

    tk.Label(
        barra,
        text=f"{titulo_base} - Login",
        fg="#FFFFFF",
        bg=COR_PRIMARY,
        font=("MS Sans Serif", 10, "bold"),
    ).pack(side="left", padx=8, pady=4)

    box = painel(
        win,
        bg=COR_CARD,
        padx=24,
        pady=20,
    )
    box.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    if os.path.exists(logo_path):
        canvas_logo = tk.Canvas(
            box,
            width=200,
            height=78,
            bg=COR_INPUT_BG,
            bd=2,
            relief="sunken",
            highlightthickness=1,
            highlightbackground=COR_BORDA,
        )
        canvas_logo.pack(pady=(0, 8))
        ref_logo = {"img": None}

        def _render_logo(_event=None):
            renderizar_preview_imagem(
                canvas_logo,
                ref_logo,
                logo_path,
                texto_vazio="Sem logo",
                modo="contain",
            )

        canvas_logo.bind("<Configure>", _render_logo)
        canvas_logo.after(40, _render_logo)

    tk.Label(
        box,
        text="Acesso ao Sistema",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 12, "bold"),
    ).pack(pady=(0, 12))

    tk.Label(box, text="Usuário", fg=COR_TXT, bg=COR_CARD).pack(anchor="w")
    ent_user = entrada(box, width=30)
    ent_user.pack(pady=(2, 8), ipady=2)

    tk.Label(box, text="Senha", fg=COR_TXT, bg=COR_CARD).pack(anchor="w")
    ent_senha = entrada(box, width=30, show="*")
    ent_senha.pack(pady=(2, 10), ipady=2)

    def entrar():
        u = ent_user.get().strip()
        s = ent_senha.get().strip()

        if not u or not s:
            messagebox.showwarning("Aviso", "Preencha usuário e senha.")
            return

        ok = verificar_login(u, s, win)
        if ok:
            return

    botao(box, "Entrar", entrar, width=14).pack(pady=10)

    tk.Label(
        box,
        text=get_footer_text(),
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).pack(side="bottom", pady=(12, 0))

    win.bind("<Return>", lambda e: entrar())
