# core/config.py

import os
import sys


# =====================================================
# APP
# =====================================================

APP_NOME = "Notile Control"
VERSAO = "1.0.0"


# =====================================================
# TEMA (WINDOWS 98)
# =====================================================

COR_BG = "#008080"        # Fundo estilo desktop classic
COR_MENU = "#C0C0C0"      # Sidebar e painéis
COR_CARD = "#C0C0C0"      # Containers internos

COR_TXT = "#000000"       # Texto principal
COR_SUBTXT = "#303030"    # Texto secundario

COR_PRIMARY = "#000080"   # Azul clássico
COR_SUCCESS = "#008000"   # Verde
COR_WARNING = "#808000"   # Oliva
COR_DANGER = "#800000"    # Vinho

COR_BTN = "#D4D0C8"       # Botao estilo 98
COR_BTN2 = "#D4D0C8"

COR_INPUT_BG = "#FFFFFF"
COR_INPUT_FG = "#000000"
COR_BORDA = "#808080"

FONTE_PADRAO = ("MS Sans Serif", 9)
FONTE_TITULO = ("MS Sans Serif", 10, "bold")


# =====================================================
# ASSETS
# =====================================================

ASSETS = "assets"

LOGO = os.path.join(ASSETS, "logo.png")
ICON = os.path.join(ASSETS, "icon.ico")


def resource_path(rel):
    try:
        base = sys._MEIPASS
    except AttributeError:
        base = os.path.abspath(".")
    return os.path.join(base, rel)


LOGO_PATH = resource_path(LOGO)
ICON_PATH = resource_path(ICON)


# =====================================================
# SISTEMA
# =====================================================

MODO_MATRIZ = True
ALERTA_DIAS = 30

BASE = os.path.join(
    os.path.expanduser("~"),
    "Documents",
    "NotileControl",
)

os.makedirs(BASE, exist_ok=True)

USUARIOS = os.path.join(BASE, "usuarios.txt")
