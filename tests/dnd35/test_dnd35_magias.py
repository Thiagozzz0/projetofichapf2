"""Testes unitários do sistema de Magias (nível 0 e 1) em D&D 3.5."""

from __future__ import annotations

import unittest

from motor.motor_dnd35 import (
    calcular_atributos_finais,
    calcular_cd_magia,
    calcular_conjuracao_nivel_1,
    calcular_falha_magia_arcana,
    magias_bonus_por_atributo,
    pode_conjurar_circulo,
    sugerir_magias_nivel_1,
)


class TestMagiasDnd35(unittest.TestCase):
    """Valida requisito mínimo de atributo, bônus, CD, falha arcana e domínios."""

    def _atributos(self, **overrides: int) -> dict:
        base = {
            "forca": 10,
            "destreza": 12,
            "constituicao": 12,
            "inteligencia": 10,
            "sabedoria": 10,
            "carisma": 10,
            **overrides,
        }
        return calcular_atributos_finais(base, raca_id="humano", nivel=1)

    def test_atributo_minimo_bloqueia_circulo_e_conhecidas(self) -> None:
        self.assertFalse(pode_conjurar_circulo(9, 0))
        self.assertTrue(pode_conjurar_circulo(10, 0))
        self.assertFalse(pode_conjurar_circulo(10, 1))
        self.assertTrue(pode_conjurar_circulo(11, 1))

        # Mago com INT 10: conjura nível 0, mas NÃO conjura nível 1 e zera grimório de nível 1
        mago_int10 = calcular_conjuracao_nivel_1("mago", self._atributos(inteligencia=10))
        self.assertTrue(mago_int10["conjura"])
        self.assertEqual(mago_int10["circulo_maximo_por_atributo"], 0)
        self.assertFalse(mago_int10["espacos_por_circulo"]["0"]["bloqueado_por_atributo"])
        self.assertEqual(mago_int10["espacos_por_circulo"]["0"]["espacos_total"], 3)
        self.assertTrue(mago_int10["espacos_por_circulo"]["1"]["bloqueado_por_atributo"])
        self.assertEqual(mago_int10["espacos_por_circulo"]["1"]["espacos_total"], 0)
        self.assertEqual(mago_int10["magias_conhecidas_max"]["1"], 0)

        # Mago com INT 9: bloqueia até truques de nível 0
        mago_int9 = calcular_conjuracao_nivel_1("mago", self._atributos(inteligencia=9))
        self.assertEqual(mago_int9["circulo_maximo_por_atributo"], -1)
        self.assertTrue(mago_int9["espacos_por_circulo"]["0"]["bloqueado_por_atributo"])
        self.assertEqual(mago_int9["magias_conhecidas_max"]["0"], 0)

        # Feiticeiro com CAR 10: conhece 4 truques (nível 0), mas 0 magias de 1º círculo
        feit_car10 = calcular_conjuracao_nivel_1("feiticeiro", self._atributos(carisma=10))
        self.assertEqual(feit_car10["magias_conhecidas_max"]["0"], 4)
        self.assertEqual(feit_car10["magias_conhecidas_max"]["1"], 0)
        self.assertTrue(feit_car10["espacos_por_circulo"]["1"]["bloqueado_por_atributo"])

    def test_espacos_bonus_cd_e_clerigo_dominios(self) -> None:
        self.assertEqual(magias_bonus_por_atributo(16, 0), 0)  # nunca dá bônus em círculo 0
        self.assertEqual(magias_bonus_por_atributo(12, 1), 1)
        self.assertEqual(magias_bonus_por_atributo(18, 1), 1)
        self.assertEqual(magias_bonus_por_atributo(20, 1), 2)
        self.assertEqual(calcular_cd_magia(1, 3), 14)

        # Clérigo SAB 16 (+3): 1 base + 1 bônus + 1 domínio = 3 espaços de 1º círculo; CD 14
        clerigo = calcular_conjuracao_nivel_1(
            "clerigo",
            self._atributos(sabedoria=16),
            dominios_ids=["da_cura", "do_bem"],
        )
        self.assertEqual(clerigo["espacos_por_circulo"]["0"]["espacos_total"], 3)
        self.assertEqual(clerigo["espacos_por_circulo"]["1"]["espacos_base"], 1)
        self.assertEqual(clerigo["espacos_por_circulo"]["1"]["espacos_bonus"], 1)
        self.assertEqual(clerigo["espacos_por_circulo"]["1"]["espacos_dominio"], 1)
        self.assertEqual(clerigo["espacos_por_circulo"]["1"]["espacos_total"], 3)
        self.assertEqual(clerigo["espacos_por_circulo"]["1"]["cd"], 14)
        self.assertEqual(len(clerigo["dominios"]), 2)

    def test_falha_magia_arcana_e_nao_conjuradores_nivel_1(self) -> None:
        # Bardo ignora armadura leve (couro_batido = 0%), mas sofre em média (cota_de_malha = 30%)
        self.assertEqual(calcular_falha_magia_arcana("bardo", armadura_id="couro_batido"), 0)
        self.assertEqual(calcular_falha_magia_arcana("bardo", armadura_id="cota_de_malha"), 30)
        # Mago sofre em armadura leve
        self.assertEqual(calcular_falha_magia_arcana("mago", armadura_id="couro_batido"), 15)
        # Clérigo divino = 0%
        self.assertEqual(calcular_falha_magia_arcana("clerigo", armadura_id="armadura_de_batalha"), 0)

        # Paladino e Ranger não conjuram no nível 1
        self.assertFalse(calcular_conjuracao_nivel_1("paladino", self._atributos(sabedoria=14))["conjura"])
        self.assertFalse(calcular_conjuracao_nivel_1("ranger", self._atributos(sabedoria=14))["conjura"])

    def test_sugerir_magias_nivel_1_conjuradores(self) -> None:
        atrs = self._atributos(inteligencia=16, sabedoria=16, carisma=16)
        for cid in ("bardo", "clerigo", "druida", "feiticeiro", "mago"):
            sug = sugerir_magias_nivel_1(cid, atrs)
            self.assertTrue(sug["conjura"])
            if cid == "mago":
                # 3 + 3 mod INT = 6 magias de 1º círculo no grimório inicial
                self.assertEqual(len(sug["conhecidas_sugeridas"]["1"]), 6)
            elif cid == "feiticeiro":
                self.assertEqual(len(sug["conhecidas_sugeridas"]["0"]), 4)
                self.assertEqual(len(sug["conhecidas_sugeridas"]["1"]), 2)
            elif cid == "bardo":
                self.assertEqual(len(sug["conhecidas_sugeridas"]["0"]), 4)

        # sugerir_magias_nivel_1 considera armadura/escudo na falha arcana e expõe magia de domínio do Clérigo
        sug_mago = sugerir_magias_nivel_1("mago", atrs, armadura_id="couro_batido")
        self.assertEqual(sug_mago["falha_magia_arcana_pct"], 15)

        sug_clerigo = sugerir_magias_nivel_1("clerigo", atrs, dominios_ids=["da_cura", "do_bem"])
        self.assertIsNotNone(sug_clerigo.get("magia_dominio_preparada"))
