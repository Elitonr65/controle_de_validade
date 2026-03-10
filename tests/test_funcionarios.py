import unittest

import core.funcionarios as funcionarios
import core.lojas as lojas
import core.session as session
import core.setup as setup

from tests.test_support import AppSandbox


class TestFuncionarios(unittest.TestCase):
    def setUp(self):
        self.sb = AppSandbox()
        self.sb.__enter__()
        setup.verificar_primeiro_acesso()
        lojas.criar_loja("Loja_1")

    def tearDown(self):
        self.sb.__exit__(None, None, None)

    def test_salvar_listar_por_loja(self):
        ok, fid = funcionarios.salvar_funcionario(
            {
                "nome": "Ana Silva",
                "cargo": "Estoquista",
                "telefone": "(11)99999-0001",
                "cpf": "111.111.111-11",
                "admissao": "01/02/2026",
                "status": "Ativo",
                "foto": "ana.jpg",
            },
            loja="Matriz",
        )
        self.assertTrue(ok)
        self.assertTrue(fid.startswith("F"))

        lista_matriz = funcionarios.listar_funcionarios("Matriz")
        self.assertEqual(len(lista_matriz), 1)
        self.assertEqual(lista_matriz[0]["nome"], "Ana Silva")
        self.assertEqual(lista_matriz[0]["cargo"], "Estoquista")

        lista_loja_1 = funcionarios.listar_funcionarios("Loja_1")
        self.assertEqual(len(lista_loja_1), 0)

    def test_cpf_duplicado_mesma_loja_bloqueia(self):
        ok, _ = funcionarios.salvar_funcionario(
            {"nome": "Ana", "cargo": "Operadora", "cpf": "222", "admissao": "01/02/2026", "foto": "ana.jpg"},
            loja="Matriz",
        )
        self.assertTrue(ok)

        ok2, msg = funcionarios.salvar_funcionario(
            {"nome": "Bia", "cargo": "Caixa", "cpf": "222", "admissao": "01/02/2026", "foto": "bia.jpg"},
            loja="Matriz",
        )
        self.assertFalse(ok2)
        self.assertIn("CPF", msg)

    def test_foto_obrigatoria_no_cadastro(self):
        ok, msg = funcionarios.salvar_funcionario(
            {"nome": "Ana", "cargo": "Operadora", "cpf": "000", "admissao": "01/02/2026"},
            loja="Matriz",
        )
        self.assertFalse(ok)
        self.assertIn("Foto", msg)

    def test_cpf_igual_em_lojas_diferentes_permite(self):
        ok1, _ = funcionarios.salvar_funcionario(
            {"nome": "Ana", "cargo": "Operadora", "cpf": "333", "admissao": "01/02/2026", "foto": "ana.jpg"},
            loja="Matriz",
        )
        ok2, _ = funcionarios.salvar_funcionario(
            {"nome": "Bia", "cargo": "Caixa", "cpf": "333", "admissao": "01/02/2026", "foto": "bia.jpg"},
            loja="Loja_1",
        )
        self.assertTrue(ok1)
        self.assertTrue(ok2)

    def test_editar_e_excluir(self):
        ok, fid = funcionarios.salvar_funcionario(
            {"nome": "Carlos", "cargo": "Supervisor", "cpf": "444", "admissao": "01/02/2026", "foto": "carlos.jpg"},
            loja="Matriz",
        )
        self.assertTrue(ok)

        ok_ed, _ = funcionarios.editar_funcionario(
            fid,
            {
                "nome": "Carlos Souza",
                "cargo": "Gerente",
                "telefone": "(11)98888-1234",
                "cpf": "444",
                "admissao": "05/02/2026",
                "status": "Inativo",
                "foto": "carlos_novo.jpg",
            },
            loja="Matriz",
        )
        self.assertTrue(ok_ed)

        lista = funcionarios.listar_funcionarios("Matriz")
        self.assertEqual(lista[0]["nome"], "Carlos Souza")
        self.assertEqual(lista[0]["status"], "Inativo")

        self.assertTrue(funcionarios.excluir_funcionario(fid, loja="Matriz"))
        self.assertEqual(len(funcionarios.listar_funcionarios("Matriz")), 0)

    def test_usa_loja_da_sessao_quando_nao_informa(self):
        session.set_usuario("admin", "admin", "Loja_1")
        ok, _ = funcionarios.salvar_funcionario(
            {"nome": "Leo", "cargo": "Auxiliar", "admissao": "01/02/2026", "foto": "leo.jpg"},
        )
        self.assertTrue(ok)
        self.assertEqual(len(funcionarios.listar_funcionarios("Loja_1")), 1)

    def test_transferir_funcionario_para_outra_loja(self):
        ok, fid = funcionarios.salvar_funcionario(
            {"nome": "Gabriela", "cargo": "Gerente", "cpf": "999", "admissao": "01/02/2026", "foto": "gabriela.jpg"},
            loja="Matriz",
        )
        self.assertTrue(ok)

        ok_t, _ = funcionarios.transferir_funcionario(fid, "Matriz", "Loja_1")
        self.assertTrue(ok_t)

        lista_origem = funcionarios.listar_funcionarios("Matriz")
        lista_destino = funcionarios.listar_funcionarios("Loja_1")

        self.assertEqual(len(lista_origem), 0)
        self.assertEqual(len(lista_destino), 1)
        self.assertEqual(lista_destino[0]["id"], fid)
        self.assertEqual(lista_destino[0]["loja"], "Loja_1")

    def test_transferir_funcionario_bloqueia_cpf_duplicado_no_destino(self):
        ok_1, fid_1 = funcionarios.salvar_funcionario(
            {"nome": "Aline", "cargo": "Gerente", "cpf": "123", "admissao": "01/02/2026", "foto": "aline.jpg"},
            loja="Matriz",
        )
        ok_2, _ = funcionarios.salvar_funcionario(
            {"nome": "Bia", "cargo": "Caixa", "cpf": "123", "admissao": "02/02/2026", "foto": "bia.jpg"},
            loja="Loja_1",
        )
        self.assertTrue(ok_1)
        self.assertTrue(ok_2)

        ok_t, msg = funcionarios.transferir_funcionario(fid_1, "Matriz", "Loja_1")
        self.assertFalse(ok_t)
        self.assertIn("CPF", msg)

    def test_listar_funcionarios_geral(self):
        ok_a, _ = funcionarios.salvar_funcionario(
            {"nome": "Ana", "cargo": "Operadora", "cpf": "100", "admissao": "01/02/2026", "foto": "ana.jpg"},
            loja="Matriz",
        )
        ok_b, _ = funcionarios.salvar_funcionario(
            {"nome": "Bruno", "cargo": "Caixa", "cpf": "200", "admissao": "01/02/2026", "foto": "bruno.jpg"},
            loja="Loja_1",
        )

        self.assertTrue(ok_a)
        self.assertTrue(ok_b)

        geral = funcionarios.listar_funcionarios_geral()
        self.assertEqual(len(geral), 2)
        lojas_ids = {(f["loja"], f["nome"]) for f in geral}
        self.assertIn(("Matriz", "Ana"), lojas_ids)
        self.assertIn(("Loja_1", "Bruno"), lojas_ids)


if __name__ == "__main__":
    unittest.main()
