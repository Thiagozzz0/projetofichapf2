"""Testes dos índices de consulta rápida (Classes e Dock Lateral/Mobile) em Castles & Crusades."""

from __future__ import annotations

import unittest

from app import app


class TestCCIndicesConsulta(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def test_api_cc_classes_retorna_13_classes_ordenadas_e_completas(self) -> None:
        """GET /api/cc/classes deve retornar todas as 13 classes ordenadas com dados completos."""
        resp = self.client.get("/api/cc/classes")
        self.assertEqual(resp.status_code, 200)
        dados = resp.get_json()
        self.assertEqual(dados["total"], 13)
        classes = dados["classes"]
        self.assertEqual(len(classes), 13)

        nomes = [c["nome"] for c in classes]
        self.assertEqual(nomes, sorted(nomes, key=str.lower))

        for cls in classes:
            self.assertTrue(str(cls.get("id") or "").strip())
            self.assertTrue(str(cls.get("nome") or "").strip())
            self.assertTrue(str(cls.get("descricao") or "").strip())
            self.assertIsInstance(cls.get("habilidades"), list)
            self.assertIsInstance(cls.get("progressao"), list)
            self.assertEqual(len(cls["progressao"]), 24)
            self.assertIsInstance(cls.get("armas"), dict)
            self.assertIsInstance(cls.get("armaduras"), dict)
            self.assertIsInstance(cls.get("ouro_inicial"), dict)

    def test_rota_cc_expoe_dock_e_indice_classes_com_popup_voltar(self) -> None:
        """GET /cc deve expor o dock de índices, o botão de classes, o modal e o pop-up com Voltar."""
        resp = self.client.get("/cc")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)

        self.assertIn('id="cc-indices-dock"', html)
        self.assertIn('id="btn-cc-indice-magias"', html)
        self.assertIn('id="btn-cc-indice-classes"', html)
        self.assertIn('id="cc-modal-indice-classes"', html)
        self.assertIn('id="cc-indice-classes-filtros"', html)
        for grupo in ("todas", "marcial", "conjurador", "versatil"):
            self.assertIn(f'data-ind-cls-grupo="{grupo}"', html)
        self.assertIn('id="cc-popup-classe-detalhe"', html)
        self.assertIn('id="btn-cc-popup-classe-voltar"', html)
        self.assertIn("indice_classes.js", html)

    def test_api_cc_racas_retorna_7_racas_ordenadas_sem_disposicoes(self) -> None:
        """GET /api/cc/racas deve retornar todas as 7 raças ordenadas sem incluir disposições."""
        resp = self.client.get("/api/cc/racas")
        self.assertEqual(resp.status_code, 200)
        dados = resp.get_json()
        self.assertEqual(dados["total"], 7)
        self.assertNotIn("disposicoes", dados)
        racas = dados["racas"]
        self.assertEqual(len(racas), 7)

        nomes = [r["nome"] for r in racas]
        self.assertEqual(nomes, sorted(nomes, key=str.lower))

        for raca in racas:
            self.assertTrue(str(raca.get("id") or "").strip())
            self.assertTrue(str(raca.get("nome") or "").strip())
            self.assertTrue(str(raca.get("descricao") or "").strip())
            self.assertIsInstance(raca.get("tracos"), list)
            self.assertIsInstance(raca.get("idiomas"), list)
            self.assertIsInstance(raca.get("modificadores_atributos"), dict)

    def test_rota_cc_expoe_indice_racas_com_popup_voltar(self) -> None:
        """GET /cc deve expor o botão de raças, o modal de raças e o pop-up com Voltar."""
        resp = self.client.get("/cc")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)

        self.assertIn('id="btn-cc-indice-racas"', html)
        self.assertIn('id="cc-modal-indice-racas"', html)
        self.assertIn('id="cc-indice-racas-filtros"', html)
        for porte in ("todas", "medio", "pequeno"):
            self.assertIn(f'data-ind-raca-porte="{porte}"', html)
        self.assertIn('id="cc-popup-raca-detalhe"', html)
        self.assertIn('id="btn-cc-popup-raca-voltar"', html)
        self.assertIn("indice_racas.js", html)

    def test_api_cc_equipamentos_retorna_catalogo_completo_com_notas(self) -> None:
        """GET /api/cc/equipamentos deve retornar os 326 itens nas 9 categorias com notas resolvidas."""
        resp = self.client.get("/api/cc/equipamentos")
        self.assertEqual(resp.status_code, 200)
        dados = resp.get_json()
        self.assertEqual(dados["total"], 326)
        self.assertEqual(len(dados["categorias"]), 9)
        self.assertEqual(len(dados["itens"]), 326)

        por_id = {(it["categoria"], it["id"]): it for it in dados["itens"]}
        adaga = por_id[("armas_corpo_a_corpo", "adaga")]
        self.assertEqual(adaga["categoria_nome"], "Armas Corpo a Corpo")
        self.assertTrue(any("arremesso" in n.lower() for n in adaga["notas_resolvidas"]))

        elmos = [it for it in dados["itens"] if it["categoria"] == "elmos"]
        self.assertTrue(elmos)
        self.assertTrue(all(len(it["notas_resolvidas"]) >= 1 for it in elmos))

    def test_rota_cc_expoe_indice_equipamentos_e_toggle_mobile(self) -> None:
        """GET /cc deve expor o botão de Armas & Equipamentos, toggle mobile e pop-up com Voltar."""
        resp = self.client.get("/cc")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)

        self.assertIn('id="btn-cc-indice-equipamentos"', html)
        self.assertIn('id="btn-cc-indices-toggle-mobile"', html)
        self.assertIn("cc-icone-romano-i", html)
        self.assertIn('id="cc-indices-dock-itens"', html)
        self.assertIn('id="cc-modal-indice-equipamentos"', html)
        self.assertIn('id="cc-indice-equip-cats"', html)
        self.assertIn('id="cc-popup-equipamento-detalhe"', html)
        self.assertIn('id="btn-cc-popup-equip-voltar"', html)
        self.assertIn("indice_equipamentos.js", html)

    def test_css_indices_mobile_rolagem_unificada_e_abas_em_faixa(self) -> None:
        """No mobile (<= 640px), os índices devem rolar junto com os filtros e manter apenas o topo sticky."""
        from pathlib import Path

        css = Path("static/css/cc/cc.css").read_text(encoding="utf-8")
        marcador = "@media (max-width: 640px) {\n  .cc-indice-modal-card {"
        self.assertIn(marcador, css)
        trecho = css.split(marcador, 1)[1].split(".cc-popup-magia-header", 1)[0]

        self.assertIn("overflow-y: auto;", trecho)
        self.assertIn("display: block;", trecho)
        self.assertIn("position: sticky;", trecho)
        self.assertIn("flex-wrap: nowrap;", trecho)
        self.assertIn("overflow-x: auto;", trecho)
        self.assertNotIn("grid-template-columns: repeat(2, 1fr);", trecho)
        self.assertIn("font-size: 16px;", trecho)
        self.assertIn("overflow-y: visible;", trecho)
        self.assertIn("position: static;", trecho)
        self.assertIn("min-height: 44px;", trecho)

    def test_rota_cc_expoe_indice_gerador_de_nomes(self) -> None:
        """GET /cc deve expor o botão e modal do Gerador de Nomes no dock de índices."""
        resp = self.client.get("/cc")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)

        self.assertIn('id="btn-cc-indice-nomes"', html)
        self.assertIn('id="cc-modal-indice-nomes"', html)
        self.assertIn('id="btn-cc-indice-nomes-fechar"', html)
        self.assertIn('id="cc-indice-nomes-saida"', html)
        for tipo in ("masculino", "feminino", "alcunha"):
            self.assertIn(f'data-ind-nome-tipo="{tipo}"', html)
        self.assertIn("indice_nomes.js", html)

    def test_dock_mobile_possui_regra_anti_sobreposicao(self) -> None:
        """No mobile, o dock Índices deve subir via --cc-dock-offset para não cobrir botões/cards."""
        from pathlib import Path

        css = Path("static/css/cc/cc.css").read_text(encoding="utf-8")
        self.assertIn("--cc-dock-offset", css)
        self.assertIn("transition: bottom 0.18s ease;", css)

        js = Path("static/js/cc/indice_equipamentos.js").read_text(encoding="utf-8")
        self.assertIn("ajustarPosicaoDockMobile", js)
        self.assertIn("--cc-dock-offset", js)

    def test_navegacao_historico_mobile_cc(self) -> None:
        """GET /cc deve carregar js/cc/navegacao.js após estado.js e antes dos módulos de índice/grimório/app."""
        from pathlib import Path

        resp = self.client.get("/cc")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)

        pos_estado = html.find("js/cc/estado.js")
        pos_nav = html.find("js/cc/navegacao.js")
        pos_grimorio = html.find("js/cc/grimorio.js")
        pos_indice_magias = html.find("js/cc/indice_magias.js")
        pos_app = html.find("js/cc/app.js")

        self.assertGreater(pos_estado, -1)
        self.assertGreater(pos_nav, pos_estado)
        self.assertGreater(pos_grimorio, pos_nav)
        self.assertGreater(pos_indice_magias, pos_nav)
        self.assertGreater(pos_app, pos_nav)

        nav_js = Path("static/js/cc/navegacao.js").read_text(encoding="utf-8")
        for gancho in ("popstate", "pushState", "empilharCamada", "fecharCamada", "registrarAba"):
            self.assertIn(gancho, nav_js)

    def test_rota_cc_mestre_expoe_indices_e_scripts_dentro_de_ccm_main(self) -> None:
        """GET /cc/mestre deve expor os 5 índices dentro de #ccm-main (bloqueado e liberado) com scripts em ordem."""
        ids_obrigatorios = (
            "cc-indices-dock",
            "btn-cc-indice-magias",
            "btn-cc-indice-classes",
            "btn-cc-indice-racas",
            "btn-cc-indice-equipamentos",
            "btn-cc-indice-nomes",
            "btn-cc-indices-toggle-mobile",
            "cc-modal-indice-magias",
            "cc-popup-magia-detalhe",
            "cc-modal-indice-classes",
            "cc-popup-classe-detalhe",
            "cc-modal-indice-racas",
            "cc-popup-raca-detalhe",
            "cc-modal-indice-nomes",
            "cc-modal-indice-equipamentos",
            "cc-popup-equipamento-detalhe",
        )

        for autenticado in (False, True):
            with self.subTest(autenticado=autenticado):
                client = app.test_client()
                if autenticado:
                    with client.session_transaction() as sess:
                        sess["cc_mestre_ok"] = True
                resp = client.get("/cc/mestre")
                self.assertEqual(resp.status_code, 200)
                html = resp.get_data(as_text=True)

                pos_main_ini = html.find('id="ccm-main"')
                pos_main_fim = html.find("</main>", pos_main_ini)
                self.assertGreater(pos_main_ini, -1)
                self.assertGreater(pos_main_fim, pos_main_ini)
                bloco_main = html[pos_main_ini:pos_main_fim]

                for elem_id in ids_obrigatorios:
                    self.assertIn(f'id="{elem_id}"', bloco_main)

                pos_estado = html.find("js/cc/estado.js")
                pos_nav = html.find("js/cc/navegacao.js")
                self.assertGreater(pos_estado, -1)
                self.assertGreater(pos_nav, pos_estado)
                for script in (
                    "js/cc/indice_magias.js",
                    "js/cc/indice_classes.js",
                    "js/cc/indice_racas.js",
                    "js/cc/indice_equipamentos.js",
                    "js/cc/indice_nomes.js",
                ):
                    pos_s = html.find(script)
                    self.assertGreater(pos_s, pos_nav, f"{script} deve carregar após navegacao.js")

    def test_navegacao_popstate_sem_ccnav_fecha_camadas_abertas(self) -> None:
        """aoPopState deve fechar todas as camadas abertas quando voltar para um estado sem ccNav (ex.: #nomes no CK)."""
        from pathlib import Path

        nav_js = Path("static/js/cc/navegacao.js").read_text(encoding="utf-8")
        marcador = "if (!st || st.ccNav !== true) {"
        self.assertIn(marcador, nav_js)
        trecho = nav_js.split(marcador, 1)[1].split("return;", 1)[0]
        self.assertIn("while (camadasAtivas.length > 0)", trecho)
        self.assertIn("camadasAtivas.pop()", trecho)
        self.assertIn("topo.fechar?.()", trecho)


if __name__ == "__main__":
    unittest.main()
