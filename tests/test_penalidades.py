import builtins
import unittest
import unicodedata
from contextlib import contextmanager

import core.funcionarios as funcionarios
import core.lojas as lojas
import core.penalidades as penalidades
import core.session as session
import core.setup as setup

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


class TestPenalidades(unittest.TestCase):
    def setUp(self):
        self.sb = AppSandbox()
        self.sb.__enter__()
        setup.verificar_primeiro_acesso()
        lojas.criar_loja("Loja_1")
        session.set_usuario("admin", "admin", "Matriz")

    def tearDown(self):
        self.sb.__exit__(None, None, None)

    def _criar_funcionario(self, nome, cpf, loja):
        ok, fid = funcionarios.salvar_funcionario(
            {
                "nome": nome,
                "cargo": "Operador",
                "telefone": "11999990000",
                "cpf": cpf,
                "admissao": "01/02/2026",
                "status": "Ativo",
                "foto": f"{nome.lower()}_foto.jpg",
            },
            loja=loja,
        )
        self.assertTrue(ok)
        return fid

    def test_salvar_advertencia(self):
        fid = self._criar_funcionario("Ana", "111", "Matriz")
        ok, pid = penalidades.salvar_penalidade(
            {
                "funcionario_id": fid,
                "funcionario_nome": "Ana",
                "funcionario_cargo": "Operador",
                "funcionario_cpf": "111",
                "funcionario_telefone": "11999990000",
                "tipo": "advertencia",
                "motivo": "Atrasos recorrentes",
                "gerente_responsavel": "gerente_matriz",
            },
            loja="Matriz",
        )
        self.assertTrue(ok)
        self.assertTrue(pid.startswith("P"))

        itens = penalidades.listar_penalidades("Matriz")
        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0]["tipo"], "advertencia")
        self.assertEqual(itens[0]["dias_suspensao"], "0")

    def test_salvar_suspensao_calcula_dias(self):
        fid = self._criar_funcionario("Bia", "222", "Matriz")
        ok, pid = penalidades.salvar_penalidade(
            {
                "funcionario_id": fid,
                "funcionario_nome": "Bia",
                "funcionario_cargo": "Operador",
                "funcionario_cpf": "222",
                "funcionario_telefone": "11999991111",
                "tipo": "suspensao",
                "motivo": "Descumprimento de procedimento",
                "inicio_suspensao": "10/02/2026",
                "fim_suspensao": "12/02/2026",
                "gerente_responsavel": "gerente_matriz",
                "testemunha_1": "Carlos",
                "testemunha_2": "Diana",
            },
            loja="Matriz",
        )
        self.assertTrue(ok)
        self.assertTrue(pid)

        reg = penalidades.obter_penalidade(pid, loja="Matriz")
        self.assertIsNotNone(reg)
        self.assertEqual(reg["tipo"], "suspensao")
        self.assertEqual(reg["dias_suspensao"], "3")

    def test_suspensao_periodo_invalido_bloqueia(self):
        fid = self._criar_funcionario("Caio", "333", "Matriz")
        ok, msg = penalidades.salvar_penalidade(
            {
                "funcionario_id": fid,
                "funcionario_nome": "Caio",
                "tipo": "suspensao",
                "motivo": "Falha grave",
                "inicio_suspensao": "15/02/2026",
                "fim_suspensao": "10/02/2026",
            },
            loja="Matriz",
        )
        self.assertFalse(ok)
        msg_norm = unicodedata.normalize("NFD", msg).encode("ascii", "ignore").decode().lower()
        self.assertIn("periodo", msg_norm)

    def test_listar_penalidades_geral(self):
        fid_a = self._criar_funcionario("Eva", "444", "Matriz")
        fid_b = self._criar_funcionario("Gui", "555", "Loja_1")

        ok_a, _ = penalidades.salvar_penalidade(
            {
                "funcionario_id": fid_a,
                "funcionario_nome": "Eva",
                "tipo": "advertencia",
                "motivo": "Teste A",
            },
            loja="Matriz",
        )
        ok_b, _ = penalidades.salvar_penalidade(
            {
                "funcionario_id": fid_b,
                "funcionario_nome": "Gui",
                "tipo": "advertencia",
                "motivo": "Teste B",
            },
            loja="Loja_1",
        )

        self.assertTrue(ok_a)
        self.assertTrue(ok_b)

        geral = penalidades.listar_penalidades("GERAL")
        self.assertEqual(len(geral), 2)
        lojas_set = {(p["funcionario_nome"], p["loja"]) for p in geral}
        self.assertIn(("Eva", "Matriz"), lojas_set)
        self.assertIn(("Gui", "Loja_1"), lojas_set)

    def test_pdf_penalidade_dependencia_ausente(self):
        registro = {
            "id": "P0001",
            "funcionario_id": "F1",
            "funcionario_nome": "Ana",
            "funcionario_cargo": "Operador",
            "funcionario_cpf": "111",
            "funcionario_telefone": "11999990000",
            "loja": "Matriz",
            "tipo": "advertencia",
            "motivo": "Teste",
            "data_registro": "16/02/2026 10:00",
        }

        with fail_import("reportlab.lib.pagesizes"):
            ok, msg = penalidades.gerar_pdf_penalidade(registro, destino="penalidade_test.pdf")
            self.assertFalse(ok)
            self.assertIn("reportlab", msg.lower())

    def test_nome_arquivo_penalidade_usa_nome_colaborador(self):
        nome = penalidades._nome_arquivo_penalidade(
            {
                "funcionario_nome": "Gabriela Souza",
                "tipo": "suspensao",
            }
        )
        self.assertIn("gabriela_souza", nome)
        self.assertIn("suspensao", nome)
        self.assertTrue(nome.endswith(".pdf"))

    def test_texto_formal_advertencia(self):
        texto = penalidades._texto_formal_penalidade(
            {
                "tipo": "advertencia",
                "loja": "Matriz",
                "funcionario_nome": "Ana",
                "funcionario_cpf": "111",
                "funcionario_cargo": "Operador",
                "motivo": "Atraso",
                "data_registro": "16/02/2026 10:00",
            }
        )
        self.assertGreaterEqual(len(texto), 3)
        self.assertIn("ADVERT", texto[0])
        self.assertIn("fato ocorrido", texto[0])

    def test_texto_formal_suspensao(self):
        texto = penalidades._texto_formal_penalidade(
            {
                "tipo": "suspensao",
                "loja": "Matriz",
                "funcionario_nome": "Bia",
                "funcionario_cpf": "222",
                "funcionario_cargo": "Operador",
                "motivo": "Descumprimento",
                "inicio_suspensao": "10/02/2026",
                "fim_suspensao": "12/02/2026",
                "dias_suspensao": "3",
            }
        )
        self.assertGreaterEqual(len(texto), 3)
        self.assertIn("SUSPENS", texto[0])
        self.assertIn("3 dia(s)", texto[1])


if __name__ == "__main__":
    unittest.main()
