import csv
import unittest

import core.auditoria as auditoria
import core.lojas as lojas
import core.session as session
import core.setup as setup

from tests.test_support import AppSandbox


class TestAuditoria(unittest.TestCase):
    def setUp(self):
        self.sb = AppSandbox()
        self.sb.__enter__()
        setup.verificar_primeiro_acesso()
        lojas.criar_loja("Loja_1")
        session.limpar_sessao()

    def tearDown(self):
        self.sb.__exit__(None, None, None)

    def test_registrar_e_listar_por_loja_e_geral_admin(self):
        session.set_usuario("admin", "admin", "Matriz")

        auditoria.registrar_acao("produtos", "salvar", "codigo=A1", loja="Matriz")
        auditoria.registrar_acao("funcionarios", "editar", "id=F1", loja="Loja_1")

        matriz = auditoria.listar_auditoria("Matriz")
        self.assertTrue(any(i["acao"] == "salvar" for i in matriz))
        self.assertTrue(all(i["loja"] == "Matriz" for i in matriz))

        geral = auditoria.listar_auditoria("GERAL")
        lojas_log = {i["loja"] for i in geral}
        self.assertIn("Matriz", lojas_log)
        self.assertIn("Loja_1", lojas_log)

    def test_user_restrito_a_propria_loja(self):
        session.set_usuario("admin", "admin", "Matriz")
        auditoria.registrar_acao("produtos", "salvar", "codigo=A1", loja="Matriz")

        session.set_usuario("maria", "user", "Loja_1")
        auditoria.registrar_acao("produtos", "salvar", "codigo=B1", loja="Matriz")

        logs = auditoria.listar_auditoria("GERAL")
        self.assertGreaterEqual(len(logs), 1)
        self.assertTrue(all(i["loja"] == "Loja_1" for i in logs))
        self.assertTrue(all(i["usuario"] == "maria" for i in logs))

    def test_filtro_por_data(self):
        arq = lojas.arquivo_auditoria("Matriz")
        with open(arq, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["10/01/2026 10:00:00", "admin", "produtos", "salvar", "Matriz", "A1"])
            w.writerow(["15/02/2026 11:30:00", "admin", "produtos", "editar", "Matriz", "A2"])

        session.set_usuario("admin", "admin", "Matriz")
        filtrados = auditoria.listar_auditoria(
            "Matriz",
            data_inicio="01/02/2026",
            data_fim="28/02/2026",
            limite=100,
        )

        self.assertEqual(len(filtrados), 1)
        self.assertEqual(filtrados[0]["acao"], "editar")


if __name__ == "__main__":
    unittest.main()
