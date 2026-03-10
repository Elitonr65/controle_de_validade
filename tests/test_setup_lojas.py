import os
import unittest

import core.appdata as appdata
import core.setup as setup
import core.lojas as lojas
import core.users as users

from tests.test_support import AppSandbox


class TestSetupLojas(unittest.TestCase):
    def test_primeiro_acesso_cria_admin_e_matriz(self):
        with AppSandbox() as sb:
            primeiro = setup.verificar_primeiro_acesso()
            self.assertTrue(primeiro)
            self.assertTrue(os.path.exists(sb.usuarios_path))

            loja_padrao = appdata.get_loja_padrao()

            with open(sb.usuarios_path, encoding="utf-8") as f:
                conteudo = f.read()
            self.assertIn(f"admin;admin123;admin;1;{loja_padrao}", conteudo)

            lojas_existentes = lojas.listar_lojas()
            self.assertIn(loja_padrao, lojas_existentes)
            self.assertTrue(os.path.exists(lojas.arquivo_produtos(loja_padrao)))
            self.assertTrue(os.path.exists(lojas.arquivo_produtos_mestre(loja_padrao)))
            self.assertTrue(os.path.exists(lojas.arquivo_movimentacoes(loja_padrao)))
            self.assertTrue(os.path.exists(lojas.arquivo_perdas(loja_padrao)))
            self.assertTrue(os.path.exists(lojas.arquivo_auditoria(loja_padrao)))
            self.assertTrue(os.path.exists(lojas.arquivo_penalidades(loja_padrao)))

    def test_segundo_acesso_nao_recria(self):
        with AppSandbox():
            self.assertTrue(setup.verificar_primeiro_acesso())
            self.assertFalse(setup.verificar_primeiro_acesso())

    def test_criar_e_excluir_loja(self):
        with AppSandbox():
            setup.verificar_primeiro_acesso()
            self.assertTrue(lojas.criar_loja("Loja 1"))
            self.assertIn("Loja_1", lojas.listar_lojas())
            self.assertFalse(lojas.criar_loja("Loja 1"))
            self.assertTrue(lojas.excluir_loja("Loja 1"))
            self.assertNotIn("Loja_1", lojas.listar_lojas())
            self.assertFalse(lojas.excluir_loja("Loja 1"))

    def test_criar_loja_com_dados_cadastra_metadados(self):
        with AppSandbox():
            setup.verificar_primeiro_acesso()
            ok = lojas.criar_loja(
                "Loja Centro",
                endereco="Rua A, 100",
                cidade="Sao Paulo",
                telefone="(11)99999-0000",
                cnpj="12.345.678/0001-90",
            )
            self.assertTrue(ok)
            self.assertTrue(os.path.exists(lojas.arquivo_perdas("Loja Centro")))
            self.assertTrue(os.path.exists(lojas.arquivo_auditoria("Loja Centro")))
            self.assertTrue(os.path.exists(lojas.arquivo_penalidades("Loja Centro")))
            self.assertTrue(os.path.exists(lojas.arquivo_produtos_mestre("Loja Centro")))
            self.assertTrue(os.path.exists(lojas.arquivo_movimentacoes("Loja Centro")))

            dados = {d["nome"]: d for d in lojas.listar_lojas_detalhes()}
            self.assertIn("Loja_Centro", dados)
            self.assertEqual(dados["Loja_Centro"]["endereco"], "Rua A, 100")
            self.assertEqual(dados["Loja_Centro"]["cidade"], "Sao Paulo")
            self.assertEqual(dados["Loja_Centro"]["telefone"], "(11)99999-0000")
            self.assertEqual(dados["Loja_Centro"]["cnpj"], "12.345.678/0001-90")

            self.assertTrue(lojas.excluir_loja("Loja Centro"))
            dados_apos = {d["nome"]: d for d in lojas.listar_lojas_detalhes()}
            self.assertNotIn("Loja_Centro", dados_apos)

    def test_editar_loja_atualiza_dados_e_renomeia(self):
        with AppSandbox():
            setup.verificar_primeiro_acesso()
            self.assertTrue(
                lojas.criar_loja(
                    "Loja 1",
                    endereco="Rua Antiga",
                    cidade="Cidade A",
                    telefone="1111-1111",
                    cnpj="00.000.000/0001-00",
                )
            )
            self.assertTrue(users.criar_usuario("u1", "123", "user", "Loja_1"))

            ok = lojas.editar_loja(
                "Loja 1",
                nome_novo="Loja Central",
                endereco="Rua Nova, 55",
                cidade="Cidade B",
                telefone="(11)99999-1111",
                cnpj="12.345.678/0001-99",
            )
            self.assertTrue(ok)
            self.assertIn("Loja_Central", lojas.listar_lojas())
            self.assertNotIn("Loja_1", lojas.listar_lojas())

            dados = {d["nome"]: d for d in lojas.listar_lojas_detalhes()}
            self.assertEqual(dados["Loja_Central"]["endereco"], "Rua Nova, 55")
            self.assertEqual(dados["Loja_Central"]["cidade"], "Cidade B")
            self.assertEqual(dados["Loja_Central"]["telefone"], "(11)99999-1111")
            self.assertEqual(dados["Loja_Central"]["cnpj"], "12.345.678/0001-99")

            usuarios = {u["user"]: u for u in users.listar_usuarios()}
            self.assertEqual(usuarios["u1"]["loja"], "Loja_Central")

    def test_editar_loja_nao_renomeia_matriz(self):
        with AppSandbox():
            setup.verificar_primeiro_acesso()
            loja_padrao = appdata.get_loja_padrao()
            ok = lojas.editar_loja(loja_padrao, nome_novo="Matriz Nova")
            self.assertTrue(ok)

            loja_nova = "Matriz_Nova"
            self.assertIn(loja_nova, lojas.listar_lojas())
            self.assertNotIn(loja_padrao, lojas.listar_lojas())
            self.assertEqual(appdata.get_loja_padrao(), loja_nova)

            usuarios = {u["user"]: u for u in users.listar_usuarios()}
            self.assertEqual(usuarios["admin"]["loja"], loja_nova)


if __name__ == "__main__":
    unittest.main()
