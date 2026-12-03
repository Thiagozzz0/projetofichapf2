"""Testes unitários e de integração da Lojinha Interativa com Dinheiro Inicial em Castles & Crusades."""

from __future__ import annotations

import unittest

from app import app
from motor.motor_cc import gerar_ficha_cc, rolar_ouro_inicial_combinado


class TestCCLojaDinheiroInicial(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def test_rolar_ouro_classe_unica_modos(self) -> None:
        """Valida POST /api/cc/rolar-ouro para Classe Única nos modos rolar, media e maximo."""
        # Combatente: 3d8x10 (min 30, max 240)
        r_rol = self.client.post("/api/cc/rolar-ouro", json={"classe_id": "combatente", "modo": "rolar", "seed": 42})
        self.assertEqual(r_rol.status_code, 200)
        d_rol = r_rol.get_json()
        self.assertEqual(d_rol["rolagem_oficial"], "3d8x10")
        self.assertEqual(len(d_rol["dados"]), 3)
        self.assertTrue(all(1 <= x <= 8 for x in d_rol["dados"]))
        self.assertEqual(d_rol["inicial_po"], sum(d_rol["dados"]) * 10)
        self.assertEqual(d_rol["moedas"]["ouro"], int(d_rol["inicial_po"]))

        r_med = self.client.post("/api/cc/rolar-ouro", json={"classe_id": "combatente", "modo": "media"})
        self.assertEqual(r_med.status_code, 200)
        self.assertEqual(r_med.get_json()["inicial_po"], 135.0)

        r_max = self.client.post("/api/cc/rolar-ouro", json={"classe_id": "mago", "modo": "maximo"})
        self.assertEqual(r_max.status_code, 200)
        self.assertEqual(r_max.get_json()["inicial_po"], 100.0)  # Mago 1d10x10

        # Erros 400
        self.assertEqual(self.client.post("/api/cc/rolar-ouro", json={"classe_id": ""}).status_code, 400)
        self.assertEqual(self.client.post("/api/cc/rolar-ouro", json={"classe_id": "inexistente"}).status_code, 400)

    def test_rolar_ouro_multiclasse_soma_dividida(self) -> None:
        """Em Multiclasse, rola ouro de cada classe, soma e divide por 2 ou 3 com detalhes por classe."""
        res = rolar_ouro_inicial_combinado(
            modo_classe="multiclasse",
            classes_ids=["combatente", "mago"],
            modo="rolar",
            seed=10,
        )
        self.assertEqual(res["modo_classe"], "multiclasse")
        self.assertEqual(len(res["detalhes_classes"]), 2)
        media_esp = round(sum(d["inicial_po"] for d in res["detalhes_classes"]) / 2.0, 2)
        self.assertAlmostEqual(res["inicial_po"], media_esp, places=2)

        r_3 = self.client.post(
            "/api/cc/rolar-ouro",
            json={
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["clerigo", "trapaceiro"],
                "modo": "media",
            },
        )
        self.assertEqual(r_3.status_code, 200)
        self.assertEqual(len(r_3.get_json()["detalhes_classes"]), 3)

    def test_compra_loja_deducao_moedas_e_orcamento_excedido(self) -> None:
        """Gerar ficha preservando ouro rolado deduz corretamente em po/pp/pc e alerta quando excede o saldo."""
        r_ouro = rolar_ouro_inicial_combinado("simples", ["mago"], modo="rolar", seed=7)
        ouro_po = r_ouro["inicial_po"]

        # Compra Adaga (2 po) + Mochila (2 po) -> saldo exato descontando 4 po
        ficha_ok = gerar_ficha_cc(
            {
                "nome": "Vael",
                "raca_id": "elfo",
                "classe_id": "mago",
                "nivel": 1,
                "atributos_base": {"forca": 9, "destreza": 14, "constituicao": 12, "inteligencia": 16, "sabedoria": 11, "carisma": 10},
                "armas_ids": ["adaga"],
                "itens_ids": ["mochila"],
                "ouro_manual_po": ouro_po,
                "auto_completar_feiticos": True,
                "seed": 7,
            }
        )
        eq = ficha_ok["equipamentos"]
        self.assertEqual(eq["ouro_inicial"]["inicial_po"], ouro_po)
        self.assertEqual(eq["custo_total_po"], 4.0)
        self.assertEqual(eq["moedas_restantes"]["ouro"], int(ouro_po - 4))
        self.assertEqual(eq["avisos"], [])

        # Item caro (Peitoral de Aço 300 po) excede ouro inicial e gera aviso
        ficha_neg = gerar_ficha_cc(
            {
                "nome": "Vael",
                "raca_id": "elfo",
                "classe_id": "combatente",
                "nivel": 1,
                "atributos_base": {"forca": 15, "destreza": 12, "constituicao": 14, "inteligencia": 10, "sabedoria": 10, "carisma": 10},
                "armadura_id": "peitoral_de_aco",
                "ouro_manual_po": 50,
                "seed": 8,
            }
        )
        self.assertLess(ficha_neg["equipamentos"]["moedas_restantes"]["total_pc"], 0)
        self.assertTrue(any("excede o ouro inicial" in a for a in ficha_neg["avisos"]))

    def test_ui_lojinha_elementos_e_scripts(self) -> None:
        """Verifica controles da Lojinha Interativa em /cc e JS de equipamentos."""
        with self.client.get("/cc") as r_html:
            html = r_html.get_data(as_text=True)
        for token in (
            'id="btn-cc-rolar-ouro"',
            'id="btn-cc-limpar-compras"',
            'id="cc-ouro-rolagem-info"',
            'id="cc-loja-categorias"',
            'id="cc-loja-apenas-saldo"',
            'id="cc-equip-resumo-ao-vivo"',
        ):
            self.assertIn(token, html)

        with self.client.get("/static/js/cc/equipamentos.js") as r_js:
            js_eq = r_js.get_data(as_text=True)
        self.assertIn("/api/cc/rolar-ouro", js_eq)
        self.assertIn("rolarOuroInicialLoja", js_eq)
        self.assertIn("limparComprasLoja", js_eq)
        self.assertIn("Saldo Restante", js_eq)


if __name__ == "__main__":
    unittest.main()
