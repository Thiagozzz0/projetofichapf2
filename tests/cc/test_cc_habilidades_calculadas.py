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
    gerar_personagem_procedural_cc,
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

        # Multiclasse 2 classes no Nv. 15 concede exatamente 1 melhoria (priorizando a classe principal por padrão, ou outro Primário no manual)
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
        self.assertEqual(f_multi15["cabecalho"]["bonus_atributo_nv15"], "sabedoria")
        self.assertEqual(f_multi15["atributos"]["atributos"]["sabedoria"]["valor"], 16)
        self.assertEqual(f_multi15["atributos"]["atributos"]["inteligencia"]["valor"], 15)

        f_multi15_int = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "clerigo",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["mago"],
                "nivel": 15,
                "atributos_base": attrs,
                "bonus_atributo_nv15": "inteligencia",
                "auto_completar_feiticos": True,
                "seed": 21,
            }
        )
        self.assertEqual(f_multi15_int["cabecalho"]["bonus_atributo_nv15"], "inteligencia")
        self.assertEqual(f_multi15_int["atributos"]["atributos"]["inteligencia"]["valor"], 16)
        self.assertEqual(f_multi15_int["atributos"]["atributos"]["sabedoria"]["valor"], 15)

        # Combatente / Explorador no Nv. 15 NÃO empilha +2 FOR (apenas +1, ou outro Primário como CON)
        f_ce_nv15 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["explorador"],
                "nivel": 15,
                "atributos_base": attrs,
                "seed": 23,
            }
        )
        self.assertEqual(f_ce_nv15["atributos"]["atributos"]["forca"]["valor"], 16)
        self.assertEqual(f_ce_nv15["atributos"]["atributos"]["forca"]["bonus_classe_epico"], 1)

        f_ce_nv15_con = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["explorador"],
                "nivel": 15,
                "atributos_base": attrs,
                "primarios_escolhidos": ["constituicao"],
                "bonus_atributo_nv15": "constituicao",
                "seed": 24,
            }
        )
        self.assertEqual(f_ce_nv15_con["atributos"]["atributos"]["constituicao"]["valor"], 16)
        self.assertEqual(f_ce_nv15_con["atributos"]["atributos"]["forca"]["valor"], 15)

        # Tentar alocar Nv. 15 em atributo Secundário deve falhar
        with self.assertRaises(ValueError):
            gerar_ficha_cc(
                {
                    "raca_id": "humano",
                    "classe_id": "combatente",
                    "nivel": 15,
                    "atributos_base": attrs,
                    "primarios_escolhidos": ["constituicao"],
                    "bonus_atributo_nv15": "carisma",
                    "seed": 25,
                }
            )

        # Procedural Mago / Clérigo Nv. 15 prioriza classe principal (Mago -> INT)
        fp_mc15 = gerar_personagem_procedural_cc(
            {
                "raca_id": "humano",
                "classe_id": "mago",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["clerigo"],
                "nivel": 15,
                "seed": 26,
            }
        )
        self.assertEqual(fp_mc15["cabecalho"]["bonus_atributo_nv15"], "inteligencia")

        # UI /cc contém seletor de melhoria de atributo Nv. 15
        html_cc = self.client.get("/cc").get_data(as_text=True)
        self.assertIn("cc-box-bonus-nv15", html_cc)
        self.assertIn("cc-bonus-nv15", html_cc)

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

    def test_recalculo_cs_sobrecarga_movimento_e_ca_ao_subir_niveis_15_e_19(self) -> None:
        """Subir para Nv. 15/19 com +1 FOR recalcula CS, categoria de sobrecarga, movimento, CA e Lutador."""
        attrs = self._attrs_15()

        # 1. Combatente FOR 15 (FOR + CON primários => CS inicial 15 + 6 = 21) -> Nv. 15 (CS 22) -> Nv. 19 FOR (CS 23)
        f14 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 14,
                "atributos_base": attrs,
                "atributos_primarios": ["forca", "constituicao", "destreza"],
                "modo_equipamentos": "manual",
                "modo_ouro": "manual",
                "ouro_manual_po": 5000,
                "armadura_id": "armadura_completa",       # SB 4
                "escudo_id": "escudo_grande_de_aco",      # SB 4
                "armas_ids": ["alabarda", "alabarda", "espada_bastarda"],  # 5 + 5 + 4 = 14 => SB total 22
                "seed": 50,
            }
        )
        self.assertEqual(f14["equipamentos"]["sobrecarga"]["categoria_sobrecarga_cs"], 21)
        self.assertEqual(f14["equipamentos"]["sobrecarga"]["sb_total"], 22.0)
        self.assertEqual(f14["equipamentos"]["sobrecarga"]["categoria_id"], "carregado")
        self.assertEqual(f14["cabecalho"]["movimento_m"], 6.0)
        self.assertEqual(f14["equipamentos"]["sobrecarga"]["movimento_ajustado_m"], 6.0)

        f15_prog = subir_nivel_ficha_cc(f14, novo_nivel=15, seed=51)
        f15_dir = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 15,
                "atributos_base": attrs,
                "atributos_primarios": ["forca", "constituicao", "destreza"],
                "modo_equipamentos": "manual",
                "modo_ouro": "manual",
                "ouro_manual_po": 5000,
                "armadura_id": "armadura_completa",
                "escudo_id": "escudo_grande_de_aco",
                "armas_ids": ["alabarda", "alabarda", "espada_bastarda"],
                "seed": 50,
            }
        )
        # CS deve subir para 22, aliviando Carregado -> Descarregado e restaurando movimento 9.0 m
        self.assertEqual(f15_prog["atributos"]["atributos"]["forca"]["valor"], 16)
        self.assertEqual(
            f15_prog["equipamentos"]["sobrecarga"]["categoria_sobrecarga_cs"],
            f15_dir["equipamentos"]["sobrecarga"]["categoria_sobrecarga_cs"],
        )
        self.assertEqual(f15_prog["equipamentos"]["sobrecarga"]["categoria_sobrecarga_cs"], 22)
        self.assertEqual(f15_prog["equipamentos"]["sobrecarga"]["categoria_id"], "descarregado")
        self.assertEqual(f15_prog["cabecalho"]["movimento_m"], 9.0)
        self.assertEqual(f15_prog["equipamentos"]["sobrecarga"]["movimento_ajustado_m"], 9.0)
        # Chaves de recipientes/capacidade devem ser preservadas
        for chave in ("sb_bruta", "sb_mitigada", "itens_em_recipientes", "gestao_recipientes"):
            self.assertIn(chave, f15_prog["equipamentos"]["sobrecarga"])

        # Subir para Nv. 19 escolhendo +1 FOR deve elevar CS para 23
        f19_prog = subir_nivel_ficha_cc(f15_prog, novo_nivel=19, bonus_atributo_nv19_combatente="forca", seed=52)
        self.assertEqual(f19_prog["atributos"]["atributos"]["forca"]["valor"], 17)
        self.assertEqual(f19_prog["equipamentos"]["sobrecarga"]["categoria_sobrecarga_cs"], 23)
        self.assertEqual(f19_prog["equipamentos"]["sobrecarga"]["limite_carregado"], 69)

        # 2. Transição Sobrecarregado -> Carregado no limite (sb_total == 64; CS 21->22 => limite 63->66) com DES 16 (+2)
        attrs_des16 = dict(attrs, destreza=16)
        f14_sobre = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 14,
                "atributos_base": attrs_des16,
                "atributos_primarios": ["forca", "constituicao", "destreza"],
                "modo_equipamentos": "manual",
                "modo_ouro": "manual",
                "ouro_manual_po": 5000,
                "armadura_id": "armadura_completa",  # SB 4
                "armas_ids": ["alabarda"] * 12,      # SB 60 => total 64
                "seed": 53,
            }
        )
        self.assertEqual(f14_sobre["equipamentos"]["sobrecarga"]["categoria_id"], "sobrecarregado")
        self.assertTrue(f14_sobre["equipamentos"]["sobrecarga"]["perde_bonus_des_ca"])
        ca_antes = f14_sobre["combate"]["ca"]["total"]

        f15_carregado = subir_nivel_ficha_cc(f14_sobre, novo_nivel=15, seed=54)
        self.assertEqual(f15_carregado["equipamentos"]["sobrecarga"]["categoria_sobrecarga_cs"], 22)
        self.assertEqual(f15_carregado["equipamentos"]["sobrecarga"]["categoria_id"], "carregado")
        self.assertFalse(f15_carregado["equipamentos"]["sobrecarga"]["perde_bonus_des_ca"])
        self.assertEqual(f15_carregado["cabecalho"]["movimento_m"], 6.0)
        self.assertEqual(f15_carregado["combate"]["ca"]["total"], ca_antes + 2)

        # 3. Multiclasse Combatente / Lutador Nv. 14 -> 15 com SB 22 (FOR/CON primários => CS 21 -> 22)
        f_lut14 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["lutador"],
                "nivel": 14,
                "atributos_base": attrs,
                "atributos_primarios": ["forca", "constituicao", "destreza"],
                "modo_equipamentos": "manual",
                "modo_ouro": "manual",
                "ouro_manual_po": 5000,
                "armas_ids": ["cajado"] * 5 + ["clava"],  # 5*4 + 2 = 22 SB, sem armadura/escudo
                "seed": 55,
            }
        )
        self.assertEqual(f_lut14["equipamentos"]["sobrecarga"]["categoria_id"], "carregado")
        self.assertEqual(f_lut14["cabecalho"]["movimento_m"], 9.0)

        f_lut15_prog = subir_nivel_ficha_cc(f_lut14, novo_nivel=15, seed=56)
        f_lut15_dir = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["lutador"],
                "nivel": 15,
                "atributos_base": attrs,
                "atributos_primarios": ["forca", "constituicao", "destreza"],
                "modo_equipamentos": "manual",
                "modo_ouro": "manual",
                "ouro_manual_po": 5000,
                "armas_ids": ["cajado"] * 5 + ["clava"],
                "seed": 55,
            }
        )
        self.assertEqual(f_lut15_prog["equipamentos"]["sobrecarga"]["categoria_id"], "descarregado")
        self.assertGreater(f_lut15_prog["cabecalho"]["movimento_m"], 9.0)
        self.assertEqual(f_lut15_prog["cabecalho"]["movimento_m"], f_lut15_dir["cabecalho"]["movimento_m"])
        self.assertEqual(
            f_lut15_prog["equipamentos"]["sobrecarga"]["movimento_ajustado_m"],
            f_lut15_dir["equipamentos"]["sobrecarga"]["movimento_ajustado_m"],
        )
