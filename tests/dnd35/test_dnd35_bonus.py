"""Testes unitários do Resolvedor de Bônus Tipados / Empilhamento (D&D 3.5)."""

from __future__ import annotations

import unittest

from motor.motor_dnd35 import AcumuladorBonus, Modificador, resolver_bonus


class TestBonusTipadosDnd35(unittest.TestCase):
    """Valida todas as regras de empilhamento de modificadores do D&D 3.5."""

    def test_tipos_nao_acumulaveis_mantem_maior(self) -> None:
        acum = AcumuladorBonus()
        acum.adicionar(2, tipo="melhoria", fonte="Luvas da Destreza +2")
        acum.adicionar(4, tipo="melhoria", fonte="Graciosidade do Gato")
        acum.adicionar(4, tipo="armadura", fonte="Camisa de Malha")
        acum.adicionar(1, tipo="armadura", fonte="Armadura Arcana (parcial)")
        acum.adicionar(1, tipo="moral", fonte="Bênção")
        acum.adicionar(2, tipo="moral", fonte="Esperança")

        res = acum.resolver(base=10)
        # Melhoria +4, Armadura +4, Moral +2 => +10
        self.assertEqual(res["bonus_total"], 10)
        self.assertEqual(res["total"], 20)
        self.assertEqual(len(res["ativos"]), 3)
        self.assertEqual(len(res["sobrepostos"]), 3)

    def test_tipos_acumulaveis_somam_entre_si(self) -> None:
        res = resolver_bonus(
            [
                Modificador(1, tipo="esquiva", fonte="Talento Esquiva"),
                Modificador(2, tipo="esquiva", fonte="Defesa Total"),
                Modificador(1, tipo="sem_tipo", fonte="Terreno"),
                Modificador(2, tipo="sem_tipo", fonte="Flanqueando"),
                Modificador(2, tipo="racial", fonte="Elfo"),
                Modificador(2, tipo="sinergia", fonte="Blefar 5+ graduações"),
            ],
            base=5,
        )
        self.assertEqual(res["bonus_total"], 10)
        self.assertEqual(res["total"], 15)
        self.assertEqual(res["sobrepostos"], [])

    def test_circunstancia_fontes_distintas_vs_mesma_fonte(self) -> None:
        res = resolver_bonus(
            [
                {"valor": 2, "tipo": "circunstancia", "fonte": "Kit de Escalada"},
                {"valor": 2, "tipo": "circunstancia", "fonte": "Ajudar Outro"},
                {"valor": 1, "tipo": "circunstancia", "fonte": "Kit de Escalada"},
            ],
            base=0,
        )
        # Kit de Escalada (+2 prevalece sobre +1 da mesma fonte) + Ajudar Outro (+2) = +4
        self.assertEqual(res["bonus_total"], 4)
        self.assertEqual(len(res["ativos"]), 2)
        self.assertEqual(len(res["sobrepostos"]), 1)

    def test_penalidades_acumulam_exceto_mesma_fonte(self) -> None:
        res = resolver_bonus(
            [
                {"valor": -2, "tipo": "penalidade_armadura", "fonte": "Gibão de Peles"},
                {"valor": -1, "tipo": "sem_tipo", "fonte": "Exaustão"},
                {"valor": -2, "tipo": "moral", "fonte": "Perdição"},
                {"valor": -1, "tipo": "moral", "fonte": "Perdição"},
            ],
            base=10,
        )
        # -2 (Gibão) + -1 (Exaustão) + -2 (Perdição mais severa) = -5
        self.assertEqual(res["bonus_total"], -5)
        self.assertEqual(res["total"], 5)
        self.assertEqual(len(res["sobrepostos"]), 1)

    def test_modificadores_condicionais_nao_entram_no_total(self) -> None:
        res = resolver_bonus(
            [
                {"valor": 2, "tipo": "racial", "fonte": "Anão", "condicao": "contra venenos"},
                {"valor": 1, "tipo": "resistencia", "fonte": "Capa de Resistência +1"},
            ],
            base=3,
        )
        self.assertEqual(res["bonus_total"], 1)
        self.assertEqual(res["total"], 4)
        self.assertEqual(len(res["condicionais"]), 1)
        self.assertEqual(res["condicionais"][0]["condicao"], "contra venenos")

    def test_sem_tipo_mesma_fonte_nao_acumula(self) -> None:
        res = resolver_bonus(
            [
                {"valor": 2, "tipo": "sem_tipo", "fonte": "Aura de Coragem"},
                {"valor": 4, "tipo": "sem_tipo", "fonte": "Aura de Coragem"},
                {"valor": 1, "tipo": "sem_tipo", "fonte": "Flanqueando"},
            ],
            base=0,
        )
        # Mesma fonte ("Aura de Coragem") mantém apenas +4; "Flanqueando" (+1) acumula => +5
        self.assertEqual(res["bonus_total"], 5)
        self.assertEqual(len(res["ativos"]), 2)
        self.assertEqual(len(res["sobrepostos"]), 1)
