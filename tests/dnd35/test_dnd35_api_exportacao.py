"""Testes de API REST e Exportação (.txt, .docx, .pdf) do módulo D&D 3.5 (Nível 1)."""

from __future__ import annotations

import io
import unittest
import xml.etree.ElementTree as ET
import zipfile

import pymupdf

from app import criar_app


class TestApiExportacaoDnd35(unittest.TestCase):
    """Valida todas as rotas REST e exportadores oficiais de D&D 3.5 no 1º nível."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = criar_app()
        cls.client = cls.app.test_client()

    def _payload_clerigo_anao(self) -> dict:
        return {
            "nome": "Thorin Escudo de Pedra",
            "jogador": "Thiago",
            "classe_id": "clerigo",
            "raca_id": "anao",
            "tendencia": "LB",
            "deus": "Moradin",
            "metodo_atributos": "valores_de_elite",
            "atributos_base": {
                "forca": 13,
                "destreza": 10,
                "constituicao": 14,
                "inteligencia": 8,
                "sabedoria": 15,
                "carisma": 12,
            },
            "dominios_ids": ["da_cura", "do_bem"],
            "modo_ouro": "maximo",
        }

    def test_opcoes_e_catalogo_magias(self) -> None:
        resp_op = self.client.get("/api/dnd35/opcoes")
        self.assertEqual(resp_op.status_code, 200)
        op = resp_op.get_json()
        self.assertEqual(len(op["racas"]), 7)
        self.assertEqual(len(op["classes"]), 11)
        self.assertEqual(len(op["metodos_atributos"]), 9)
        self.assertEqual(len(op["tendencias"]), 9)
        self.assertEqual(len(op["deuses"]), 19)
        self.assertEqual(len(op["pericias"]), 45)
        self.assertEqual(len(op["talentos"]), 109)
        self.assertEqual(len(op["dominios"]), 22)
        self.assertEqual(len(op["armas"]), 76)
        self.assertEqual(len(op["armaduras"]), 12)
        self.assertEqual(len(op["escudos"]), 6)

        resp_mag = self.client.get("/api/dnd35/magias?classe=mago&circulo=1&q=mísseis")
        self.assertEqual(resp_mag.status_code, 200)
        mag_data = resp_mag.get_json()
        self.assertGreaterEqual(mag_data["total"], 1)
        self.assertTrue(any("mísseis" in m["nome"].lower() for m in mag_data["magias"]))

    def test_rolar_sugerir_atributos_e_etapas(self) -> None:
        resp_rol = self.client.post(
            "/api/dnd35/rolar-atributos",
            json={"metodo": "padrao_4d6_descarta_menor", "seed": 42},
        )
        self.assertEqual(resp_rol.status_code, 200)
        rol = resp_rol.get_json()
        self.assertEqual(len(rol["valores"]), 6)

        resp_sug = self.client.post(
            "/api/dnd35/sugerir-atributos",
            json={"classe_id": "mago", "metodo": "padrao_4d6_descarta_menor", "valores": rol["valores"]},
        )
        self.assertEqual(resp_sug.status_code, 200)
        aloc = resp_sug.get_json()["atributos"]
        self.assertEqual(aloc["inteligencia"], max(rol["valores"]))

        for etapa in ("pericias", "talentos", "equipamentos", "magias"):
            resp_et = self.client.post(
                "/api/dnd35/sugerir-etapa",
                json={"etapa": etapa, "classe_id": "clerigo", "raca_id": "anao", "atributos_base": aloc},
            )
            self.assertEqual(resp_et.status_code, 200, f"Falha em sugerir-etapa {etapa}: {resp_et.get_json()}")
            self.assertEqual(resp_et.get_json()["etapa"], etapa)

    def test_gerar_manual_valido_e_erros_validacao(self) -> None:
        resp_ok = self.client.post("/api/dnd35/gerar", json=self._payload_clerigo_anao())
        self.assertEqual(resp_ok.status_code, 200)
        ficha = resp_ok.get_json()
        self.assertEqual(ficha["cabecalho"]["nome"], "Thorin Escudo de Pedra")
        self.assertEqual(ficha["cabecalho"]["metodo_atributos"], "valores_de_elite")
        # d8 (8) + CON 16 (+3) + Vitalidade sugerida (+3) = 14
        self.assertEqual(ficha["classe"]["pv"]["total"], 14)

        # Seleção manual de magias no payload (Clérigo preparando Curar Ferimentos Leves)
        payload_mag = self._payload_clerigo_anao()
        payload_mag["magias_escolhidas"] = {
            "0": ["criar_agua", "luz", "detectar_magia"],
            "1": ["curar_ferimentos_leves", "bencao"],
        }
        resp_mag = self.client.post("/api/dnd35/gerar", json=payload_mag)
        self.assertEqual(resp_mag.status_code, 200, resp_mag.get_json())
        ficha_mag = resp_mag.get_json()
        prep_1 = [m.get("magia_id") or m.get("id") for m in ficha_mag["magia"]["preparadas_sugeridas"]["1"]]
        self.assertEqual(prep_1, ["curar_ferimentos_leves", "bencao"])

        # Tendência inválida para Paladino
        resp_pal = self.client.post(
            "/api/dnd35/gerar",
            json={"classe_id": "paladino", "raca_id": "humano", "tendencia": "CN"},
        )
        self.assertEqual(resp_pal.status_code, 400)
        self.assertIn("erro", resp_pal.get_json())

        # Excesso de pontos de perícia
        resp_per = self.client.post(
            "/api/dnd35/gerar",
            json={
                "classe_id": "guerreiro",
                "raca_id": "anao",
                "tendencia": "LN",
                "atributos_base": {"forca": 14, "destreza": 12, "constituicao": 14, "inteligencia": 10, "sabedoria": 10, "carisma": 8},
                "graduacoes_pericias": {"intimidacao": 4, "escalar": 4, "saltar": 4},
            },
        )
        self.assertEqual(resp_per.status_code, 400)
        self.assertIn("erro", resp_per.get_json())

    def test_procedural_deterministico_por_api(self) -> None:
        p1 = self.client.post(
            "/api/dnd35/procedural",
            json={"classe_id": "mago", "raca_id": "elfo", "metodo_atributos": "compra_por_pontos_padrao", "seed": 77},
        )
        p2 = self.client.post(
            "/api/dnd35/procedural",
            json={"classe_id": "mago", "raca_id": "elfo", "metodo_atributos": "compra_por_pontos_padrao", "seed": 77},
        )
        self.assertEqual(p1.status_code, 200)
        self.assertEqual(p2.status_code, 200)
        self.assertEqual(p1.get_json(), p2.get_json())
        self.assertTrue(p1.get_json()["magia"]["conjura"])

    def test_exportacoes_txt_docx_e_pdf_oficial(self) -> None:
        resp_ficha = self.client.post("/api/dnd35/gerar", json=self._payload_clerigo_anao())
        self.assertEqual(resp_ficha.status_code, 200)
        ficha = resp_ficha.get_json()

        # 1. TXT
        resp_txt = self.client.post("/api/dnd35/exportar/txt", json={"ficha": ficha})
        self.assertEqual(resp_txt.status_code, 200)
        self.assertIn("text/plain", resp_txt.content_type)
        txt = resp_txt.get_data(as_text=True)
        self.assertIn("Thorin Escudo de Pedra", txt)
        self.assertIn("Valores de Elite", txt)
        self.assertIn("CA Normal:", txt)
        self.assertIn("Domínios:", txt)

        # 2. DOCX
        resp_docx = self.client.post("/api/dnd35/exportar/docx", json={"ficha": ficha})
        self.assertEqual(resp_docx.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(resp_docx.data), "r") as zf:
            nomes = set(zf.namelist())
            self.assertIn("word/document.xml", nomes)
            self.assertIn("word/settings.xml", nomes)
            doc_xml = zf.read("word/document.xml").decode("utf-8")
            settings_xml = zf.read("word/settings.xml").decode("utf-8")
            ET.fromstring(doc_xml)
            ET.fromstring(settings_xml)
            self.assertIn('w:edit="readOnly"', settings_xml)
            self.assertIn('w:enforcement="1"', settings_xml)
            self.assertIn("Thorin Escudo de Pedra", doc_xml)
            self.assertIn("Valores de Elite", doc_xml)

        # 3. PDF Oficial (2 páginas + trava somente leitura AES-256)
        resp_pdf = self.client.post("/api/dnd35/exportar/pdf", json={"ficha": ficha})
        self.assertEqual(resp_pdf.status_code, 200)
        self.assertEqual(resp_pdf.mimetype, "application/pdf")
        doc = pymupdf.open(stream=resp_pdf.data, filetype="pdf")
        try:
            self.assertEqual(len(doc), 2)
            self.assertEqual(doc.needs_pass, 0)
            self.assertFalse(bool(doc.permissions & pymupdf.PDF_PERM_MODIFY))
            self.assertTrue(bool(doc.permissions & pymupdf.PDF_PERM_PRINT))
            texto_p1 = doc[0].get_text()
            texto_p2 = doc[1].get_text()
            self.assertIn("Thorin Escudo de Pedra", texto_p1)
            self.assertIn("Valores de Elite", texto_p1)
            self.assertIn("Clérigo 1", texto_p1)
            self.assertIn("Domínios:", texto_p2)
        finally:
            doc.close()
