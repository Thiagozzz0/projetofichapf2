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
        self.assertEqual([m["id"] for m in op["modos_classe"]], ["simples", "multiclasse", "classe_e_meia"])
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


if __name__ == "__main__":
    unittest.main()
