import os
import unittest
from unittest.mock import patch

import core.auth as auth
import core.config as cfg
import core.lojas as lojas
import core.session as session
import core.setup as setup
import core.users as users

from tests.test_support import AppSandbox


class DummyWindow:
    def __init__(self):
        self.destroyed = False

    def destroy(self):
        self.destroyed = True


class TestUsersAuth(unittest.TestCase):
    def setUp(self):
        self.sb = AppSandbox()
        self.sb.__enter__()
        setup.verificar_primeiro_acesso()
        lojas.criar_loja("Loja_1")

    def tearDown(self):
        self.sb.__exit__(None, None, None)

    def test_criar_usuario_valida_perfil_e_loja(self):
        self.assertFalse(users.criar_usuario("u1", "123", "perfil_invalido", "Loja_1"))
        self.assertFalse(users.criar_usuario("u1", "123", "user", "LojaInexistente"))

        self.assertTrue(users.criar_usuario("u1", "123", "user", "Loja_1"))
        self.assertFalse(users.criar_usuario("u1", "999", "user", "Loja_1"))

        nomes = [u["user"] for u in users.listar_usuarios()]
        self.assertIn("u1", nomes)

    def test_excluir_usuario(self):
        users.criar_usuario("u2", "123", "gerente", "Loja_1")
        self.assertTrue(users.excluir_usuario("u2"))
        self.assertNotIn("u2", [u["user"] for u in users.listar_usuarios()])

    def test_login_sucesso_e_falha(self):
        with open(cfg.USUARIOS, "w", encoding="utf-8") as f:
            f.write("joao;senha123;admin;0;Loja_1")

        with patch("core.router.abrir_dashboard") as abrir_dash, patch("core.auth.messagebox.showerror") as show_error:
            win = DummyWindow()
            ok = auth.verificar_login("joao", "senha123", win)
            self.assertTrue(ok)
            self.assertTrue(win.destroyed)
            abrir_dash.assert_called_once()
            show_error.assert_not_called()
            self.assertEqual(session.USUARIO_LOGADO, "joao")
            self.assertEqual(session.PERFIL_LOGADO, "admin")
            self.assertEqual(session.LOJA_ATUAL, "Loja_1")

        with patch("core.auth.messagebox.showerror") as show_error:
            win = DummyWindow()
            ok = auth.verificar_login("joao", "senha_errada", win)
            self.assertFalse(ok)
            show_error.assert_called_once()
            self.assertFalse(win.destroyed)

    def test_login_sem_arquivo_usuarios(self):
        if os.path.exists(cfg.USUARIOS):
            os.remove(cfg.USUARIOS)

        with patch("core.auth.messagebox.showerror") as show_error:
            win = DummyWindow()
            ok = auth.verificar_login("x", "y", win)
            self.assertFalse(ok)
            show_error.assert_called_once()


if __name__ == "__main__":
    unittest.main()
