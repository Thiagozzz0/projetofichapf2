"""Testes das mecânicas reais dos traços raciais (Meio-Orc, Elfo e Gnomo) em Castles & Crusades."""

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


class TestCCTracosRaciaisMecanicos(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def _attrs(self) -> dict[str, int]:
        return {
            "forca": 16,        # +2
            "destreza": 16,     # +2
            "constituicao": 14, # +1
            "inteligencia": 14, # +1
            "sabedoria": 14,    # +1
            "carisma": 12,      # 0
        }

    def test_meio_orc_proeza_marcial_sem_armadura_e_progressao(self) -> None:
        """Meio-Orc recebe +1 na CA quando não usa armadura (acumula com Lutador) e não duplica ao subir nível."""
        attrs = self._attrs()

        # Meio-Orc Lutador Nv. 1 sem armadura: base 10 + 1 Lutador + 2 DES + 1 Proeza = 14
        f_lut = gerar_ficha_cc(
            {
                "raca_id": "meio_orc",
                "classe_id": "lutador",
                "nivel": 1,
                "atributos_base": attrs,
                "seed": 500,
            }
        )
        self.assertEqual(f_lut["combate"]["ca"]["bonus_proeza_marcial"], 1)
        self.assertEqual(f_lut["combate"]["ca"]["total"], 14)

        # Ao subir para Nv. 2 (Lutador ganha +2 CA corporal): 10 + 2 Lutador + 2 DES + 1 Proeza = 15 (sem duplicar Proeza)
        f_lut2 = subir_nivel_ficha_cc(f_lut, novo_nivel=2, seed=501)
        self.assertEqual(f_lut2["combate"]["ca"]["bonus_proeza_marcial"], 1)
        self.assertEqual(f_lut2["combate"]["ca"]["total"], 15)

        # Meio-Orc Bárbaro Nv. 1 sem armadura: base 10 + 2 DES + 1 Proeza = 13
        f_barb_sem = gerar_ficha_cc(
            {
                "raca_id": "meio_orc",
                "classe_id": "barbaro",
                "nivel": 1,
                "atributos_base": attrs,
                "seed": 502,
            }
        )
        self.assertEqual(f_barb_sem["combate"]["ca"]["bonus_proeza_marcial"], 1)
        self.assertEqual(f_barb_sem["combate"]["ca"]["total"], 13)

        # Meio-Orc Bárbaro com armadura de couro (+2): não ganha Proeza Marcial (10 + 2 + 2 = 14)
        f_barb_com = gerar_ficha_cc(
            {
                "raca_id": "meio_orc",
                "classe_id": "barbaro",
                "nivel": 1,
                "atributos_base": attrs,
                "modo_equipamentos": "manual",
                "armadura_id": "armadura_de_couro",
                "seed": 503,
            }
        )
        self.assertEqual(f_barb_com["combate"]["ca"]["bonus_proeza_marcial"], 0)
        self.assertEqual(f_barb_com["combate"]["ca"]["total"], 14)

    def test_elfo_treinamento_com_armas_ataque_sem_dano_e_acumulo(self) -> None:
        """Elfo recebe +1 ataque (sem +1 dano) na arma élfica escolhida, acumula com Combatente e preserva na subida."""
        attrs = self._attrs()  # Elfo: DES 17 (+2), CON 13 (+1), FOR 16 (+2)

        # Trapaceiro Nv. 1 (BpA 0) com arco_longo e espada_longa; treino em arco_longo
        f_elf = gerar_ficha_cc(
            {
                "raca_id": "elfo",
                "classe_id": "trapaceiro",
                "nivel": 1,
                "atributos_base": attrs,
                "modo_equipamentos": "manual",
                "armas_ids": ["espada_longa", "arco_longo"],
                "treinamento_arma_elfo_id": "arco_longo",
                "seed": 510,
            }
        )
        self.assertEqual(f_elf["cabecalho"]["treinamento_arma_elfo_id"], "arco_longo")
        atq_arco = next(a for a in f_elf["combate"]["ataques"] if a["id"] == "arco_longo")
        atq_esp = next(a for a in f_elf["combate"]["ataques"] if a["id"] == "espada_longa")
        self.assertEqual(atq_arco["treinamento_elfo_bonus"], 1)
        self.assertEqual(atq_arco["total_ataque"], 0 + 2 + 1)
        self.assertEqual(atq_arco["total_dano"], "1d6")
        self.assertEqual(atq_esp["treinamento_elfo_bonus"], 0)
        self.assertEqual(atq_esp["total_ataque"], 0 + 2)

        # Subida de nível preserva treinamento_arma_elfo_id e o +1 ataque
        f_elf2 = subir_nivel_ficha_cc(f_elf, novo_nivel=2, seed=511)
        atq_arco2 = next(a for a in f_elf2["combate"]["ataques"] if a["id"] == "arco_longo")
        self.assertEqual(atq_arco2["treinamento_elfo_bonus"], 1)
        self.assertEqual(atq_arco2["total_ataque"], 1 + 2 + 1)

        # Acumula com Especialização em Armas do Combatente (espada_longa: +1 Esp + 1 Elfo no atq; +1 Esp no dano)
        f_comb = gerar_ficha_cc(
            {
                "raca_id": "elfo",
                "classe_id": "combatente",
                "nivel": 1,
                "atributos_base": attrs,
                "modo_equipamentos": "manual",
                "armas_ids": ["espada_longa"],
                "especializacao_arma_id": "espada_longa",
                "treinamento_arma_elfo_id": "espada_longa",
                "seed": 512,
            }
        )
        atq_comb = next(a for a in f_comb["combate"]["ataques"] if a["id"] == "espada_longa")
        self.assertEqual(atq_comb["total_ataque"], 1 + 2 + 1 + 1)  # BpA 1 + FOR 2 + Esp 1 + Elfo 1
        self.assertEqual(atq_comb["total_dano"], "1d8+3")          # FOR 2 + Esp 1 (sem dano élfico)

        # Arma não élfica deve falhar com ValueError
        with self.assertRaises(ValueError):
            gerar_ficha_cc(
                {
                    "raca_id": "elfo",
                    "classe_id": "combatente",
                    "nivel": 1,
                    "atributos_base": attrs,
                    "treinamento_arma_elfo_id": "machado_de_batalha",
                    "seed": 513,
                }
            )

        # Procedural Elfo sempre escolhe uma arma válida em treinamento_arma_elfo_id
        fp_elfo = gerar_personagem_procedural_cc({"raca_id": "elfo", "classe_id": "explorador", "nivel": 3, "seed": 514})
        self.assertIn(
            fp_elfo["cabecalho"]["treinamento_arma_elfo_id"],
            {"arco_longo_composto", "arco_curto_composto", "arco_longo", "arco_curto", "espada_longa", "espada_curta"},
        )

    def test_gnomo_feiticos_inatos_nao_conjurador_conjurador_e_exportadores(self) -> None:
        """Gnomo (Combatente ou Mago) expõe os 3 feitiços inatos em magias, referência completa e nos 4 exportadores."""
        attrs = self._attrs()

        f_gnomo_comb = gerar_ficha_cc(
            {
                "nome": "Boddynock Físico",
                "raca_id": "gnomo",
                "classe_id": "combatente",
                "nivel": 1,
                "atributos_base": attrs,
                "seed": 520,
            }
        )
        inatos = f_gnomo_comb["magias"]["feiticos_inatos_raciais"]
        self.assertEqual([x["id"] for x in inatos], ["orbes_dancantes", "som_fantasma", "prestidigitacao"])

        # Gnomo Mago também mantém os 3 inatos adicionais e não perde na evolução
        f_gnomo_mago = gerar_ficha_cc(
            {
                "raca_id": "gnomo",
                "classe_id": "mago",
                "nivel": 1,
                "atributos_base": attrs,
                "auto_completar_feiticos": True,
                "seed": 521,
            }
        )
        self.assertEqual(len(f_gnomo_mago["magias"]["feiticos_inatos_raciais"]), 3)
        f_gnomo_mago2 = subir_nivel_ficha_cc(f_gnomo_mago, novo_nivel=2, seed=522)
        self.assertEqual(len(f_gnomo_mago2["magias"]["feiticos_inatos_raciais"]), 3)

        # Referência completa + exportadores exibem Feitiços Inatos mesmo para Combatente não-conjurador
        sec_mag = next(s for s in f_gnomo_comb["referencia_completa"] if s["id"] == "magias")
        self.assertTrue(any("Feitiços Inatos" in g["titulo"] for g in sec_mag["grupos"]))

        txt = exportar_ficha_cc_txt(f_gnomo_comb)
        self.assertIn("Feitiços Inatos (Gnomo — 1x/dia, Nv. 1): Orbes Dançantes, Som Fantasma, Prestidigitação", txt)

        docx_bytes = exportar_ficha_cc_docx(f_gnomo_comb)
        with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
            doc_xml = zf.read("word/document.xml").decode("utf-8")
        self.assertIn("Feitiços Inatos (Gnomo", doc_xml)
        self.assertIn("Orbes Dançantes", doc_xml)

        tp_bytes = exportar_ficha_cc_txt_pdf(f_gnomo_comb)
        doc_tp = pymupdf.open(stream=tp_bytes, filetype="pdf")
        try:
            full_tp = "\n".join(p.get_text("text") for p in doc_tp)
        finally:
            doc_tp.close()
        self.assertIn("Feitiços Inatos (Gnomo", full_tp)

        of_bytes = exportar_ficha_cc_pdf(f_gnomo_comb)
        doc_of = pymupdf.open(stream=of_bytes, filetype="pdf")
        try:
            full_of = "\n".join(p.get_text("text") for p in doc_of)
        finally:
            doc_of.close()
        self.assertIn("Orbes Dançantes", full_of)

        # GET /cc contém o seletor de Treinamento com Armas do Elfo
        html_cc = self.client.get("/cc").get_data(as_text=True)
        self.assertIn("cc-box-treinamento-elfo", html_cc)
        self.assertIn("cc-treinamento-arma-elfo", html_cc)
