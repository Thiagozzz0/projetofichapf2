"""Testes unitários e de integração dos exportadores e rotas Flask /api/cc/*."""

from __future__ import annotations

import io
import unittest
import xml.etree.ElementTree as ET
import zipfile

import pymupdf

from app import app
from motor.motor_cc import (
    exportar_ficha_cc_docx,
    exportar_ficha_cc_pdf,
    exportar_ficha_cc_txt,
    exportar_ficha_cc_txt_pdf,
    gerar_ficha_cc,
)


class TestCCApiExportacao(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def _payload_marcial(self) -> dict:
        return {
            "nome": "Sir Roland",
            "titulos": "Campeão da Fronteira",
            "jogador": "Thiago",
            "raca_id": "humano",
            "classe_id": "combatente",
            "nivel": 3,
            "disposicao_id": "lei_bem",
            "metodo_geracao": "distribuido_62",
            "regra_pv": "padrao",
            "atributos_base": {
                "forca": 16,
                "destreza": 12,
                "constituicao": 14,
                "inteligencia": 7,
                "sabedoria": 6,
                "carisma": 7,
            },
            "primarios_escolhidos": ["constituicao", "destreza"],
            "armadura_id": "camisa_de_cota_de_malha",
            "escudo_id": "escudo_medio_de_aco",
            "elmo_id": "elmo_normal",
            "armas_ids": ["espada_longa", "arco_longo"],
            "itens_ids": ["mochila", "corda_de_canhamo_15_metros"],
            "anotacoes": "Juramento de proteger a cidade livre.",
        }

    def _payload_conjurador_alto(self) -> dict:
        return {
            "nome": "Alatar",
            "titulos": "Mestre das Runas",
            "raca_id": "elfo",
            "classe_id": "mago",
            "nivel": 9,
            "disposicao_id": "neutro_bem",
            "metodo_geracao": "old_school_3d6_ordem",
            "regra_pv": "padrao",
            "atributos_base": {
                "forca": 8,
                "destreza": 14,
                "constituicao": 12,
                "inteligencia": 18,
                "sabedoria": 11,
                "carisma": 10,
            },
            "primarios_escolhidos": ["destreza"],
            "armas_ids": ["adaga"],
            "auto_completar_feiticos": True,
        }

    def test_exportadores_marcial_txt_docx_pdf(self) -> None:
        ficha = gerar_ficha_cc(self._payload_marcial())

        # 1. TXT e PDF de Texto Somente Leitura
        txt = exportar_ficha_cc_txt(ficha)
        self.assertIn("Método de Atributos: Distribuído: 62 pontos", txt)
        self.assertIn("Estilo de HP: HP: Padrão (rolado)", txt)
        self.assertIn("[ REFERÊNCIA COMPLETA - RAÇA, CLASSE, MAGIAS E PARTICULARIDADES ]", txt)
        self.assertIn("--- HABILIDADES DA RAÇA ---", txt)
        self.assertIn("--- HABILIDADES E PODERES DA CLASSE ---", txt)
        self.assertIn("--- OUTRAS PARTICULARIDADES ---", txt)
        self.assertIn("Sir Roland", txt)
        self.assertIn("Espada, Longa", txt)

        txt_pdf_bytes = exportar_ficha_cc_txt_pdf(ficha)
        doc_tp = pymupdf.open(stream=txt_pdf_bytes, filetype="pdf")
        try:
            self.assertGreaterEqual(len(doc_tp), 1)
            self.assertEqual(doc_tp.needs_pass, 0)
            self.assertFalse(bool(doc_tp.permissions & pymupdf.PDF_PERM_MODIFY))
            self.assertTrue(bool(doc_tp.permissions & pymupdf.PDF_PERM_PRINT))
            txt_tp_full = "\n".join(p.get_text() for p in doc_tp)
            self.assertIn("FICHA TEXTO SOMENTE LEITURA", txt_tp_full)
            self.assertIn("Sir Roland", txt_tp_full)
            self.assertIn("HABILIDADES DA RAÇA", txt_tp_full)
            self.assertIn("HABILIDADES E PODERES DA CLASSE", txt_tp_full)
        finally:
            doc_tp.close()

        # 2. DOCX (OOXML válido com trava somente leitura + Referência Completa)
        docx_bytes = exportar_ficha_cc_docx(ficha)
        with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
            nomes = set(zf.namelist())
            self.assertIn("word/document.xml", nomes)
            self.assertIn("word/settings.xml", nomes)
            doc_xml = zf.read("word/document.xml").decode("utf-8")
            settings_xml = zf.read("word/settings.xml").decode("utf-8")
            ET.fromstring(doc_xml)
            ET.fromstring(settings_xml)
            self.assertIn('w:edit="readOnly"', settings_xml)
            self.assertIn('w:enforcement="1"', settings_xml)
            self.assertIn("Distribuído: 62 pontos", doc_xml)
            self.assertIn("HP: Padrão (rolado)", doc_xml)
            self.assertIn("Referência Completa", doc_xml)
            self.assertIn("Habilidades e Poderes da Classe", doc_xml)
            self.assertIn("Sir Roland", doc_xml)

        # 3. PDF Oficial (página 1 preenchida + folhas de Referência Completa + trava somente leitura)
        pdf_bytes = exportar_ficha_cc_pdf(ficha)
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        try:
            self.assertGreaterEqual(len(doc), 2)
            self.assertEqual(doc.needs_pass, 0)
            self.assertFalse(bool(doc.permissions & pymupdf.PDF_PERM_MODIFY))
            self.assertTrue(bool(doc.permissions & pymupdf.PDF_PERM_PRINT))
            texto_p1 = doc[0].get_text()
            texto_ref = "\n".join(p.get_text() for p in doc[1:])
            self.assertIn("Método: Distribuído: 62 pontos", texto_p1)
            self.assertIn("HP: Padrão (rolado)", texto_p1)
            self.assertIn("Sir Roland", texto_p1)
            self.assertIn("Des", texto_p1)
            self.assertIn("Espada, Longa", texto_p1)
            self.assertIn("Arco, Longo", texto_p1)
            self.assertIn("REFERÊNCIA COMPLETA", texto_ref)
            self.assertIn("HABILIDADES DA RAÇA", texto_ref)
            self.assertIn("HABILIDADES E PODERES DA CLASSE", texto_ref)
            self.assertIn("OUTRAS PARTICULARIDADES", texto_ref)
        finally:
            doc.close()

        # 4. Estampa explícita dos novos estilos de HP (Cheio e Rolar 2x no 1º Nv.) em TXT, DOCX e PDF
        for regra, rotulo in (
            ("maximo_cheio", "HP: Cheio no 1º Nv."),
            ("rolar_2x_maior", "HP: Rolar 2x no 1º Nv."),
        ):
            p_hp = self._payload_marcial()
            p_hp["regra_pv"] = regra
            ficha_hp = gerar_ficha_cc(p_hp)
            self.assertIn(rotulo, exportar_ficha_cc_txt(ficha_hp))
            with zipfile.ZipFile(io.BytesIO(exportar_ficha_cc_docx(ficha_hp)), "r") as zf_hp:
                self.assertIn(rotulo, zf_hp.read("word/document.xml").decode("utf-8"))
            doc_hp = pymupdf.open(stream=exportar_ficha_cc_pdf(ficha_hp), filetype="pdf")
            try:
                self.assertIn(rotulo, doc_hp[0].get_text())
            finally:
                doc_hp.close()

        # 5. Exportação com Destreza negativa subtraindo na CA (-2 com Armadura de Couro +2 -> CA 10)
        p_des_neg = self._payload_marcial()
        p_des_neg["metodo_geracao"] = "classico_3d6_livre"
        p_des_neg["atributos_base"]["destreza"] = 5  # Mod -2
        p_des_neg["armadura_id"] = "armadura_de_couro"
        p_des_neg["escudo_id"] = None
        f_des_neg = gerar_ficha_cc(p_des_neg)
        self.assertEqual(f_des_neg["combate"]["ca"]["total"], 10)
        self.assertEqual(f_des_neg["combate"]["ca"]["mod_destreza"], -2)
        self.assertIn("- 2 (DES)", exportar_ficha_cc_txt(f_des_neg))
        doc_t_neg = pymupdf.open(stream=exportar_ficha_cc_txt_pdf(f_des_neg), filetype="pdf")
        try:
            self.assertIn("- 2 (DES)", "\n".join(p.get_text() for p in doc_t_neg))
        finally:
            doc_t_neg.close()
        with zipfile.ZipFile(io.BytesIO(exportar_ficha_cc_docx(f_des_neg)), "r") as zf_neg:
            self.assertIn("- 2 (DES)", zf_neg.read("word/document.xml").decode("utf-8"))
        doc_p_neg = pymupdf.open(stream=exportar_ficha_cc_pdf(f_des_neg), filetype="pdf")
        try:
            self.assertIn("-2", doc_p_neg[0].get_text())
            self.assertIn("Classe de Armadura (CA) & Destreza", "\n".join(p.get_text() for p in doc_p_neg[1:]))
        finally:
            doc_p_neg.close()

        # 6. Fluxo contínuo sem salto de página em branco entre Anexo (3+ armas) e Referência Completa
        p_3armas = self._payload_marcial()
        p_3armas["armas_ids"] = ["espada_longa", "arco_longo", "adaga"]
        doc_3a = pymupdf.open(stream=exportar_ficha_cc_pdf(gerar_ficha_cc(p_3armas)), filetype="pdf")
        try:
            p2_txt = doc_3a[1].get_text()
            self.assertIn("ARMAS ADICIONAIS", p2_txt)
            self.assertIn("HABILIDADES DA RAÇA", p2_txt)
        finally:
            doc_3a.close()

    def test_exportador_conjurador_alto_com_anexo_e_old_school(self) -> None:
        ficha = gerar_ficha_cc(self._payload_conjurador_alto())

        txt = exportar_ficha_cc_txt(ficha)
        self.assertIn("Método de Atributos: Old School: 3d6 em ordem", txt)
        self.assertIn("[ MAGIAS E FEITIÇOS ]", txt)
        self.assertIn("--- GRIMÓRIO — MAGIAS E FEITIÇOS ---", txt)
        self.assertIn(">> Truques (Nível 0)", txt)
        self.assertIn(">> 1º Círculo", txt)

        docx_bytes = exportar_ficha_cc_docx(ficha)
        with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
            doc_xml = zf.read("word/document.xml").decode("utf-8")
            ET.fromstring(doc_xml)
            self.assertIn("Old School: 3d6 em ordem", doc_xml)
            self.assertIn("Truques (Nível 0)", doc_xml)
            self.assertIn("1º Círculo", doc_xml)

        pdf_bytes = exportar_ficha_cc_pdf(ficha)
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        try:
            # Mago Nv 9 possui página 1 + folhas contínuas (anexo círculos 4–5 + Grimório agrupado + Outras Particularidades)
            self.assertGreaterEqual(len(doc), 2)
            texto_p1 = doc[0].get_text()
            texto_p2 = doc[1].get_text()
            texto_rest = "\n".join(p.get_text() for p in doc[1:])
            self.assertIn("Método: Old School: 3d6 em ordem", texto_p1)
            self.assertIn("Alatar", texto_p1)
            self.assertIn("Nível 4", texto_p2)
            self.assertIn("Nível 5", texto_p2)
            self.assertIn("HABILIDADES DA RAÇA", texto_rest)
            self.assertIn("GRIMÓRIO - MAGIAS E FEITIÇOS", texto_rest)
            self.assertIn("TRUQUES (NÍVEL 0)", texto_rest)
            self.assertIn("1º CÍRCULO", texto_rest)
            self.assertIn("2º CÍRCULO", texto_rest)
            self.assertLess(texto_rest.index("TRUQUES (NÍVEL 0)"), texto_rest.index("1º CÍRCULO"))
            self.assertLess(texto_rest.index("1º CÍRCULO"), texto_rest.index("2º CÍRCULO"))
            self.assertIn("OUTRAS PARTICULARIDADES", texto_rest)
        finally:
            doc.close()

    def test_rotas_api_cc(self) -> None:
        # GET /api/cc/opcoes
        r_op = self.client.get("/api/cc/opcoes")
        self.assertEqual(r_op.status_code, 200)
        dados_op = r_op.get_json()
        self.assertEqual(len(dados_op["racas"]), 7)
        self.assertEqual(len(dados_op["classes"]), 13)
        self.assertEqual(len(dados_op["metodos_atributos"]), 4)
        ids_pv = {p["id"] for p in dados_op["regras_pv"]}
        self.assertEqual(ids_pv, {"padrao", "maximo_cheio", "rolar_2x_maior"})

        # POST /api/cc/rolar-atributos
        r_rol = self.client.post("/api/cc/rolar-atributos", json={"metodo": "heroico_4d6", "seed": 7})
        self.assertEqual(r_rol.status_code, 200)
        self.assertEqual(r_rol.get_json()["rotulo_ficha"], "Heróico: 4d6")

        r_rol_err = self.client.post("/api/cc/rolar-atributos", json={"metodo": "invalido"})
        self.assertEqual(r_rol_err.status_code, 400)

        # POST /api/cc/gerar (válido e inválido)
        payload = self._payload_marcial()
        r_ger = self.client.post("/api/cc/gerar", json=payload)
        self.assertEqual(r_ger.status_code, 200)
        ficha = r_ger.get_json()
        self.assertEqual(ficha["cabecalho"]["nome"], "Sir Roland")

        r_ger_err = self.client.post("/api/cc/gerar", json={"raca_id": "inexistente", "classe_id": "combatente"})
        self.assertEqual(r_ger_err.status_code, 400)

        # POST /api/cc/exportar/txt-pdf (Ficha Texto em PDF somente leitura)
        r_tpdf = self.client.post("/api/cc/exportar/txt-pdf", json={"ficha": ficha})
        self.assertEqual(r_tpdf.status_code, 200)
        self.assertEqual(r_tpdf.content_type, "application/pdf")
        self.assertIn("ficha_cc_sir_roland_combatente_nv3_texto.pdf", r_tpdf.headers["Content-Disposition"])
        self.assertTrue(r_tpdf.data.startswith(b"%PDF"))

        # POST /api/cc/exportar/txt (a partir da ficha pronta)
        r_txt = self.client.post("/api/cc/exportar/txt", json={"ficha": ficha})
        self.assertEqual(r_txt.status_code, 200)
        self.assertIn("text/plain", r_txt.content_type)
        self.assertIn("ficha_cc_sir_roland_combatente_nv3.txt", r_txt.headers["Content-Disposition"])
        self.assertIn("Distribuído: 62 pontos", r_txt.get_data(as_text=True))

        # POST /api/cc/exportar/docx (sob demanda direto do payload)
        r_docx = self.client.post("/api/cc/exportar/docx", json=payload)
        self.assertEqual(r_docx.status_code, 200)
        self.assertIn("officedocument.wordprocessingml", r_docx.content_type)
        self.assertIn(".docx", r_docx.headers["Content-Disposition"])
        with zipfile.ZipFile(io.BytesIO(r_docx.data), "r") as zf:
            self.assertIn("word/document.xml", zf.namelist())

        # POST /api/cc/exportar/pdf
        r_pdf = self.client.post("/api/cc/exportar/pdf", json={"ficha": ficha})
        self.assertEqual(r_pdf.status_code, 200)
        self.assertEqual(r_pdf.content_type, "application/pdf")
        self.assertIn("ficha_cc_sir_roland_combatente_nv3.pdf", r_pdf.headers["Content-Disposition"])
        self.assertTrue(r_pdf.data.startswith(b"%PDF"))

    def test_rotas_ui_cc_e_hub(self) -> None:
        r_saude = self.client.get("/api/saude")
        self.assertEqual(r_saude.status_code, 200)
        saude = r_saude.get_json()
        self.assertEqual(saude["status"], "ok")
        self.assertIn("sistemas", saude)
        self.assertEqual(saude["sistemas"]["pf2"]["classes"], 12)
        self.assertEqual(saude["sistemas"]["cc"]["racas"], 7)
        self.assertEqual(saude["sistemas"]["cc"]["classes"], 13)
        self.assertEqual(saude["sistemas"]["cc"]["magias"], 378)
        self.assertGreaterEqual(saude["sistemas"]["cc"]["equipamentos"], 300)

        r_hub = self.client.get("/")
        self.assertEqual(r_hub.status_code, 200)
        html_hub = r_hub.get_data(as_text=True)
        self.assertIn("card-sistema-cc", html_hub)
        self.assertIn("/castle-and-crusades", html_hub)

        r_pf2 = self.client.get("/pf2")
        self.assertEqual(r_pf2.status_code, 200)

        r_cc = self.client.get("/cc")
        self.assertEqual(r_cc.status_code, 200)
        html_cc = r_cc.get_data(as_text=True)
        self.assertIn('id="cc-modo-tabs"', html_cc)
        self.assertIn('id="btn-cc-aba-manual"', html_cc)
        self.assertIn('id="btn-cc-aba-procedural"', html_cc)
        self.assertIn('id="form-cc-gerador"', html_cc)
        self.assertIn('id="cc-ficha-pronta"', html_cc)
        self.assertIn('id="cc-proc-regra-pv"', html_cc)
        self.assertIn('id="cc-regra-pv"', html_cc)
        self.assertIn('id="cc-overlay-download"', html_cc)
        self.assertIn("img/icone-cc.png", html_cc)
        self.assertIn("static/css/cc/cc.css", html_cc)
        self.assertIn("static/css/cc/ficha.css", html_cc)
        self.assertIn("static/js/shared/tema.js", html_cc)
        self.assertIn("static/js/cc/equipamentos.js", html_cc)
        self.assertIn("static/js/cc/magias.js", html_cc)
        self.assertIn("static/js/cc/exportacao.js", html_cc)
        self.assertIn("static/js/cc/app.js", html_cc)

        for static_path in (
            "/static/css/cc/cc.css",
            "/static/css/cc/ficha.css",
            "/static/js/shared/tema.js",
            "/static/js/cc/estado.js",
            "/static/js/cc/atributos.js",
            "/static/js/cc/equipamentos.js",
            "/static/js/cc/magias.js",
            "/static/js/cc/exportacao.js",
            "/static/js/cc/render_ficha.js",
            "/static/js/cc/app.js",
        ):
            with self.client.get(static_path) as r_st:
                self.assertEqual(r_st.status_code, 200, static_path)
                if static_path == "/static/js/cc/atributos.js":
                    js_attr = r_st.get_data(as_text=True)
                    self.assertIn("cc-attr-valor-travado", js_attr)
                    self.assertNotIn("ou edite manualmente (3–18)", js_attr)
                if static_path == "/static/js/cc/render_ficha.js":
                    js_ren = r_st.get_data(as_text=True)
                    self.assertIn("btn-cc-editar-passo", js_ren)
                    self.assertIn("cc-pv-registro-box", js_ren)
                    self.assertIn("Registro de HP", js_ren)

    def test_registro_hp_por_nivel_todos_formatos(self) -> None:
        """Verifica o registro detalhado de HP por nível (incluindo rolagens e pós-10) em TXT, DOCX, TXT-PDF e PDF Oficial."""
        base_nv13 = self._payload_marcial()
        base_nv13["nivel"] = 13
        base_nv13["regra_pv"] = "maximo_cheio"
        base_nv13["seed"] = 7
        ficha_cheio = gerar_ficha_cc(base_nv13)

        # 1. TXT
        txt = exportar_ficha_cc_txt(ficha_cheio)
        self.assertIn("Registro de HP (PV por Nível):", txt)
        self.assertIn("(máx.)", txt)
        self.assertIn("fixo pós-10", txt)

        # 2. Ficha Texto PDF
        txt_pdf = exportar_ficha_cc_txt_pdf(ficha_cheio)
        doc_txt = pymupdf.open(stream=txt_pdf, filetype="pdf")
        try:
            texto_txt_pdf = "\n".join(p.get_text("text") for p in doc_txt)
        finally:
            doc_txt.close()
        self.assertIn("Registro de HP (PV por Nível):", texto_txt_pdf)
        self.assertIn("(máx.)", texto_txt_pdf)
        self.assertIn("fixo pós-10", texto_txt_pdf)

        # 3. DOCX
        docx_bytes = exportar_ficha_cc_docx(ficha_cheio)
        with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
            doc_xml = zf.read("word/document.xml").decode("utf-8")
        self.assertIn("Registro de HP (por Nível)", doc_xml)
        self.assertIn("(máx.)", doc_xml)
        self.assertIn("fixo pós-10", doc_xml)

        # 4. PDF Oficial (Pág. 1 indicação abaixo de PV + Pág. 2 registro completo)
        pdf_bytes = exportar_ficha_cc_pdf(ficha_cheio)
        doc_of = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        try:
            pag1_txt = doc_of[0].get_text("text")
            pag2_txt = doc_of[1].get_text("text")
        finally:
            doc_of.close()
        self.assertIn("DV d10 | Reg. HP completo p. 2", pag1_txt)
        self.assertIn("REGISTRO DE PONTOS DE VIDA (HP) POR NÍVEL", pag2_txt)
        self.assertIn("(máx.)", pag2_txt)
        self.assertIn("fixo pós-10", pag2_txt)

        # 5. Regra rolar_2x_maior: mostra [r1,r2]->maior no 1º nível
        base_2x = self._payload_marcial()
        base_2x["nivel"] = 2
        base_2x["regra_pv"] = "rolar_2x_maior"
        base_2x["seed"] = 19
        ficha_2x = gerar_ficha_cc(base_2x)
        r1, r2 = ficha_2x["combate"]["pv"]["por_nivel"][0]["rolagens"]
        self.assertIn(f"[{r1},{r2}]->", exportar_ficha_cc_txt(ficha_2x))

    def test_ergonomia_mobile_first_css_e_asset_version(self) -> None:
        """Verifica ASSET_VERSION e regras mobile-first críticas em /cc (cc.css e ficha.css)."""
        from app import ASSET_VERSION

        with self.client.get("/cc") as r_html:
            html = r_html.get_data(as_text=True)
        self.assertIn(f"cc.css?v={ASSET_VERSION}", html)
        self.assertIn(f"ficha.css?v={ASSET_VERSION}", html)
        self.assertIn('id="cc-qtd-arma"', html)
        # Entrada limpa: apenas as 2 opções visíveis inicialmente; ambos painéis ocultos até o toque
        self.assertIn('id="cc-painel-procedural" class="cc-painel-procedural oculto"', html)
        self.assertIn('id="form-cc-gerador" class="oculto"', html)
        self.assertIn('id="cc-corpo-raca-classe" class="cc-etapa-corpo oculto"', html)
        self.assertIn('id="cc-corpo-primarios" class="cc-subsecao-etapa"', html)
        self.assertIn('class="cc-proc-avancado"', html)
        # Ordem lógica: Tópico 1 (Estilo rolagem + HP) antes do Tópico 2; Classe antes dos atributos/primários
        idx_metodos = html.index('id="cc-metodos-grid"')
        idx_hp = html.index('id="cc-regra-pv"')
        idx_t2 = html.index('id="cc-corpo-raca-classe"')
        idx_classe = html.index('id="cc-classe"')
        idx_rolar = html.index('id="btn-cc-rolar-atributos"')
        idx_otimizar = html.index('id="btn-cc-otimizar-classe"')
        idx_grid = html.index('id="cc-atributos-grid"')
        idx_prim = html.index('id="cc-primarios-container"')
        self.assertLess(idx_metodos, idx_t2)
        self.assertLess(idx_hp, idx_t2)
        self.assertLess(idx_t2, idx_classe)
        self.assertLess(idx_classe, idx_rolar)
        self.assertLess(idx_classe, idx_otimizar)
        self.assertLess(idx_rolar, idx_grid)
        self.assertLess(idx_grid, idx_prim)

        with self.client.get("/static/js/cc/app.js") as r_app_js:
            app_js = r_app_js.get_data(as_text=True)
        self.assertNotIn('["cc-corpo-raca-classe", "cc-corpo-primarios"]', app_js)

        with self.client.get("/api/cc/opcoes") as r_op:
            self.assertEqual(r_op.status_code, 200)
            eq_op = r_op.get_json()["equipamentos"]
        ids_op = {
            it["id"]
            for lista in eq_op.values()
            if isinstance(lista, list)
            for it in lista
            if isinstance(it, dict) and "id" in it
        }
        for unit_id in ("racoes_1_dia", "vela", "flecha", "virote", "bandagem"):
            self.assertIn(unit_id, ids_op)
        for pkg_id in ("racoes_1_semana", "vela_5_unidades", "flechas_20", "virotes_12"):
            self.assertNotIn(pkg_id, ids_op)

        with self.client.get("/static/css/cc/cc.css") as r_cc:
            cc_css = r_cc.get_data(as_text=True)
        for regra in (
            "overflow-x: clip;",
            "100dvh",
            "position: sticky;",
            "max-height: 52dvh;",
            "overflow-x: auto;",
            ".cc-modo-selecionado",
            ".cc-proc-avancado",
        ):
            self.assertIn(regra, cc_css)

        with self.client.get("/static/css/cc/ficha.css") as r_ficha:
            ficha_css = r_ficha.get_data(as_text=True)
        self.assertIn("overflow-wrap: anywhere;", ficha_css)
        self.assertIn("min-height: 46px;", ficha_css)

    def test_opcoes_centralizam_conceitos_combinados_e_regras_recipientes(self) -> None:
        from motor.motor_cc import conceitos as mod_conceitos
        from motor.motor_cc import equipamentos as mod_eq
        from motor.motor_cc import procedural as mod_proc

        # Retrocompatibilidade dos símbolos re-exportados pelo módulo procedural
        self.assertIs(mod_proc.PAPEIS_POR_CLASSE, mod_conceitos.PAPEIS_POR_CLASSE)
        self.assertIs(mod_proc.PAPEIS_PROCEDURAIS, mod_conceitos.PAPEIS_PROCEDURAIS)
        self.assertIs(mod_proc.NOMES_POR_RACA, mod_conceitos.NOMES_POR_RACA)

        with self.client.get("/api/cc/opcoes") as r_op:
            self.assertEqual(r_op.status_code, 200)
            op = r_op.get_json()

        self.assertTrue(op["conceitos_multiclasse"])
        self.assertEqual(op["conceitos_multiclasse"], mod_conceitos.CONCEITOS_MULTICLASSE)
        self.assertTrue(op["conceitos_classe_meia"])
        self.assertEqual(op["conceitos_classe_meia"], mod_conceitos.CONCEITOS_CLASSE_MEIA)

        regras_rec = op["recipientes_regras"]
        self.assertEqual(regras_rec["ids_corpo_cinto"], sorted(mod_eq.IDS_CORPO_CINTO))
        self.assertEqual(regras_rec["ids_prioridade_mochila"], sorted(mod_eq.IDS_PRIORIDADE_MOCHILA))
        self.assertEqual(regras_rec["ids_recipientes_liquido"], sorted(mod_eq.IDS_RECIPIENTES_LIQUIDO))


if __name__ == "__main__":
    unittest.main()
