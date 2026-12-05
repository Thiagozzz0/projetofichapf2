"""Testes unitários dos módulos de Raças e Classe Nível 1 (D&D 3.5)."""

from __future__ import annotations

import unittest

from motor.motor_dnd35 import (
    calcular_atributos_finais,
    calcular_classe_nivel_1,
    calcular_nivel_conjurador,
    calcular_pontos_pericia_nivel_1,
    calcular_pv_nivel_1,
    calcular_tracos_raciais,
    listar_classes,
    listar_racas,
    rolar_ouro_inicial,
    validar_tendencia_classe,
)


class TestRacasEClassesDnd35(unittest.TestCase):
    """Valida traços das 7 raças e cálculos de 1º nível das 11 classes."""

    def setUp(self) -> None:
        self.base_padrao = {
            "forca": 15,
            "destreza": 14,
            "constituicao": 13,
            "inteligencia": 12,
            "sabedoria": 10,
            "carisma": 8,
        }

    def test_todas_7_racas_tracos_e_resistencias(self) -> None:
        racas = listar_racas()
        self.assertEqual(len(racas), 7)

        for raca in racas:
            tracos = calcular_tracos_raciais(raca["id"], mod_inteligencia=2, nivel=1)
            self.assertEqual(tracos["id"], raca["id"])
            self.assertEqual(tracos["idiomas_adicionais_qtd"], 2)

        humano = calcular_tracos_raciais("humano", mod_inteligencia=1, nivel=1)
        self.assertEqual(humano["talento_adicional_nivel_1"], 1)
        self.assertEqual(humano["pontos_pericia_extras_nivel_1"], 4)

        halfling = calcular_tracos_raciais("halfling", mod_inteligencia=-1, nivel=1)
        self.assertEqual(halfling["tamanho"], "Pequeno")
        self.assertEqual(halfling["idiomas_adicionais_qtd"], 0)
        self.assertEqual(halfling["bonus_resistencias_modificadores"]["fortitude"][0]["valor"], 1)
        self.assertEqual(len(halfling["bonus_resistencias_modificadores"]["vontade"]), 2)

        anao = calcular_tracos_raciais("anao", mod_inteligencia=0, nivel=1)
        self.assertTrue(anao["ignora_penalidade_deslocamento_armadura_carga"])
        self.assertEqual(len(anao["bonus_resistencias_modificadores"]["fortitude"]), 2)

    def test_pv_nivel_1_e_piso_minimo(self) -> None:
        # Bárbaro d12 + CON +2 = 14
        pv_barbaro = calcular_pv_nivel_1("barbaro", mod_constituicao=2)
        self.assertEqual(pv_barbaro["total"], 14)

        # Mago d4 + CON -4 => piso mínimo 1
        pv_mago_fragil = calcular_pv_nivel_1("mago", mod_constituicao=-4)
        self.assertEqual(pv_mago_fragil["total"], 1)
        self.assertTrue(pv_mago_fragil["piso_minimo_aplicado"])

    def test_pontos_pericia_nivel_1_e_minimo_com_int_negativa(self) -> None:
        # Guerreiro (2/nível) com INT -3 => max(1, 2 - 3) * 4 = 4
        per_guerr = calcular_pontos_pericia_nivel_1("guerreiro", mod_inteligencia=-3)
        self.assertEqual(per_guerr["total"], 4)

        # Ladino Humano (8 + 2 INT) * 4 + 4 racial = 44
        per_ladino = calcular_pontos_pericia_nivel_1("ladino", mod_inteligencia=2, raca_id="humano")
        self.assertEqual(per_ladino["pontos_classe"], 40)
        self.assertEqual(per_ladino["pontos_raca"], 4)
        self.assertEqual(per_ladino["total"], 44)

    def test_validacao_tendencias_classes(self) -> None:
        self.assertTrue(validar_tendencia_classe("paladino", "lb")["valido"])
        self.assertFalse(validar_tendencia_classe("paladino", "NB")["valido"])
        self.assertFalse(validar_tendencia_classe("barbaro", "LB")["valido"])
        self.assertTrue(validar_tendencia_classe("barbaro", "CN")["valido"])
        self.assertTrue(validar_tendencia_classe("monge", "LN")["valido"])
        self.assertFalse(validar_tendencia_classe("monge", "CB")["valido"])
        self.assertTrue(validar_tendencia_classe("druida", "N")["valido"])
        self.assertFalse(validar_tendencia_classe("druida", "LB")["valido"])

    def test_ouro_inicial_modos_e_monge(self) -> None:
        monge_media = rolar_ouro_inicial("monge", modo="media")
        self.assertEqual(monge_media["total_po"], 12.5)
        self.assertEqual(monge_media["multiplicador"], 1)

        monge_max = rolar_ouro_inicial("monge", modo="maximo")
        self.assertEqual(monge_max["total_po"], 20.0)

        guerr_max = rolar_ouro_inicial("guerreiro", modo="maximo")
        self.assertEqual(guerr_max["total_po"], 240.0)

        rol1 = rolar_ouro_inicial("ladino", modo="rolar", seed=99)
        rol2 = rolar_ouro_inicial("ladino", modo="rolar", seed=99)
        self.assertEqual(rol1, rol2)

    def test_todas_11_classes_nivel_1_consolidadas(self) -> None:
        classes = listar_classes()
        self.assertEqual(len(classes), 11)

        atributos = calcular_atributos_finais(self.base_padrao, raca_id="halfling", nivel=1)
        # Halfling com base 15 FOR -> 13 (+1), 14 DES -> 16 (+3), 13 CON (+1), 12 INT (+1), 10 SAB (0), 8 CAR (-1)
        for cls in classes:
            res = calcular_classe_nivel_1(
                cls["id"],
                atributos,
                raca_id="halfling",
                modo_ouro="media",
            )
            self.assertEqual(res["classe_id"], cls["id"])
            self.assertEqual(res["nivel"], 1)
            self.assertGreaterEqual(res["pv"]["total"], 1)
            self.assertGreaterEqual(res["pontos_pericia"]["total"], 4)
            # Halfling soma +1 racial fixo nas 3 resistências
            base_prog = cls["progressao"][0]
            self.assertEqual(res["resistencias"]["fortitude"]["total"], base_prog["fortitude"] + 1 + 1)
            self.assertEqual(res["resistencias"]["reflexos"]["total"], base_prog["reflexos"] + 3 + 1)
            self.assertEqual(res["resistencias"]["vontade"]["total"], base_prog["vontade"] + 0 + 1)
            # Condicional de medo +2 em Vontade permanece separado
            self.assertEqual(len(res["resistencias"]["vontade"]["calculo"]["condicionais"]), 1)

    def test_idiomas_permitidos_habilidades_gnomo_e_nivel_conjurador(self) -> None:
        humano = calcular_tracos_raciais("humano", mod_inteligencia=1, nivel=1)
        self.assertEqual(len(humano["idiomas_adicionais_permitidos"]), 1)
        self.assertIn("Qualquer um", humano["idiomas_adicionais_permitidos"][0])

        meio_elfo = calcular_tracos_raciais("meio_elfo", mod_inteligencia=1, nivel=1)
        self.assertEqual(len(meio_elfo["idiomas_adicionais_permitidos"]), 1)

        gnomo = calcular_tracos_raciais("gnomo", mod_inteligencia=0, nivel=1)
        self.assertIsInstance(gnomo["habilidades_similares_magia"], dict)
        self.assertIn("inatas", gnomo["habilidades_similares_magia"])
        self.assertIn("condicionais_carisma_10", gnomo["habilidades_similares_magia"])

        for cid in ("bardo", "clerigo", "druida", "feiticeiro", "mago"):
            self.assertEqual(calcular_nivel_conjurador(cid, nivel=1), 1)
        for cid in ("barbaro", "guerreiro", "ladino", "monge", "paladino", "ranger"):
            self.assertEqual(calcular_nivel_conjurador(cid, nivel=1), 0)
        self.assertEqual(calcular_nivel_conjurador("paladino", nivel=4), 2)
        self.assertEqual(calcular_nivel_conjurador("ranger", nivel=4), 2)

        # Druida recebe Druídico gratuito e Silvestre como adicional permitido
        atributos = calcular_atributos_finais(self.base_padrao, raca_id="humano", nivel=1)
        druida = calcular_classe_nivel_1("druida", atributos, raca_id="humano", tendencia="N")
        self.assertIn("Druídico", druida["tracos_raciais"]["idiomas_basicos"])
        self.assertIn("Silvestre", druida["tracos_raciais"]["idiomas_adicionais_permitidos"])

        # Piso mínimo de 1 PV aplica apenas antes de Vitalidade: max(1, 4 - 4) + 3 = 4
        pv_vit = calcular_pv_nivel_1(
            "mago",
            mod_constituicao=-4,
            modificadores_extras=[{"valor": 3, "tipo": "sem_tipo", "fonte": "Talento: Vitalidade"}],
        )
        self.assertEqual(pv_vit["total"], 4)
        self.assertTrue(pv_vit["piso_minimo_aplicado"])

        # Clérigo expõe espaco_dominio_extra=True e Gnomo tem condicional contra ilusões nas 3 resistências
        clerigo = calcular_classe_nivel_1("clerigo", atributos, raca_id="gnomo", tendencia="NB")
        self.assertTrue(clerigo["conjuracao"]["espaco_dominio_extra"])
        for res_nome in ("fortitude", "reflexos", "vontade"):
            conds = clerigo["resistencias"][res_nome]["calculo"]["condicionais"]
            self.assertTrue(any("ilusões" in (c.get("condicao") or "") for c in conds))
