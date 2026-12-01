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


if __name__ == "__main__":
    unittest.main()
