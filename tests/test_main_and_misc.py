import unittest
from unittest.mock import patch

import core.alertas as alertas
import core.appdata as appdata
import core.permissoes as permissoes
import core.session as session
import main


class FakeRoot:
    def __init__(self):
        self.withdraw_called = False
        self.mainloop_called = False
        self.after_calls = []

    def withdraw(self):
        self.withdraw_called = True

    def after(self, delay_ms, callback):
        self.after_calls.append(delay_ms)
        callback()

    def mainloop(self):
        self.mainloop_called = True


class TestMainAndMisc(unittest.TestCase):
    def test_main_orquestra_bootstrap(self):
        fake_root = FakeRoot()

        with patch("main.tk.Tk", return_value=fake_root), patch("main.verificar_primeiro_acesso") as primeiro, patch(
            "main.abrir_splash"
        ) as splash, patch("main.tela_login") as tela_login:

            def _trigger_callback(_root, callback):
                callback()

            splash.side_effect = _trigger_callback

            main.main()

            primeiro.assert_called_once()
            splash.assert_called_once()
            tela_login.assert_called_once()
            self.assertTrue(fake_root.withdraw_called)
            self.assertTrue(fake_root.mainloop_called)

    def test_permissoes(self):
        self.assertTrue(permissoes.pode("admin", "admin"))
        self.assertTrue(permissoes.pode("gerente", "relatorios"))
        self.assertTrue(permissoes.pode("user", "relatorios"))
        self.assertFalse(permissoes.pode("user", "admin"))
        self.assertFalse(permissoes.pode("desconhecido", "dashboard"))
        self.assertTrue(permissoes.pode_painel_master("admin"))
        self.assertTrue(permissoes.pode_painel_master("gerente"))
        self.assertFalse(permissoes.pode_painel_master("user"))
        self.assertTrue(permissoes.pode_relatorios_sensiveis("admin"))
        self.assertTrue(permissoes.pode_relatorios_sensiveis("gerente"))
        self.assertFalse(permissoes.pode_relatorios_sensiveis("user"))

    def test_session_setters(self):
        session.set_usuario("maria", "admin", "Loja_1")
        self.assertEqual(session.USUARIO_LOGADO, "maria")
        self.assertEqual(session.PERFIL_LOGADO, "admin")
        self.assertEqual(session.LOJA_ATUAL, "Loja_1")

        session.set_loja(None)
        self.assertEqual(session.LOJA_ATUAL, appdata.get_loja_padrao())

        session.limpar_sessao()
        self.assertIsNone(session.USUARIO_LOGADO)
        self.assertIsNone(session.PERFIL_LOGADO)
        self.assertEqual(session.LOJA_ATUAL, appdata.get_loja_padrao())

    def test_alertas_so_inicia_com_usuario_logado(self):
        alertas.parar_monitoramento()
        session.limpar_sessao()

        with patch("core.alertas.threading.Thread") as th:
            alertas.iniciar_monitoramento()
            th.assert_not_called()

    def test_alertas_inicia_e_para(self):
        alertas.parar_monitoramento()
        session.set_usuario("maria", "admin", "Matriz")

        with patch("core.alertas.threading.Thread") as th:
            fake_thread = th.return_value
            alertas.iniciar_monitoramento()
            th.assert_called_once()
            fake_thread.start.assert_called_once()

        self.assertTrue(alertas.rodando)
        alertas.parar_monitoramento()
        self.assertFalse(alertas.rodando)
        session.limpar_sessao()


if __name__ == "__main__":
    unittest.main()
