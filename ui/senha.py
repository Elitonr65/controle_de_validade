# ui/senha.py

import tkinter as tk
from tkinter import messagebox
import os

from core.config import *
from core import session
from ui.win98 import botao, entrada, painel, centralizar_janela, aplicar_icone_janela


def trocar_senha():
    win = tk.Toplevel()
    win.title("Trocar Senha")
    win.geometry("340x310")
    win.configure(bg=COR_BG)
    aplicar_icone_janela(win)
    win.grab_set()
    centralizar_janela(win, 340, 310)

    box = painel(win, padx=16, pady=16)
    box.pack(fill="both", expand=True, padx=8, pady=8)

    tk.Label(
        box,
        text="Alterar Senha",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 11, "bold"),
    ).pack(pady=(0, 10))

    def campo(txt):
        tk.Label(
            box,
            text=txt,
            bg=COR_CARD,
            fg=COR_TXT,
            anchor="w",
        ).pack(fill="x")

        ent = entrada(box, show="*", width=28)
        ent.pack(pady=(2, 8), ipady=2)
        return ent

    ent_atual = campo("Senha Atual")
    ent_nova = campo("Nova Senha")
    ent_conf = campo("Confirmar Senha")

    def salvar():
        atual = ent_atual.get().strip()
        nova = ent_nova.get().strip()
        conf = ent_conf.get().strip()

        if not atual or not nova or not conf:
            messagebox.showwarning("Erro", "Preencha todos os campos.")
            return

        if nova != conf:
            messagebox.showerror("Erro", "As senhas não coincidem.")
            return

        if len(nova) < 4:
            messagebox.showwarning("Erro", "Senha muito curta (mínimo 4).")
            return

        if not os.path.exists(USUARIOS):
            messagebox.showerror("Erro", "Arquivo de usuários não encontrado.")
            return

        linhas = []
        alterou = False

        with open(USUARIOS, encoding="utf-8") as f:
            for l in f:
                dados = l.strip().split(";")
                if len(dados) != 5:
                    continue

                u, s, p, a, loja = dados

                if u == session.USUARIO_LOGADO:
                    if s != atual:
                        messagebox.showerror("Erro", "Senha atual incorreta.")
                        return
                    s = nova
                    alterou = True

                linhas.append(f"{u};{s};{p};{a};{loja}\n")

        if alterou:
            with open(USUARIOS, "w", encoding="utf-8") as f:
                f.writelines(linhas)

            messagebox.showinfo("Sucesso", "Senha alterada com sucesso.")
            win.destroy()
        else:
            messagebox.showerror("Erro", "Usuário não encontrado.")

    botao(box, "Salvar", salvar, width=12).pack(pady=8)
