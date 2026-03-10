# core/auth.py

import os
from tkinter import messagebox

from core.config import USUARIOS
from core import session


def verificar_login(user, senha, janela):
    if not os.path.exists(USUARIOS):
        messagebox.showerror("Erro", "Nenhum usuário cadastrado.")
        return False

    with open(USUARIOS, encoding="utf-8") as f:
        for l in f:
            dados = l.strip().split(";")
            if len(dados) < 5:
                continue

            u, s, perfil, _ativo, loja = dados

            u = u.strip()
            s = s.strip()
            perfil = perfil.strip().lower()
            loja = loja.strip()

            if u == user and s == senha:
                session.set_usuario(u, perfil, loja)

                janela.destroy()

                from core.router import abrir_dashboard

                abrir_dashboard()
                return True

    messagebox.showerror("Erro", "Login inválido.")
    return False
