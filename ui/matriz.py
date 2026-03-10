# ui/matriz.py

import tkinter as tk
from tkinter import messagebox

from core.config import *
from core import session
from core.lojas import listar_lojas, pasta_loja
from core.router import abrir_dashboard
from ui.win98 import botao, painel, centralizar_janela, aplicar_icone_janela


def escolher_loja():
    win = tk.Toplevel()
    win.title("Selecionar Loja")
    win.geometry("350x390")
    win.configure(bg=COR_BG)
    aplicar_icone_janela(win)
    win.grab_set()
    centralizar_janela(win, 350, 390)

    box = painel(win, padx=12, pady=12)
    box.pack(fill="both", expand=True, padx=8, pady=8)

    tk.Label(
        box,
        text="Selecione a Loja",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 10, "bold"),
    ).pack(pady=(0, 8))

    lista = tk.Listbox(
        box,
        width=30,
        height=12,
        font=FONTE_PADRAO,
        bg=COR_INPUT_BG,
        fg=COR_TXT,
        bd=2,
        relief="sunken",
        highlightthickness=1,
        highlightbackground=COR_BORDA,
    )
    lista.pack(fill="both", expand=True, pady=4)

    for loja in listar_lojas():
        lista.insert(tk.END, loja)

    def confirmar():
        sel = lista.curselection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione uma loja.")
            return

        session.set_loja(lista.get(sel[0]))
        pasta_loja()
        win.destroy()
        abrir_dashboard()

    botao(box, "Entrar na Loja", confirmar, width=16).pack(pady=(8, 0))
