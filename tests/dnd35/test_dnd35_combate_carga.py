"""Testes unitários de Equipamentos, Carga, Deslocamento e Combate Nível 1 (D&D 3.5)."""

from __future__ import annotations

import unittest

from motor.motor_dnd35 import (
    avaliar_carga,
    calcular_agarrar,
    calcular_ataque_arma,
    calcular_atributos_finais,
    calcular_ca,
    calcular_combate_nivel_1,
    calcular_deslocamento,
    calcular_equipamento_e_carga,
    calcular_iniciativa,
    capacidade_carga_forca,
    verificar_proficiencia_arma,
)


class TestCombateECargaDnd35(unittest.TestCase):
    """Valida capacidade de carga, deslocamento, CA, iniciativa, agarrar e ataques."""

    def setUp(self) -> None:
        self.atributos_guerreiro = calcular_atributos_finais(
            {
                "forca": 16,
                "destreza": 14,
                "constituicao": 14,
                "inteligencia": 10,
                "sabedoria": 12,
                "carisma": 8,
            },
            raca_id="humano",
            nivel=1,
        )
        self.atributos_ladino_halfling = calcular_atributos_finais(
            {
                "forca": 12,
                "destreza": 16,
                "constituicao": 12,
                "inteligencia": 14,
                "sabedoria": 10,
                "carisma": 10,
            },
            raca_id="halfling",
            nivel=1,
        )

    def test_capacidade_carga_e_tamanho(self) -> None:
        # Força 10 Médio: 16.5 / 33.0 / 50.0
        medio = capacidade_carga_forca(10, tamanho="Medio")
        self.assertEqual(medio["leve_max_kg"], 16.5)
        self.assertEqual(medio["media_max_kg"], 33.0)
        self.assertEqual(medio["pesada_max_kg"], 50.0)

        # Força 10 Pequeno (0.75x): 12.38 / 24.75 / 37.5
        pequeno = capacidade_carga_forca(10, tamanho="Pequeno")
        self.assertEqual(pequeno["pesada_max_kg"], 37.5)

        # Força 20 = Força 10 * 4
        f20 = capacidade_carga_forca(20, tamanho="Medio")
        self.assertEqual(f20["pesada_max_kg"], 200.0)

        # Classificação de carga
        self.assertEqual(avaliar_carga(15.0, 10)["categoria"], "leve")
        media = avaliar_carga(25.0, 10)
        self.assertEqual(media["categoria"], "media")
        self.assertEqual(media["bonus_max_destreza"], 3)
        self.assertEqual(media["penalidade_carga"], -3)

    def test_deslocamento_anao_e_barbaro(self) -> None:
        # Bárbaro Humano sem armadura pesada: 9 + 3 = 12 m
        barb = calcular_deslocamento("humano", armadura_id="couro_batido", classe_id="barbaro")
        self.assertEqual(barb["deslocamento_efetivo_m"], 12.0)

        # Bárbaro Humano com cota de malha (média): 12 -> 9 m (reduz)
        barb_media = calcular_deslocamento("humano", armadura_id="cota_de_malha", classe_id="barbaro")
        self.assertEqual(barb_media["deslocamento_efetivo_m"], 9.0)
        self.assertTrue(barb_media["reducao_aplicada"])

        # Anão ignora redução de armadura pesada (mantém 6.0 m)
        anao_pes = calcular_deslocamento("anao", armadura_id="armadura_de_batalha", categoria_carga="pesada")
        self.assertEqual(anao_pes["deslocamento_efetivo_m"], 6.0)
        self.assertFalse(anao_pes["reducao_aplicada"])

    def test_ca_normal_toque_surpreso_teto_des_des_negativa_e_monge(self) -> None:
        # Guerreiro Des +2, Cota de Malha (+5, Des max +2), Escudo Grande Metal (+2)
        # Normal: 10 + 5 + 2 + 2 = 19 | Toque: 10 + 2 = 12 | Surpreso: 10 + 5 + 2 = 17
        ca_guerr = calcular_ca(
            self.atributos_guerreiro,
            raca_id="humano",
            armadura_id="cota_de_malha",
            escudo_id="escudo_grande_de_metal",
        )
        self.assertEqual(ca_guerr["normal"], 19)
        self.assertEqual(ca_guerr["toque"], 12)
        self.assertEqual(ca_guerr["surpreso"], 17)

        # Des negativa (-2) permanece na CA Surpreso
        atr_lento = calcular_atributos_finais(
            {"forca": 14, "destreza": 6, "constituicao": 12, "inteligencia": 10, "sabedoria": 10, "carisma": 10},
            raca_id="humano",
            nivel=1,
        )
        ca_lento = calcular_ca(atr_lento, raca_id="humano", armadura_id="couro")
        self.assertEqual(ca_lento["normal"], 10)   # 10 + 2 - 2
        self.assertEqual(ca_lento["toque"], 8)     # 10 - 2
        self.assertEqual(ca_lento["surpreso"], 10) # 10 + 2 - 2

        # Monge Humano sem armadura/escudo e carga leve soma Sabedoria (+3) na Normal, Toque e Surpreso
        atr_monge = calcular_atributos_finais(
            {"forca": 12, "destreza": 14, "constituicao": 12, "inteligencia": 10, "sabedoria": 16, "carisma": 8},
            raca_id="humano",
            nivel=1,
        )
        ca_monge = calcular_ca(atr_monge, raca_id="humano", classe_id="monge", categoria_carga="leve")
        self.assertEqual(ca_monge["normal"], 15)   # 10 + 2 Des + 3 Sab
        self.assertEqual(ca_monge["toque"], 15)
        self.assertEqual(ca_monge["surpreso"], 13) # 10 + 3 Sab

    def test_iniciativa_agarrar_e_ataques(self) -> None:
        ini = calcular_iniciativa(
            self.atributos_guerreiro,
            modificadores_extras=[{"valor": 4, "tipo": "sem_tipo", "fonte": "Talento: Iniciativa Aprimorada"}],
        )
        self.assertEqual(ini["total"], 6)

        # Halfling (FOR 10 -> +0, tamanho -4 agarrar) com BBA +0 => -4
        agar_half = calcular_agarrar(0, self.atributos_ladino_halfling, raca_id="halfling")
        self.assertEqual(agar_half["total"], -4)

        # Guerreiro FOR +3, BBA +1, Espada Larga (2 maos => 1.5 * 3 = +4 dano): +4 ataque, 2d6+4
        atq_larga = calcular_ataque_arma("espada_larga", bba=1, atributos_finais=self.atributos_guerreiro, raca_id="humano")
        self.assertEqual(atq_larga["bonus_ataque"], 4)
        self.assertEqual(atq_larga["dano_texto"], "2d6+4")

        # Halfling Ladino (FOR +0, DES +4, tamanho +1 ataque) com Acuidade com Arma e Adaga: +5 ataque, 1d3
        atq_adaga = calcular_ataque_arma(
            "adaga",
            bba=0,
            atributos_finais=self.atributos_ladino_halfling,
            raca_id="halfling",
            talentos_possuidos=["acuidade_com_arma"],
        )
        self.assertEqual(atq_adaga["bonus_ataque"], 5)
        self.assertEqual(atq_adaga["dano_texto"], "1d3")

        # Arco Curto para Halfling: +5 ataque (DES +4 + Tam +1), dano Pequeno 1d4
        atq_arco = calcular_ataque_arma(
            "arco_curto",
            bba=0,
            atributos_finais=self.atributos_ladino_halfling,
            raca_id="halfling",
        )
        self.assertEqual(atq_arco["bonus_ataque"], 5)
        self.assertEqual(atq_arco["dano_texto"], "1d4")

    def test_consolidado_combate_nivel_1(self) -> None:
        comb = calcular_combate_nivel_1(
            atributos_finais=self.atributos_guerreiro,
            bba=1,
            raca_id="humano",
            classe_id="guerreiro",
            armadura_id="cota_de_malha",
            escudo_id="escudo_grande_de_metal",
            armas_ids=["espada_longa", "arco_curto"],
            peso_extra_kg=5.0,
        )
        self.assertEqual(comb["ca"]["normal"], 19)
        self.assertEqual(comb["agarrar"]["total"], 4)
        self.assertEqual(len(comb["ataques"]), 2)
        self.assertGreater(comb["equipamento_carga"]["peso_total_kg"], 20.0)
        self.assertEqual(comb["equipamento_carga"]["falha_magia_arcana_pct"], 45)

    def test_monge_desarmado_peso_pequeno_e_bonus_raciais_combate(self) -> None:
        # 1. Monge Humano (1d6) vs Monge Halfling (1d4) no ataque desarmado
        atq_monge_hum = calcular_ataque_arma(
            "ataque_desarmado",
            bba=0,
            atributos_finais=self.atributos_guerreiro,
            raca_id="humano",
            classe_id="monge",
        )
        self.assertEqual(atq_monge_hum["dano_dado"], "1d6")
        self.assertEqual(atq_monge_hum["dano_texto"], "1d6+3")

        atq_monge_half = calcular_ataque_arma(
            "ataque_desarmado",
            bba=0,
            atributos_finais=self.atributos_ladino_halfling,
            raca_id="halfling",
            classe_id="monge",
        )
        self.assertEqual(atq_monge_half["dano_dado"], "1d4")
        self.assertEqual(atq_monge_half["dano_texto"], "1d4")

        # 2. Peso x0.5 para equipamentos de raças Pequenas (Brunea 15kg + Espada Longa 2kg -> 8.5kg)
        comb_half = calcular_combate_nivel_1(
            atributos_finais=self.atributos_ladino_halfling,
            bba=1,
            raca_id="halfling",
            classe_id="guerreiro",
            armadura_id="brunea",
            armas_ids=["espada_longa"],
            peso_extra_kg=1.0,
        )
        self.assertEqual(comb_half["equipamento_carga"]["fator_peso_tamanho"], 0.5)
        self.assertEqual(comb_half["equipamento_carga"]["peso_total_kg"], 9.5)

        # 3. Halfling: +1 racial fixo com funda/azagaia e +1 condicional quando adaga é arremessada
        atq_funda = calcular_ataque_arma(
            "funda",
            bba=0,
            atributos_finais=self.atributos_ladino_halfling,
            raca_id="halfling",
        )
        # DES +4 + Tam +1 + Racial Halfling +1 = +6
        self.assertEqual(atq_funda["bonus_ataque"], 6)

        atq_adaga_half = calcular_ataque_arma(
            "adaga",
            bba=0,
            atributos_finais=self.atributos_ladino_halfling,
            raca_id="halfling",
            talentos_possuidos=["acuidade_com_arma"],
        )
        # Corpo a corpo fica +5, mas traz condicional "+1 quando arremessada"
        self.assertEqual(atq_adaga_half["bonus_ataque"], 5)
        self.assertEqual(len(atq_adaga_half["calculo_ataque"]["condicionais"]), 1)

        # 4. Anão: +4 esquiva condicional na CA contra gigantes e +1 condicional em ataque vs orcs/goblinoides
        ca_anao = calcular_ca(self.atributos_guerreiro, raca_id="anao", armadura_id="brunea")
        self.assertEqual(ca_anao["normal"], 16)  # 10 + 4 + 2 (condicional não altera CA fixa)
        self.assertEqual(len(ca_anao["detalhes"]["normal"]["condicionais"]), 1)
        self.assertEqual(ca_anao["detalhes"]["normal"]["condicionais"][0]["valor"], 4)

        atq_anao = calcular_ataque_arma(
            "machado_de_batalha",
            bba=1,
            atributos_finais=self.atributos_guerreiro,
            raca_id="anao",
        )
        self.assertEqual(len(atq_anao["calculo_ataque"]["condicionais"]), 1)
        self.assertEqual(atq_anao["calculo_ataque"]["condicionais"][0]["valor"], 1)

    def test_dominio_da_guerra_e_tiro_certeiro_em_combate(self) -> None:
        # Clérigo de Heironeous com Domínio da Guerra recebe +1 no ataque com espada_longa
        comb_guerra = calcular_combate_nivel_1(
            atributos_finais=self.atributos_guerreiro,
            bba=0,
            raca_id="humano",
            classe_id="clerigo",
            armas_ids=["espada_longa"],
            dominios_ids=["da_guerra", "do_bem"],
            deus="Heironeous",
        )
        atq_esp = comb_guerra["ataques"][0]
        self.assertTrue(atq_esp["proficiente"])
        # FOR +3 + Domínio da Guerra (+1) = +4
        self.assertEqual(atq_esp["bonus_ataque"], 4)

        # Sem duplicar caso Foco em Arma (espada_longa) já venha nos modificadores
        comb_sem_dup = calcular_combate_nivel_1(
            atributos_finais=self.atributos_guerreiro,
            bba=0,
            raca_id="humano",
            classe_id="clerigo",
            armas_ids=["espada_longa"],
            dominios_ids=["da_guerra", "do_bem"],
            deus="Heironeous",
            modificadores_ataque_armas={
                "espada_longa": [{"valor": 1, "tipo": "sem_tipo", "fonte": "Talento: Foco em Arma (espada_longa)"}]
            },
        )
        self.assertEqual(comb_sem_dup["ataques"][0]["bonus_ataque"], 4)

        # Tiro Certeiro em arco_curto adiciona +1 condicional (ataque e dano até 9m) sem somar no fixo
        comb_arco = calcular_combate_nivel_1(
            atributos_finais=self.atributos_ladino_halfling,
            bba=1,
            raca_id="halfling",
            classe_id="guerreiro",
            armas_ids=["arco_curto"],
            talentos_possuidos=["tiro_certeiro"],
        )
        atq_arco = comb_arco["ataques"][0]
        self.assertEqual(atq_arco["bonus_ataque"], 6)  # BBA 1 + DES 4 + Tam 1
        self.assertTrue(
            any("Tiro Certeiro" in c["fonte"] and c["valor"] == 1 for c in atq_arco["calculo_ataque"]["condicionais"])
        )
        self.assertTrue(
            any("Tiro Certeiro" in c["fonte"] and c["valor"] == 1 for c in atq_arco["calculo_dano"]["condicionais"])
        )

    def test_acuidade_escudo_rede_arco_composto_sobrecarregado_e_bastarda_2m(self) -> None:
        # Acuidade com Arma aplica penalidade do escudo (mesmo sendo proficiente com escudo)
        atq_acuidade_esc = calcular_ataque_arma(
            "sabre",
            bba=1,
            atributos_finais=self.atributos_ladino_halfling,
            raca_id="halfling",
            classe_id="guerreiro",
            talentos_possuidos=["acuidade_com_arma"],
            escudo_id="escudo_grande_de_metal",
        )
        # BBA 1 + DES 4 + Tam 1 - Pen Escudo 2 = +4
        self.assertEqual(atq_acuidade_esc["bonus_ataque"], 4)

        # Rede não causa dano letal nem soma Força
        atq_rede = calcular_ataque_arma(
            "rede",
            bba=1,
            atributos_finais=self.atributos_guerreiro,
            raca_id="humano",
            classe_id="guerreiro",
            talentos_possuidos=["usar_armas_exoticas"],
        )
        self.assertEqual(atq_rede["dano_dado"], "—")
        self.assertEqual(atq_rede["dano_texto"], "—")

        # Arco longo composto aplica penalidade de Força negativa no dano
        atr_fraco = calcular_atributos_finais(
            {"forca": 6, "destreza": 14, "constituicao": 10, "inteligencia": 10, "sabedoria": 10, "carisma": 10},
            raca_id="humano",
            nivel=1,
        )
        atq_comp = calcular_ataque_arma(
            "arco_longo_composto",
            bba=1,
            atributos_finais=atr_fraco,
            raca_id="humano",
            classe_id="guerreiro",
        )
        self.assertEqual(atq_comp["dano_texto"], "1d8-2")

        # Sobrecarregado: bonus_max_destreza == 0 e deslocamento == 1.5m (inclusive para Anão)
        carga_sobre = avaliar_carga(peso_total_kg=200.0, forca=10, tamanho="Medio", raca_id="anao")
        self.assertEqual(carga_sobre["categoria"], "sobrecarregado")
        self.assertEqual(carga_sobre["bonus_max_destreza"], 0)
        desl_anao_sobre = calcular_deslocamento("anao", categoria_carga="sobrecarregado")
        self.assertEqual(desl_anao_sobre["deslocamento_efetivo_m"], 1.5)

        # Espada bastarda com 2 mãos é tratada como arma comum
        self.assertFalse(
            verificar_proficiencia_arma("espada_bastarda", classe_id="guerreiro", duas_maos=False)["proficiente"]
        )
        self.assertTrue(
            verificar_proficiencia_arma("espada_bastarda", classe_id="guerreiro", duas_maos=True)["proficiente"]
        )

    def test_broquel_iniciativa_armadura_chicote_e_falha_efetiva_bardo(self) -> None:
        # Broquel aplica -1 em ataques com arma de 2 mãos ou à distância
        atq_2m_broquel = calcular_ataque_arma(
            "espada_larga",
            bba=1,
            atributos_finais=self.atributos_guerreiro,
            raca_id="humano",
            classe_id="guerreiro",
            escudo_id="broquel",
        )
        # BBA 1 + FOR 3 - 1 broquel = +3
        self.assertEqual(atq_2m_broquel["bonus_ataque"], 3)

        # Armadura sem proficiência penaliza Iniciativa
        comb_np = calcular_combate_nivel_1(
            atributos_finais=self.atributos_ladino_halfling,
            bba=0,
            raca_id="halfling",
            classe_id="feiticeiro",
            armadura_id="cota_de_malha",
        )
        # DES +4 - Pen. Cota de Malha 5 = -1
        self.assertEqual(comb_np["iniciativa"]["total"], -1)

        # Chicote com duas_maos=True não aplica 1,5x Força
        atq_chicote = calcular_ataque_arma(
            "chicote",
            bba=1,
            atributos_finais=self.atributos_guerreiro,
            raca_id="humano",
            classe_id="guerreiro",
            talentos_possuidos=["usar_armas_exoticas"],
            duas_maos=True,
        )
        self.assertEqual(atq_chicote["dano_texto"], "1d3+3")

        # Bardo em armadura leve tem falha_magia_arcana_efetiva_pct == 0
        eq_bardo = calcular_equipamento_e_carga(
            forca=10, raca_id="humano", classe_id="bardo", armadura_id="couro_batido"
        )
        self.assertEqual(eq_bardo["falha_magia_arcana_pct"], 15)
        self.assertEqual(eq_bardo["falha_magia_arcana_efetiva_pct"], 0)
