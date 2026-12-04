"""Testes da Fase 0 (Esqueleto, Camada de Dados, Hub e Rotas) do módulo D&D 3.5."""

from __future__ import annotations

import unittest

from app import criar_app
from motor.motor_dnd35 import (
    TEMPLATE_PDF_DND35,
    carregar_atributos,
    carregar_classes,
    carregar_descricao,
    carregar_equipamentos,
    carregar_estrutura_ficha,
    carregar_magias,
    carregar_pericias,
    carregar_racas,
    carregar_talentos,
    listar_classes,
    listar_dominios,
    listar_magias,
    listar_metodos_atributos,
    listar_pericias,
    listar_racas,
    listar_talentos,
    mapa_classes,
    mapa_dominios,
    mapa_magias,
    mapa_metodos_atributos,
    mapa_pericias,
    mapa_racas,
    mapa_talentos,
    resumo_catalogo_dnd35,
)


class TestEsqueletoDnd35(unittest.TestCase):
    """Valida carregamento de dados, rotas Web/API e isolamento do Hub."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = criar_app()
        cls.client = cls.app.test_client()

    def test_carregamento_e_contagens_dados(self) -> None:
        self.assertTrue(TEMPLATE_PDF_DND35.exists())
        self.assertIn("metodos", carregar_atributos())
        self.assertIn("classes", carregar_classes())
        self.assertIn("tendencias", carregar_descricao())
        self.assertIn("armas", carregar_equipamentos())
        self.assertIn("paginas", carregar_estrutura_ficha())
        self.assertIn("magias", carregar_magias())
        self.assertIn("pericias", carregar_pericias())
        self.assertIn("racas", carregar_racas())
        self.assertIn("talentos", carregar_talentos())

        self.assertEqual(len(listar_racas()), 7)
        self.assertEqual(len(mapa_racas()), 7)
        self.assertEqual(len(listar_classes()), 11)
        self.assertEqual(len(mapa_classes()), 11)
        self.assertEqual(len(listar_pericias()), 45)
        self.assertEqual(len(mapa_pericias()), 45)
        self.assertEqual(len(listar_talentos()), 109)
        self.assertEqual(len(mapa_talentos()), 109)
        self.assertEqual(len(listar_magias()), 601)
        self.assertEqual(len(mapa_magias()), 601)
        self.assertEqual(len(listar_dominios()), 22)
        self.assertEqual(len(mapa_dominios()), 22)
        self.assertEqual(len(listar_metodos_atributos()), 9)
        self.assertEqual(len(mapa_metodos_atributos()), 9)

        resumo = resumo_catalogo_dnd35()
        self.assertEqual(resumo["status"], "ok")
        self.assertEqual(resumo["armas"], 76)
        self.assertEqual(resumo["armaduras"], 12)
        self.assertEqual(resumo["escudos"], 6)
        self.assertTrue(resumo["template_pdf_disponivel"])

    def test_hub_e_saude_multi_sistema(self) -> None:
        resp_hub = self.client.get("/")
        self.assertEqual(resp_hub.status_code, 200)
        html_hub = resp_hub.get_data(as_text=True)
        self.assertIn("card-sistema-pf2", html_hub)
        self.assertIn("card-sistema-cc", html_hub)
        self.assertIn("card-sistema-dnd35", html_hub)
        self.assertIn("/dnd-3-5", html_hub)

        resp_saude = self.client.get("/api/saude")
        self.assertEqual(resp_saude.status_code, 200)
        saude = resp_saude.get_json()
        self.assertEqual(saude["status"], "ok")
        self.assertIn("pf2", saude["sistemas"])
        self.assertIn("cc", saude["sistemas"])
        self.assertIn("dnd35", saude["sistemas"])

        dnd35 = saude["sistemas"]["dnd35"]
        self.assertEqual(dnd35["status"], "ok")
        self.assertEqual(dnd35["racas"], 7)
        self.assertEqual(dnd35["classes"], 11)
        self.assertEqual(dnd35["magias"], 601)

    def test_rotas_dnd35_e_api_status(self) -> None:
        for rota in ("/dnd35", "/dnd-3-5"):
            resp = self.client.get(rota)
            self.assertEqual(resp.status_code, 200)
            html = resp.get_data(as_text=True)
            self.assertIn("static/css/dnd35/dnd35.css", html)
            self.assertIn("static/js/dnd35/dnd35.js", html)
            self.assertIn("static/js/shared/tema.js", html)
            self.assertIn('id="btn-dnd35-modo-manual"', html)
            self.assertIn('id="btn-dnd35-modo-procedural"', html)

        resp_status = self.client.get("/api/dnd35/status")
        self.assertEqual(resp_status.status_code, 200)
        dados = resp_status.get_json()
        self.assertEqual(dados["status"], "ok")
        self.assertEqual(dados["racas"], 7)
        self.assertEqual(dados["classes"], 11)
        self.assertEqual(dados["pericias"], 45)
        self.assertEqual(dados["talentos"], 109)
        self.assertEqual(dados["magias"], 601)
        self.assertEqual(dados["dominios"], 22)
        self.assertEqual(dados["metodos_atributos"], 9)
        self.assertEqual(dados["marcos"], [1, 5, 10, 15, 20])
