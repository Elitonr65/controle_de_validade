import csv
import unittest
from datetime import date, timedelta

import core.dashboard as dashboard
import core.lojas as lojas
import core.monitor as monitor
import core.produtos as produtos
import core.perdas as perdas
import core.auditoria as auditoria
import core.session as session
import core.setup as setup

from tests.test_support import AppSandbox


class FakeTabela:
    def __init__(self):
        self.rows = []

    def get_children(self):
        return list(range(len(self.rows)))

    def delete(self, *_):
        self.rows = []

    def insert(self, *_args, values=None, **_kwargs):
        self.rows.append(values)


class TestProdutosDashboardMonitor(unittest.TestCase):
    def setUp(self):
        self.sb = AppSandbox()
        self.sb.__enter__()
        setup.verificar_primeiro_acesso()
        lojas.criar_loja("Loja_1")

    def tearDown(self):
        self.sb.__exit__(None, None, None)

    def _forcar_validade_csv(self, loja, codigo, nova_validade):
        path = lojas.arquivo_produtos(loja)
        rows = []
        achou = False

        with open(path, encoding="utf-8") as f:
            for row in csv.reader(f):
                if row and row[0] == codigo:
                    achou = True
                    while len(row) < 6:
                        row.append("")
                    row[5] = str(nova_validade)
                rows.append(row)

        if not achou:
            raise AssertionError(f"Produto {codigo} nao encontrado em {path}")

        with open(path, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows(rows)

    def _add_produtos_base(self):
        hoje = date.today()
        vencido = (hoje - timedelta(days=2)).strftime("%d/%m/%Y")
        alerta = (hoje + timedelta(days=5)).strftime("%d/%m/%Y")
        ok = (hoje + timedelta(days=60)).strftime("%d/%m/%Y")
        chegada = hoje.strftime("%d/%m/%Y")
        validade_ok_para_salvar = (hoje + timedelta(days=1)).strftime("%d/%m/%Y")

        session.set_loja("Matriz")
        produtos.salvar_produto(["A1", "Prod A", "111", "1", chegada, validade_ok_para_salvar, "F1"])
        self._forcar_validade_csv("Matriz", "A1", vencido)
        produtos.salvar_produto(["A2", "Prod B", "222", "2", chegada, alerta, "F1"])
        produtos.salvar_produto(["A3", "Prod C", "333", "3", chegada, ok, "F2"])

        session.set_loja("Loja_1")
        produtos.salvar_produto(["B1", "Prod D", "444", "4", chegada, validade_ok_para_salvar, "F3"])
        self._forcar_validade_csv("Loja_1", "B1", vencido)

    def _add_produtos_faixas(self):
        hoje = date.today()
        chegada = hoje.strftime("%d/%m/%Y")
        validade_ok_para_salvar = (hoje + timedelta(days=1)).strftime("%d/%m/%Y")

        session.set_loja("Matriz")
        produtos.salvar_produto(["F1", "Prod Venc", "L1", "1", chegada, validade_ok_para_salvar, "Matriz"])
        self._forcar_validade_csv("Matriz", "F1", (hoje - timedelta(days=1)).strftime("%d/%m/%Y"))
        produtos.salvar_produto(["F2", "Prod 7", "L2", "1", chegada, (hoje + timedelta(days=3)).strftime("%d/%m/%Y"), "Matriz"])
        produtos.salvar_produto(["F3", "Prod 15", "L3", "1", chegada, (hoje + timedelta(days=12)).strftime("%d/%m/%Y"), "Matriz"])
        produtos.salvar_produto(["F4", "Prod 30", "L4", "1", chegada, (hoje + timedelta(days=25)).strftime("%d/%m/%Y"), "Matriz"])
        produtos.salvar_produto(["F5", "Prod OK", "L5", "1", chegada, (hoje + timedelta(days=50)).strftime("%d/%m/%Y"), "Matriz"])

    def test_listar_produtos_status(self):
        self._add_produtos_base()

        session.set_loja("Matriz")
        itens = produtos.listar_produtos()
        status = {p["codigo"]: p["status"] for p in itens}
        self.assertEqual(status["A1"], "vencido")
        self.assertEqual(status["A2"], "alerta")
        self.assertEqual(status["A3"], "ok")

    def test_dashboard_matriz_e_geral(self):
        self._add_produtos_base()
        self.assertEqual(dashboard.calcular_dashboard("Matriz"), (3, 1, 1))
        self.assertEqual(dashboard.calcular_dashboard("GERAL"), (4, 2, 1))

    def test_monitor_status_lojas(self):
        self._add_produtos_base()
        dados = {d["loja"]: d for d in monitor.status_lojas()}
        self.assertIn("Matriz", dados)
        self.assertIn("Loja_1", dados)
        self.assertEqual(dados["Matriz"]["total"], 3)
        self.assertEqual(dados["Loja_1"]["total"], 1)

    def test_carregar_produtos_com_filtro(self):
        self._add_produtos_base()
        session.set_loja("Matriz")

        tabela = FakeTabela()
        produtos.carregar_produtos(tabela, filtro="prod b")
        self.assertEqual(len(tabela.rows), 1)
        self.assertEqual(tabela.rows[0][0], "A2")

    def test_carregar_produtos_traz_foto_na_coluna_oculta(self):
        hoje = date.today()
        session.set_loja("Matriz")
        produtos.salvar_produto(
            {
                "codigo": "A-FOTO",
                "barras": "7894561239870",
                "descricao": "Leite Longa Vida",
                "lote": "LT1234",
                "qtd": "20",
                "chegada": hoje.strftime("%d/%m/%Y"),
                "validade": (hoje + timedelta(days=10)).strftime("%d/%m/%Y"),
                "foto": "C:/imagens/leite.jpg",
            },
            loja="Matriz",
        )

        tabela = FakeTabela()
        produtos.carregar_produtos(tabela, filtro="", loja="Matriz")

        self.assertEqual(len(tabela.rows), 1)
        self.assertEqual(tabela.rows[0][0], "A-FOTO")
        self.assertEqual(tabela.rows[0][8], "C:/imagens/leite.jpg")

    def test_excluir_produto(self):
        self._add_produtos_base()
        session.set_loja("Matriz")
        produtos.excluir_produto("A2")

        with open(lojas.arquivo_produtos("Matriz"), encoding="utf-8") as f:
            codigos = [row[0] for row in csv.reader(f) if row]
        self.assertNotIn("A2", codigos)

    def test_excluir_produto_codigo_numerico_int(self):
        session.set_loja("Matriz")
        chegada = date.today().strftime("%d/%m/%Y")
        produtos.salvar_produto(["5454565654545", "Prod Num", "111", "1", chegada, "31/12/2030", "L1"], loja="Matriz")

        ok = produtos.excluir_produto(5454565654545, loja="Matriz")
        self.assertTrue(ok)

        itens = produtos.listar_produtos("Matriz")
        self.assertEqual(len(itens), 0)

    def test_baixa_codigo_com_zero_esquerda_aceita_int(self):
        session.set_usuario("admin", "admin", "Matriz")
        session.set_loja("Matriz")

        produtos.salvar_produto(
            {
                "codigo": "000148",
                "barras": "7893216549874",
                "descricao": "Farinha de Trigo 1kg",
                "lote": "TRG20260216D",
                "qtd": "25",
                "chegada": "16/02/2026",
                "validade": "16/03/2026",
            },
            loja="Matriz",
        )

        ok, resp = produtos.baixa_produto(148, "venda", qtd_baixa=1, loja="Matriz")
        self.assertTrue(ok)
        self.assertEqual(resp["codigo"], "000148")
        self.assertEqual(resp["qtd_restante"], 24)

    def test_dashboard_detalhado_faixas(self):
        self._add_produtos_faixas()
        dados = dashboard.calcular_dashboard_detalhado("Matriz")

        self.assertEqual(dados["total"], 5)
        self.assertEqual(dados["vencidos"], 1)
        self.assertEqual(dados["ate_7"], 1)
        self.assertEqual(dados["ate_15"], 1)
        self.assertEqual(dados["ate_30"], 1)
        self.assertEqual(dados["ok"], 1)
        self.assertEqual(dados["alerta"], 3)

    def test_listar_prioridade_ordenada_por_urgencia(self):
        self._add_produtos_faixas()
        session.set_loja("Matriz")
        itens = produtos.listar_prioridade("Matriz")

        codigos = [p["codigo"] for p in itens]
        self.assertEqual(codigos[:4], ["F1", "F2", "F3", "F4"])

    def test_salvar_formato_simplificado(self):
        session.set_loja("Matriz")
        produtos.salvar_produto(["Arroz", "LT99", "12", "31/12/2030"], loja="Matriz")
        itens = produtos.listar_produtos("Matriz")

        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0]["nome"], "Arroz")
        self.assertEqual(itens[0]["lote"], "LT99")
        self.assertEqual(itens[0]["qtd"], "12")

    def test_salvar_formato_completo_com_barras_descricao(self):
        session.set_loja("Matriz")
        produtos.salvar_produto(["COD-1", "7891234567890", "Iogurte Natural", "LT-44", "8", "30/12/2030"], loja="Matriz")
        itens = produtos.listar_produtos("Matriz")

        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0]["codigo"], "COD-1")
        self.assertEqual(itens[0]["barras"], "7891234567890")
        self.assertEqual(itens[0]["descricao"], "Iogurte Natural")
        self.assertEqual(itens[0]["lote"], "LT-44")

    def test_salvar_com_chegada_explicita(self):
        session.set_loja("Matriz")
        produtos.salvar_produto(
            {
                "codigo": "C-10",
                "barras": "7890001112223",
                "descricao": "Leite Integral",
                "lote": "L-55",
                "qtd": "6",
                "chegada": "15/02/2026",
                "validade": "15/04/2026",
            },
            loja="Matriz",
        )
        itens = produtos.listar_produtos("Matriz")

        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0]["codigo"], "C-10")
        self.assertEqual(itens[0]["chegada"], "15/02/2026")
        self.assertEqual(itens[0]["validade"], "15/04/2026")

    def test_salvar_produto_com_foto_opcional(self):
        session.set_loja("Matriz")
        produtos.salvar_produto(
            {
                "codigo": "FOTO-1",
                "barras": "7890001113334",
                "descricao": "Queijo",
                "lote": "LQ-01",
                "qtd": "4",
                "chegada": "16/02/2026",
                "validade": "16/03/2026",
                "foto": "produto_queijo.jpg",
            },
            loja="Matriz",
        )

        itens = produtos.listar_produtos("Matriz")
        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0]["codigo"], "FOTO-1")
        self.assertEqual(itens[0]["foto"], "produto_queijo.jpg")

    def test_user_fica_restrito_a_propria_loja(self):
        self._add_produtos_base()
        session.set_usuario("ana", "user", "Matriz")

        total_matriz = dashboard.calcular_dashboard("Matriz")
        total_geral_para_user = dashboard.calcular_dashboard("GERAL")
        self.assertEqual(total_geral_para_user, total_matriz)

        itens_geral_para_user = produtos.listar_produtos("GERAL")
        itens_matriz = produtos.listar_produtos("Matriz")
        self.assertEqual(len(itens_geral_para_user), len(itens_matriz))

    def test_baixa_parcial_registra_perda_e_auditoria(self):
        session.set_usuario("admin", "admin", "Matriz")
        session.set_loja("Matriz")

        produtos.salvar_produto(
            {
                "codigo": "PX1",
                "barras": "7890000000001",
                "descricao": "Iogurte",
                "lote": "L1",
                "qtd": "10",
                "chegada": "10/02/2026",
                "validade": "10/04/2026",
            },
            loja="Matriz",
        )

        ok, resp = produtos.baixa_produto("PX1", "perda", qtd_baixa=3, loja="Matriz")
        self.assertTrue(ok)
        self.assertEqual(resp["qtd_restante"], 7)

        itens = produtos.listar_produtos("Matriz")
        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0]["qtd"], "7")

        itens_perda = perdas.listar_perdas("Matriz")
        self.assertEqual(len(itens_perda), 1)
        self.assertEqual(itens_perda[0]["codigo"], "PX1")
        self.assertEqual(itens_perda[0]["motivo"], "perda")
        self.assertEqual(itens_perda[0]["qtd_int"], 3)

        logs = auditoria.listar_auditoria("Matriz", limite=50)
        self.assertTrue(any(l["acao"] == "salvar" and "PX1" in l["detalhes"] for l in logs))
        self.assertTrue(any(l["acao"] == "baixa" and "PX1" in l["detalhes"] for l in logs))

    def test_baixa_venda_nao_entra_em_perdas_padrao(self):
        session.set_usuario("admin", "admin", "Matriz")
        session.set_loja("Matriz")

        produtos.salvar_produto(
            {
                "codigo": "PX2",
                "barras": "7890000000002",
                "descricao": "Leite",
                "lote": "L2",
                "qtd": "2",
                "chegada": "10/02/2026",
                "validade": "10/04/2026",
            },
            loja="Matriz",
        )

        ok, _ = produtos.baixa_produto("PX2", "venda", qtd_baixa=1, loja="Matriz")
        self.assertTrue(ok)

        perdas_sem_venda = perdas.listar_perdas("Matriz")
        self.assertFalse(any(it["motivo"] == "venda" for it in perdas_sem_venda))

        perdas_com_venda = perdas.listar_perdas("Matriz", incluir_venda=True)
        self.assertTrue(any(it["motivo"] == "venda" for it in perdas_com_venda))

if __name__ == "__main__":
    unittest.main()
