# ui/pages/page_home.py

import tkinter as tk

from core.config import COR_BG, COR_TXT, COR_SUBTXT


def tela_home(parent):
    frame = tk.Frame(parent, bg=COR_BG)

    tk.Label(
        frame,
        text="Dashboard",
        fg=COR_TXT,
        bg=COR_BG,
        font=("MS Sans Serif", 13, "bold"),
    ).pack(pady=24)

    tk.Label(
        frame,
        text="Bem-vindo ao sistema.",
        fg=COR_SUBTXT,
        bg=COR_BG,
        font=("MS Sans Serif", 9),
    ).pack()

    return frame
