"""Testes unitários do módulo de Atributos e Modificadores (D&D 3.5)."""

from __future__ import annotations

import unittest

from motor.motor_dnd35 import (
    ORDEM_ATRIBUTOS,
    aumentos_permitidos_por_nivel,
    calcular_atributos_finais,
    calcular_custo_point_buy,
    calcular_modificador,
    listar_metodos_atributos,
    rolar_atributos_dnd35,
    sugerir_alocacao_atributos,
    sugerir_point_buy,
)


class TestAtributosDnd35(unittest.TestCase):
    """Valida geração nos 9 métodos, Point Buy, sugestões, raças e aumentos por nível."""

    def test_tabela_modificadores_inclui_impares_negativos(self) -> None:
        esperados = {
            1: -5,
            2: -4,
            3: -4,
            7: -2,
            8: -1,
            9: -1,
            10: 0,
            11: 0,
            12: 1,
            15: 2,
            18: 4,
            20: 5,
        }
        for val, mod in esperados.items():
            self.assertEqual(calcular_modificador(val), mod, f"Falha para valor {val}")

    def test_todos_os_9_metodos_oficiais_deterministico(self) -> None:
        metodos = [m["id"] for m in listar_metodos_atributos()]
        self.assertEqual(len(metodos), 9)

        for metodo_id in metodos:
            res1 = rolar_atributos_dnd35(metodo_id, seed=42)
            res2 = rolar_atributos_dnd35(metodo_id, seed=42)
            self.assertEqual(res1, res2, f"Método {metodo_id} não foi determinístico")

        elite = rolar_atributos_dnd35("valores_de_elite")
        self.assertEqual(elite["valores"], [15, 14, 13, 12, 10, 8])

        pb_padrao = rolar_atributos_dnd35("compra_por_pontos_padrao")
        self.assertEqual(pb_padrao["pontos_disponiveis"], 25)

        pb_opcional = rolar_atributos_dnd35("compra_por_pontos_opcional", orcamento_pontos=32)
        self.assertEqual(pb_opcional["pontos_disponiveis"], 32)
        with self.assertRaises(ValueError):
            rolar_atributos_dnd35("compra_por_pontos_opcional", orcamento_pontos=99)

        flutuante = rolar_atributos_dnd35("jogada_flutuante", seed=123)
        self.assertEqual(len(flutuante["valores"]), 6)
        self.assertIn("jogada_flutuante", flutuante["detalhes"])

        organico = rolar_atributos_dnd35(
            "personagens_organicos", seed=77, troca_organico=("forca", "carisma")
        )
        self.assertEqual(set(organico["atributos_em_ordem"].keys()), set(ORDEM_ATRIBUTOS))
        self.assertEqual(organico["troca_aplicada"], ["forca", "carisma"])

        poderosos = rolar_atributos_dnd35("personagens_poderosos", seed=10)
        soma_mod = sum(calcular_modificador(v) for v in poderosos["valores"])
        self.assertGreater(soma_mod, 2)
        self.assertGreaterEqual(max(poderosos["valores"]), 15)

        padrao_aleat = rolar_atributos_dnd35("personagens_padrao_aleatorios", seed=15)
        self.assertEqual(set(padrao_aleat["atributos_em_ordem"].keys()), set(ORDEM_ATRIBUTOS))

    def test_validacao_point_buy(self) -> None:
        # 15(8) + 14(6) + 13(5) + 12(4) + 10(2) + 8(0) = 25 pontos
        valido = {
            "forca": 15,
            "destreza": 14,
            "constituicao": 13,
            "inteligencia": 12,
            "sabedoria": 10,
            "carisma": 8,
        }
        res = calcular_custo_point_buy(valido, pontos_disponiveis=25)
        self.assertTrue(res["valido"])
        self.assertEqual(res["pontos_gastos"], 25)
        self.assertEqual(res["pontos_restantes"], 0)

        estourado = {**valido, "forca": 18}
        res_est = calcular_custo_point_buy(estourado, pontos_disponiveis=25)
        self.assertFalse(res_est["valido"])
        self.assertLess(res_est["pontos_restantes"], 0)

        fora_faixa = {**valido, "carisma": 7, "forca": 19}
        res_faixa = calcular_custo_point_buy(fora_faixa, pontos_disponiveis=32)
        self.assertFalse(res_faixa["valido"])
        self.assertGreaterEqual(len(res_faixa["erros"]), 2)

    def test_sugestoes_alocacao_e_point_buy(self) -> None:
        alocado = sugerir_alocacao_atributos(
            [10, 17, 12, 8, 15, 13],
            ["inteligencia", "destreza", "constituicao"],
        )
        self.assertEqual(alocado["inteligencia"], 17)
        self.assertEqual(alocado["destreza"], 15)
        self.assertEqual(alocado["constituicao"], 13)

        for orcamento in (15, 22, 25, 28, 32):
            sug = sugerir_point_buy(["forca", "constituicao", "destreza"], orcamento)
            self.assertTrue(sug["valido"])
            self.assertLessEqual(sug["pontos_gastos"], orcamento)

    def test_calcular_atributos_finais_racas_piso_e_nivel(self) -> None:
        base = {
            "forca": 15,
            "destreza": 14,
            "constituicao": 13,
            "inteligencia": 10,
            "sabedoria": 12,
            "carisma": 8,
        }

        # Elfo (+2 Des, -2 Con) no nível 1
        elfo = calcular_atributos_finais(base, raca_id="elfo", nivel=1)
        self.assertEqual(elfo["atributos"]["destreza"]["total"], 16)
        self.assertEqual(elfo["atributos"]["destreza"]["modificador"], 3)
        self.assertEqual(elfo["atributos"]["constituicao"]["total"], 11)
        self.assertEqual(elfo["atributos"]["constituicao"]["modificador"], 0)

        # Piso mínimo de Inteligência 3 para Meio-Orc (-2 Int)
        meio_orc_baixa_int = calcular_atributos_finais(
            {**base, "inteligencia": 4}, raca_id="meio_orc", nivel=1
        )
        self.assertEqual(meio_orc_baixa_int["atributos"]["inteligencia"]["total"], 3)
        self.assertTrue(meio_orc_baixa_int["atributos"]["inteligencia"]["piso_minimo_aplicado"])

        # Aumentos por nível
        self.assertEqual(aumentos_permitidos_por_nivel(1), 0)
        self.assertEqual(aumentos_permitidos_por_nivel(4), 1)
        self.assertEqual(aumentos_permitidos_por_nivel(8), 2)
        with self.assertRaises(ValueError):
            calcular_atributos_finais(base, nivel=1, aumentos_nivel={"forca": 1})

        nv8 = calcular_atributos_finais(
            base,
            raca_id="humano",
            nivel=8,
            aumentos_nivel={"forca": 2},
            modificadores_extras={
                "forca": [
                    {"valor": 2, "tipo": "melhoria", "fonte": "Manoplas de Ogro"},
                    {"valor": 4, "tipo": "melhoria", "fonte": "Força do Touro"},
                ]
            },
        )
        # 15 base + 2 nível + 4 melhoria (sobrepõe +2) = 21 (+5)
        self.assertEqual(nv8["atributos"]["forca"]["total"], 21)
        self.assertEqual(nv8["atributos"]["forca"]["modificador"], 5)
        self.assertEqual(len(nv8["atributos"]["forca"]["calculo"]["sobrepostos"]), 1)

    def test_rerolagem_4d6_padrao_orcamento_fixo_e_piso_int_racial_apenas(self) -> None:
        # Método padrão 4d6 descarta menor agora aplica regra oficial de rerolagem (mods > 0 e maior >= 14)
        for seed in range(1, 25):
            r = rolar_atributos_dnd35("padrao_4d6_descarta_menor", seed=seed)
            soma_m = sum(calcular_modificador(v) for v in r["valores"])
            self.assertGreater(soma_m, 0)
            self.assertGreaterEqual(max(r["valores"]), 14)

        # compra_por_pontos_padrao deve rejeitar orçamento diferente de 25
        with self.assertRaises(ValueError):
            rolar_atributos_dnd35("compra_por_pontos_padrao", orcamento_pontos=28)

        # Piso >= 3 aplica apenas sobre a penalidade racial de Meio-Orc; penalidade externa pode reduzir abaixo de 3
        meio_orc_maldicao = calcular_atributos_finais(
            {
                "forca": 10,
                "destreza": 10,
                "constituicao": 10,
                "inteligencia": 4,
                "sabedoria": 10,
                "carisma": 10,
            },
            raca_id="meio_orc",
            nivel=1,
            modificadores_extras={
                "inteligencia": [{"valor": -2, "tipo": "sem_tipo", "fonte": "Dano de Inteligência"}]
            },
        )
        # Base 4 + ajuste racial limitado a -1 (piso racial 3) - 2 dano externo = 1
        self.assertEqual(meio_orc_maldicao["atributos"]["inteligencia"]["total"], 1)

        # Booleano em Point Buy deve ser rejeitado explicitamente
        pb_bool = calcular_custo_point_buy(
            {
                "forca": True,
                "destreza": 10,
                "constituicao": 10,
                "inteligencia": 10,
                "sabedoria": 10,
                "carisma": False,
            },
            pontos_disponiveis=25,
        )
        self.assertFalse(pb_bool["valido"])
        self.assertGreaterEqual(len(pb_bool["erros"]), 2)
