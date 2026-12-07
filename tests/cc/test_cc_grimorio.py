"""Testes do endpoint de catálogo de magias e da UI do Grimório Interativo em Castles & Crusades."""

from __future__ import annotations

import unittest

from app import app


class TestCCGrimorioInterativo(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def test_api_magias_catalogo_completo(self) -> None:
        """GET /api/cc/magias sem filtros deve retornar todos os 378 feitiços do Livro do Jogador."""
        resp = self.client.get("/api/cc/magias")
        self.assertEqual(resp.status_code, 200)
        dados = resp.get_json()
        self.assertEqual(dados["total"], 378)
        self.assertEqual(len(dados["magias"]), 378)

        amostra = dados["magias"][0]
        for campo in ("id", "nome", "descricao", "componentes", "classes_niveis"):
            self.assertIn(campo, amostra)

    def test_api_magias_filtros_classe_circulo_e_busca(self) -> None:
        """GET /api/cc/magias deve filtrar corretamente por classe, círculo e busca textual."""
        r_mago_1 = self.client.get("/api/cc/magias?classe=mago&circulo=1")
        self.assertEqual(r_mago_1.status_code, 200)
        d_mago_1 = r_mago_1.get_json()
        self.assertGreater(d_mago_1["total"], 10)
        for m in d_mago_1["magias"]:
            self.assertEqual(m["classes_niveis"].get("mago"), 1)

        r_clerigo_0 = self.client.get("/api/cc/magias?classe=clerigo&circulo=0")
        self.assertEqual(r_clerigo_0.status_code, 200)
        d_clerigo_0 = r_clerigo_0.get_json()
        self.assertGreater(d_clerigo_0["total"], 5)
        for m in d_clerigo_0["magias"]:
            self.assertEqual(m["classes_niveis"].get("clerigo"), 0)

        r_busca = self.client.get("/api/cc/magias?q=Aben%C3%A7oar%20a%20%C3%81gua")
        self.assertEqual(r_busca.status_code, 200)
        d_busca = r_busca.get_json()
        self.assertGreaterEqual(d_busca["total"], 1)
        self.assertTrue(any(m["id"] == "abencoar_a_agua" for m in d_busca["magias"]))

        r_err = self.client.get("/api/cc/magias?circulo=abc")
        self.assertEqual(r_err.status_code, 400)

    def test_rota_cc_expoe_modal_grimorio_e_script(self) -> None:
        """GET /cc deve incluir o modal do Grimório Interativo, botões de acesso e grimorio.js."""
        resp = self.client.get("/cc")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn('id="cc-modal-grimorio"', html)
        self.assertIn('id="btn-cc-abrir-grimorio-topo"', html)
        self.assertIn('id="btn-cc-abrir-grimorio-etapa5"', html)
        self.assertIn('id="cc-grimorio-slots-barra"', html)
        self.assertIn("grimorio.js", html)

    def test_paridade_canonica_ids_listas_e_grimorio(self) -> None:
        """Todos os IDs em /api/cc/opcoes (listas_magias) existem literalmente no catálogo /api/cc/magias."""
        from motor.motor_cc import gerar_ficha_cc

        opcoes = self.client.get("/api/cc/opcoes").get_json()
        catalogo = self.client.get("/api/cc/magias").get_json()
        ids_catalogo = {m["id"] for m in catalogo["magias"]}

        divergencias: list[tuple[str, str, str]] = []
        for cls_id, circs in (opcoes.get("listas_magias") or {}).items():
            for circ, lst in (circs or {}).items():
                for ent in (lst or []):
                    if ent["id"] not in ids_catalogo:
                        divergencias.append((cls_id, circ, ent["id"]))
        self.assertEqual(divergencias, [])

        # Seleção via IDs canônicos do Grimório (ex-divergentes) gera sem avisos e com descrição completa
        f_ilus = gerar_ficha_cc(
            {
                "nome": "Vesper",
                "raca_id": "humano",
                "classe_id": "ilusionista",
                "nivel": 1,
                "modo_feiticos": "manual",
                "feiticos_escolhidos": {
                    "0": ["marca_de_dragao"],
                    "1": ["armadura_de_dragao"],
                },
                "seed": 15,
            }
        )
        self.assertEqual(f_ilus["avisos"], [])
        self.assertEqual([f["id"] for f in f_ilus["magias"]["feiticos_por_circulo"]["0"]], ["marca_de_dragao"])
        self.assertEqual([f["id"] for f in f_ilus["magias"]["feiticos_por_circulo"]["1"]], ["armadura_de_dragao"])
        self.assertTrue(f_ilus["magias"]["feiticos_por_circulo"]["0"][0]["descricao"])

        # Retrocompatibilidade com slugs legados
        f_legado = gerar_ficha_cc(
            {
                "nome": "Anselmo",
                "raca_id": "humano",
                "classe_id": "clerigo",
                "nivel": 1,
                "modo_feiticos": "manual",
                "feiticos_escolhidos": {
                    "1": ["abencoar_agua"],
                },
                "seed": 16,
            }
        )
        self.assertEqual(f_legado["avisos"], [])
        self.assertEqual([f["id"] for f in f_legado["magias"]["feiticos_por_circulo"]["1"]], ["abencoar_a_agua"])


if __name__ == "__main__":
    unittest.main()
