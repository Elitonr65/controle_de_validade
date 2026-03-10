# main.py

import tkinter as tk

from ui.splash import abrir_splash
from ui.login import tela_login
from ui.win98 import aplicar_icone_janela

from core.setup import verificar_primeiro_acesso


def main():
    verificar_primeiro_acesso()

    root = tk.Tk()
    aplicar_icone_janela(root)
    root.withdraw()

    def iniciar_sistema():
        tela_login()

    abrir_splash(
        root,
        callback=lambda: root.after(100, iniciar_sistema),
    )

    root.mainloop()


if __name__ == "__main__":
    main()
