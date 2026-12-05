"""Testes unitários do módulo de Talentos (Nível 1) em D&D 3.5."""

from __future__ import annotations

import unittest

from motor.motor_dnd35 import (
    calcular_atributos_finais,
    listar_classes,
    modificadores_de_talentos,
    resolver_bonus,
    slots_talentos_nivel_1,
    sugerir_talentos_nivel_1,
    validar_selecao_talentos,
    verificar_pre_requisitos_talento,
)


class TestTalentosDnd35(unittest.TestCase):
    """Valida slots de 1º nível, pré-requisitos, modificadores e sugestor procedural."""

    def setUp(self) -> None:
        self.atributos_marcial = calcular_atributos_finais(
            {
                "forca": 15,
                "destreza": 14,
                "constituicao": 13,
                "inteligencia": 12,
                "sabedoria": 10,
                "carisma": 8,
            },
            raca_id="humano",
            nivel=1,
        )
        self.atributos_baixos = calcular_atributos_finais(
            {
                "forca": 10,
                "destreza": 10,
                "constituicao": 10,
                "inteligencia": 10,
                "sabedoria": 10,
                "carisma": 10,
            },
            raca_id="elfo",
            nivel=1,
        )

    def test_slots_talentos_nivel_1_por_classe_e_raca(self) -> None:
        guerr_hum = slots_talentos_nivel_1("guerreiro", raca_id="humano", nivel=1)
        self.assertEqual(guerr_hum["total_gerais_escolhiveis"], 2)
        self.assertEqual(guerr_hum["automaticos_classe"], [])
        self.assertEqual(len(guerr_hum["bonus_classe"]), 1)

        mago_elfo = slots_talentos_nivel_1("mago", raca_id="elfo", nivel=1)
        self.assertEqual(mago_elfo["total_gerais_escolhiveis"], 1)
        self.assertEqual(mago_elfo["automaticos_classe"], ["escrever_pergaminho"])

        monge = slots_talentos_nivel_1("monge", raca_id="anao", nivel=1)
        self.assertEqual(monge["automaticos_classe"], ["ataque_desarmado_aprimorado"])
        self.assertTrue(monge["bonus_classe"][0]["ignora_pre_requisitos"])

        ranger = slots_talentos_nivel_1("ranger", raca_id="humano", nivel=1)
        self.assertEqual(ranger["automaticos_classe"], ["rastrear"])

    def test_pre_requisitos_cadeia_e_classe(self) -> None:
        # Ataque Poderoso exige For 13
        ok_ap = verificar_pre_requisitos_talento(
            "ataque_poderoso", self.atributos_marcial, bba=1, classe_id="guerreiro"
        )
        self.assertTrue(ok_ap["elegivel"])

        fail_ap = verificar_pre_requisitos_talento(
            "ataque_poderoso", self.atributos_baixos, bba=1, classe_id="guerreiro"
        )
        self.assertFalse(fail_ap["elegivel"])

        # Foco em Arma exige BBA +1 (Mago nv 1 tem BBA 0)
        self.assertFalse(
            verificar_pre_requisitos_talento(
                "foco_em_arma", self.atributos_marcial, bba=0, classe_id="mago"
            )["elegivel"]
        )
        self.assertTrue(
            verificar_pre_requisitos_talento(
                "foco_em_arma", self.atributos_marcial, bba=1, classe_id="guerreiro"
            )["elegivel"]
        )

        # Expulsão Adicional exige expulsar mortos-vivos (Clérigo ok, Guerreiro não)
        self.assertTrue(
            verificar_pre_requisitos_talento(
                "expulsao_adicional", self.atributos_marcial, bba=0, classe_id="clerigo"
            )["elegivel"]
        )
        self.assertFalse(
            verificar_pre_requisitos_talento(
                "expulsao_adicional", self.atributos_marcial, bba=1, classe_id="guerreiro"
            )["elegivel"]
        )

        # Cadeia no 1º nível: Humano Guerreiro pega Ataque Poderoso + Trespassar + Foco em Arma
        cadeia = validar_selecao_talentos(
            "guerreiro",
            self.atributos_marcial,
            bba=1,
            talentos_escolhidos=["ataque_poderoso", "trespassar"],
            raca_id="humano",
            talento_bonus_classe="foco_em_arma",
        )
        self.assertTrue(cadeia["valido"], cadeia["erros"])
        self.assertEqual(
            cadeia["talentos_finais"],
            ["foco_em_arma", "ataque_poderoso", "trespassar"],
        )

    def test_monge_bonus_ignora_prereq_e_duplicata_vs_vitalidade(self) -> None:
        # Monge com Des 12 / Sab 10 ainda pode escolher Ataque Atordoante como bônus de 1º nível
        monge_ok = validar_selecao_talentos(
            "monge",
            self.atributos_baixos,
            bba=0,
            talentos_escolhidos=["vitalidade"],
            raca_id="elfo",
            talento_bonus_classe="ataque_atordoante",
        )
        self.assertTrue(monge_ok["valido"], monge_ok["erros"])

        # Duplicata de Iniciativa Aprimorada deve ser rejeitada
        dup_err = validar_selecao_talentos(
            "clerigo",
            self.atributos_marcial,
            bba=0,
            talentos_escolhidos=["iniciativa_aprimorada", "iniciativa_aprimorada"],
            raca_id="humano",
        )
        self.assertFalse(dup_err["valido"])

        # Vitalidade permite múltiplas escolhas (2x -> +6 PV)
        vit_ok = validar_selecao_talentos(
            "clerigo",
            self.atributos_marcial,
            bba=0,
            talentos_escolhidos=["vitalidade", "vitalidade"],
            raca_id="humano",
        )
        self.assertTrue(vit_ok["valido"], vit_ok["erros"])
        pv_res = resolver_bonus(vit_ok["modificadores"]["pv"], base=8)
        self.assertEqual(pv_res["total"], 14)

    def test_modificadores_de_talentos(self) -> None:
        mods = modificadores_de_talentos(
            ["prontidao", "fortitude_maior", "iniciativa_aprimorada", "esquiva", "vitalidade", "agarrar_aprimorado"]
        )
        self.assertEqual(resolver_bonus(mods["pericias"]["ouvir"])["bonus_total"], 2)
        self.assertEqual(resolver_bonus(mods["pericias"]["observar"])["bonus_total"], 2)
        self.assertEqual(resolver_bonus(mods["resistencias"]["fortitude"])["bonus_total"], 2)
        self.assertEqual(resolver_bonus(mods["iniciativa"])["bonus_total"], 4)
        self.assertEqual(resolver_bonus(mods["pv"])["bonus_total"], 3)
        self.assertEqual(resolver_bonus(mods["agarrar"])["bonus_total"], 4)
        # Esquiva é condicional ("contra 1 alvo designado")
        ca_res = resolver_bonus(mods["ca"], base=10)
        self.assertEqual(ca_res["total"], 10)
        self.assertEqual(len(ca_res["condicionais"]), 1)

    def test_sugerir_talentos_nivel_1_todas_11_classes(self) -> None:
        for cls in listar_classes():
            bba = int(cls["progressao"][0]["bba"])
            sug = sugerir_talentos_nivel_1(
                cls["id"],
                self.atributos_marcial,
                bba=bba,
                raca_id="humano",
            )
            self.assertTrue(sug["valido"], f"Sugestão falhou para {cls['id']}: {sug['erros']}")
            self.assertEqual(len(sug["talentos_escolhidos"]), 2)

    def test_nivel_conjurador_proficiencias_nativas_e_especializacoes(self) -> None:
        # Conjuradores plenos de 1º nível podem pegar Escrever Pergaminho; marciais não
        for cid in ("clerigo", "bardo", "druida", "feiticeiro"):
            res_ok = validar_selecao_talentos(
                cid,
                self.atributos_marcial,
                bba=0,
                talentos_escolhidos=["escrever_pergaminho"],
                raca_id="elfo",
            )
            self.assertTrue(res_ok["valido"], f"{cid} deveria aceitar Escrever Pergaminho: {res_ok['erros']}")

        for cid in ("guerreiro", "paladino", "ranger"):
            res_fail = validar_selecao_talentos(
                cid,
                self.atributos_marcial,
                bba=1,
                talentos_escolhidos=["escrever_pergaminho"],
                raca_id="elfo",
                talento_bonus_classe="vitalidade" if cid == "guerreiro" else None,
            )
            self.assertFalse(res_fail["valido"])

        # Proficiências nativas atendem talentos_req
        ladino_med = validar_selecao_talentos(
            "ladino", self.atributos_marcial, bba=0, talentos_escolhidos=["usar_armadura_media"], raca_id="elfo"
        )
        self.assertTrue(ladino_med["valido"], ladino_med["erros"])

        barbaro_pes = validar_selecao_talentos(
            "barbaro",
            self.atributos_marcial,
            bba=1,
            talentos_escolhidos=["usar_armadura_pesada", "ataque_com_escudo_aprimorado"],
            raca_id="humano",
        )
        self.assertTrue(barbaro_pes["valido"], barbaro_pes["erros"])

        clerigo_corpo = validar_selecao_talentos(
            "clerigo", self.atributos_marcial, bba=0, talentos_escolhidos=["usar_escudo_de_corpo"], raca_id="elfo"
        )
        self.assertTrue(clerigo_corpo["valido"], clerigo_corpo["erros"])

        # Magias em Combate é condicional (+4 não soma no total fixo)
        mods_mc = modificadores_de_talentos(["magias_em_combate"])
        conc_res = resolver_bonus(mods_mc["pericias"]["concentracao"], base=4)
        self.assertEqual(conc_res["total"], 4)
        self.assertEqual(len(conc_res["condicionais"]), 1)
        self.assertEqual(conc_res["condicionais"][0]["valor"], 4)

        # Foco em Perícia (+3), Foco em Arma (+1) e Tiro Certeiro (+1 condicional <= 9m)
        mods_esp = modificadores_de_talentos(
            ["foco_em_pericia", "foco_em_arma", "tiro_certeiro"],
            talentos_especializacoes={
                "foco_em_pericia": ["concentracao"],
                "foco_em_arma": ["espada_longa"],
            },
        )
        self.assertEqual(resolver_bonus(mods_esp["pericias"]["concentracao"])["bonus_total"], 3)
        self.assertEqual(resolver_bonus(mods_esp["ataque_armas"]["espada_longa"])["bonus_total"], 1)
        atq_dist_res = resolver_bonus(mods_esp["ataque_distancia"])
        self.assertEqual(atq_dist_res["total"], 0)
        self.assertEqual(atq_dist_res["condicionais"][0]["valor"], 1)
        dano_dist_res = resolver_bonus(mods_esp["dano_distancia"])
        self.assertEqual(dano_dist_res["condicionais"][0]["valor"], 1)

    def test_validacao_talentos_independente_de_ordem(self) -> None:
        # Trespassar informado antes de Ataque Poderoso (entre gerais e entre bônus x gerais)
        res1 = validar_selecao_talentos(
            "guerreiro",
            self.atributos_marcial,
            bba=1,
            talentos_escolhidos=["trespassar", "ataque_poderoso"],
            raca_id="humano",
            talento_bonus_classe="foco_em_arma",
        )
        self.assertTrue(res1["valido"], res1["erros"])

        res2 = validar_selecao_talentos(
            "guerreiro",
            self.atributos_marcial,
            bba=1,
            talentos_escolhidos=["ataque_poderoso"],
            raca_id="elfo",
            talento_bonus_classe="trespassar",
        )
        self.assertTrue(res2["valido"], res2["erros"])
