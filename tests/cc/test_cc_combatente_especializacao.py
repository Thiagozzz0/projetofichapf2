"""Testes da Especialização em Armas (Nv. 1–24) e Especialização Avançada do Combatente em C&C."""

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
from motor.motor_cc.conceitos import PAPEIS_POR_CLASSE


class TestCCCombatenteEspecializacao(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def _attrs(self) -> dict[str, int]:
        return {
            "forca": 16,       # +2
            "destreza": 14,    # +1
            "constituicao": 14,
            "inteligencia": 12,
            "sabedoria": 12,
            "carisma": 10,
        }

    def test_escala_matematica_niveis_1_a_24_acumulada_e_duas_armas(self) -> None:
        """Valida +1/+1 (N1-6), +2/+2 (N7-18), +3/+3 (N19+) e Avançada (+1/+1 N13, +2/+2 N19) acumulada ou em 2ª arma."""
        attrs = self._attrs()
        # Espada Longa (1d8) e Arco Longo (1d8)
        esperados_acum = {
            1: (1, 1, 1 + 2 + 1, "1d8+3", 2),
            6: (1, 1, 6 + 2 + 1, "1d8+3", 2),
            7: (2, 2, 7 + 2 + 2, "1d8+4", 2),
            13: (3, 3, 13 + 2 + 3, "1d8+5", 2),
            18: (3, 3, 18 + 2 + 3, "1d8+5", 2),
            19: (5, 5, 19 + 3 + 5, "1d8+8", 3),
            24: (5, 5, 24 + 3 + 5, "1d8+8", 3),
        }
        for nv, (b_esp, b_var, atq_esp, dano_esp, mod_for_esp) in esperados_acum.items():
            with self.subTest(modo="acumulada", nivel=nv):
                f = gerar_ficha_cc(
                    {
                        "raca_id": "humano",
                        "classe_id": "combatente",
                        "nivel": nv,
                        "atributos_base": attrs,
                        "armas_ids": ["espada_longa", "adaga"],
                        "especializacao_arma_id": "espada_longa",
                        "seed": 10 + nv,
                    }
                )
                atq_el = next(a for a in f["combate"]["ataques"] if a["id"] == "espada_longa")
                atq_ad = next(a for a in f["combate"]["ataques"] if a["id"] == "adaga")
                self.assertEqual(atq_el["especializacao_bonus"], b_esp)
                self.assertEqual(atq_el["var_ataque"], b_var)
                self.assertEqual(atq_el["total_ataque"], atq_esp)
                self.assertEqual(atq_el["total_dano"], dano_esp)
                self.assertEqual(atq_ad["especializacao_bonus"], 0)
                self.assertEqual(atq_ad["total_ataque"], nv + mod_for_esp)

        # Duas armas distintas no Nv. 13 (+2/+2 na 1ª, +1/+1 na 2ª) e no Nv. 19 (+3/+3 na 1ª, +2/+2 na 2ª)
        for nv, b1, b2, mod_for_esp in ((13, 2, 1, 2), (19, 3, 2, 3)):
            with self.subTest(modo="duas_armas", nivel=nv):
                f2 = gerar_ficha_cc(
                    {
                        "raca_id": "humano",
                        "classe_id": "combatente",
                        "nivel": nv,
                        "atributos_base": attrs,
                        "armas_ids": ["espada_longa", "arco_longo"],
                        "especializacao_arma_id": "espada_longa",
                        "especializacao_arma_avancada_id": "arco_longo",
                        "seed": 30 + nv,
                    }
                )
                esp_el = next(a for a in f2["combate"]["ataques"] if a["id"] == "espada_longa")
                esp_al = next(a for a in f2["combate"]["ataques"] if a["id"] == "arco_longo")
                self.assertEqual(esp_el["especializacao_bonus"], b1)
                self.assertEqual(esp_el["total_ataque"], nv + mod_for_esp + b1)
                self.assertEqual(esp_el["total_dano"], f"1d8+{mod_for_esp + b1}")
                self.assertEqual(esp_al["especializacao_bonus"], b2)
                self.assertEqual(esp_al["total_ataque"], nv + 1 + b2)
                self.assertEqual(esp_al["total_dano"], f"{esp_al['dano_base']}+{b2}")

    def test_multiclasse_e_classe_e_meia_principal_e_apoio(self) -> None:
        """Valida Combatente em Multiclasse, Classe-e-Meia (Principal e Apoio Nv. 0/1/7) e restrição da Classe Principal."""
        attrs = self._attrs()

        # Classe-e-Meia com Combatente como apoio: Nv. 1 -> Apoio Nv. 0 (bônus 0); Nv. 2 -> Apoio Nv. 1 (+1/+1); Nv. 14 -> Apoio Nv. 7 (+2/+2)
        for nv, b_esp, nv_ap in ((1, 0, 0), (2, 1, 1), (14, 2, 7)):
            f = gerar_ficha_cc(
                {
                    "raca_id": "humano",
                    "classe_id": "explorador",
                    "modo_classe": "classe_e_meia",
                    "classe_apoio_id": "combatente",
                    "nivel": nv,
                    "atributos_base": attrs,
                    "armas_ids": ["espada_longa"],
                    "especializacao_arma_id": "espada_longa",
                    "seed": 50 + nv,
                }
            )
            esp = f["combate"]["especializacao_armas"]
            self.assertEqual(esp["nivel_combatente"], nv_ap)
            self.assertFalse(esp["tem_avancada"])
            atq = f["combate"]["ataques"][0]
            self.assertEqual(atq["especializacao_bonus"], b_esp)

        # Clérigo / ½ Combatente Nv. 4: Clérigo não usa espada_longa -> deve rejeitar com ValueError
        with self.assertRaises(ValueError):
            gerar_ficha_cc(
                {
                    "raca_id": "humano",
                    "classe_id": "clerigo",
                    "modo_classe": "classe_e_meia",
                    "classe_apoio_id": "combatente",
                    "nivel": 4,
                    "atributos_base": attrs,
                    "especializacao_arma_id": "espada_longa",
                }
            )

        # Clérigo / ½ Combatente Nv. 4 com maça pesada (permitida ao Clérigo) -> +1/+1
        f_cl = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "clerigo",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "combatente",
                "nivel": 4,
                "atributos_base": attrs,
                "armas_ids": ["maca_pesada"],
                "especializacao_arma_id": "maca_pesada",
                "seed": 61,
            }
        )
        self.assertEqual(f_cl["combate"]["ataques"][0]["especializacao_bonus"], 1)

    def test_procedural_compra_arma_especializada_e_alinha_com_conceito(self) -> None:
        """Procedural escolhe arma coerente com o conceito do Combatente, compra essa arma e aplica o bônus."""
        for papel_obj in PAPEIS_POR_CLASSE["combatente"]:
            pid = papel_obj["id"]
            with self.subTest(papel=pid):
                f = gerar_personagem_procedural_cc(
                    {
                        "classe_id": "combatente",
                        "papel_classe": pid,
                        "raca_id": "humano",
                        "nivel": 7,
                        "seed": 700,
                    }
                )
                esp = f["combate"]["especializacao_armas"]
                self.assertIsNotNone(esp)
                self.assertTrue(esp["ativa"])
                arma_esp_id = esp["arma_id"]
                self.assertIn(arma_esp_id, papel_obj["armas_primarias"])
                armas_compradas = [a["id"] for a in f["equipamentos"]["armas"]]
                self.assertIn(arma_esp_id, armas_compradas)
                atq = next(a for a in f["combate"]["ataques"] if a["id"] == arma_esp_id)
                self.assertEqual(atq["especializacao_bonus"], 2)

        # Raça pequena (Pequenino) + Destruidor (armas grandes) ainda compra uma arma válida e aplica bônus
        f_peq = gerar_personagem_procedural_cc(
            {
                "classe_id": "combatente",
                "papel_classe": "duas_maos",
                "raca_id": "pequenino",
                "nivel": 1,
                "seed": 701,
            }
        )
        arma_peq = f_peq["combate"]["especializacao_armas"]["arma_id"]
        self.assertIn(arma_peq, [a["id"] for a in f_peq["equipamentos"]["armas"]])
        atq_peq = next(a for a in f_peq["combate"]["ataques"] if a["id"] == arma_peq)
        self.assertEqual(atq_peq["especializacao_bonus"], 1)

    def test_progressao_e_adocao_tardia_atualizam_bonus_automaticamente(self) -> None:
        """subir_nivel_ficha_cc preserva a arma escolhida e escala Nv. 1 -> 7 -> 13 -> 19."""
        attrs = self._attrs()
        f1 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 1,
                "atributos_base": attrs,
                "armas_ids": ["espada_longa"],
                "especializacao_arma_id": "espada_longa",
                "seed": 80,
            }
        )
        self.assertEqual(f1["combate"]["ataques"][0]["especializacao_bonus"], 1)

        f7 = subir_nivel_ficha_cc(f1, novo_nivel=7, seed=81)
        self.assertEqual(f7["combate"]["ataques"][0]["especializacao_bonus"], 2)
        self.assertEqual(f7["combate"]["ataques"][0]["total_ataque"], 7 + 2 + 2)

        f13 = subir_nivel_ficha_cc(f7, novo_nivel=13, seed=82)
        self.assertEqual(f13["combate"]["ataques"][0]["especializacao_bonus"], 3)
        self.assertEqual(f13["combate"]["especializacao_armas"]["arma_avancada_id"], "espada_longa")

        f19 = subir_nivel_ficha_cc(f13, novo_nivel=19, seed=83)
        self.assertEqual(f19["combate"]["ataques"][0]["especializacao_bonus"], 5)
        self.assertEqual(f19["combate"]["ataques"][0]["total_dano"], "1d8+8")

        # Adoção tardia de Combatente como apoio no Nv. 4 via endpoint /api/cc/subir-nivel
        f_exp3 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "explorador",
                "nivel": 3,
                "atributos_base": attrs,
                "armas_ids": ["espada_longa"],
                "seed": 84,
            }
        )
        resp_ad = self.client.post(
            "/api/cc/subir-nivel",
            json={
                "ficha": f_exp3,
                "adotar_classe_apoio_id": "combatente",
                "especializacao_arma_id": "espada_longa",
                "seed": 85,
            },
        )
        self.assertEqual(resp_ad.status_code, 200)
        f_exp4 = resp_ad.get_json()
        self.assertEqual(f_exp4["combate"]["especializacao_armas"]["arma_id"], "espada_longa")
        self.assertEqual(f_exp4["combate"]["ataques"][0]["especializacao_bonus"], 0)

        f_exp5 = subir_nivel_ficha_cc(f_exp4, novo_nivel=5, seed=86)
        self.assertEqual(f_exp5["combate"]["ataques"][0]["especializacao_bonus"], 1)

    def test_ui_modal_e_exportadores_exibem_especializacao(self) -> None:
        """Verifica presença do modal mobile-first em /cc e exibição nos 4 exportadores."""
        resp_html = self.client.get("/cc")
        self.assertEqual(resp_html.status_code, 200)
        html_txt = resp_html.get_data(as_text=True)
        self.assertIn("cc-modal-especializacao", html_txt)
        self.assertIn("cc-box-especializacao-combatente", html_txt)
        self.assertIn("btn-cc-esp-acumular", html_txt)

        f = gerar_ficha_cc(
            {
                "nome": "Sir Marcus",
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 7,
                "atributos_base": self._attrs(),
                "armas_ids": ["espada_longa"],
                "especializacao_arma_id": "espada_longa",
                "seed": 90,
            }
        )
        txt = exportar_ficha_cc_txt(f)
        self.assertIn("Especialização em Armas:", txt)
        self.assertIn("[Esp. +2/+2]", txt)

        docx_bytes = exportar_ficha_cc_docx(f)
        with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
            doc_xml = zf.read("word/document.xml").decode("utf-8")
        self.assertIn("Especialização em Armas", doc_xml)
        self.assertIn("[Esp. +2/+2]", doc_xml)

        txt_pdf = exportar_ficha_cc_txt_pdf(f)
        doc_tp = pymupdf.open(stream=txt_pdf, filetype="pdf")
        try:
            full_tp = "\n".join(p.get_text("text") for p in doc_tp)
        finally:
            doc_tp.close()
        self.assertIn("Especialização em Armas:", full_tp)
        self.assertIn("[Esp. +2/+2]", full_tp)

        of_pdf = exportar_ficha_cc_pdf(f)
        doc_of = pymupdf.open(stream=of_pdf, filetype="pdf")
        try:
            full_of = "\n".join(p.get_text("text") for p in doc_of)
        finally:
            doc_of.close()
        self.assertIn("ESPECIALIZAÇÃO EM ARMAS (COMBATENTE)", full_of.upper())
        self.assertIn("Espada, Longa: +2 ataque / +2 dano", full_of)

    def test_espaco_de_batalha_combatente_nv13_aplica_bonus_ca(self) -> None:
        """Espaço de Batalha (Combatente Nv. 13+) aplica +1 CA sem arma de 2 mãos e respeita progressão e combinações."""
        attrs = dict(self._attrs(), destreza=15)  # DES +1

        # 1. Combatente Nv. 13 com espada_longa (1 mão), sem armadura: 10 + 1 DES + 1 Espaço de Batalha = 12
        f13_1m = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 13,
                "atributos_base": attrs,
                "modo_equipamentos": "manual",
                "armas_ids": ["espada_longa"],
                "especializacao_arma_id": "espada_longa",
                "seed": 91,
            }
        )
        self.assertEqual(f13_1m["combate"]["ca"]["bonus_espaco_batalha"], 1)
        self.assertEqual(f13_1m["combate"]["ca"]["total"], 12)

        # 2. Combatente Nv. 13 com espada_duas_maos: bônus não se aplica (CA 11)
        f13_2m = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 13,
                "atributos_base": attrs,
                "modo_equipamentos": "manual",
                "armas_ids": ["espada_duas_maos"],
                "especializacao_arma_id": "espada_duas_maos",
                "seed": 92,
            }
        )
        self.assertEqual(f13_2m["combate"]["ca"]["bonus_espaco_batalha"], 0)
        self.assertEqual(f13_2m["combate"]["ca"]["total"], 11)

        # 3. Subida Nv. 12 -> 13 -> 14 ativa +1 CA no Nv. 13 e não duplica no Nv. 14
        f12 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 12,
                "atributos_base": attrs,
                "modo_equipamentos": "manual",
                "armas_ids": ["espada_longa"],
                "especializacao_arma_id": "espada_longa",
                "seed": 93,
            }
        )
        self.assertEqual(f12["combate"]["ca"]["bonus_espaco_batalha"], 0)
        self.assertEqual(f12["combate"]["ca"]["total"], 11)

        f13_prog = subir_nivel_ficha_cc(f12, novo_nivel=13, seed=94)
        self.assertEqual(f13_prog["combate"]["ca"]["bonus_espaco_batalha"], 1)
        self.assertEqual(f13_prog["combate"]["ca"]["total"], 12)

        f14_prog = subir_nivel_ficha_cc(f13_prog, novo_nivel=14, seed=95)
        self.assertEqual(f14_prog["combate"]["ca"]["bonus_espaco_batalha"], 1)
        self.assertEqual(f14_prog["combate"]["ca"]["total"], 12)

        # 4. Multiclasse Combatente / Explorador Nv. 13 ganha +1 CA; Classe-e-Meia Mago / ½ Combatente Nv. 26 (apoio Nv. 13) NÃO ganha
        f_mc = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["explorador"],
                "nivel": 13,
                "atributos_base": attrs,
                "modo_equipamentos": "manual",
                "armas_ids": ["espada_longa"],
                "especializacao_arma_id": "espada_longa",
                "seed": 96,
            }
        )
        self.assertEqual(f_mc["combate"]["ca"]["bonus_espaco_batalha"], 1)
        self.assertEqual(f_mc["combate"]["ca"]["total"], 12)

        f_ap = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "mago",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "combatente",
                "nivel": 24,  # máximo permitido (apoio Nv. 12) - também garante que apoio não ativa
                "atributos_base": attrs,
                "modo_equipamentos": "manual",
                "armas_ids": ["cajado"],
                "especializacao_arma_id": "cajado",
                "auto_completar_feiticos": True,
                "seed": 97,
            }
        )
        self.assertEqual(f_ap["combate"]["ca"]["bonus_espaco_batalha"], 0)
