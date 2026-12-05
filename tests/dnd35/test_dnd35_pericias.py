"""Testes unitários do módulo de Perícias (Nível 1, sem sinergias) e revisão de importações."""

from __future__ import annotations

import unittest

import motor.motor_dnd35 as motor_dnd35
from motor.motor_dnd35 import (
    calcular_atributos_finais,
    calcular_pericias_personagem,
    calcular_pontos_pericia_nivel_1,
    limites_graduacao,
    listar_classes,
    sugerir_distribuicao_pericias,
    validar_distribuicao_pericias,
)


class TestPericiasDnd35(unittest.TestCase):
    """Valida regras de perícias do 1º nível e integridade das importações de motor_dnd35."""

    def setUp(self) -> None:
        self.base = {
            "forca": 14,
            "destreza": 16,
            "constituicao": 12,
            "inteligencia": 14,
            "sabedoria": 10,
            "carisma": 10,
        }

    def test_revisao_importacoes_e_all(self) -> None:
        self.assertGreater(len(motor_dnd35.__all__), 40)
        for simbolo in motor_dnd35.__all__:
            self.assertTrue(
                hasattr(motor_dnd35, simbolo),
                f"Símbolo {simbolo!r} listado em __all__ mas ausente no módulo.",
            )

    def test_limites_e_validacao_classe_cruzada_falar_idioma(self) -> None:
        tetos = limites_graduacao(1)
        self.assertEqual(tetos["classe"], 4.0)
        self.assertEqual(tetos["cruzada"], 2.0)

        # Guerreiro com 16 pontos: Escalar 4 (4 pts), Esconder-se 1.5 cruzada (3 pts), Falar Idioma 1 cruzada (2 pts) = 9 pts
        val_ok = validar_distribuicao_pericias(
            "guerreiro",
            {"escalar": 4, "esconder_se": 1.5, "falar_idioma": 1},
            pontos_disponiveis=16,
            nivel=1,
        )
        self.assertTrue(val_ok["valido"])
        self.assertEqual(val_ok["pontos_gastos"], 9)
        self.assertEqual(val_ok["pontos_restantes"], 7)

        # Erros: classe com 0.5, cruzada acima do teto, orçamento estourado
        val_err = validar_distribuicao_pericias(
            "guerreiro",
            {"escalar": 4.5, "abrir_fechaduras": 2.5},
            pontos_disponiveis=5,
            nivel=1,
        )
        self.assertFalse(val_err["valido"])
        self.assertGreaterEqual(len(val_err["erros"]), 2)

        # Bardo compra falar_idioma por 1 ponto (é perícia de classe)
        val_bardo = validar_distribuicao_pericias(
            "bardo",
            {"falar_idioma": 2},
            pontos_disponiveis=4,
            nivel=1,
        )
        self.assertTrue(val_bardo["valido"])
        self.assertEqual(val_bardo["pontos_gastos"], 2)

    def test_calculo_45_pericias_treinadas_penalidade_armadura_e_raciais(self) -> None:
        atributos = calcular_atributos_finais(self.base, raca_id="halfling", nivel=1)
        # Halfling: FOR 12 (+1), DES 18 (+4), CON 12 (+1), INT 14 (+2), SAB 10 (0), CAR 10 (0)
        # Ladino Halfling tem (8 + 2) * 4 = 40 pontos
        res = calcular_pericias_personagem(
            "ladino",
            atributos,
            graduacoes={
                "abrir_fechaduras": 4,
                "esconder_se": 4,
                "natacao": 4,
                "cavalgar": 1.5,  # cruzada: custa 3 pts e trunca para +1 efetivo
            },
            raca_id="halfling",
            nivel=1,
            penalidade_armadura=-2,
        )
        self.assertTrue(res["validacao"]["valido"])
        self.assertEqual(len(res["pericias"]), 45)

        per = res["pericias"]
        # Abrir Fechaduras (treinada): 4 grad + 4 DES = 8
        self.assertTrue(per["abrir_fechaduras"]["pode_testar"])
        self.assertEqual(per["abrir_fechaduras"]["total"], 8)

        # Equilíbrio (permite destreinado, penalidade normal): só DES +4 - 2 armadura = 2
        self.assertTrue(per["equilibrio"]["pode_testar"])
        self.assertEqual(per["equilibrio"]["total"], 2)

        # Acrobacia e Conhecimento (arcano) (somente_treinado, 0 grad): não pode testar -> None
        self.assertFalse(per["acrobacia"]["pode_testar"])
        self.assertIsNone(per["acrobacia"]["total"])
        self.assertFalse(per["conhecimento_arcano"]["pode_testar"])
        self.assertIsNone(per["conhecimento_arcano"]["total"])

        # Esconder-se (Halfling): 4 grad + 4 DES + 4 Tamanho - 2 armadura = 10
        self.assertEqual(per["esconder_se"]["total"], 10)

        # Natação (penalidade DOBRO): 4 grad + 1 FOR - 4 armadura (2 * -2) = 1
        self.assertEqual(per["natacao"]["total"], 1)

        # Cavalgar (meia graduação 1.5 trunca em 1): 1 grad + 4 DES = 5
        self.assertEqual(per["cavalgar"]["graduacao_efetiva"], 1)
        self.assertEqual(per["cavalgar"]["total"], 5)

        # Saltar (Halfling +2 racial, sem graduação): 0 grad + 1 FOR + 2 Racial - 2 armadura = 1
        self.assertEqual(per["saltar"]["total"], 1)

    def test_bonus_condicional_anao_nao_soma_no_total_fixo(self) -> None:
        atributos = calcular_atributos_finais(self.base, raca_id="anao", nivel=1)
        res = calcular_pericias_personagem("guerreiro", atributos, raca_id="anao", nivel=1)
        procurar = res["pericias"]["procurar"]
        # INT +2 apenas; +2 alvenaria vai para condicionais
        self.assertEqual(procurar["total"], 2)
        self.assertEqual(len(procurar["calculo"]["condicionais"]), 1)

    def test_sugerir_distribuicao_para_todas_11_classes(self) -> None:
        for cls in listar_classes():
            orcamento = calcular_pontos_pericia_nivel_1(
                cls["id"], mod_inteligencia=1, raca_id="humano"
            )["total"]
            sug = sugerir_distribuicao_pericias(cls["id"], orcamento, nivel=1)
            self.assertTrue(sug["validacao"]["valido"], f"Falha na sugestão de {cls['id']}")
            self.assertEqual(sug["validacao"]["pontos_restantes"], 0)

    def test_falar_idioma_sem_teto_bardo_e_saltar_por_velocidade(self) -> None:
        # Bardo pode comprar > 4 idiomas no 1º nível (custo 1 pt/idioma, sem teto)
        val_bardo = validar_distribuicao_pericias(
            "bardo", {"falar_idioma": 6}, pontos_disponiveis=6, nivel=1
        )
        self.assertTrue(val_bardo["valido"], val_bardo["erros"])
        self.assertEqual(val_bardo["pontos_gastos"], 6)

        # Velocidade em Saltar: 12m => +4; 6m => -6
        atributos_hum = calcular_atributos_finais(self.base, raca_id="humano", nivel=1)
        saltar_12 = calcular_pericias_personagem(
            "barbaro",
            atributos_hum,
            graduacoes={"saltar": 4},
            raca_id="humano",
            deslocamento_efetivo_m=12.0,
        )["pericias"]["saltar"]
        # 4 grad + 2 FOR + 4 velocidade = 10
        self.assertEqual(saltar_12["total"], 10)

        saltar_6 = calcular_pericias_personagem(
            "guerreiro",
            atributos_hum,
            graduacoes={"saltar": 4},
            raca_id="humano",
            deslocamento_efetivo_m=6.0,
        )["pericias"]["saltar"]
        # 4 grad + 2 FOR - 6 velocidade = 0
        self.assertEqual(saltar_6["total"], 0)
