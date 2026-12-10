"""Testes de Bônus de Atributo Épicos (Nv. 15/19) e Quadros Calculados de Habilidades-Chave em C&C."""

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
    subir_nivel_ficha_cc,
)
from motor.motor_cc.dados import listar_classes


class TestCCHabilidadesCalculadasEBonusEpicos(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def _attrs_15(self) -> dict[str, int]:
        # Todos 15 (+1); ao subir para 16 passam para +2; e 17 -> 18 passa para +3
        return {
            "forca": 15,
            "destreza": 15,
            "constituicao": 15,
            "inteligencia": 15,
            "sabedoria": 15,
            "carisma": 15,
        }

    def test_bonus_epico_nv15_todas_13_classes_e_nv19_combatente(self) -> None:
        """Todas as 13 classes ganham +1 no atributo principal no Nv. 15; Combatente ganha +1 FOR/DES no Nv. 19."""
        attrs = self._attrs_15()
        for cls in listar_classes():
            cid = cls["id"]
            ap = cls["atributo_principal"]
            with self.subTest(classe=cid):
                f14 = gerar_ficha_cc(
                    {
                        "raca_id": "humano",
                        "classe_id": cid,
                        "nivel": 14,
                        "atributos_base": attrs,
                        "auto_completar_feiticos": True,
                        "seed": 10,
                    }
                )
                self.assertEqual(f14["atributos"]["atributos"][ap]["valor"], 15)
                self.assertEqual(f14["atributos"]["atributos"][ap]["modificador"], 1)

                f15 = subir_nivel_ficha_cc(f14, novo_nivel=15, seed=11)
                self.assertEqual(f15["atributos"]["atributos"][ap]["valor"], 16)
                self.assertEqual(f15["atributos"]["atributos"][ap]["modificador"], 2)
                self.assertEqual(f15["atributos"]["atributos"][ap]["bonus_classe_epico"], 1)

                # Subir para 16 não pode duplicar o +1 do Nv. 15
                f16 = subir_nivel_ficha_cc(f15, novo_nivel=16, seed=12)
                self.assertEqual(f16["atributos"]["atributos"][ap]["valor"], 16)

                # Se DES subiu (Trapaceiro/Assassino), CA deve refletir +2 em vez de +1
                if ap == "destreza":
                    self.assertEqual(f15["combate"]["ca"]["mod_destreza"], 2)
                    self.assertEqual(f15["combate"]["ca"]["total"], 12)

                # Se INT/SAB subiu de 15 para 16, conjurador desbloqueia feitiço bônus de 2º círculo
                if cid in {"mago", "ilusionista", "clerigo", "druida"}:
                    self.assertEqual(f15["magias"]["espacos_por_circulo"]["2"]["bonus_atributo"], 1)

        # Combatente no Nv. 19 escolhendo Destreza (com base FOR=15, DES=15)
        f_comb19 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 19,
                "atributos_base": attrs,
                "bonus_atributo_nv19_combatente": "destreza",
                "seed": 20,
            }
        )
        self.assertEqual(f_comb19["atributos"]["atributos"]["forca"]["valor"], 16)
        self.assertEqual(f_comb19["atributos"]["atributos"]["destreza"]["valor"], 16)
        self.assertEqual(f_comb19["combate"]["ca"]["mod_destreza"], 2)

        # Multiclasse 2 classes no Nv. 15 aplica +1 em ambos os atributos principais
        f_multi15 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "clerigo",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["mago"],
                "nivel": 15,
                "atributos_base": attrs,
                "auto_completar_feiticos": True,
                "seed": 21,
            }
        )
        self.assertEqual(f_multi15["atributos"]["atributos"]["sabedoria"]["valor"], 16)
        self.assertEqual(f_multi15["atributos"]["atributos"]["inteligencia"]["valor"], 16)

        # Classe-e-Meia no Nv. 15 NÃO aplica +1 épico para a classe de apoio
        f_meia15 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "mago",
                "nivel": 15,
                "atributos_base": attrs,
                "auto_completar_feiticos": True,
                "seed": 22,
            }
        )
        self.assertEqual(f_meia15["atributos"]["atributos"]["forca"]["valor"], 16)
        self.assertEqual(f_meia15["atributos"]["atributos"]["inteligencia"]["valor"], 15)

    def test_quadros_calculados_habilidades_chave_e_classe_e_meia(self) -> None:
        """Valida números exatos dos quadros calculados nas classes e respeito aos filtros de Classe-e-Meia."""
        attrs = self._attrs_15()

        # Clérigo Nv. 10 (CAR 15 -> +1): Afastar Nv. 10, 1d12+1, destrói <= 5 DV
        f_cl = gerar_ficha_cc({"raca_id": "humano", "classe_id": "clerigo", "nivel": 10, "atributos_base": attrs, "seed": 30})
        q_cl = {it["nome"]: it["valor"] for it in f_cl["combate"]["habilidades_calculadas"][0]["itens"]}
        self.assertIn("Nv. efetivo 10", q_cl["Afastar Mortos-Vivos"])
        self.assertIn("1d12+1", q_cl["Afastar Mortos-Vivos"])
        self.assertIn("≤ 5 DV", q_cl["Afastar Mortos-Vivos"])

        # Paladino Nv. 10 (CAR 15 -> +1): Imposição 20 PV; Afastar como Clérigo Nv. 8 (destrói <= 3 DV); Destruir +1/+10
        f_pal = gerar_ficha_cc({"raca_id": "humano", "classe_id": "paladino", "nivel": 10, "atributos_base": attrs, "seed": 31})
        q_pal = {it["nome"]: it["valor"] for it in f_pal["combate"]["habilidades_calculadas"][0]["itens"]}
        self.assertIn("20 PV", q_pal["Imposição de Mãos"])
        self.assertIn("Clérigo Nv. 8", q_pal["Afastar Mortos-Vivos"])
        self.assertIn("≤ 3 DV", q_pal["Afastar Mortos-Vivos"])
        self.assertIn("+10 dano", q_pal["Destruir o Mal"])

        # Trapaceiro Nv. 14 e Nv. 24
        f_tr14 = gerar_ficha_cc({"raca_id": "humano", "classe_id": "trapaceiro", "nivel": 14, "atributos_base": attrs, "seed": 32})
        q_tr14 = {it["nome"]: it["valor"] for it in f_tr14["combate"]["habilidades_calculadas"][0]["itens"]}
        self.assertEqual(q_tr14["Ataque pelas Costas"], "+6 ataque e dano ×5")
        self.assertEqual(q_tr14["Ataque Furtivo"], "+3 ataque e +6 dano (≤ 9 m)")

        f_tr24 = gerar_ficha_cc({"raca_id": "humano", "classe_id": "trapaceiro", "nivel": 24, "atributos_base": attrs, "seed": 33})
        q_tr24 = {it["nome"]: it["valor"] for it in f_tr24["combate"]["habilidades_calculadas"][0]["itens"]}
        self.assertEqual(q_tr24["Ataque pelas Costas"], "+7 ataque e dano ×6")
        self.assertEqual(q_tr24["Ataque Furtivo"], "+5 ataque e +9 dano (≤ 9 m)")
        self.assertIn("+4 CA", q_tr24["Manobra Evasiva"])

        # Classe-e-Meia Combatente / ½ Explorador Nv. 12 (Apoio Nv. 6): Explorador apoio não ganha Combate Devastador nem Inimigo Predileto
        f_meia_exp = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "explorador",
                "nivel": 12,
                "atributos_base": attrs,
                "seed": 34,
            }
        )
        q_exp = next(q for q in f_meia_exp["combate"]["habilidades_calculadas"] if q["classe_id"] == "explorador")
        nomes_exp = {it["nome"] for it in q_exp["itens"]}
        self.assertIn("Armadilhas", nomes_exp)
        self.assertNotIn("Combate Devastador", nomes_exp)
        self.assertNotIn("Inimigo Predileto", nomes_exp)

    def test_exportadores_exibem_quadros_calculados(self) -> None:
        """TXT, DOCX, TXT-PDF e PDF Oficial exibem os Quadros Calculados de Habilidades-Chave."""
        f = gerar_ficha_cc(
            {
                "nome": "Vaelen Sombrio",
                "raca_id": "humano",
                "classe_id": "trapaceiro",
                "nivel": 14,
                "atributos_base": self._attrs_15(),
                "seed": 40,
            }
        )
        txt = exportar_ficha_cc_txt(f)
        self.assertIn("Habilidades Calculadas (Trapaceiro (Nv. 14)):", txt)
        self.assertIn("+6 ataque e dano ×5", txt)

        docx_bytes = exportar_ficha_cc_docx(f)
        with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
            doc_xml = zf.read("word/document.xml").decode("utf-8")
        self.assertIn("Trapaceiro (Nv. 14)", doc_xml)
        self.assertIn("+6 ataque e dano ×5", doc_xml)

        tp_bytes = exportar_ficha_cc_txt_pdf(f)
        doc_tp = pymupdf.open(stream=tp_bytes, filetype="pdf")
        try:
            full_tp = "\n".join(p.get_text("text") for p in doc_tp)
        finally:
            doc_tp.close()
        self.assertIn("Habilidades Calculadas (Trapaceiro (Nv. 14)):", full_tp)

        of_bytes = exportar_ficha_cc_pdf(f)
        doc_of = pymupdf.open(stream=of_bytes, filetype="pdf")
        try:
            full_of = "\n".join(p.get_text("text") for p in doc_of)
        finally:
            doc_of.close()
        self.assertIn("QUADROS CALCULADOS DE HABILIDADES-CHAVE", full_of.upper())
        self.assertIn("+6 ataque e dano ×5", full_of)
