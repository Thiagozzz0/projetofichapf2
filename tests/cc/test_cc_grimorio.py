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
        self.assertNotIn('id="btn-cc-abrir-grimorio-topo"', html)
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

    def test_grimorio_modo_ficha_sincroniza_exportacao_e_level_up(self) -> None:
        """Grimório em modo ficha mantém feiticos_por_circulo, conjuracoes_por_classe e referencia_completa sincronizados."""
        import io
        import zipfile
        import pymupdf
        from motor.motor_cc import (
            exportar_ficha_cc_docx,
            exportar_ficha_cc_pdf,
            exportar_ficha_cc_txt,
            exportar_ficha_cc_txt_pdf,
            gerar_ficha_cc,
            subir_nivel_ficha_cc,
        )
        from motor.motor_cc.dados import mapa_magias
        from motor.motor_cc.exportacao.comum import coletar_referencia_completa_cc

        # 1. JS do Grimório contém todos os helpers de sincronização no modo ficha
        with self.client.get("/static/js/cc/grimorio.js") as r_js:
            self.assertEqual(r_js.status_code, 200)
            js_txt = r_js.get_data(as_text=True)
            for simbolo in (
                "_removerFeiticoDaFicha",
                "_adicionarFeiticoNaFicha",
                "_limparFeiticosDaFicha",
                "_sincronizarReferenciaMagiasFicha",
                "conjuracoes_por_classe",
                "referencia_completa",
            ):
                self.assertIn(simbolo, js_txt)

        # 2. Simula exatamente a troca de magia preparada no modo ficha (remove 'misseis_arcanos', prepara 'armadura_arcana')
        ficha = gerar_ficha_cc(
            {
                "nome": "Kael",
                "raca_id": "humano",
                "classe_id": "mago",
                "nivel": 1,
                "modo_feiticos": "manual",
                "feiticos_escolhidos": {
                    "0": ["luz", "consertar", "alcance_arcano", "prestidigitacao"],
                    "1": ["misseis_arcanos", "sono"],
                },
                "seed": 33,
            }
        )
        mag_sub = mapa_magias()["armadura_arcana"]
        ficha["magias"]["preparadas_por_circulo"] = {
            "0": ["luz", "consertar", "alcance_arcano", "prestidigitacao"],
            "1": ["armadura_arcana", "sono"],
        }
        ficha["magias"]["feiticos_por_circulo"]["1"] = [
            f for f in ficha["magias"]["feiticos_por_circulo"]["1"] if f["id"] != "misseis_arcanos"
        ]
        ficha["magias"]["feiticos_por_circulo"]["1"].append(
            {
                "id": mag_sub["id"],
                "nome": mag_sub["nome"],
                "reversivel": bool(mag_sub.get("reversivel")),
                "resumo": "Concede proteção mágica (+4 CA).",
                "descricao": mag_sub.get("descricao", ""),
                "reverso": mag_sub.get("reverso"),
                "pagina_livro": mag_sub.get("pagina_livro"),
                "componentes": mag_sub.get("componentes", ""),
            }
        )
        ficha["referencia_completa"] = coletar_referencia_completa_cc(ficha)

        txt = exportar_ficha_cc_txt(ficha)
        self.assertIn("Armadura Arcana", txt)
        self.assertNotIn("Mísseis Arcanos", txt)

        docx_bytes = exportar_ficha_cc_docx(ficha)
        with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
            xml_txt = zf.read("word/document.xml").decode("utf-8")
            self.assertIn("Armadura Arcana", xml_txt)
            self.assertNotIn("Mísseis Arcanos", xml_txt)

        for pdf_bytes in (exportar_ficha_cc_txt_pdf(ficha), exportar_ficha_cc_pdf(ficha)):
            doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
            try:
                texto_pdf = "\n".join(pg.get_text("text") for pg in doc)
                self.assertIn("Armadura Arcana", texto_pdf)
                self.assertNotIn("Mísseis Arcanos", texto_pdf)
            finally:
                doc.close()

        ficha_nv2 = subir_nivel_ficha_cc(ficha, seed=34)
        ids_nv2_c1 = [f["id"] for f in ficha_nv2["magias"]["feiticos_por_circulo"]["1"]]
        self.assertIn("armadura_arcana", ids_nv2_c1)
        self.assertNotIn("misseis_arcanos", ids_nv2_c1)
        avisos_excesso = [a for a in ficha_nv2.get("avisos", []) if "limite diário" in a]
        self.assertEqual(avisos_excesso, [])

    def test_rota_cc_expoe_indice_magias_e_popup_detalhe(self) -> None:
        """GET /cc deve expor o botão lateral livro-aberto, o Índice por classe e o pop-up com Voltar."""
        resp = self.client.get("/cc")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)

        self.assertIn('id="btn-cc-indice-magias"', html)
        self.assertIn("<svg", html)
        self.assertIn('id="cc-modal-indice-magias"', html)
        self.assertIn('id="cc-indice-classes-tabs"', html)
        for cls_id in ("clerigo", "druida", "mago", "ilusionista"):
            self.assertIn(f'data-ind-classe="{cls_id}"', html)
        self.assertIn('id="cc-popup-magia-detalhe"', html)
        self.assertIn('id="btn-cc-popup-magia-voltar"', html)
        self.assertIn("indice_magias.js", html)

        for cls_id in ("clerigo", "druida", "mago", "ilusionista"):
            r_cls = self.client.get(f"/api/cc/magias?classe={cls_id}")
            self.assertEqual(r_cls.status_code, 200)
            dados_cls = r_cls.get_json()
            self.assertGreater(dados_cls["total"], 30)
            for mag in dados_cls["magias"]:
                self.assertTrue(str(mag.get("nome") or "").strip())
                self.assertTrue(str(mag.get("descricao") or "").strip())


if __name__ == "__main__":
    unittest.main()
