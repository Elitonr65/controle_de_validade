import builtins
import csv
import os
import unittest
from contextlib import contextmanager
from datetime import date
from unittest.mock import patch

import core.backup as backup
import core.auditoria as auditoria
import core.lojas as lojas
import core.relatorios as relatorios
import core.saude as saude
import core.session as session
import core.setup as setup
import core.perdas as perdas

from tests.test_support import AppSandbox


@contextmanager
def fail_import(module_name):
    original_import = builtins.__import__

    def custom_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == module_name:
            raise ModuleNotFoundError(module_name)
        return original_import(name, globals, locals, fromlist, level)

    builtins.__import__ = custom_import
    try:
        yield
    finally:
        builtins.__import__ = original_import


class TestSaudeBackupRelatorios(unittest.TestCase):
    def setUp(self):
        self.sb = AppSandbox()
        self.sb.__enter__()
        setup.verificar_primeiro_acesso()
        session.set_loja("Matriz")

    def tearDown(self):
        self.sb.__exit__(None, None, None)

    def _criar_csv_base(self):
        arq = lojas.arquivo_produtos("Matriz")
        hoje = date.today().strftime("%d/%m/%Y")
        with open(arq, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["A1", "Prod A", "111", "1", hoje, hoje, "F"])

    def test_backup_auto(self):
        self._criar_csv_base()
        backup.backup_auto()
        pasta = lojas.pasta_backup("Matriz")
        arquivos = os.listdir(pasta)
        self.assertTrue(arquivos)
        self.assertTrue(any(a.endswith(".csv") for a in arquivos))

    def test_verificar_saude_campos(self):
        s = saude.verificar_saude()
        for campo in [
            "base_ok",
            "usuarios_total",
            "total_lojas",
            "lojas_ok",
            "backup_ok",
            "backup_total",
            "ultima_verificacao",
        ]:
            self.assertIn(campo, s)

    def test_relatorios_validacao_arquivo(self):
        # Sem arquivo, deve alertar
        arq = lojas.arquivo_produtos("Matriz")
        if os.path.exists(arq):
            os.remove(arq)

        with patch("core.relatorios.messagebox.showwarning") as warn:
            ok = relatorios._validar_arquivo_produtos()
            self.assertFalse(ok)
            warn.assert_called_once()

        # Com arquivo presente, valida
        self._criar_csv_base()
        with patch("core.relatorios.messagebox.showwarning") as warn:
            ok = relatorios._validar_arquivo_produtos()
            self.assertTrue(ok)
            warn.assert_not_called()

    def test_exportar_excel_dependencia_ausente(self):
        self._criar_csv_base()

        with patch("core.relatorios.messagebox.showerror") as err, fail_import("openpyxl"):
            relatorios.exportar_excel()
            err.assert_called_once()

    def test_gerar_pdf_dependencia_ausente(self):
        self._criar_csv_base()

        with patch("core.relatorios.messagebox.showerror") as err, fail_import("reportlab.lib.pagesizes"):
            relatorios.gerar_pdf()
            err.assert_called_once()

    def test_funcoes_em_construcao(self):
        with patch("core.relatorios.messagebox.showinfo") as info:
            relatorios.gerar_pdf_geral()
            relatorios.gerar_ranking_lojas()
            self.assertEqual(info.call_count, 2)

    def test_permissao_relatorios_user_e_gerente(self):
        self._criar_csv_base()

        session.set_usuario("u1", "user", "Matriz")
        with patch("core.relatorios.messagebox.showwarning") as warn, patch(
            "core.relatorios.filedialog.asksaveasfilename", return_value=""
        ):
            relatorios.gerar_pdf()
            warn.assert_not_called()

        session.set_usuario("u2", "gerente", "Matriz")
        with patch("core.relatorios.messagebox.showwarning") as warn, patch(
            "core.relatorios.filedialog.asksaveasfilename", return_value=""
        ):
            relatorios.exportar_excel()
            warn.assert_not_called()

    def test_bloqueio_relatorios_para_perfil_sem_permissao(self):
        self._criar_csv_base()
        session.set_usuario("u3", "visitante", "Matriz")

        with patch("core.relatorios.messagebox.showwarning") as warn:
            relatorios.gerar_pdf()
            self.assertEqual(warn.call_count, 1)

    def test_user_bloqueado_em_relatorios_sensiveis(self):
        session.set_usuario("u4", "user", "Matriz")

        with patch("core.relatorios.messagebox.showwarning") as warn, patch(
            "core.relatorios.filedialog.asksaveasfilename", return_value=""
        ) as ask:
            relatorios.gerar_pdf_funcionarios()
            relatorios.exportar_excel_funcionarios()
            relatorios.gerar_pdf_perdas()
            relatorios.exportar_excel_perdas()

            self.assertEqual(warn.call_count, 4)
            ask.assert_not_called()

    def test_relatorio_geral_agrupar_por_loja_com_dados_loja(self):
        lojas.criar_loja(
            "Loja_1",
            endereco="Rua 1",
            cidade="Sao Paulo",
            telefone="1111-1111",
            cnpj="11.111.111/0001-11",
        )
        lojas.criar_loja(
            "Loja_2",
            endereco="Rua 2",
            cidade="Campinas",
            telefone="2222-2222",
            cnpj="22.222.222/0001-22",
        )

        hoje = date.today().strftime("%d/%m/%Y")
        with open(lojas.arquivo_produtos("Loja_1"), "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["A1", "P1", "789", "2", hoje, hoje, "L1", "Loja_1"])
        with open(lojas.arquivo_produtos("Loja_2"), "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["B1", "P2", "456", "3", hoje, hoje, "L2", "Loja_2"])

        session.set_usuario("admin", "admin", "Matriz")
        session.set_loja("GERAL")

        produtos = relatorios._produtos_contexto_relatorio()
        grupos = relatorios._agrupar_por_loja(produtos)
        detalhes = relatorios._detalhes_lojas()

        self.assertIn("Loja_1", grupos)
        self.assertIn("Loja_2", grupos)
        self.assertEqual(len(grupos["Loja_1"]), 1)
        self.assertEqual(len(grupos["Loja_2"]), 1)

        self.assertEqual(detalhes["Loja_1"]["cidade"], "Sao Paulo")
        self.assertEqual(detalhes["Loja_2"]["cidade"], "Campinas")

    def test_relatorio_funcionarios_geral_agrupar_por_loja(self):
        lojas.criar_loja("Loja_1", cidade="Sao Paulo")
        lojas.criar_loja("Loja_2", cidade="Campinas")

        with open(lojas.arquivo_funcionarios("Loja_1"), "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["F1", "Ana", "Caixa", "111", "123", "01/01/2026", "Ativo"])
        with open(lojas.arquivo_funcionarios("Loja_2"), "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["F2", "Bia", "Gerente", "222", "456", "02/01/2026", "Ativo"])

        session.set_usuario("admin", "admin", "Matriz")
        session.set_loja("GERAL")

        funcs = relatorios._funcionarios_contexto_relatorio()
        grupos = relatorios._agrupar_por_loja(funcs)

        self.assertIn("Loja_1", grupos)
        self.assertIn("Loja_2", grupos)
        self.assertEqual(len(grupos["Loja_1"]), 1)
        self.assertEqual(len(grupos["Loja_2"]), 1)

    def test_validar_arquivo_funcionarios(self):
        # Sem funcionarios
        with patch("core.relatorios.messagebox.showwarning") as warn:
            ok = relatorios._validar_arquivo_funcionarios([])
            self.assertFalse(ok)
            warn.assert_called_once()

        # Com funcionarios
        with patch("core.relatorios.messagebox.showwarning") as warn:
            ok = relatorios._validar_arquivo_funcionarios([{"id": "F1"}])
            self.assertTrue(ok)
            warn.assert_not_called()

    def test_relatorio_perdas_contexto_filtra_periodo(self):
        lojas.criar_loja("Loja_1")
        session.set_usuario("admin", "admin", "Matriz")
        session.set_loja("Matriz")

        perdas.registrar_baixa(
            {"codigo": "A1", "descricao": "Prod 1", "lote": "L1"},
            2,
            "perda",
            loja="Matriz",
        )
        perdas.registrar_baixa(
            {"codigo": "A2", "descricao": "Prod 2", "lote": "L2"},
            1,
            "vencido",
            loja="Matriz",
        )

        itens = relatorios._perdas_contexto_relatorio(
            data_inicio="01/01/2026",
            data_fim="31/12/2030",
        )
        self.assertGreaterEqual(len(itens), 2)
        self.assertTrue(all(i["loja"] == "Matriz" for i in itens))

    def test_validar_arquivo_perdas(self):
        with patch("core.relatorios.messagebox.showwarning") as warn:
            ok = relatorios._validar_arquivo_perdas([])
            self.assertFalse(ok)
            warn.assert_called_once()

        with patch("core.relatorios.messagebox.showwarning") as warn:
            ok = relatorios._validar_arquivo_perdas([{"codigo": "A1"}])
            self.assertTrue(ok)
            warn.assert_not_called()

    def test_backup_manual_listar_e_restaurar(self):
        session.set_usuario("admin", "admin", "Matriz")

        hoje = date.today().strftime("%d/%m/%Y")
        with open(lojas.arquivo_produtos("Matriz"), "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["X1", "Prod Antigo", "111", "5", hoje, hoje, "L1", "Matriz"])

        caminho = backup.criar_backup_manual("Matriz")
        self.assertTrue(os.path.exists(caminho))
        self.assertTrue(caminho.endswith(".zip"))

        lista = backup.listar_backups("Matriz")
        self.assertIn(caminho, lista)

        with open(lojas.arquivo_produtos("Matriz"), "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["X2", "Prod Novo", "222", "9", hoje, hoje, "L2", "Matriz"])

        ok, _ = backup.restaurar_backup(caminho, "Matriz")
        self.assertTrue(ok)

        with open(lojas.arquivo_produtos("Matriz"), encoding="utf-8") as f:
            linhas = [r for r in csv.reader(f) if r]

        self.assertEqual(len(linhas), 1)
        self.assertEqual(linhas[0][0], "X1")

        logs = auditoria.listar_auditoria("Matriz", limite=50)
        self.assertTrue(any(l["acao"] == "backup_manual" for l in logs))
        self.assertTrue(any(l["acao"] == "restaurar_backup" for l in logs))


if __name__ == "__main__":
    unittest.main()
