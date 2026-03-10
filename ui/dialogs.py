# ui/dialogs.py

from tkinter import messagebox


# =========================
# MENSAGENS PADRÃO
# =========================


def info(msg, titulo="Informação"):
    messagebox.showinfo(titulo, msg)


def erro(msg, titulo="Erro"):
    messagebox.showerror(titulo, msg)


def aviso(msg, titulo="Aviso"):
    messagebox.showwarning(titulo, msg)


def confirmar(msg, titulo="Confirmação"):
    return messagebox.askyesno(titulo, msg)



# =========================
# MENSAGENS PRONTAS
# =========================


def login_invalido():
    erro("Usuário ou senha inválidos")


def usuario_bloqueado():
    erro("Este usuário está bloqueado")


def campos_obrigatorios():
    aviso("Preencha todos os campos obrigatórios")


def salvar_sucesso():
    info("Dados salvos com sucesso!")


def excluir_confirma():
    return confirmar("Deseja realmente excluir?")


def acesso_negado():
    erro("Você não tem permissão para isso")


def operacao_sucesso():
    info("Operação realizada com sucesso")


def erro_inesperado(e=None):

    msg = "Ocorreu um erro inesperado."

    if e:
        msg += f"\n\nDetalhes:\n{e}"

    erro(msg)
