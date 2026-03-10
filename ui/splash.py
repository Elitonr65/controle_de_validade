# ui/splash.py

import tkinter as tk
import time
import threading
import os

from core.config import COR_CARD, COR_PRIMARY, COR_INPUT_BG, COR_BORDA
from core.branding import get_logo_path, get_window_title
from ui.win98 import centralizar_janela, renderizar_preview_imagem, aplicar_icone_janela


def abrir_splash(root, callback=None):
    logo_path = get_logo_path()
    titulo_base = get_window_title()

    win = tk.Toplevel(root)
    win.overrideredirect(True)
    win.configure(bg=COR_CARD, bd=2, relief="raised")
    aplicar_icone_janela(win)

    w = 420
    h = 250

    centralizar_janela(win, w, h)
    win.attributes("-alpha", 0.0)

    barra = tk.Frame(win, bg=COR_PRIMARY, bd=2, relief="raised")
    barra.pack(fill="x")

    tk.Label(
        barra,
        text=f"Inicializando {titulo_base}",
        fg="#FFFFFF",
        bg=COR_PRIMARY,
        font=("MS Sans Serif", 9, "bold"),
    ).pack(side="left", padx=8, pady=3)

    def fade_in(a=0):
        if a <= 1:
            win.attributes("-alpha", a)
            win.after(25, lambda: fade_in(a + 0.08))

    fade_in()

    corpo = tk.Frame(win, bg=COR_CARD)
    corpo.pack(fill="both", expand=True, padx=12, pady=10)

    if os.path.exists(logo_path):
        canvas_logo = tk.Canvas(
            corpo,
            width=220,
            height=88,
            bg=COR_INPUT_BG,
            bd=2,
            relief="sunken",
            highlightthickness=1,
            highlightbackground=COR_BORDA,
        )
        canvas_logo.pack(pady=(4, 8))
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

    lbl_txt = tk.Label(
        corpo,
        text="Carregando...",
        fg="#000000",
        bg=COR_CARD,
        font=("MS Sans Serif", 9),
    )
    lbl_txt.pack()

    bar = tk.Canvas(
        corpo,
        width=300,
        height=12,
        bg=COR_INPUT_BG,
        highlightthickness=1,
        highlightbackground=COR_BORDA,
    )
    bar.pack(pady=12)

    prog = bar.create_rectangle(
        0, 0, 0, 12,
        fill=COR_PRIMARY,
        outline="",
    )

    def carregar():
        textos = [
            "Carregando modulos...",
            "Validando dados...",
            "Preparando interface...",
            "Quase pronto...",
        ]

        for i in range(1, 101):
            win.after(0, lambda v=i: bar.coords(prog, 0, 0, 3 * v, 12))

            if i % 25 == 0:
                idx = (i // 25) - 1
                win.after(0, lambda t=textos[idx]: lbl_txt.config(text=t))

            time.sleep(0.025)

        win.after(250, finalizar)

    def finalizar():
        def fade_out(a=1):
            if a >= 0:
                win.attributes("-alpha", a)
                win.after(25, lambda: fade_out(a - 0.08))
            else:
                win.destroy()
                if callback:
                    callback()

        fade_out()

    threading.Thread(target=carregar, daemon=True).start()
