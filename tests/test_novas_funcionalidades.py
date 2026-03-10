import csv
import os
import unittest
from datetime import date, timedelta
import unicodedata

import core.alerta_diario as alerta_diario
import core.lojas as lojas
import core.metas as metas
import core.perdas as perdas
import core.produtos as produtos
import core.session as session
import core.setup as setup
from core.historico_precos import listar_historico_precos
from core.inventario import listar_contagens, registrar_contagem, resumo_inventario
from core.solicitacoes_baixa import aprovar_solicitacao, listar_solicitacoes, solicitar_baixa
from tests.test_support import AppSandbox


class TestNovasFuncionalidades(unittest.TestCase):
    def setUp(self):
        self.sb = AppSandbox()
        self.sb.__enter__()
        setup.verificar_primeiro_acesso()

    def tearDown(self):
        self.sb.__exit__(None, None, None)

    def _salvar_produto(self, codigo, dias_validade, qtd="10", valor="10.00", custo="6.00"):
        hoje = date.today()
        session.set_loja("Matriz")
        produtos.salvar_produto(
            {
                "codigo": codigo,
                "barras": f"789{codigo}",
                "descricao": f"Produto {codigo}",
                "lote": f"L-{codigo}",
                "qtd": str(qtd),
                "chegada": hoje.strftime("%d/%m/%Y"),
                "validade": (hoje + timedelta(days=dias_validade)).strftime("%d/%m/%Y"),
                "valor_unitario": valor,
                "custo_unitario": custo,
            },
            loja="Matriz",
        )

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

    @staticmethod
    def _norm(txt):
        bruto = str(txt or "").strip().lower()
        return "".join(
            ch
            for ch in unicodedata.normalize("NFD", bruto)
            if unicodedata.category(ch) != "Mn"
        )

    def test_aprovacao_baixa_por_nivel(self):
        self._salvar_produto("AP1", dias_validade=20, qtd="8")
        item = produtos.listar_produtos("Matriz")[0]

        session.set_usuario("ana", "user", "Matriz")
        ok_direto, msg = produtos.baixa_produto("AP1", "perda", qtd_baixa=2, loja="Matriz")
        self.assertFalse(ok_direto)
        self.assertIn("aprovacao", self._norm(msg))

        ok_sol, sid = solicitar_baixa(
            produto=item,
            qtd=2,
            motivo="perda",
            loja="Matriz",
            observacao="Avaria no transporte",
            foto_evidencia="evidencia.jpg",
        )
        self.assertTrue(ok_sol)
        self.assertTrue(str(sid).startswith("SB"))

        pendentes = listar_solicitacoes(loja="Matriz", status="pendente")
        self.assertEqual(len(pendentes), 1)
        self.assertEqual(str(pendentes[0]["codigo"]), "AP1")

        session.set_usuario("maria", "gerente", "Matriz")
        ok_aprov, resp_aprov = aprovar_solicitacao(sid, loja="Matriz", aprovador="maria")
        self.assertTrue(ok_aprov)
        self.assertEqual(int(resp_aprov.get("qtd_restante", 0)), 6)

    def test_bloqueio_item_vencido_para_venda(self):
        # Nao e permitido cadastrar produto ja vencido; simulamos item vencido ajustando o CSV.
        self._salvar_produto("VENC1", dias_validade=1, qtd="5")
        vencido = (date.today() - timedelta(days=1)).strftime("%d/%m/%Y")
        self._forcar_validade_csv("Matriz", "VENC1", vencido)
        session.set_usuario("admin", "admin", "Matriz")
        ok, msg = produtos.baixa_produto("VENC1", "venda", qtd_baixa=1, loja="Matriz")
        self.assertFalse(ok)
        self.assertIn("item vencido", str(msg).lower())

    def test_previsao_risco_3_7_15(self):
        self._salvar_produto("R3", dias_validade=2)
        self._salvar_produto("R7", dias_validade=7)
        self._salvar_produto("R15", dias_validade=15)
        self._salvar_produto("R20", dias_validade=20)
        resumo = produtos.previsao_risco("Matriz")

        self.assertEqual(int(resumo["ate_3"]), 1)
        self.assertEqual(int(resumo["ate_7"]), 2)
        self.assertEqual(int(resumo["ate_15"]), 3)

    def test_historico_preco_margem(self):
        self._salvar_produto("HP1", dias_validade=30, valor="12.00", custo="7.00")
        ok, _ = produtos.editar_produto(
            "HP1",
            {
                "descricao": "Produto HP1 Editado",
                "lote": "L-HP1",
                "qtd": "9",
                "chegada": date.today().strftime("%d/%m/%Y"),
                "validade": (date.today() + timedelta(days=25)).strftime("%d/%m/%Y"),
                "valor_unitario": "13.50",
                "custo_unitario": "8.00",
            },
            loja="Matriz",
        )
        self.assertTrue(ok)
        hist = listar_historico_precos(loja="Matriz", codigo="HP1", limite=20)
        self.assertGreaterEqual(len(hist), 2)
        self.assertGreater(float(hist[0]["margem_pct"]), 0.0)

    def test_inventario_rotativo_divergencia(self):
        self._salvar_produto("INV1", dias_validade=12, qtd="10")
        item = produtos.listar_produtos("Matriz")[0]

        ok, resp = registrar_contagem(item, qtd_contada=8, loja="Matriz", usuario="admin", observacao="Contagem cega")
        self.assertTrue(ok)
        self.assertEqual(int(resp["divergencia"]), -2)
        self.assertEqual(resp["status"], "DIVERGENCIA")

        itens = listar_contagens(loja="Matriz")
        self.assertEqual(len(itens), 1)
        self.assertEqual(str(itens[0]["status"]), "DIVERGENCIA")

        resumo = resumo_inventario(loja="Matriz")
        self.assertEqual(int(resumo["divergentes"]), 1)

    def test_alerta_diario_automatico(self):
        self._salvar_produto("AD1", dias_validade=2)
        self._salvar_produto("AD2", dias_validade=11)
        path = alerta_diario.gerar_resumo_diario_auto(loja="Matriz")

        self.assertTrue(bool(path))
        self.assertTrue(os.path.exists(path))
        with open(path, encoding="utf-8") as f:
            html = f.read()
        html_norm = self._norm(html)
        self.assertIn("resumo diario de risco e validade", html_norm)
        self.assertIn("ate 3 dias", html_norm)

    def test_metas_perda_semaforo(self):
        self._salvar_produto("META1", dias_validade=30, qtd="20", valor="10.00", custo="7.00")
        session.set_usuario("admin", "admin", "Matriz")
        produto = produtos.listar_produtos("Matriz")[0]

        perdas.registrar_baixa(
            produto=produto,
            qtd=5,
            motivo="perda",
            loja="Matriz",
            usuario="admin",
            observacao="Teste meta",
            foto_evidencia="",
            valor_unitario="10.00",
        )

        mes = date.today().strftime("%Y-%m")
        ok, _ = metas.definir_meta("Matriz", 20.0, mes=mes)
        self.assertTrue(ok)

        itens = metas.resumo_meta_lojas(mes=mes)
        matriz = [i for i in itens if str(i.get("loja")) == "Matriz"][0]
        self.assertGreater(float(matriz.get("realizado", 0.0)), 0.0)

        txt, chave = metas.classificar_meta(matriz.get("percentual"), matriz.get("meta"))
        self.assertIn(chave, ("ok", "atencao", "critico", "sem_meta"))
        self.assertTrue(bool(txt))

    def test_cadastro_mestre_sem_quantidade(self):
        session.set_loja("Matriz")
        ok, codigo = produtos.salvar_produto_mestre(
            {
                "codigo": "MST1",
                "barras": "7899990001112",
                "descricao": "Cadastro Mestre Sem Lote",
                "marca": "Marca X",
            },
            loja="Matriz",
        )
        self.assertTrue(ok)
        self.assertEqual(str(codigo), "MST1")

        mestres = produtos.listar_produtos_mestre("Matriz")
        self.assertTrue(any(m.get("codigo") == "MST1" for m in mestres))

    def test_entrada_mesmo_lote_agrega_quantidade(self):
        hoje = date.today()
        session.set_loja("Matriz")

        produtos.salvar_produto(
            {
                "codigo": "AG1",
                "barras": "789AG1",
                "descricao": "Produto AG1",
                "lote": "L1",
                "qtd": "2",
                "chegada": hoje.strftime("%d/%m/%Y"),
                "validade": (hoje + timedelta(days=20)).strftime("%d/%m/%Y"),
            },
            loja="Matriz",
        )
        produtos.salvar_produto(
            {
                "codigo": "AG1",
                "barras": "789AG1",
                "descricao": "Produto AG1",
                "lote": "L1",
                "qtd": "3",
                "chegada": hoje.strftime("%d/%m/%Y"),
                "validade": (hoje + timedelta(days=20)).strftime("%d/%m/%Y"),
            },
            loja="Matriz",
        )

        itens = [i for i in produtos.listar_produtos("Matriz") if i.get("codigo") == "AG1"]
        self.assertEqual(len(itens), 1)
        self.assertEqual(str(itens[0].get("qtd")), "5")

    def test_baixa_fefo_e_movimentacoes(self):
        hoje = date.today()
        session.set_loja("Matriz")
        session.set_usuario("admin", "admin", "Matriz")

        produtos.salvar_produto(
            {
                "codigo": "FEFO1",
                "barras": "789FEFO1",
                "descricao": "Produto FEFO",
                "lote": "L-A",
                "qtd": "3",
                "chegada": hoje.strftime("%d/%m/%Y"),
                "validade": (hoje + timedelta(days=5)).strftime("%d/%m/%Y"),
            },
            loja="Matriz",
        )
        produtos.salvar_produto(
            {
                "codigo": "FEFO1",
                "barras": "789FEFO1",
                "descricao": "Produto FEFO",
                "lote": "L-B",
                "qtd": "3",
                "chegada": hoje.strftime("%d/%m/%Y"),
                "validade": (hoje + timedelta(days=20)).strftime("%d/%m/%Y"),
            },
            loja="Matriz",
        )

        ok_bx, resp = produtos.baixa_produto("FEFO1", "venda", qtd_baixa=4, loja="Matriz")
        self.assertTrue(ok_bx)
        self.assertEqual(int(resp.get("qtd_restante", 0)), 2)

        consumos = list(resp.get("consumos") or [])
        self.assertEqual(len(consumos), 2)
        self.assertEqual(str(consumos[0].get("lote")), "L-A")
        self.assertEqual(int(consumos[0].get("qtd_consumida", 0)), 3)
        self.assertEqual(str(consumos[1].get("lote")), "L-B")
        self.assertEqual(int(consumos[1].get("qtd_consumida", 0)), 1)

        movs = produtos.listar_movimentacoes(loja="Matriz", codigo="FEFO1", limite=20)
        self.assertTrue(any(str(m.get("tipo")) == "entrada" for m in movs))
        self.assertTrue(any(str(m.get("tipo")) == "venda" for m in movs))


if __name__ == "__main__":
    unittest.main()
