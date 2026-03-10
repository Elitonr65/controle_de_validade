# ui/pages/page_sobre.py

import os
import platform
import sys
from datetime import datetime
import tkinter as tk

from core import session
from core.appdata import get_loja_padrao
from core.branding import get_branding
from core.config import ALERTA_DIAS, APP_NOME, BASE, MODO_MATRIZ, VERSAO, COR_BG, COR_CARD, COR_SUBTXT, COR_TXT, FONTE_PADRAO
from core.lojas import listar_lojas
from ui.win98 import painel


def _linha(parent, nome, valor, row):
    tk.Label(
        parent,
        text=f"{nome}:",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
        anchor="w",
    ).grid(row=row, column=0, sticky="w", pady=2)
    tk.Label(
        parent,
        text=str(valor),
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 9, "bold"),
        anchor="w",
        justify="left",
    ).grid(row=row, column=1, sticky="w", padx=(6, 0), pady=2)


def tela_sobre(parent):
    frame = tk.Frame(parent, bg=COR_BG)
    frame.pack(fill="both", expand=True, padx=16, pady=12)

    branding = get_branding()
    loja = str(session.LOJA_ATUAL or get_loja_padrao())
    usuario = str(session.USUARIO_LOGADO or "-")
    perfil = str(session.PERFIL_LOGADO or "-")
    lojas_total = len(listar_lojas())
    logo_path = str(branding.get("logo_path") or "")
    logo_status = "OK" if logo_path and os.path.exists(logo_path) else "Não encontrada"

    topo = painel(frame, padx=14, pady=12)
    topo.pack(fill="x", pady=(0, 8))
    tk.Label(
        topo,
        text="Sobre o Aplicativo",
        fg=COR_TXT,
        bg=COR_CARD,
        font=("MS Sans Serif", 12, "bold"),
    ).pack(anchor="w")
    tk.Label(
        topo,
        text="Informações técnicas, versão e contexto da instalação.",
        fg=COR_SUBTXT,
        bg=COR_CARD,
        font=FONTE_PADRAO,
    ).pack(anchor="w", pady=(2, 0))

    corpo = tk.Frame(frame, bg=COR_BG)
    corpo.pack(fill="both", expand=True)

    col_esq = painel(corpo, padx=12, pady=10)
    col_esq.pack(side="left", fill="both", expand=True, padx=(0, 6))
    col_dir = painel(corpo, padx=12, pady=10)
    col_dir.pack(side="left", fill="both", expand=True, padx=(6, 0))

    tk.Label(col_esq, text="Identificação", fg=COR_TXT, bg=COR_CARD, font=("MS Sans Serif", 10, "bold")).pack(anchor="w", pady=(0, 6))
    grid_id = tk.Frame(col_esq, bg=COR_CARD)
    grid_id.pack(fill="x")
    _linha(grid_id, "Aplicativo", APP_NOME, 0)
    _linha(grid_id, "Nome exibição", branding.get("title", APP_NOME), 1)
    _linha(grid_id, "Versão", VERSAO, 2)
    _linha(grid_id, "Empresa (cliente)", branding.get("company_name", APP_NOME), 3)
    _linha(grid_id, "Data/Hora local", datetime.now().strftime("%d/%m/%Y %H:%M:%S"), 4)

    tk.Label(col_esq, text="Sessão atual", fg=COR_TXT, bg=COR_CARD, font=("MS Sans Serif", 10, "bold")).pack(anchor="w", pady=(12, 6))
    grid_sess = tk.Frame(col_esq, bg=COR_CARD)
    grid_sess.pack(fill="x")
    _linha(grid_sess, "Usuário", usuario, 0)
    _linha(grid_sess, "Perfil", perfil, 1)
    _linha(grid_sess, "Loja ativa", loja, 2)
    _linha(grid_sess, "Lojas cadastradas", lojas_total, 3)

    tk.Label(col_dir, text="Configuração", fg=COR_TXT, bg=COR_CARD, font=("MS Sans Serif", 10, "bold")).pack(anchor="w", pady=(0, 6))
    grid_cfg = tk.Frame(col_dir, bg=COR_CARD)
    grid_cfg.pack(fill="x")
    _linha(grid_cfg, "Pasta base", BASE, 0)
    _linha(grid_cfg, "Modo matriz", "Ativo" if MODO_MATRIZ else "Desativado", 1)
    _linha(grid_cfg, "Janela de alerta", f"{ALERTA_DIAS} dias", 2)
    _linha(grid_cfg, "Logo ativa", logo_status, 3)
    _linha(grid_cfg, "Arquivo de logo", logo_path or "-", 4)

    tk.Label(col_dir, text="Ambiente", fg=COR_TXT, bg=COR_CARD, font=("MS Sans Serif", 10, "bold")).pack(anchor="w", pady=(12, 6))
    grid_env = tk.Frame(col_dir, bg=COR_CARD)
    grid_env.pack(fill="x")
    _linha(grid_env, "Python", f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}", 0)
    _linha(grid_env, "Plataforma", platform.platform(), 1)
    _linha(grid_env, "Arquitetura", platform.machine() or "-", 2)

    # Rodapé removido conforme solicitação: sem informações extras.
