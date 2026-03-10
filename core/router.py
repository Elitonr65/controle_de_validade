# core/router.py


def abrir_dashboard():
    from ui.dashboard import abrir_sistema
    abrir_sistema()


def abrir_login():
    from ui.login import tela_login
    tela_login()


def abrir_matriz():
    from ui.matriz import escolher_loja
    escolher_loja()
