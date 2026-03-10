import tkinter as tk
import unittest
from unittest import skipIf

import core.session as session
import core.setup as setup
import ui.pages.page_admin as page_admin
import ui.pages.page_produtos as page_produtos
import ui.pages.page_relatorios as page_relatorios

from tests.test_support import AppSandbox


def _tk_available():
    try:
        root = tk.Tk()
        root.withdraw()
        root.destroy()
        return True
    except tk.TclError:
        return False


@skipIf(not _tk_available(), "Tk não disponível neste ambiente")
class TestUISmoke(unittest.TestCase):
    def setUp(self):
        self.sb = AppSandbox()
        self.sb.__enter__()
        setup.verificar_primeiro_acesso()

        self.root = tk.Tk()
        self.root.withdraw()

    def tearDown(self):
        for w in list(self.root.winfo_children()):
            try:
                w.destroy()
            except Exception:
                pass
        self.root.destroy()
        self.sb.__exit__(None, None, None)

    def test_page_produtos_renderiza_campos(self):
        frame = tk.Frame(self.root)
        frame.pack()
        page_produtos.tela_produtos(frame)
        self.root.update_idletasks()
        self.root.update()

        entries = []

        def walk(w):
            for c in w.winfo_children():
                if isinstance(c, tk.Entry):
                    entries.append(c)
                walk(c)

        walk(frame)
        self.assertGreaterEqual(len(entries), 5)

    def test_page_relatorios_renderiza_sem_erros(self):
        frame = tk.Frame(self.root)
        frame.pack()
        session.set_loja("Matriz")
        page_relatorios.tela_relatorios(frame)
        self.root.update_idletasks()
        self.root.update()

        labels = []

        def walk(w):
            for c in w.winfo_children():
                if isinstance(c, tk.Label):
                    labels.append(c)
                walk(c)

        walk(frame)
        self.assertGreater(len(labels), 0)

    def test_page_admin_renderiza_abas(self):
        frame = tk.Frame(self.root)
        frame.pack()
        page_admin.tela_admin(frame)
        self.root.update_idletasks()
        self.root.update()

        notebooks = []

        def walk(w):
            for c in w.winfo_children():
                if c.winfo_class() == "TNotebook":
                    notebooks.append(c)
                walk(c)

        walk(frame)
        self.assertEqual(len(notebooks), 1)

    def test_page_admin_gerente_ve_apenas_colaboradores_e_penalidades(self):
        frame = tk.Frame(self.root)
        frame.pack()
        session.set_usuario("ger1", "gerente", "Matriz")
        page_admin.tela_admin(frame)
        self.root.update_idletasks()
        self.root.update()

        notebooks = []

        def walk(w):
            for c in w.winfo_children():
                if c.winfo_class() == "TNotebook":
                    notebooks.append(c)
                walk(c)

        walk(frame)
        self.assertEqual(len(notebooks), 1)

        nb = notebooks[0]
        textos = [nb.tab(t, "text") for t in nb.tabs()]

        self.assertIn("Colaboradores", textos)
        self.assertIn("Penalidades", textos)
        self.assertNotIn("Usuarios", textos)
        self.assertNotIn("Lojas", textos)
        self.assertNotIn("Monitor", textos)
        self.assertNotIn("Auditoria", textos)
        self.assertNotIn("Saude", textos)


if __name__ == "__main__":
    unittest.main()
