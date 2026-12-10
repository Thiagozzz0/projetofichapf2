"""Testes unitários e de integração para Multiclasse e Classe-e-Meia de Castles & Crusades (pp. 83–85)."""

from __future__ import annotations

import io
import unittest
import zipfile

import pymupdf

from app import app
from motor.motor_cc import (
    exportar_ficha_cc_docx,
    exportar_ficha_cc_pdf,
    exportar_ficha_cc_txt,
    exportar_ficha_cc_txt_pdf,
    gerar_ficha_cc,
    gerar_personagem_procedural_cc,
    subir_nivel_ficha_cc,
)
from motor.motor_cc.combate import obter_linha_progressao
from motor.motor_cc.dados import mapa_classes


class TestCCMulticlasseEClasseMeia(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()
        self.classes = mapa_classes()

    def _attrs_base_padrao(self) -> dict[str, int]:
        return {
            "forca": 15,
            "destreza": 14,
            "constituicao": 13,
            "inteligencia": 15,
            "sabedoria": 14,
            "carisma": 12,
        }

    def test_multiclasse_2_classes_elfo_combatente_mago(self) -> None:
        """Multiclasse 2 classes (Elfo Combatente/Mago Nv. 3): DV d6/2, BpA +3, PPE somado+adicional, ouro dividido, primários FOR+INT."""
        ficha = gerar_ficha_cc(
            {
                "nome": "Elarion",
                "raca_id": "elfo",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["mago"],
                "nivel": 3,
                "metodo_geracao": "classico_3d6_livre",
                "atributos_base": self._attrs_base_padrao(),
                "modo_ouro": "media",
                "armadura_id": "camisa_de_cota_de_malha",
                "auto_completar_feiticos": True,
                "seed": 42,
            }
        )
        cab = ficha["cabecalho"]
        self.assertEqual(cab["modo_classe"], "multiclasse")
        self.assertEqual(cab["classe_nome"], "Combatente / Mago")
        self.assertEqual(cab["classes_ids"], ["combatente", "mago"])

        # Tabela Multiclasse: Combatente (d10/4) + Mago (d4/1) => d6/2
        self.assertEqual(ficha["combate"]["pv"]["dado_vida"], "d6")
        self.assertEqual(ficha["combate"]["pv"]["pv_apos_nivel_10"], 2)

        # Melhor BpA no Nv. 3 (Combatente +3 vs Mago +0) => +3
        self.assertEqual(ficha["combate"]["bpa"], 3)

        # PPE Nv. 3: Combatente + Mago + 400 adicional
        ppe_comb = obter_linha_progressao(self.classes["combatente"], 3)["ppe"]
        ppe_mago = obter_linha_progressao(self.classes["mago"], 3)["ppe"]
        self.assertEqual(cab["exp"], ppe_comb + ppe_mago + 400)

        # Primários obrigatórios: FOR (Combatente) e INT (Mago) — ocupando os 2 slots do Elfo
        prims = ficha["atributos"]["primarios"]
        self.assertIn("forca", prims)
        self.assertIn("inteligencia", prims)
        self.assertEqual(len(prims), 2)

        # Ouro inicial em Multiclasse = média de Combatente (3d8x10 -> 135) e Mago (1d10x10 -> 55) = 95.0 po
        self.assertAlmostEqual(ficha["equipamentos"]["ouro_inicial"]["inicial_po"], 95.0, places=2)

        # Conjuração de Mago + Aviso oficial de Mago usando armadura (+4 CA -> +4 JP alvo)
        self.assertTrue(ficha["magias"]["conjurador"])
        self.assertTrue(any("Jogada de Proteção" in av for av in ficha["avisos"]))

        # Habilidades de ambas as classes presentes
        origens = {h.get("classe_origem_id") for h in ficha["habilidades"]["classe"]}
        self.assertEqual(origens, {"combatente", "mago"})

    def test_multiclasse_3_classes_humano_permitido_nao_humano_bloqueado(self) -> None:
        """Multiclasse de 3 classes deve funcionar para Humano e falhar com ValueError para Elfo/Anão."""
        ficha_hum = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["clerigo", "trapaceiro"],
                "nivel": 2,
                "atributos_base": self._attrs_base_padrao(),
                "auto_completar_feiticos": True,
                "seed": 7,
            }
        )
        self.assertEqual(ficha_hum["cabecalho"]["classe_nome"], "Combatente / Clérigo / Trapaceiro")
        # Primários do Humano (3): FOR, SAB, DES obrigatórios
        self.assertEqual(set(ficha_hum["atributos"]["primarios"]), {"forca", "sabedoria", "destreza"})
        # DV 3 classes: d10/4 + d8/3 -> d8/3; d8/3 + d6/2 -> d6/2
        self.assertEqual(ficha_hum["combate"]["pv"]["dado_vida"], "d6")

        for raca_nao_hum in ("elfo", "anao"):
            with self.assertRaises(ValueError):
                gerar_ficha_cc(
                    {
                        "raca_id": raca_nao_hum,
                        "classe_id": "combatente",
                        "modo_classe": "multiclasse",
                        "classes_secundarias_ids": ["clerigo", "trapaceiro"],
                        "nivel": 2,
                        "atributos_base": self._attrs_base_padrao(),
                    }
                )

    def test_classe_e_meia_nivel_1_apoio_nivel_0(self) -> None:
        """Classe-e-Meia Nv. 1: apoio fica no Nv. 0 (2 truques se conjurador; só habilidades com teste; apenas primário da principal)."""
        # Combatente / ½ Mago no Nv. 1
        ficha_mago = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "mago",
                "nivel": 1,
                "atributos_base": self._attrs_base_padrao(),
                "primarios_escolhidos": ["constituicao", "sabedoria"],
                "auto_completar_feiticos": True,
                "seed": 11,
            }
        )
        cab = ficha_mago["cabecalho"]
        self.assertEqual(cab["modo_classe"], "classe_e_meia")
        self.assertEqual(cab["classe_nome"], "Combatente / ½ Mago")
        self.assertEqual(cab["nivel_apoio"], 0)
        # Apenas FOR é obrigatório da classe; jogador escolheu CON e SAB livremente
        self.assertEqual(ficha_mago["atributos"]["primarios_classe"], ["forca"])
        self.assertEqual(set(ficha_mago["atributos"]["primarios"]), {"forca", "constituicao", "sabedoria"})
        # Regra oficial Nv. 0 de apoio conjurador: exatamente 2 feitiços de nível 0
        self.assertTrue(ficha_mago["magias"]["conjurador"])
        self.assertEqual(ficha_mago["magias"]["espacos_por_circulo"], {"0": {"base": 2, "bonus_atributo": 0, "total": 2}})
        self.assertEqual(len(ficha_mago["magias"]["feiticos_por_circulo"]["0"]), 2)

        # Combatente / ½ Trapaceiro no Nv. 1: habilidades sem teste (Ataque pelas Costas, A Gíria) omitidas; com teste mantidas em +0
        ficha_trap = gerar_ficha_cc(
            {
                "raca_id": "anao",
                "classe_id": "combatente",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "trapaceiro",
                "nivel": 1,
                "atributos_base": self._attrs_base_padrao(),
                "seed": 12,
            }
        )
        nomes_apoio = [
            h["nome"] for h in ficha_trap["habilidades"]["classe"] if h.get("classe_origem_id") == "trapaceiro"
        ]
        self.assertIn("Escalar", nomes_apoio)
        self.assertIn("Abrir Fechaduras", nomes_apoio)
        self.assertNotIn("Ataque pelas Costas", nomes_apoio)
        self.assertNotIn("A Gíria", nomes_apoio)

    def test_classe_e_meia_nivel_4_filtros_e_progressao(self) -> None:
        """Classe-e-Meia Nv. 4 (apoio Nv. 2): DV tabela principal/apoio, PPE = principal + 1/2 apoio, filtros oficiais e Druida sem Druídico."""
        # Explorador / ½ Combatente Nv. 4 => DV Explorador(d10/4) + Combatente(d10/4) => d10/4
        ficha_comb = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "explorador",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "combatente",
                "nivel": 4,
                "atributos_base": self._attrs_base_padrao(),
                "seed": 21,
            }
        )
        self.assertEqual(ficha_comb["cabecalho"]["nivel_apoio"], 2)
        self.assertEqual(ficha_comb["combate"]["pv"]["dado_vida"], "d10")
        ppe_e = obter_linha_progressao(self.classes["explorador"], 4)["ppe"]
        ppe_c = obter_linha_progressao(self.classes["combatente"], 4)["ppe"]
        self.assertEqual(ficha_comb["cabecalho"]["exp"], ppe_e + (ppe_c // 2))
        habs_apoio_comb = [
            h["nome"] for h in ficha_comb["habilidades"]["classe"] if h.get("classe_origem_id") == "combatente"
        ]
        self.assertEqual(habs_apoio_comb, ["Especialização em Armas"])

        # Combatente / ½ Bárbaro Nv. 4 (apoio Nv. 2): mantém apenas Senso de Combate, Caçador de Cervos, Instinto Primitivo (sem Intimidação)
        ficha_barb = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "barbaro",
                "nivel": 4,
                "atributos_base": self._attrs_base_padrao(),
                "seed": 22,
            }
        )
        habs_apoio_barb = [
            h["nome"] for h in ficha_barb["habilidades"]["classe"] if h.get("classe_origem_id") == "barbaro"
        ]
        self.assertIn("Senso de Combate", habs_apoio_barb)
        self.assertIn("Caçador de Cervos", habs_apoio_barb)
        self.assertIn("Instinto Primitivo", habs_apoio_barb)
        self.assertNotIn("Intimidação", habs_apoio_barb)

        # Clérigo / ½ Druida Nv. 4 (apoio Nv. 2): Druida de apoio NÃO aprende Druídico e perde Forma do Totem
        ficha_druida = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "clerigo",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "druida",
                "nivel": 4,
                "atributos_base": self._attrs_base_padrao(),
                "auto_completar_feiticos": True,
                "seed": 23,
            }
        )
        self.assertNotIn("Druídico", ficha_druida["cabecalho"]["idiomas"])
        habs_apoio_druida = [
            h["nome"] for h in ficha_druida["habilidades"]["classe"] if h.get("classe_origem_id") == "druida"
        ]
        self.assertNotIn("Forma do Totem", habs_apoio_druida)
        # Clérigo Nv. 4 + Druida Nv. 2 possuem ambos listas divinas consolidadas
        self.assertTrue(ficha_druida["magias"]["conjurador"])

        # Combatente / ½ Cavaleiro Nv. 4: ganha apenas Equitação
        ficha_cav = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "cavaleiro",
                "nivel": 4,
                "atributos_base": self._attrs_base_padrao(),
                "seed": 24,
            }
        )
        habs_apoio_cav = [
            h["nome"] for h in ficha_cav["habilidades"]["classe"] if h.get("classe_origem_id") == "cavaleiro"
        ]
        self.assertEqual(habs_apoio_cav, ["Equitação"])

    def test_classe_e_meia_restricoes_oficiais(self) -> None:
        """Verifica todas as restrições oficiais de Classe-e-Meia (p. 85)."""
        base = {
            "atributos_base": self._attrs_base_padrao(),
            "nivel": 2,
            "modo_classe": "classe_e_meia",
        }

        # Paladino nunca pode ser classe de apoio
        with self.assertRaises(ValueError):
            gerar_ficha_cc({**base, "raca_id": "humano", "classe_id": "combatente", "classe_apoio_id": "paladino"})

        # Trapaceiro e Assassino não podem apoiar Cavaleiro ou Paladino
        for apoio in ("trapaceiro", "assassino"):
            for princ in ("cavaleiro", "paladino"):
                with self.assertRaises(ValueError):
                    gerar_ficha_cc({**base, "raca_id": "humano", "classe_id": princ, "classe_apoio_id": apoio})

        # Bárbaro não pode se alinhar com Mago ou Ilusionista
        with self.assertRaises(ValueError):
            gerar_ficha_cc({**base, "raca_id": "humano", "classe_id": "barbaro", "classe_apoio_id": "mago"})
        with self.assertRaises(ValueError):
            gerar_ficha_cc({**base, "raca_id": "humano", "classe_id": "ilusionista", "classe_apoio_id": "barbaro"})

        # Mago apoiando Paladino: bloqueado para Humano, permitido para Elfo
        with self.assertRaises(ValueError):
            gerar_ficha_cc({**base, "raca_id": "humano", "classe_id": "paladino", "classe_apoio_id": "mago"})

        ficha_elfo = gerar_ficha_cc(
            {**base, "raca_id": "elfo", "classe_id": "paladino", "classe_apoio_id": "mago", "auto_completar_feiticos": True}
        )
        self.assertEqual(ficha_elfo["cabecalho"]["classe_nome"], "Paladino / ½ Mago")

    def test_dupla_conjuracao_e_exportadores_flask(self) -> None:
        """Dupla conjuração (Clérigo/Mago), endpoints /api/cc/opcoes, /api/cc/gerar e exportação em todos os formatos."""
        resp_op = self.client.get("/api/cc/opcoes")
        self.assertEqual(resp_op.status_code, 200)
        op = resp_op.get_json()
        self.assertEqual(
            [m["id"] for m in op["modos_classe"]],
            ["simples", "multiclasse", "classe_e_meia", "classe_e_meia_tardia"],
        )
        self.assertIn("multiclasse_regras", op)

        resp_html = self.client.get("/cc")
        self.assertEqual(resp_html.status_code, 200)
        html_txt = resp_html.get_data(as_text=True)
        self.assertIn("cc-modo-classe", html_txt)
        self.assertIn("cc-box-multiclasse", html_txt)
        self.assertIn("cc-box-classe-e-meia", html_txt)

        payload_dupla = {
            "nome": "Vaelor",
            "raca_id": "humano",
            "classe_id": "clerigo",
            "modo_classe": "multiclasse",
            "classes_secundarias_ids": ["mago"],
            "nivel": 3,
            "atributos_base": self._attrs_base_padrao(),
            "auto_completar_feiticos": True,
            "seed": 99,
        }
        resp_ger = self.client.post("/api/cc/gerar", json=payload_dupla)
        self.assertEqual(resp_ger.status_code, 200)
        ficha = resp_ger.get_json()

        mag = ficha["magias"]
        self.assertTrue(mag["conjurador"])
        self.assertEqual(len(mag["conjuracoes_por_classe"]), 2)
        # Ambos os círculos 0 e 1 possuem espaços consolidados > de 1 só classe
        self.assertGreaterEqual(mag["espacos_por_circulo"]["1"]["total"], 4)

        # Exportadores TXT, DOCX, TXT-PDF e PDF Oficial
        txt = exportar_ficha_cc_txt(ficha)
        self.assertIn("Clérigo / Mago", txt)
        self.assertIn("Regras de Multiclasse", txt)

        docx_bytes = exportar_ficha_cc_docx(ficha)
        with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
            doc_xml = zf.read("word/document.xml").decode("utf-8")
        self.assertIn("Clérigo / Mago", doc_xml)

        txt_pdf_bytes = exportar_ficha_cc_txt_pdf(ficha)
        doc_txt = pymupdf.open(stream=txt_pdf_bytes, filetype="pdf")
        try:
            self.assertIn("Clérigo / Mago", "".join(p.get_text("text") for p in doc_txt))
        finally:
            doc_txt.close()

        pdf_bytes = exportar_ficha_cc_pdf(ficha)
        doc_of = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        try:
            self.assertIn("Clérigo / Mago", doc_of[0].get_text("text"))
        finally:
            doc_of.close()

    def test_classe_e_meia_tardia_pos_nivel_1(self) -> None:
        """Valida Classe-e-Meia Tardia: bloqueio no Nv. 1, cálculo de apoio, XP, PV por fase, magias e progressão."""
        from motor.motor_cc import gerar_personagem_procedural_cc, subir_nivel_ficha_cc
        from motor.motor_cc.dados import mapa_classes
        from motor.motor_cc.multiclasse import calcular_nivel_apoio

        attrs = self._attrs_base_padrao()
        attrs["inteligencia"] = 14

        # 1. Bloqueada no nível 1 (API e motor)
        with self.assertRaises(ValueError):
            gerar_ficha_cc(
                {
                    "raca_id": "humano",
                    "classe_id": "combatente",
                    "modo_classe": "classe_e_meia_tardia",
                    "classe_apoio_id": "mago",
                    "nivel": 1,
                    "atributos_base": attrs,
                }
            )
        r_nv1 = self.client.post(
            "/api/cc/gerar",
            json={
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "classe_e_meia_tardia",
                "classe_apoio_id": "mago",
                "nivel": 1,
                "atributos_base": attrs,
            },
        )
        self.assertEqual(r_nv1.status_code, 400)

        # 2. Progressão do nível de apoio a partir da entrada no nível 4
        esperados_apoio = {4: 0, 5: 1, 6: 1, 7: 2, 8: 2, 9: 3}
        for nv, ap_esp in esperados_apoio.items():
            self.assertEqual(calcular_nivel_apoio(nv, "classe_e_meia_tardia", 4), ap_esp)

        # 3. Ficha gerada no Nv. 7 com entrada no Nv. 4: PV usa d10 nos níveis 1..4 e d8 nos níveis 5..7
        f7 = gerar_ficha_cc(
            {
                "nome": "Aldric Tardio",
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "classe_e_meia_tardia",
                "classe_apoio_id": "mago",
                "nivel": 7,
                "nivel_entrada_apoio": 4,
                "atributos_base": attrs,
                "escudo_id": "escudo_medio_de_aco",
                "auto_completar_feiticos": True,
                "seed": 42,
            }
        )
        cab = f7["cabecalho"]
        self.assertEqual(cab["modo_classe"], "classe_e_meia_tardia")
        self.assertEqual(cab["rotulo_modo_classe"], "Classe-e-Meia Tardia")
        self.assertEqual(cab["classe_nome"], "Combatente / ½ Mago")
        self.assertEqual(cab["nivel_entrada_apoio"], 4)
        self.assertEqual(cab["nivel_apoio"], 2)

        # PPE exato: Combatente Nv.7 + metade da diferença do Mago entre Nv.7 e Nv.4
        cls_map = mapa_classes()
        ppe_comb_7 = next(l["ppe"] for l in cls_map["combatente"]["progressao"] if l["nivel"] == 7)
        ppe_mago_7 = next(l["ppe"] for l in cls_map["mago"]["progressao"] if l["nivel"] == 7)
        ppe_mago_4 = next(l["ppe"] for l in cls_map["mago"]["progressao"] if l["nivel"] == 4)
        self.assertEqual(cab["exp"], ppe_comb_7 + ((ppe_mago_7 - ppe_mago_4) // 2))

        # PV: d10 (1..10) nos níveis 1..4 e d8 (1..8) nos níveis 5..7
        self.assertEqual(f7["combate"]["pv"]["dado_vida"], "d10→d8")
        self.assertEqual(f7["combate"]["pv"]["dado_vida_evolucao"], "d8")
        for ent in f7["combate"]["pv"]["por_nivel"][4:]:
            self.assertLessEqual(int(ent["rolagem"]), 8)

        # Escudo permitido pela classe principal (Combatente) e 2º nível de mago para espaços
        self.assertIsNotNone(f7["equipamentos"]["escudo"])
        self.assertEqual(f7["magias"]["espacos_por_circulo"]["1"]["total"], 4)

        # 4. Evolução via subir_nivel_ficha_cc a partir do Nv. 4 preservando nivel_entrada_apoio
        f4 = gerar_ficha_cc(
            {
                "nome": "Aldric Tardio",
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "classe_e_meia_tardia",
                "classe_apoio_id": "mago",
                "nivel": 4,
                "nivel_entrada_apoio": 4,
                "atributos_base": attrs,
                "auto_completar_feiticos": True,
                "seed": 42,
            }
        )
        self.assertEqual(f4["cabecalho"]["nivel_apoio"], 0)
        self.assertEqual(f4["magias"]["espacos_por_circulo"], {"0": {"base": 2, "bonus_atributo": 0, "total": 2}})
        f5 = subir_nivel_ficha_cc(f4, novo_nivel=5, seed=43)
        self.assertEqual(f5["cabecalho"]["nivel_apoio"], 1)
        self.assertEqual(f5["cabecalho"]["nivel_entrada_apoio"], 4)
        self.assertEqual(f5["magias"]["espacos_por_circulo"]["1"]["total"], 3)

        # 5. Procedural em nível >= 2 + UI exibe opção cc-box-nivel-entrada-apoio
        fp = gerar_personagem_procedural_cc({"modo_classe": "classe_e_meia_tardia", "nivel": 6, "seed": 25})
        self.assertEqual(fp["cabecalho"]["modo_classe"], "classe_e_meia_tardia")
        self.assertGreaterEqual(fp["cabecalho"]["nivel_entrada_apoio"], 2)
        self.assertLessEqual(fp["cabecalho"]["nivel_entrada_apoio"], 6)

        txt = exportar_ficha_cc_txt(f7)
        self.assertIn("Classe-e-Meia Tardia", txt)
        self.assertIn("desde Nv. 4", txt)
        html_txt = self.client.get("/cc").get_data(as_text=True)
        self.assertIn("cc-box-nivel-entrada-apoio", html_txt)

    def test_multiclasse_bloqueia_classes_incompativeis(self) -> None:
        """Multiclasse bloqueia pares incompatíveis (ex.: Paladino + Trapaceiro) e exige Elfo/Meio-Elfo élfico quando aplicável."""
        attrs = self._attrs_base_padrao()
        incompativeis = [
            ("humano", "paladino", ["trapaceiro"]),
            ("humano", "paladino", ["assassino"]),
            ("humano", "paladino", ["druida"]),
            ("humano", "cavaleiro", ["trapaceiro"]),
            ("humano", "cavaleiro", ["assassino"]),
            ("humano", "cavaleiro", ["barbaro"]),
            ("humano", "barbaro", ["mago"]),
            ("humano", "barbaro", ["ilusionista"]),
            ("humano", "paladino", ["mago"]),
        ]
        for raca_id, princ, secs in incompativeis:
            with self.subTest(raca_id=raca_id, princ=princ, secs=secs):
                with self.assertRaises(ValueError):
                    gerar_ficha_cc(
                        {
                            "raca_id": raca_id,
                            "classe_id": princ,
                            "modo_classe": "multiclasse",
                            "classes_secundarias_ids": secs,
                            "nivel": 1,
                            "atributos_base": attrs,
                        }
                    )
                resp = self.client.post(
                    "/api/cc/gerar",
                    json={
                        "raca_id": raca_id,
                        "classe_id": princ,
                        "modo_classe": "multiclasse",
                        "classes_secundarias_ids": secs,
                        "nivel": 1,
                        "atributos_base": attrs,
                    },
                )
                self.assertEqual(resp.status_code, 400)

        ficha_elfo = gerar_ficha_cc(
            {
                "raca_id": "elfo",
                "classe_id": "paladino",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["mago"],
                "nivel": 1,
                "atributos_base": attrs,
                "auto_completar_feiticos": True,
                "seed": 55,
            }
        )
        self.assertEqual(ficha_elfo["cabecalho"]["classes_ids"], ["paladino", "mago"])

    def test_cabecalho_nivel_multiclasse_e_classe_e_meia_todos_exportadores(self) -> None:
        """Exibe nível do personagem + nível de Multiclasse/Classe-e-Meia (normal e tardia) em TXT, DOCX, TXT-PDF e PDF Oficial."""
        attrs = self._attrs_base_padrao()
        cenarios = [
            (
                {
                    "nome": "Multi2",
                    "raca_id": "elfo",
                    "classe_id": "combatente",
                    "modo_classe": "multiclasse",
                    "classes_secundarias_ids": ["mago"],
                    "nivel": 3,
                    "atributos_base": attrs,
                    "auto_completar_feiticos": True,
                    "seed": 10,
                },
                "3 / 3",
                "3 / 3 (Multiclasse)",
            ),
            (
                {
                    "nome": "Multi3",
                    "raca_id": "humano",
                    "classe_id": "combatente",
                    "modo_classe": "multiclasse",
                    "classes_secundarias_ids": ["clerigo", "trapaceiro"],
                    "nivel": 2,
                    "atributos_base": attrs,
                    "auto_completar_feiticos": True,
                    "seed": 11,
                },
                "2 / 2 / 2",
                "2 / 2 / 2 (Multiclasse)",
            ),
            (
                {
                    "nome": "MeiaNv4",
                    "raca_id": "humano",
                    "classe_id": "combatente",
                    "modo_classe": "classe_e_meia",
                    "classe_apoio_id": "mago",
                    "nivel": 4,
                    "atributos_base": attrs,
                    "auto_completar_feiticos": True,
                    "seed": 12,
                },
                "4 / 2 (Apoio)",
                "4 / Apoio 2 (Classe-e-Meia)",
            ),
            (
                {
                    "nome": "MeiaNv1",
                    "raca_id": "humano",
                    "classe_id": "combatente",
                    "modo_classe": "classe_e_meia",
                    "classe_apoio_id": "mago",
                    "nivel": 1,
                    "atributos_base": attrs,
                    "auto_completar_feiticos": True,
                    "seed": 13,
                },
                "1 / 0 (Apoio)",
                "1 / Apoio 0 (Classe-e-Meia)",
            ),
            (
                {
                    "nome": "MeiaTardia",
                    "raca_id": "humano",
                    "classe_id": "combatente",
                    "modo_classe": "classe_e_meia_tardia",
                    "classe_apoio_id": "mago",
                    "nivel": 7,
                    "nivel_entrada_apoio": 4,
                    "atributos_base": attrs,
                    "auto_completar_feiticos": True,
                    "seed": 14,
                },
                "7 / 2 (Apoio, Nv. 4+)",
                "7 / Apoio 2 (Classe-e-Meia Tardia, desde Nv. 4)",
            ),
        ]

        for payload, esperado_pdf_oficial, esperado_completo in cenarios:
            with self.subTest(nome=payload["nome"], modo=payload["modo_classe"]):
                ficha = gerar_ficha_cc(payload)

                txt = exportar_ficha_cc_txt(ficha)
                self.assertIn(f"Nível: {esperado_completo}", txt)

                docx_bytes = exportar_ficha_cc_docx(ficha)
                with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
                    doc_xml = zf.read("word/document.xml").decode("utf-8")
                self.assertIn(f"Nível {esperado_completo}", doc_xml)
                self.assertIn(f"Nv. {esperado_completo}", doc_xml)

                txt_pdf_bytes = exportar_ficha_cc_txt_pdf(ficha)
                doc_tp = pymupdf.open(stream=txt_pdf_bytes, filetype="pdf")
                try:
                    self.assertIn(f"Nv. {esperado_completo}", doc_tp[0].get_text("text"))
                finally:
                    doc_tp.close()

                pdf_bytes = exportar_ficha_cc_pdf(ficha)
                doc_of = pymupdf.open(stream=pdf_bytes, filetype="pdf")
                try:
                    self.assertIn(esperado_pdf_oficial, doc_of[0].get_text("text"))
                    if len(doc_of) > 1:
                        self.assertIn(f"Nv. {esperado_pdf_oficial}", doc_of[1].get_text("text"))
                finally:
                    doc_of.close()

    def _auditar_matematica_grimorio(self, ficha: dict) -> dict:
        """Garante que os espaços e quantidades de feitiços dos subgrupos batem 100% com o consolidado."""
        mag = ficha["magias"]
        sec_mag = next(s for s in ficha["referencia_completa"] if s["id"] == "magias")
        sub_conjs = mag.get("conjuracoes_por_classe") or []

        for circ, esp in mag["espacos_por_circulo"].items():
            if sub_conjs:
                soma_esp = sum(
                    int((sc.get("espacos_por_circulo") or {}).get(circ, {}).get("total", 0))
                    for sc in sub_conjs
                )
                self.assertEqual(esp["total"], soma_esp, f"Divergência de espaços no círculo {circ}")

        for gr in sec_mag["grupos"]:
            circ = gr["circulo"]
            if "subgrupos" in gr:
                soma_itens = sum(len(sg["itens"]) for sg in gr["subgrupos"])
                self.assertEqual(soma_itens, len(gr["itens"]))
                self.assertEqual(soma_itens, len(mag["feiticos_por_circulo"][circ]))
        return sec_mag

    def test_grimorio_divisoria_por_classe_multiclasse_e_classe_e_meia(self) -> None:
        """Divide magias por classe dentro de cada círculo do Grimório em Multiclasse, Classe-e-Meia e Tardia."""
        from motor.motor_cc import subir_nivel_ficha_cc

        attrs = self._attrs_base_padrao()
        attrs["sabedoria"] = 15

        # 1. Multiclasse 2 conjuradoras: Mago / Clérigo Nv. 3 e Ilusionista / Druida Nv. 3
        for princ_id, princ_nome, sec_id, sec_nome in (
            ("mago", "Mago", "clerigo", "Clérigo"),
            ("ilusionista", "Ilusionista", "druida", "Druida"),
        ):
            with self.subTest(par=f"{princ_id}/{sec_id}"):
                ficha = gerar_ficha_cc(
                    {
                        "nome": f"Arcano_{princ_id}",
                        "raca_id": "humano",
                        "classe_id": princ_id,
                        "modo_classe": "multiclasse",
                        "classes_secundarias_ids": [sec_id],
                        "nivel": 3,
                        "atributos_base": attrs,
                        "auto_completar_feiticos": True,
                        "seed": 31,
                    }
                )
                sec_mag = self._auditar_matematica_grimorio(ficha)
                grupos_por_circ = {g["circulo"]: g for g in sec_mag["grupos"]}
                self.assertIn("0", grupos_por_circ)
                self.assertIn("1", grupos_por_circ)
                for c_str in ("0", "1"):
                    sgs = grupos_por_circ[c_str]["subgrupos"]
                    self.assertEqual([sg["classe_id"] for sg in sgs], [princ_id, sec_id])
                    self.assertEqual(sgs[0]["papel"], "Classe Principal")
                    self.assertEqual(sgs[1]["papel"], "Classe Secundária")

                # Verifica ordem: Truques -> Principal -> Secundária -> 1º Círculo -> Principal -> Secundária
                txt = exportar_ficha_cc_txt(ficha)
                i_t0 = txt.index("Truques (Nível 0)")
                i_m0 = txt.index(f"[{princ_nome} (Classe Principal)", i_t0)
                i_c0 = txt.index(f"[{sec_nome} (Classe Secundária)", i_m0)
                i_t1 = txt.index("1º Círculo", i_c0)
                i_m1 = txt.index(f"[{princ_nome} (Classe Principal)", i_t1)
                i_c1 = txt.index(f"[{sec_nome} (Classe Secundária)", i_m1)
                self.assertLess(i_t0, i_m0)
                self.assertLess(i_m0, i_c0)
                self.assertLess(i_c0, i_t1)
                self.assertLess(i_t1, i_m1)
                self.assertLess(i_m1, i_c1)

                docx_bytes = exportar_ficha_cc_docx(ficha)
                with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
                    doc_xml = zf.read("word/document.xml").decode("utf-8")
                self.assertIn(f"▸ {princ_nome} (Classe Principal)", doc_xml)
                self.assertIn(f"▸ {sec_nome} (Classe Secundária)", doc_xml)

                for pdf_bytes in (exportar_ficha_cc_txt_pdf(ficha), exportar_ficha_cc_pdf(ficha)):
                    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
                    try:
                        full = "\n".join(p.get_text("text") for p in doc)
                    finally:
                        doc.close()
                    j_t0 = full.index("TRUQUES (NÍVEL 0)")
                    j_m0 = full.index(f"{princ_nome} (Classe Principal)", j_t0)
                    j_c0 = full.index(f"{sec_nome} (Classe Secundária)", j_m0)
                    j_t1 = full.index("1º CÍRCULO", j_c0)
                    j_m1 = full.index(f"{princ_nome} (Classe Principal)", j_t1)
                    j_c1 = full.index(f"{sec_nome} (Classe Secundária)", j_m1)
                    self.assertLess(j_t0, j_m0)
                    self.assertLess(j_m0, j_c0)
                    self.assertLess(j_c0, j_t1)
                    self.assertLess(j_t1, j_m1)
                    self.assertLess(j_m1, j_c1)

        # 2. Multiclasse 3 conjuradoras Humano: Mago / Clérigo / Druida Nv. 3
        ficha_tri = gerar_ficha_cc(
            {
                "nome": "Trino",
                "raca_id": "humano",
                "classe_id": "mago",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["clerigo", "druida"],
                "nivel": 3,
                "atributos_base": attrs,
                "auto_completar_feiticos": True,
                "seed": 32,
            }
        )
        sec_tri = self._auditar_matematica_grimorio(ficha_tri)
        for gr in sec_tri["grupos"]:
            self.assertEqual(
                [sg["papel"] for sg in gr["subgrupos"]],
                ["Classe Principal", "Classe Secundária", "Classe Terciária"],
            )

        # 3. Classe-e-Meia normal (Nv. 1 e Nv. 4) e Tardia (Nv. 7, entrada Nv. 4)
        f_meia_1 = gerar_ficha_cc(
            {
                "nome": "Meia1",
                "raca_id": "humano",
                "classe_id": "mago",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "clerigo",
                "nivel": 1,
                "atributos_base": attrs,
                "auto_completar_feiticos": True,
                "seed": 33,
            }
        )
        sec_m1 = self._auditar_matematica_grimorio(f_meia_1)
        g_m1 = {g["circulo"]: g for g in sec_m1["grupos"]}
        self.assertEqual([sg["papel"] for sg in g_m1["0"]["subgrupos"]], ["Classe Principal", "Classe de Apoio • Nv. 0"])
        self.assertEqual([sg["papel"] for sg in g_m1["1"]["subgrupos"]], ["Classe Principal"])

        f_meia_4 = gerar_ficha_cc(
            {
                "nome": "Meia4",
                "raca_id": "humano",
                "classe_id": "mago",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "clerigo",
                "nivel": 4,
                "atributos_base": attrs,
                "auto_completar_feiticos": True,
                "seed": 34,
            }
        )
        sec_m4 = self._auditar_matematica_grimorio(f_meia_4)
        g_m4 = {g["circulo"]: g for g in sec_m4["grupos"]}
        for c_str in ("0", "1"):
            self.assertEqual([sg["papel"] for sg in g_m4[c_str]["subgrupos"]], ["Classe Principal", "Classe de Apoio • Nv. 2"])
        self.assertEqual([sg["papel"] for sg in g_m4["2"]["subgrupos"]], ["Classe Principal"])

        f_tardia = gerar_ficha_cc(
            {
                "nome": "Tardia7",
                "raca_id": "humano",
                "classe_id": "mago",
                "modo_classe": "classe_e_meia_tardia",
                "classe_apoio_id": "clerigo",
                "nivel": 7,
                "nivel_entrada_apoio": 4,
                "atributos_base": attrs,
                "auto_completar_feiticos": True,
                "seed": 35,
            }
        )
        sec_t = self._auditar_matematica_grimorio(f_tardia)
        self.assertEqual(
            [sg["papel"] for sg in sec_t["grupos"][0]["subgrupos"]],
            ["Classe Principal", "Classe de Apoio • Nv. 2 (desde Nv. 4)"],
        )
        txt_t = exportar_ficha_cc_txt(f_tardia)
        self.assertIn("Clérigo (Classe de Apoio • Nv. 2 (desde Nv. 4))", txt_t)
        with zipfile.ZipFile(io.BytesIO(exportar_ficha_cc_docx(f_tardia)), "r") as zf_t:
            self.assertIn(
                "▸ Clérigo (Classe de Apoio • Nv. 2 (desde Nv. 4))",
                zf_t.read("word/document.xml").decode("utf-8"),
            )
        for pdf_bytes in (exportar_ficha_cc_txt_pdf(f_tardia), exportar_ficha_cc_pdf(f_tardia)):
            doc_t = pymupdf.open(stream=pdf_bytes, filetype="pdf")
            try:
                full_t = "\n".join(p.get_text("text") for p in doc_t)
            finally:
                doc_t.close()
            self.assertIn("Clérigo (Classe de Apoio * Nv. 2 (desde Nv. 4))", full_t)

        # 4. Classe Única NÃO deve gerar subgrupos
        f_simples = gerar_ficha_cc(
            {
                "nome": "MagoSimples",
                "raca_id": "humano",
                "classe_id": "mago",
                "modo_classe": "simples",
                "nivel": 3,
                "atributos_base": attrs,
                "auto_completar_feiticos": True,
                "seed": 36,
            }
        )
        sec_s = self._auditar_matematica_grimorio(f_simples)
        for gr in sec_s["grupos"]:
            self.assertNotIn("subgrupos", gr)

        # 5. Subir de nível em Mago / Clérigo (Nv. 2 -> Nv. 3) mantém integridade matemática e subgrupos
        f_nv2 = gerar_ficha_cc(
            {
                "nome": "EvolMulti",
                "raca_id": "humano",
                "classe_id": "mago",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["clerigo"],
                "nivel": 2,
                "atributos_base": attrs,
                "auto_completar_feiticos": True,
                "seed": 37,
            }
        )
        f_nv3 = subir_nivel_ficha_cc(f_nv2, novo_nivel=3, seed=38)
        sec_nv3 = self._auditar_matematica_grimorio(f_nv3)
        for gr in sec_nv3["grupos"]:
            self.assertEqual([sg["classe_id"] for sg in gr["subgrupos"]], ["mago", "clerigo"])

    def test_interacoes_cruzadas_equipamentos_e_kit_procedural_multiclasse(self) -> None:
        """Valida avisos cruzados (Mago/Clérigo, Druida metal, Trapaceiro/Explorador armadura, Escudo em Classe-e-Meia) e kit procedural."""
        from motor.motor_cc import gerar_personagem_procedural_cc, subir_nivel_ficha_cc
        from motor.motor_cc.proficiencias import obter_proficiencias_classe_cc

        attrs = self._attrs_base_padrao()

        # 1. Mago / Clérigo com armadura e escudo: avisa +CA na JP e bloqueio de escudo arcano
        f_mc = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "mago",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["clerigo"],
                "nivel": 3,
                "atributos_base": attrs,
                "armadura_id": "cota_de_malha_completa",
                "escudo_id": "escudo_medio_de_aco",
                "auto_completar_feiticos": True,
                "seed": 41,
            }
        )
        self.assertTrue(any("Jogada de Proteção" in a for a in f_mc["avisos"]))
        self.assertTrue(any("uso de escudo impede" in a for a in f_mc["avisos"]))

        # 2. Combatente / Druida com metal -> aviso druídico; procedural escolhe armadura natural e escudo de madeira
        f_cd = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["druida"],
                "nivel": 3,
                "atributos_base": attrs,
                "armadura_id": "cota_de_malha_completa",
                "escudo_id": "escudo_medio_de_aco",
                "auto_completar_feiticos": True,
                "seed": 42,
            }
        )
        self.assertTrue(any("druídica" in a for a in f_cd["avisos"]))

        fp_cd = gerar_personagem_procedural_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["druida"],
                "nivel": 3,
                "seed": 42,
            }
        )
        prof_dr = obter_proficiencias_classe_cc("druida")
        if fp_cd["equipamentos"]["armadura"]:
            self.assertIn(fp_cd["equipamentos"]["armadura"]["id"], prof_dr["armaduras"])
        if fp_cd["equipamentos"]["escudo"]:
            self.assertIn(fp_cd["equipamentos"]["escudo"]["id"], prof_dr["escudos"])

        # 3. Combatente / Trapaceiro e Combatente / Explorador com Cota de Placas: avisos de furtividade e Combate Devastador
        f_ct = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["trapaceiro"],
                "nivel": 3,
                "atributos_base": attrs,
                "armadura_id": "cota_de_placas",
                "seed": 43,
            }
        )
        self.assertTrue(any("habilidades furtivas" in a for a in f_ct["avisos"]))

        f_ce = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["explorador"],
                "nivel": 3,
                "atributos_base": attrs,
                "armadura_id": "cota_de_placas",
                "armas_ids": ["espada_longa"],
                "especializacao_arma_id": "espada_longa",
                "seed": 44,
            }
        )
        self.assertTrue(any("Combate Devastador" in a for a in f_ce["avisos"]))
        self.assertEqual(f_ce["combate"]["ataques"][0]["especializacao_bonus"], 1)

        # 4. Trapaceiro / ½ Combatente com Escudo Grande: aviso explícito de escudo fora da Classe Principal
        f_tc = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "trapaceiro",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "combatente",
                "nivel": 4,
                "atributos_base": attrs,
                "escudo_id": "escudo_grande_de_aco",
                "seed": 45,
            }
        )
        self.assertTrue(any("Classe-e-Meia" in a and "Escudo" in a for a in f_tc["avisos"]))

        # 5. Adoção tardia de Druida por Combatente usando armadura metálica emite aviso cruzado
        f_comb1 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 1,
                "atributos_base": attrs,
                "armadura_id": "cota_de_malha_completa",
                "seed": 46,
            }
        )
        f_comb2 = subir_nivel_ficha_cc(f_comb1, novo_nivel=2, adotar_classe_apoio_id="druida", seed=47)
        self.assertTrue(any("druídica" in a for a in f_comb2["avisos"]))

        # 6. Procedural Mago / Clérigo evita escudo (para não travar magias arcanas)
        fp_mc = gerar_personagem_procedural_cc(
            {
                "raca_id": "humano",
                "classe_id": "mago",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["clerigo"],
                "nivel": 3,
                "seed": 48,
            }
        )
        self.assertIsNone(fp_mc["equipamentos"]["escudo"])

        # 7. UI /cc contém container de avisos ao vivo na Lojinha
        html_txt = self.client.get("/cc").get_data(as_text=True)
        self.assertIn("cc-loja-avisos-interacao", html_txt)

    def test_validacao_e_sorteio_aleatorio_disposicao_em_combinacoes(self) -> None:
        """Valida avisos de disposição incompatível e sorteio aleatório pela interseção das classes."""
        attrs = self._attrs_base_padrao()

        # 1. Combatente / Paladino com Caos/Mal gera aviso de Paladino (Lei/Bem)
        f_cp = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["paladino"],
                "nivel": 2,
                "atributos_base": attrs,
                "disposicao_id": "caos_mal",
                "seed": 60,
            }
        )
        self.assertTrue(any("Paladino" in a and "Lei/Bem" in a for a in f_cp["avisos"]))

        # 2. Clérigo / Druida com Caos/Mal gera aviso de Druida (Neutra)
        f_cd = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "clerigo",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["druida"],
                "nivel": 2,
                "atributos_base": attrs,
                "disposicao_id": "caos_mal",
                "auto_completar_feiticos": True,
                "seed": 61,
            }
        )
        self.assertTrue(any("Druida" in a and "Neutra" in a for a in f_cd["avisos"]))

        # 3. Combatente / ½ Assassino com Lei/Bem gera aviso de Assassino (não-Boa)
        f_ca = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "assassino",
                "nivel": 2,
                "atributos_base": attrs,
                "disposicao_id": "lei_bem",
                "seed": 62,
            }
        )
        self.assertTrue(any("Assassino" in a and "não-Boa" in a for a in f_ca["avisos"]))

        # 4. Sorteio 'aleatorio' em gerar_ficha_cc respeita interseção de todas as classes
        for s in range(1, 10):
            f_pal_ale = gerar_ficha_cc(
                {
                    "raca_id": "humano",
                    "classe_id": "combatente",
                    "modo_classe": "multiclasse",
                    "classes_secundarias_ids": ["paladino"],
                    "nivel": 2,
                    "atributos_base": attrs,
                    "disposicao_id": "aleatorio",
                    "seed": 100 + s,
                }
            )
            self.assertEqual(f_pal_ale["cabecalho"]["disposicao_id"], "lei_bem")
            self.assertFalse(any("Disposição incompatível" in a for a in f_pal_ale["avisos"]))

        intersecao_druida_assassino = {"lei_neutro", "neutro", "neutro_mal", "caos_neutro"}
        for s in range(1, 21):
            f_da = gerar_ficha_cc(
                {
                    "raca_id": "humano",
                    "classe_id": "druida",
                    "modo_classe": "multiclasse",
                    "classes_secundarias_ids": ["assassino"],
                    "nivel": 2,
                    "atributos_base": attrs,
                    "disposicao_id": "aleatorio",
                    "auto_completar_feiticos": True,
                    "seed": 200 + s,
                }
            )
            self.assertIn(f_da["cabecalho"]["disposicao_id"], intersecao_druida_assassino)
            self.assertFalse(any("Disposição incompatível" in a for a in f_da["avisos"]))

        # 5. Procedural Druida / Assassino sorteia dentro da interseção válida sem aviso
        for s in range(1, 15):
            fp_da = gerar_personagem_procedural_cc(
                {
                    "raca_id": "humano",
                    "classe_id": "druida",
                    "modo_classe": "multiclasse",
                    "classes_secundarias_ids": ["assassino"],
                    "nivel": 2,
                    "seed": 300 + s,
                }
            )
            self.assertIn(fp_da["cabecalho"]["disposicao_id"], intersecao_druida_assassino)
            self.assertFalse(any("Disposição incompatível" in a for a in fp_da["avisos"]))

        # 6. Classe-e-Meia Tardia: Combatente Lei/Bem adotando Assassino recebe aviso de disposição incompatível
        f_base = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 1,
                "atributos_base": attrs,
                "disposicao_id": "lei_bem",
                "seed": 63,
            }
        )
        f_tardia = subir_nivel_ficha_cc(f_base, novo_nivel=2, adotar_classe_apoio_id="assassino", seed=64)
        self.assertTrue(any("Disposição incompatível com Assassino" in a for a in f_tardia["avisos"]))

    def test_feiticos_por_classe_compartilhados_e_previas_ui_manual(self) -> None:
        """Permite preparar a mesma magia compartilhada em 2 conjuradoras via feiticos_por_classe e valida scripts UI."""
        attrs = self._attrs_base_padrao()
        f_mc = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "mago",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["clerigo"],
                "nivel": 1,
                "atributos_base": attrs,
                "modo_feiticos": "manual",
                "feiticos_por_classe": {
                    "mago": {"0": ["luz"]},
                    "clerigo": {"0": ["luz"]},
                },
                "seed": 65,
            }
        )
        por_classe = {c["classe_conjuradora_id"]: c for c in f_mc["magias"]["conjuracoes_por_classe"]}
        mago_c0 = [f["id"] for f in por_classe["mago"]["feiticos_por_circulo"]["0"]]
        cler_c0 = [f["id"] for f in por_classe["clerigo"]["feiticos_por_circulo"]["0"]]
        self.assertIn("luz", mago_c0)
        self.assertIn("luz", cler_c0)

        from pathlib import Path

        attr_js = Path("static/js/cc/atributos.js").read_text(encoding="utf-8")
        mag_js = Path("static/js/cc/magias.js").read_text(encoding="utf-8")
        eq_js = Path("static/js/cc/equipamentos.js").read_text(encoding="utf-8")
        self.assertIn("obterBonusEpicosAtributosCliente", attr_js)
        self.assertIn("data-feitico-classe", mag_js)
        self.assertIn("obterBonusEpicosAtributosCliente", mag_js)
        self.assertIn("Movimento Rápido", eq_js)
        self.assertIn("obterBonusEpicosAtributosCliente", eq_js)


if __name__ == "__main__":
    unittest.main()
