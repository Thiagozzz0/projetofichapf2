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

    def test_exportacoes_todas_11_classes_e_falar_idioma(self) -> None:
        from motor.motor_dnd35 import (
            exportar_ficha_dnd35_docx,
            exportar_ficha_dnd35_pdf,
            exportar_ficha_dnd35_txt,
            gerar_ficha_dnd35_nivel_1,
            gerar_personagem_procedural_dnd35,
            listar_classes,
            listar_racas,
        )

        classes = [c["id"] for c in listar_classes()]
        racas = [r["id"] for r in listar_racas()]

        for idx, cid in enumerate(classes):
            rid = racas[idx % len(racas)]
            ficha = gerar_personagem_procedural_dnd35(classe_id=cid, raca_id=rid, seed=200 + idx)
            txt = exportar_ficha_dnd35_txt(ficha)
            self.assertIn(ficha["cabecalho"]["nome"], txt)
            docx = exportar_ficha_dnd35_docx(ficha)
            with zipfile.ZipFile(io.BytesIO(docx), "r") as zf:
                self.assertIn("word/document.xml", zf.namelist())
            pdf = exportar_ficha_dnd35_pdf(ficha)
            doc = pymupdf.open(stream=pdf, filetype="pdf")
            try:
                self.assertEqual(len(doc), 2)
            finally:
                doc.close()

        # Guerreiro não-Bardo comprando 1 idioma via falar_idioma (custo 2 pts)
        ficha_idioma = gerar_ficha_dnd35_nivel_1(
            {
                "nome": "Kael Poliglota",
                "classe_id": "guerreiro",
                "raca_id": "humano",
                "tendencia": "LN",
                "atributos_base": {
                    "forca": 15,
                    "destreza": 14,
                    "constituicao": 13,
                    "inteligencia": 12,
                    "sabedoria": 10,
                    "carisma": 8,
                },
                "graduacoes_pericias": {"intimidacao": 4, "escalar": 4, "saltar": 4, "falar_idioma": 1},
            }
        )
        self.assertTrue(ficha_idioma["pericias"]["validacao"]["valido"])
        txt_id = exportar_ficha_dnd35_txt(ficha_idioma)
        self.assertIn("1 idioma(s)", txt_id)
        with zipfile.ZipFile(io.BytesIO(exportar_ficha_dnd35_docx(ficha_idioma)), "r") as zf_id:
            self.assertIn("1 idioma(s)", zf_id.read("word/document.xml").decode("utf-8"))
        doc_id = pymupdf.open(stream=exportar_ficha_dnd35_pdf(ficha_idioma), filetype="pdf")
        try:
            self.assertEqual(len(doc_id), 2)
        finally:
            doc_id.close()

    def test_validacao_point_buy_em_gerar_manual(self) -> None:
        # Point Buy Padrão (25 pts) válido -> 200
        resp_ok = self.client.post(
            "/api/dnd35/gerar",
            json={
                "classe_id": "guerreiro",
                "raca_id": "humano",
                "tendencia": "LN",
                "metodo_atributos": "compra_por_pontos_padrao",
                "atributos_base": {
                    "forca": 15,
                    "destreza": 14,
                    "constituicao": 13,
                    "inteligencia": 12,
                    "sabedoria": 10,
                    "carisma": 8,
                },
            },
        )
        self.assertEqual(resp_ok.status_code, 200)

        # Point Buy Padrão (25 pts) estourado -> 400
        resp_estouro = self.client.post(
            "/api/dnd35/gerar",
            json={
                "classe_id": "guerreiro",
                "raca_id": "humano",
                "tendencia": "LN",
                "metodo_atributos": "compra_por_pontos_padrao",
                "atributos_base": {
                    "forca": 18,
                    "destreza": 18,
                    "constituicao": 18,
                    "inteligencia": 10,
                    "sabedoria": 10,
                    "carisma": 10,
                },
            },
        )
        self.assertEqual(resp_estouro.status_code, 400)
        self.assertIn("erro", resp_estouro.get_json())

        # Point Buy Opcional (32 pts) válido -> 200
        resp_32 = self.client.post(
            "/api/dnd35/gerar",
            json={
                "classe_id": "paladino",
                "raca_id": "humano",
                "tendencia": "LB",
                "metodo_atributos": "compra_por_pontos_opcional",
                "orcamento_pontos": 32,
                "atributos_base": {
                    "forca": 16,
                    "destreza": 12,
                    "constituicao": 14,
                    "inteligencia": 10,
                    "sabedoria": 14,
                    "carisma": 14,
                },  # 10 + 4 + 6 + 2 + 6 + 6 = 34? Opa: 16(10)+12(4)+14(6)+10(2)+14(6)+12(4) = 32!
            },
        )
        self.assertEqual(resp_32.status_code, 400)  # 34 pts > 32

        resp_32_ok = self.client.post(
            "/api/dnd35/gerar",
            json={
                "classe_id": "paladino",
                "raca_id": "humano",
                "tendencia": "LB",
                "metodo_atributos": "compra_por_pontos_opcional",
                "orcamento_pontos": 32,
                "atributos_base": {
                    "forca": 16,
                    "destreza": 12,
                    "constituicao": 14,
                    "inteligencia": 10,
                    "sabedoria": 14,
                    "carisma": 12,
                },
            },
        )
        self.assertEqual(resp_32_ok.status_code, 200)

    def test_favicon_e_magias_manuais_feiticeiro(self) -> None:
        from motor.motor_dnd35 import listar_magias_classe

        resp_html = self.client.get("/dnd35")
        self.assertEqual(resp_html.status_code, 200)
        self.assertIn("icone-dnd35.png", resp_html.get_data(as_text=True))

        resp_png = self.client.get("/static/img/icone-dnd35.png")
        self.assertEqual(resp_png.status_code, 200)
        self.assertIn("image/png", resp_png.content_type)
        resp_png.close()

        truques = [m["magia_id"] for m in listar_magias_classe("feiticeiro", 0)]
        circ1 = [m["magia_id"] for m in listar_magias_classe("feiticeiro", 1)]

        # Feiticeiro conhece 4 truques (0º) e 2 magias (1º) -> 200
        resp_ok = self.client.post(
            "/api/dnd35/gerar",
            json={
                "classe_id": "feiticeiro",
                "raca_id": "elfo",
                "tendencia": "CB",
                "atributos_base": {
                    "forca": 8,
                    "destreza": 14,
                    "constituicao": 12,
                    "inteligencia": 10,
                    "sabedoria": 10,
                    "carisma": 15,
                },
                "magias_escolhidas": {
                    "0": truques[:4],
                    "1": circ1[:2],
                },
            },
        )
        self.assertEqual(resp_ok.status_code, 200, resp_ok.get_json())
        ficha = resp_ok.get_json()
        self.assertEqual(
            [m["magia_id"] for m in ficha["magia"]["conhecidas_sugeridas"]["1"]],
            circ1[:2],
        )

        # Excedendo limite do 1º círculo (3 > 2) -> 400
        resp_excesso = self.client.post(
            "/api/dnd35/gerar",
            json={
                "classe_id": "feiticeiro",
                "raca_id": "elfo",
                "tendencia": "CB",
                "atributos_base": {
                    "forca": 8,
                    "destreza": 14,
                    "constituicao": 12,
                    "inteligencia": 10,
                    "sabedoria": 10,
                    "carisma": 15,
                },
                "magias_escolhidas": {
                    "0": truques[:4],
                    "1": circ1[:3],
                },
            },
        )
        self.assertEqual(resp_excesso.status_code, 400)
        self.assertIn("erro", resp_excesso.get_json())

    def test_agarrar_halfling_pdf_falha_arcana_unificada_e_idiomas_int(self) -> None:
        from motor.motor_dnd35 import (
            carregar_estrutura_ficha,
            exportar_ficha_dnd35_docx,
            exportar_ficha_dnd35_pdf,
            exportar_ficha_dnd35_txt,
            gerar_ficha_dnd35_nivel_1,
        )

        # 1. Halfling no PDF: Mod. Tamanho do Agarrar deve ser -4 e Outros deve ser 0
        ficha_half = gerar_ficha_dnd35_nivel_1(
            {
                "nome": "Milo Pequenino",
                "classe_id": "ladino",
                "raca_id": "halfling",
                "tendencia": "CN",
                "atributos_base": {
                    "forca": 12,
                    "destreza": 16,
                    "constituicao": 12,
                    "inteligencia": 12,
                    "sabedoria": 10,
                    "carisma": 10,
                },
            }
        )
        pdf_half = exportar_ficha_dnd35_pdf(ficha_half)
        doc_half = pymupdf.open(stream=pdf_half, filetype="pdf")
        try:
            ag_rects = carregar_estrutura_ficha()["paginas"][0]["blocos"]["combate_base"]["agarrar"]
            self.assertEqual(doc_half[0].get_textbox(ag_rects["mod_tamanho"]).strip(), "-4")
            self.assertEqual(doc_half[0].get_textbox(ag_rects["outros"]).strip(), "0")
        finally:
            doc_half.close()

        # 2. Bardo com Couro Batido: 0% (isento) em Equipamentos no TXT e DOCX
        ficha_bardo = gerar_ficha_dnd35_nivel_1(
            {
                "nome": "Lyra Cancioneira",
                "classe_id": "bardo",
                "raca_id": "humano",
                "tendencia": "CB",
                "armadura_id": "couro_batido",
            }
        )
        txt_bardo = exportar_ficha_dnd35_txt(ficha_bardo)
        self.assertIn("Falha Arcana: 0% (isento: Bardo em armadura leve)", txt_bardo)
        with zipfile.ZipFile(io.BytesIO(exportar_ficha_dnd35_docx(ficha_bardo)), "r") as zf_b:
            self.assertIn(
                "0% (isento: Bardo em armadura leve)",
                zf_b.read("word/document.xml").decode("utf-8"),
            )

        # 3. Mago com INT 16 (+3): exibe "+3 adicional(is) por INT" em TXT, DOCX e PDF
        ficha_mago = gerar_ficha_dnd35_nivel_1(
            {
                "nome": "Alaric Sábio",
                "classe_id": "mago",
                "raca_id": "humano",
                "tendencia": "NB",
                "atributos_base": {
                    "forca": 8,
                    "destreza": 14,
                    "constituicao": 12,
                    "inteligencia": 16,
                    "sabedoria": 10,
                    "carisma": 10,
                },
            }
        )
        self.assertIn("+3 adicional(is) por INT", exportar_ficha_dnd35_txt(ficha_mago))
        with zipfile.ZipFile(io.BytesIO(exportar_ficha_dnd35_docx(ficha_mago)), "r") as zf_m:
            self.assertIn(
                "+3 adicional(is) por INT",
                zf_m.read("word/document.xml").decode("utf-8"),
            )
        doc_m = pymupdf.open(stream=exportar_ficha_dnd35_pdf(ficha_mago), filetype="pdf")
        try:
            self.assertIn("+3 adicional(is) por INT", doc_m[1].get_text())
        finally:
            doc_m.close()

        # 4. Exportação com payload bruto inválido deve rejeitar com HTTP 400
        resp_exp_inv = self.client.post(
            "/api/dnd35/exportar/txt",
            json={
                "classe_id": "paladino",
                "raca_id": "humano",
                "tendencia": "CM",
            },
        )
        self.assertEqual(resp_exp_inv.status_code, 400)

        # 5. /api/dnd35/procedural com orcamento_pontos não numérico retorna HTTP 400
        resp_proc_inv = self.client.post(
            "/api/dnd35/procedural",
            json={
                "classe_id": "guerreiro",
                "raca_id": "humano",
                "metodo_atributos": "compra_por_pontos_opcional",
                "orcamento_pontos": "abc",
            },
        )
        self.assertEqual(resp_proc_inv.status_code, 400)

    def test_correcoes_alta_severidade_pdf_halfling_arremesso_e_peso(self) -> None:
        from motor.motor_dnd35 import exportar_ficha_dnd35_pdf, gerar_ficha_dnd35_nivel_1

        ficha_roscoe = gerar_ficha_dnd35_nivel_1(
            {
                "nome": "Roscoe",
                "classe_id": "ladino",
                "raca_id": "halfling",
                "tendencia": "CN",
                "atributos_base": {
                    "forca": 8,
                    "destreza": 15,
                    "constituicao": 13,
                    "inteligencia": 14,
                    "sabedoria": 10,
                    "carisma": 11,
                },
                "graduacoes_pericias": {
                    "abrir_fechaduras": 4,
                    "acrobacia": 4,
                    "arte_da_fuga": 4,
                    "atuacao": 4,
                    "esconder_se": 4,
                    "furtividade": 4,
                    "operar_mecanismo": 4,
                    "ouvir": 4,
                    "procurar": 4,
                    "conhecimento_local": 4,
                },
                "armadura_id": "couro",
                "armas_ids": ["espada_curta", "arco_curto", "adaga"],
            }
        )
        adaga = next(a for a in ficha_roscoe["combate"]["ataques"] if a["arma_id"] == "adaga")
        self.assertEqual(adaga["bonus_ataque"], -1)
        self.assertEqual(adaga["bonus_ataque_arremesso"], 5)

        pdf_bytes = exportar_ficha_dnd35_pdf(ficha_roscoe)
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        try:
            p1 = doc[0].get_text()
            p2 = doc[1].get_text()
            p1_norm = " ".join(p1.split())
            # 1) Adaga mostra bônus de arremesso (+5) em Notas
            self.assertIn("Arremesso: +5", p1_norm)
            # 2) Atuação não pode aparecer duplicada 5x na tabela de perícias
            self.assertEqual(p1_norm.count("+4 0 4"), 1)
            # 3) Couro de Halfling Pequeno exibe peso reduzido pela metade (3,75 kg)
            self.assertIn("3,75 kg", p2)
            # 4) Traço "+1 em todos os Testes de Resistência" não pode sumir
            self.assertIn("Testes de Resist", p2)
            # 5) Severidade média: sem '?' espúrio, com 'N/T', tipo abreviado limpo e teto 4/2
            self.assertNotIn("?", p1)
            self.assertIn("N/T", p1)
            self.assertIn("Perf./Cort.", p1)
            self.assertNotIn("perfurante, cort", p1)
            self.assertIn("4\n2\n", p1)
        finally:
            doc.close()
