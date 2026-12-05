"""Testes unitários de Validações de Proficiência, Juramento Druídico e Divindade (D&D 3.5)."""

from __future__ import annotations

import io
import unittest
import zipfile

from motor.motor_dnd35 import (
    exportar_ficha_dnd35_docx,
    exportar_ficha_dnd35_txt,
    gerar_ficha_dnd35_nivel_1,
    verificar_proficiencia_arma,
)


class TestValidacoesDnd35(unittest.TestCase):
    """Valida proficiências raciais/classe, penalidade -4, Druida metálico e Clérigo × Deus."""

    def test_proficiencia_armas_mago_elfo_anao_e_penalidade_menos_4(self) -> None:
        # Mago Humano com Espada Longa: sem proficiência -> -4 no ataque e aviso
        mago_hum = gerar_ficha_dnd35_nivel_1(
            {
                "classe_id": "mago",
                "raca_id": "humano",
                "tendencia": "NB",
                "atributos_base": {"forca": 10, "destreza": 12, "constituicao": 12, "inteligencia": 15, "sabedoria": 10, "carisma": 8},
                "armas_ids": ["espada_longa", "besta_leve"],
            }
        )
        atq_esp = mago_hum["combate"]["ataques"][0]
        atq_bes = mago_hum["combate"]["ataques"][1]
        self.assertFalse(atq_esp["proficiente"])
        self.assertEqual(atq_esp["bonus_ataque"], -4)  # BBA 0 + FOR 0 - 4 sem proficiencia
        self.assertTrue(atq_bes["proficiente"])
        self.assertEqual(atq_bes["bonus_ataque"], 1)   # BBA 0 + DES +1
        self.assertTrue(any(av["tipo"] == "proficiencia_arma" for av in mago_hum["avisos"]))

        # Elfo Mago com Espada Longa e Arco Longo: proficiente pela raça!
        mago_elfo = gerar_ficha_dnd35_nivel_1(
            {
                "classe_id": "mago",
                "raca_id": "elfo",
                "tendencia": "CB",
                "atributos_base": {"forca": 10, "destreza": 14, "constituicao": 12, "inteligencia": 15, "sabedoria": 10, "carisma": 8},
                "armas_ids": ["espada_longa", "arco_longo"],
            }
        )
        self.assertTrue(mago_elfo["combate"]["ataques"][0]["proficiente"])
        self.assertTrue(mago_elfo["combate"]["ataques"][1]["proficiente"])
        self.assertEqual(mago_elfo["combate"]["ataques"][0]["bonus_ataque"], 0)
        self.assertEqual(mago_elfo["combate"]["ataques"][1]["bonus_ataque"], 3)  # DES +2 + 1 racial? Nao, +3 (DES 16 elfo)
        self.assertEqual(mago_elfo["avisos"], [])

        # Anão Guerreiro tem familiaridade com Machado de Guerra Anão
        chk_anao = verificar_proficiencia_arma("machado_de_guerra_anao", classe_id="guerreiro", raca_id="anao")
        self.assertTrue(chk_anao["proficiente"])
        chk_hum = verificar_proficiencia_arma("machado_de_guerra_anao", classe_id="guerreiro", raca_id="humano")
        self.assertFalse(chk_hum["proficiente"])

    def test_feiticeiro_armadura_sem_proficiencia_e_druida_metalico(self) -> None:
        # Feiticeiro usando Cota de Malha (penalidade -5): penaliza ataque em -5 e gera aviso
        feit = gerar_ficha_dnd35_nivel_1(
            {
                "classe_id": "feiticeiro",
                "raca_id": "humano",
                "tendencia": "CB",
                "atributos_base": {"forca": 10, "destreza": 12, "constituicao": 12, "inteligencia": 10, "sabedoria": 10, "carisma": 15},
                "armadura_id": "cota_de_malha",
                "armas_ids": ["adaga"],
            }
        )
        self.assertEqual(feit["combate"]["ataques"][0]["bonus_ataque"], -5)
        self.assertTrue(any(av["tipo"] == "proficiencia_armadura" for av in feit["avisos"]))

        # Druida vestindo Brunea (metálica) e Escudo Grande de Metal -> avisos críticos
        druida = gerar_ficha_dnd35_nivel_1(
            {
                "classe_id": "druida",
                "raca_id": "humano",
                "tendencia": "N",
                "armadura_id": "brunea",
                "escudo_id": "escudo_grande_de_metal",
            }
        )
        criticos = [av for av in druida["avisos"] if av["tipo"] == "druida" and av["nivel"] == "critico"]
        self.assertEqual(len(criticos), 2)

        txt = exportar_ficha_dnd35_txt(druida)
        self.assertIn("[ AVISOS DE REGRAS ]", txt)
        self.assertIn("juramento druídico", txt)
        with zipfile.ZipFile(io.BytesIO(exportar_ficha_dnd35_docx(druida)), "r") as zf:
            self.assertIn("AVISOS DE REGRAS", zf.read("word/document.xml").decode("utf-8"))

    def test_clerigo_divindade_tendencia_e_dominios(self) -> None:
        # Moradin (LB): domínios Bem, Ordem, Proteção, Terra
        clerigo_incomp = gerar_ficha_dnd35_nivel_1(
            {
                "classe_id": "clerigo",
                "raca_id": "anao",
                "tendencia": "CM",
                "deus": "Moradin",
                "dominios_ids": ["da_morte", "do_mal"],
            }
        )
        avisos_div = [av for av in clerigo_incomp["avisos"] if av["tipo"] == "clerigo_divindade"]
        self.assertEqual(len(avisos_div), 3)  # 1 tendencia + 2 dominios

        clerigo_ok = gerar_ficha_dnd35_nivel_1(
            {
                "classe_id": "clerigo",
                "raca_id": "anao",
                "tendencia": "LB",
                "deus": "Moradin",
                "dominios_ids": ["do_bem", "da_protecao"],
            }
        )
        self.assertEqual([av for av in clerigo_ok["avisos"] if av["tipo"] == "clerigo_divindade"], [])

    def test_clerigo_dominio_tendencia_divindade_racial_e_exotica_especializada(self) -> None:
        # Clérigo CM sem deus não pode escolher domínio do_bem
        clerigo_sem_deus = gerar_ficha_dnd35_nivel_1(
            {
                "classe_id": "clerigo",
                "raca_id": "humano",
                "tendencia": "CM",
                "dominios_ids": ["do_bem", "da_morte"],
            }
        )
        self.assertTrue(
            any(av["tipo"] == "clerigo_dominio_tendencia" for av in clerigo_sem_deus["avisos"])
        )

        # Humano adorando divindade racial anã (Moradin) gera aviso de divindade racial
        hum_moradin = gerar_ficha_dnd35_nivel_1(
            {
                "classe_id": "clerigo",
                "raca_id": "humano",
                "tendencia": "LB",
                "deus": "Moradin",
                "dominios_ids": ["do_bem", "da_protecao"],
            }
        )
        self.assertTrue(
            any("divindade racial" in av["mensagem"] for av in hum_moradin["avisos"])
        )

        # usar_armas_exoticas com especialização libera apenas a arma escolhida
        chk_ok = verificar_proficiencia_arma(
            "espada_bastarda",
            classe_id="guerreiro",
            talentos_possuidos=["usar_armas_exoticas"],
            talentos_especializacoes={"usar_armas_exoticas": ["espada_bastarda"]},
        )
        self.assertTrue(chk_ok["proficiente"])
        chk_outro = verificar_proficiencia_arma(
            "chicote",
            classe_id="guerreiro",
            talentos_possuidos=["usar_armas_exoticas"],
            talentos_especializacoes={"usar_armas_exoticas": ["espada_bastarda"]},
        )
        self.assertFalse(chk_outro["proficiente"])
