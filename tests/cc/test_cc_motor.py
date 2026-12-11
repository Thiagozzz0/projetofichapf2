"""Testes unitários do motor de regras de Castles & Crusades (motor_cc)."""

from __future__ import annotations

import unittest

from motor.motor_cc import METODOS_GERACAO, REGRAS_PV, gerar_ficha_cc, obter_opcoes_criacao, rolar_atributos
from motor.motor_cc.atributos import calcular_modificador
from motor.motor_cc.dados import (
    listar_classes,
    listar_disposicoes,
    listar_magias,
    listar_racas,
    mapa_todos_equipamentos,
)


class TestMotorCC(unittest.TestCase):
    def test_carregamento_completo_dados_cc(self) -> None:
        self.assertEqual(len(listar_racas()), 7)
        self.assertEqual(len(listar_classes()), 13)
        self.assertEqual(len(listar_disposicoes()), 9)
        self.assertEqual(len(mapa_todos_equipamentos()), 326)
        self.assertEqual(len(listar_magias()), 378)

        opcoes = obter_opcoes_criacao()
        self.assertEqual(len(opcoes["metodos_atributos"]), 4)
        self.assertEqual(len(opcoes["racas"]), 7)
        self.assertEqual(len(opcoes["classes"]), 13)

    def test_tabela_modificadores_oficial_cc(self) -> None:
        esperados = {
            1: -4,
            2: -3,
            3: -3,
            4: -2,
            5: -2,
            6: -1,
            8: -1,
            9: 0,
            12: 0,
            13: 1,
            15: 1,
            16: 2,
            17: 2,
            18: 3,
            19: 3,
        }
        for val, mod in esperados.items():
            self.assertEqual(calcular_modificador(val), mod, f"Valor {val}")

    def test_quatro_metodos_rolagem_atributos(self) -> None:
        for metodo in METODOS_GERACAO:
            res = rolar_atributos(metodo=metodo, seed=42)
            self.assertEqual(res["metodo"], metodo)
            self.assertEqual(len(res["valores"]), 6)
            for v in res["valores"].values():
                self.assertGreaterEqual(v, 3)
                self.assertLessEqual(v, 18)
            if metodo == "distribuido_62":
                self.assertEqual(sum(res["valores"].values()), 62)
            if metodo == "old_school_3d6_ordem":
                self.assertFalse(res["alocacao_livre"])
                self.assertEqual(len(res["sugestoes_classes"]), 13)

    def test_distribuido_62_rejeita_soma_invalida(self) -> None:
        with self.assertRaises(ValueError):
            gerar_ficha_cc(
                {
                    "raca_id": "humano",
                    "classe_id": "combatente",
                    "metodo_geracao": "distribuido_62",
                    "atributos_base": {
                        "forca": 18,
                        "destreza": 18,
                        "constituicao": 18,
                        "inteligencia": 10,
                        "sabedoria": 10,
                        "carisma": 10,
                    },
                }
            )

    def test_primarios_humano_vs_anao_e_meio_elfo(self) -> None:
        base_62 = {
            "forca": 15,
            "destreza": 12,
            "constituicao": 13,
            "inteligencia": 8,
            "sabedoria": 7,
            "carisma": 7,
        }
        ficha_hum = gerar_ficha_cc(
            {
                "nome": "Aldric",
                "raca_id": "humano",
                "classe_id": "combatente",
                "metodo_geracao": "distribuido_62",
                "atributos_base": base_62,
                "primarios_escolhidos": ["constituicao", "destreza"],
            }
        )
        self.assertEqual(ficha_hum["atributos"]["total_primarios"], 3)
        self.assertEqual(ficha_hum["atributos"]["atributos"]["forca"]["classe_base_siege"], 12)
        self.assertEqual(ficha_hum["atributos"]["atributos"]["inteligencia"]["classe_base_siege"], 18)
        self.assertEqual(ficha_hum["cabecalho"]["rotulo_metodo"], "Distribuído: 62 pontos")

        ficha_anao = gerar_ficha_cc(
            {
                "raca_id": "anao",
                "classe_id": "combatente",
                "metodo_geracao": "classico_3d6_livre",
                "atributos_base": base_62,
                "primarios_escolhidos": ["constituicao"],
            }
        )
        self.assertEqual(ficha_anao["atributos"]["total_primarios"], 2)
        # Anão: +1 CON, -1 DES
        self.assertEqual(ficha_anao["atributos"]["atributos"]["constituicao"]["valor"], 14)
        self.assertEqual(ficha_anao["atributos"]["atributos"]["destreza"]["valor"], 11)

        ficha_me = gerar_ficha_cc(
            {
                "raca_id": "meio_elfo",
                "linhagem_meio_elfo": "humana",
                "atributo_secundario_meio_elfo": "sabedoria",
                "classe_id": "bardo",
                "metodo_geracao": "classico_3d6_livre",
                "atributos_base": base_62,
            }
        )
        # Bardo tem CAR como primário; SAB é secundário e recebe +2 da linhagem humana
        self.assertEqual(ficha_me["atributos"]["atributo_secundario_meio_elfo"], "sabedoria")
        self.assertEqual(ficha_me["atributos"]["atributos"]["sabedoria"]["bonus_extra_teste"], 2)

    def test_pv_pos_nivel_10_e_ca_sobrecarga(self) -> None:
        base = {
            "forca": 10,
            "destreza": 16,  # +2
            "constituicao": 14,  # +1
            "inteligencia": 10,
            "sabedoria": 10,
            "carisma": 10,
        }
        ficha = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 12,
                "regra_pv": "maximo_cheio",
                "seed": 10,
                "atributos_base": base,
                "armadura_id": "camisa_de_cota_de_malha",
                "escudo_id": "escudo_medio_de_aco",
                "armas_ids": ["espada_longa", "arco_longo"],
            }
        )
        # N1 cheio (10+1=11), N2..10 rolados (1..10 + 1), N11..12 = 4 cada fixo pos-10
        por_nivel = ficha["combate"]["pv"]["por_nivel"]
        self.assertEqual(len(por_nivel), 12)
        self.assertEqual(por_nivel[0]["rolagem"], 10)
        self.assertEqual(por_nivel[0]["pv"], 11)
        for p in por_nivel[1:10]:
            self.assertTrue(1 <= p["rolagem"] <= 10)
            self.assertEqual(p["pv"], max(1, p["rolagem"] + 1))
        for p in por_nivel[10:]:
            self.assertEqual(p["pv"], 4)
            self.assertEqual(p["origem"], "fixo_pos_10")
        self.assertEqual(ficha["combate"]["pv"]["total"], sum(x["pv"] for x in por_nivel))
        self.assertEqual(len(ficha["combate"]["ataques"]), 2)
        self.assertEqual(ficha["combate"]["ca"]["total"], 10 + 4 + 1 + 2)  # 17

        # Testar perda de bônus de DES na CA quando Sobrecarregado (SB > 3 * CS)
        # FOR 3 (sem FOR/CON primários) => CS = 3, limite carregado = 9; itens de SB alto estouram 9
        base_fraco = {
            "forca": 3,
            "destreza": 16,  # +2
            "constituicao": 10,
            "inteligencia": 16,
            "sabedoria": 10,
            "carisma": 10,
        }
        ficha_sobre = gerar_ficha_cc(
            {
                "raca_id": "elfo",
                "classe_id": "mago",
                "primarios_escolhidos": ["destreza"],
                "atributos_base": base_fraco,
                "armadura_id": "armadura_completa",
                "escudo_id": "escudo_grande_de_aco",
                "armas_ids": ["alabarda", "bardiche"],
            }
        )
        self.assertEqual(ficha_sobre["equipamentos"]["sobrecarga"]["categoria_id"], "sobrecarregado")
        self.assertTrue(ficha_sobre["combate"]["ca"]["perdeu_des_por_sobrecarga"])
        self.assertEqual(ficha_sobre["combate"]["ca"]["mod_destreza"], 0)

    def test_conjuracao_com_feiticos_bonus_por_atributo(self) -> None:
        base = {
            "forca": 10,
            "destreza": 12,
            "constituicao": 12,
            "inteligencia": 18,  # +1 de 1º, +1 de 2º, +1 de 3º (cumulativo)
            "sabedoria": 10,
            "carisma": 10,
        }
        # Mago nível 1: tem acesso a 0º e 1º (não a 2º nem 3º) -> só ganha +1 de 1º!
        ficha_n1 = gerar_ficha_cc(
            {
                "raca_id": "elfo",
                "classe_id": "mago",
                "nivel": 1,
                "atributos_base": base,
                "auto_completar_feiticos": True,
            }
        )
        esp_n1 = ficha_n1["magias"]["espacos_por_circulo"]
        self.assertEqual(esp_n1["1"]["bonus_atributo"], 1)
        self.assertNotIn("2", esp_n1)

        # Mago nível 5: tem acesso a 0º, 1º, 2º e 3º -> ganha +1 em 1º, 2º e 3º!
        ficha_n5 = gerar_ficha_cc(
            {
                "raca_id": "elfo",
                "classe_id": "mago",
                "nivel": 5,
                "atributos_base": base,
                "auto_completar_feiticos": True,
            }
        )
        esp_n5 = ficha_n5["magias"]["espacos_por_circulo"]
        self.assertEqual(esp_n5["1"]["bonus_atributo"], 1)
        self.assertEqual(esp_n5["2"]["bonus_atributo"], 1)
        self.assertEqual(esp_n5["3"]["bonus_atributo"], 1)

    def test_todas_combinacoes_7_racas_x_13_classes(self) -> None:
        base = {
            "forca": 12,
            "destreza": 12,
            "constituicao": 12,
            "inteligencia": 12,
            "sabedoria": 12,
            "carisma": 12,
        }
        for raca in listar_racas():
            for classe in listar_classes():
                ficha = gerar_ficha_cc(
                    {
                        "raca_id": raca["id"],
                        "classe_id": classe["id"],
                        "nivel": 3,
                        "atributos_base": base,
                        "regra_pv": "padrao",
                        "auto_completar_feiticos": True,
                    }
                )
                self.assertGreater(ficha["combate"]["pv"]["total"], 0)
                self.assertGreaterEqual(ficha["combate"]["ca"]["total"], 9)

    def test_regras_hp_cheio_rolar_2x_e_padrao(self) -> None:
        self.assertEqual(set(REGRAS_PV.keys()), {"padrao", "maximo_cheio", "rolar_2x_maior"})
        base = {
            "forca": 14,
            "destreza": 12,
            "constituicao": 14,  # +1 mod CON
            "inteligencia": 10,
            "sabedoria": 10,
            "carisma": 10,
        }
        # Opcionais antigas devem ser rejeitadas
        for regra_removida in ("opcional_1_maximo_n1", "opcional_2_multiplas_rolagens_con", "media_fixa"):
            with self.assertRaises(ValueError):
                gerar_ficha_cc(
                    {
                        "raca_id": "humano",
                        "classe_id": "combatente",
                        "nivel": 1,
                        "atributos_base": base,
                        "regra_pv": regra_removida,
                    }
                )

        # Combatente (d10) nível 4 com +1 CON -> Nv. 1 cheio (10+1=11), Nv. 2–4 rolados normalmente
        ficha_cheio = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 4,
                "atributos_base": base,
                "regra_pv": "maximo_cheio",
                "seed": 42,
            }
        )
        self.assertEqual(ficha_cheio["cabecalho"]["regra_pv"], "maximo_cheio")
        self.assertEqual(ficha_cheio["cabecalho"]["rotulo_pv"], "HP: Cheio no 1º Nv.")
        por_nv_cheio = ficha_cheio["combate"]["pv"]["por_nivel"]
        self.assertEqual(por_nv_cheio[0]["rolagem"], 10)
        self.assertEqual(por_nv_cheio[0]["pv"], 11)
        for p in por_nv_cheio[1:]:
            self.assertTrue(1 <= p["rolagem"] <= 10)
            self.assertEqual(p["pv"], max(1, p["rolagem"] + 1))
        self.assertTrue(any(p["rolagem"] < 10 for p in por_nv_cheio[1:]))

        # Rolar 2x e pegar o maior apenas no 1º nível; níveis 2–5 rolam 1x normalmente
        ficha_2x = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 5,
                "atributos_base": base,
                "regra_pv": "rolar_2x_maior",
                "seed": 42,
            }
        )
        self.assertEqual(ficha_2x["cabecalho"]["regra_pv"], "rolar_2x_maior")
        self.assertEqual(ficha_2x["cabecalho"]["rotulo_pv"], "HP: Rolar 2x no 1º Nv.")
        por_nv_2x = ficha_2x["combate"]["pv"]["por_nivel"]
        self.assertEqual(len(por_nv_2x[0]["rolagens"]), 2)
        self.assertEqual(por_nv_2x[0]["rolagem"], max(por_nv_2x[0]["rolagens"]))
        self.assertEqual(por_nv_2x[0]["pv"], max(1, por_nv_2x[0]["rolagem"] + 1))
        for nivel_pv in por_nv_2x[1:]:
            self.assertNotIn("rolagens", nivel_pv)
            self.assertTrue(1 <= nivel_pv["rolagem"] <= 10)
            self.assertEqual(nivel_pv["pv"], max(1, nivel_pv["rolagem"] + 1))

        # Padrão rola desde nível 1
        ficha_pad = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "mago",
                "nivel": 3,
                "atributos_base": base,
                "regra_pv": "padrao",
                "seed": 7,
            }
        )
        self.assertEqual(ficha_pad["cabecalho"]["rotulo_pv"], "HP: Padrão (rolado)")

    def test_capacidade_mochila_e_referencia_completa_ordenada(self) -> None:
        # Mago Humano (Mov 9m) com FOR 7 (CS 7): itens guardados na Mochila não somam SB extra
        base = {
            "forca": 7,
            "destreza": 12,
            "constituicao": 10,
            "inteligencia": 16,
            "sabedoria": 10,
            "carisma": 10,
        }
        ficha = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "mago",
                "nivel": 3,
                "atributos_base": base,
                "regra_pv": "padrao",
                "armas_ids": ["adaga"],
                "itens_ids": [
                    "mochila",          # SB 2, cap 8
                    "cantil",           # Corpo/Cinto (SB 1)
                    "racoes_1_dia",     # SB 1 x 4 -> cabe na mochila (4 slots)
                    "racoes_1_dia",
                    "racoes_1_dia",
                    "racoes_1_dia",
                    "oleo_frasco",      # SB 1 -> cabe na mochila (1 slot)
                    "tocha",            # SB 1 x 2 -> cabe na mochila (2 slots)
                    "tocha",
                    "cinto_para_componentes",      # Corpo/Cinto (SB 2)
                ],
                "auto_completar_feiticos": True,
                "seed": 11,
            }
        )
        sc = ficha["equipamentos"]["sobrecarga"]
        # SB efetiva = adaga (1) + cantil (1, corpo/cinto) + cinto_para_componentes (2, corpo/cinto) + mochila (2) = 6 <= CS 7 -> Descarregado, Movimento 9 m!
        self.assertEqual(sc["sb_total"], 6.0)
        self.assertEqual(sc["sb_bruta"], 13.0)
        self.assertEqual(sc["itens_em_recipientes"], 7)
        self.assertEqual(ficha["cabecalho"]["movimento_m"], 9.0)
        resumo = ficha["equipamentos"]["todos_itens_resumo"]
        nomes_resumo = [it["nome"] for it in resumo]
        self.assertIn("Ração de Viagem: 4", nomes_resumo)
        # Itens de corpo/cinto vêm primeiro; itens na mochila vêm depois
        idx_primeiro_mochila = next(i for i, it in enumerate(resumo) if it["na_mochila"])
        self.assertTrue(all(not it["na_mochila"] for it in resumo[:idx_primeiro_mochila]))
        self.assertTrue(all(it["na_mochila"] for it in resumo[idx_primeiro_mochila:]))

        # Referência Completa na ordem Raça -> Classe -> Grimório (Magias) -> Outras Particularidades
        refs = ficha["referencia_completa"]
        self.assertEqual([s["id"] for s in refs], ["raca", "classe", "magias", "particularidades"])
        self.assertIn("Grimório", refs[2]["titulo"])
        grupos = refs[2]["grupos"]
        self.assertGreaterEqual(len(grupos), 3)
        self.assertIn("Truques (Nível 0)", grupos[0]["titulo"])
        self.assertIn("1º Círculo", grupos[1]["titulo"])
        self.assertIn("2º Círculo", grupos[2]["titulo"])
        # Verifica que descrições completas de magias estão presentes
        itens_mag = refs[2]["itens"]
        self.assertGreater(len(itens_mag), 1)
        self.assertTrue(any(len(it["descricao"]) > 40 for it in itens_mag[1:]))

    def test_ca_destreza_positiva_negativa_e_sobrecarga(self) -> None:
        # 1. DES positiva soma na CA
        f_pos = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "atributos_base": {"forca": 12, "destreza": 16, "constituicao": 12, "inteligencia": 10, "sabedoria": 10, "carisma": 10},
            }
        )
        self.assertEqual(f_pos["combate"]["ca"]["mod_destreza"], 2)
        self.assertEqual(f_pos["combate"]["ca"]["total"], 12)

        f_pos_arm = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "atributos_base": {"forca": 12, "destreza": 16, "constituicao": 12, "inteligencia": 10, "sabedoria": 10, "carisma": 10},
                "armadura_id": "armadura_de_couro",
            }
        )
        self.assertEqual(f_pos_arm["combate"]["ca"]["total"], 14)

        # 2. DES negativa subtrai da CA (inclusive abaixo de 10 e com armadura)
        f_neg = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "atributos_base": {"forca": 12, "destreza": 5, "constituicao": 12, "inteligencia": 10, "sabedoria": 10, "carisma": 10},
            }
        )
        self.assertEqual(f_neg["combate"]["ca"]["mod_destreza"], -2)
        self.assertEqual(f_neg["combate"]["ca"]["total"], 8)

        f_neg3 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "atributos_base": {"forca": 12, "destreza": 3, "constituicao": 12, "inteligencia": 10, "sabedoria": 10, "carisma": 10},
            }
        )
        self.assertEqual(f_neg3["combate"]["ca"]["mod_destreza"], -3)
        self.assertEqual(f_neg3["combate"]["ca"]["total"], 7)

        f_neg_arm = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "atributos_base": {"forca": 12, "destreza": 5, "constituicao": 12, "inteligencia": 10, "sabedoria": 10, "carisma": 10},
                "armadura_id": "armadura_de_couro",
            }
        )
        self.assertEqual(f_neg_arm["combate"]["ca"]["total"], 10)

        # 3. Sobrecarregado remove apenas bonus positivo; penalidade negativa de DES continua subtraindo
        f_neg_sobre = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "mago",
                "primarios_escolhidos": ["destreza", "sabedoria"],
                "atributos_base": {"forca": 3, "destreza": 5, "constituicao": 10, "inteligencia": 16, "sabedoria": 10, "carisma": 10},
                "armadura_id": "armadura_completa",
                "escudo_id": "escudo_grande_de_aco",
                "armas_ids": ["alabarda", "bardiche"],
            }
        )
        self.assertEqual(f_neg_sobre["equipamentos"]["sobrecarga"]["categoria_id"], "sobrecarregado")
        self.assertFalse(f_neg_sobre["combate"]["ca"]["perdeu_des_por_sobrecarga"])
        self.assertEqual(f_neg_sobre["combate"]["ca"]["mod_destreza"], -2)
        self.assertEqual(
            f_neg_sobre["combate"]["ca"]["total"],
            10 + f_neg_sobre["combate"]["ca"]["armadura"] + f_neg_sobre["combate"]["ca"]["escudo"] - 2,
        )

    def test_compra_por_unidades_agrupamento_moedas_e_legado(self) -> None:
        from motor.motor_cc.exportacao import (
            exportar_ficha_cc_docx,
            exportar_ficha_cc_pdf,
            exportar_ficha_cc_txt,
            exportar_ficha_cc_txt_pdf,
        )

        # 1. Compra de 5 Ração de Viagem (50 pc cada = 250 pc) + 3 Tochas (1 pc cada = 3 pc) + 20 Flechas (10 pc cada = 200 pc)
        ficha = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "ouro_manual_po": 10,  # 1000 pc
                "armas_ids": ["arco_curto"] + ["flecha"] * 20,
                "itens_ids": ["racoes_1_dia"] * 5 + ["tocha"] * 3,
            }
        )
        eq = ficha["equipamentos"]
        # Arco Curto (30 po = 3000 pc) + 20 Flechas (200 pc) + 5 Rações (250 pc) + 3 Tochas (3 pc) = 3453 pc
        self.assertEqual(eq["custo_total_pc"], 3453)
        self.assertEqual(eq["moedas_restantes"]["total_pc"], 1000 - 3453)
        # Ataques da ficha com arco e flechas listam apenas o arco (sem flecha)
        self.assertEqual([a["id"] for a in ficha["combate"]["ataques"]], ["arco_curto"])

        # Apenas 5 rações + 3 tochas sem arco para validar saldo positivo exato
        ficha_saldo = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "ouro_manual_po": 10,  # 1000 pc
                "armas_ids": [{"id": "flecha", "quantidade": 20}],
                "itens_ids": [{"id": "racoes_1_dia", "quantidade": 5}, {"id": "tocha", "quantidade": 3}],
            }
        )
        eq_s = ficha_saldo["equipamentos"]
        # 200 + 250 + 3 = 453 pc -> restante 547 pc = 5 po, 4 pp, 7 pc
        self.assertEqual(eq_s["custo_total_pc"], 453)
        self.assertEqual(eq_s["moedas_restantes"], {"ouro": 5, "prata": 4, "cobre": 7, "total_pc": 547})
        # SB = 20*0.1 (2.0) + 5*1 (5.0) + 3*1 (3.0) = 10.0
        self.assertEqual(eq_s["sobrecarga"]["sb_total"], 10.0)

        resumo_por_id = {it["id"]: it for it in eq_s["todos_itens_resumo"]}
        self.assertEqual(resumo_por_id["racoes_1_dia"]["nome"], "Ração de Viagem: 5")
        self.assertEqual(resumo_por_id["racoes_1_dia"]["quantidade"], 5)
        self.assertEqual(resumo_por_id["tocha"]["nome"], "Tocha: 3")
        self.assertEqual(resumo_por_id["tocha"]["quantidade"], 3)
        self.assertEqual(resumo_por_id["flecha"]["nome"], "Flecha: 20")
        self.assertEqual(resumo_por_id["flecha"]["quantidade"], 20)

        # Munições isoladas não entram na tabela de ataques, permanecendo apenas no inventário
        atqs = ficha_saldo["combate"]["ataques"]
        self.assertEqual(atqs, [])

        # Exportadores exibem o formato agrupado "Ração de Viagem: 5" e "Tocha: 3"
        txt = exportar_ficha_cc_txt(ficha_saldo)
        self.assertIn("Ração de Viagem: 5", txt)
        self.assertIn("Tocha: 3", txt)
        self.assertTrue(len(exportar_ficha_cc_docx(ficha_saldo)) > 1000)
        self.assertTrue(len(exportar_ficha_cc_pdf(ficha_saldo)) > 1000)
        self.assertTrue(len(exportar_ficha_cc_txt_pdf(ficha_saldo)) > 1000)

        # 2. Compatibilidade com IDs legados de pacotes
        ficha_leg = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "ouro_manual_po": 10,
                "armas_ids": ["flechas_20"],
                "itens_ids": ["racoes_1_semana", "vela_5_unidades"],
            }
        )
        res_leg = {it["id"]: it for it in ficha_leg["equipamentos"]["todos_itens_resumo"]}
        self.assertEqual(res_leg["racoes_1_dia"]["quantidade"], 7)
        self.assertEqual(res_leg["racoes_1_dia"]["nome"], "Ração de Viagem: 7")
        self.assertEqual(res_leg["vela"]["quantidade"], 5)
        self.assertEqual(res_leg["vela"]["nome"], "Vela: 5")
        self.assertEqual(res_leg["flecha"]["quantidade"], 20)

    def test_gerar_ficha_cc_subseeds_independentes_atributos_ouro_pv(self) -> None:
        # 1. Reprodutibilidade determinística com seed fixa
        payload_base = {
            "raca_id": "humano",
            "classe_id": "clerigo",
            "nivel": 5,
            "metodo_geracao": "classico_3d6_livre",
            "modo_ouro": "rolar",
            "regra_pv": "padrao",
            "modo_feiticos": "aleatorio",
            "seed": 2026,
        }
        f1 = gerar_ficha_cc(payload_base)
        f2 = gerar_ficha_cc(payload_base)
        self.assertEqual(f1["atributos"], f2["atributos"])
        self.assertEqual(f1["combate"]["pv"], f2["combate"]["pv"])
        self.assertEqual(f1["equipamentos"]["ouro_inicial"], f2["equipamentos"]["ouro_inicial"])
        self.assertEqual(f1["magias"]["feiticos_por_circulo"], f2["magias"]["feiticos_por_circulo"])

        # 2. Independência entre atributos (3d6) e PV (d6) no Trapaceiro nível 6 em múltiplas seeds
        coincidencias_for_e_des = 0
        for sd in range(1, 41):
            f = gerar_ficha_cc(
                {
                    "raca_id": "humano",
                    "classe_id": "trapaceiro",
                    "nivel": 6,
                    "metodo_geracao": "classico_3d6_livre",
                    "modo_ouro": "rolar",
                    "regra_pv": "padrao",
                    "seed": sd,
                }
            )
            for_base = f["atributos"]["atributos"]["forca"]["base"]
            des_base = f["atributos"]["atributos"]["destreza"]["base"]
            rolagens_pv = [int(p["rolagem"]) for p in f["combate"]["pv"]["por_nivel"]]
            if sum(rolagens_pv[:3]) == for_base and sum(rolagens_pv[3:6]) == des_base:
                coincidencias_for_e_des += 1

        self.assertLess(
            coincidencias_for_e_des,
            40,
            "Rolagens de PV (d6) não devem repetir sistematicamente os 3d6 de FOR e DES.",
        )
        self.assertLessEqual(coincidencias_for_e_des, 5)

    def test_rolagens_sem_seed_usam_system_random_e_respeitam_faixas(self) -> None:
        from motor.motor_cc.combate import calcular_pv
        from motor.motor_cc.dados import mapa_classes
        from motor.motor_cc.equipamentos import obter_ouro_inicial

        for metodo in ("old_school_3d6_ordem", "classico_3d6_livre", "heroico_4d6"):
            rol = rolar_atributos(metodo=metodo, seed=None)
            self.assertEqual(len(rol["valores"]), 6)
            for v in rol["valores"].values():
                self.assertGreaterEqual(v, 3)
                self.assertLessEqual(v, 18)

        combatente = mapa_classes()["combatente"]
        pv = calcular_pv(combatente, nivel=4, mod_con=1, regra_pv="padrao", seed=None)
        self.assertEqual(len(pv["por_nivel"]), 4)
        for ent in pv["por_nivel"]:
            self.assertGreaterEqual(ent["rolagem"], 1)
            self.assertLessEqual(ent["rolagem"], 10)

        ouro = obter_ouro_inicial("combatente", modo="rolar", seed=None)
        self.assertGreaterEqual(ouro["inicial_po"], 30)
        self.assertLessEqual(ouro["inicial_po"], 240)

    def test_calcular_ataques_filtra_municoes_e_agrupa_armas(self) -> None:
        from motor.motor_cc.combate import calcular_ataques
        from motor.motor_cc.exportacao import exportar_ficha_cc_txt
        from motor.motor_cc.progressao import subir_nivel_ficha_cc

        catalogo = mapa_todos_equipamentos()
        armas_entrada = [
            catalogo["adaga"],
            catalogo["adaga"],
            catalogo["arco_longo"],
            catalogo["flecha"],
            catalogo["flecha_prata"],
            catalogo["virote"],
        ]
        ataques_dir = calcular_ataques(armas=armas_entrada, bpa=2, mod_for=1, mod_des=2)
        self.assertEqual([a["id"] for a in ataques_dir], ["adaga", "arco_longo"])
        self.assertEqual(ataques_dir[0]["nome"], "Adaga: 2")
        self.assertEqual(ataques_dir[0]["quantidade"], 2)

        ficha = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 1,
                "ouro_manual_po": 200,
                "armas_ids": [
                    {"id": "arco_longo", "quantidade": 1},
                    {"id": "besta_leve", "quantidade": 1},
                    {"id": "flecha", "quantidade": 20},
                    {"id": "flecha_prata", "quantidade": 2},
                    {"id": "virote", "quantidade": 12},
                ],
                "seed": 77,
            }
        )
        ids_ataques = [a["id"] for a in ficha["combate"]["ataques"]]
        self.assertEqual(ids_ataques, ["arco_longo", "besta_leve"])
        for mid in ("flecha", "flecha_prata", "virote"):
            self.assertNotIn(mid, ids_ataques)

        resumo_ids = {it["id"] for it in ficha["equipamentos"]["todos_itens_resumo"]}
        self.assertTrue({"flecha", "flecha_prata", "virote"}.issubset(resumo_ids))

        txt = exportar_ficha_cc_txt(ficha)
        self.assertIn("Flecha: 20", txt)
        self.assertNotIn("como Arco", txt)
        self.assertNotIn("como Besta", txt)

        ficha_nv2 = subir_nivel_ficha_cc(ficha, seed=78)
        self.assertEqual(
            [a["id"] for a in ficha_nv2["combate"]["ataques"]],
            ["arco_longo", "besta_leve"],
        )

    def test_calcular_ataques_armas_arremesso_aplicam_for_no_dano(self) -> None:
        from motor.motor_cc.combate import calcular_ataques

        catalogo = mapa_todos_equipamentos()
        arremesso_ids = ("dardo", "arpao", "aclis", "boleadeira", "azagaia", "pedra")
        mecanicos_ids = (
            "arco_longo",
            "arco_longo_composto",
            "arco_curto",
            "arco_curto_composto",
            "besta_leve",
            "besta_de_mao",
            "besta_pesada",
            "funda",
            "zarabatana",
        )

        # 1. Arremesso com FOR positiva (+2) e DES (+1)
        armas_arremesso = [catalogo[aid] for aid in arremesso_ids]
        atqs_pos = {a["id"]: a for a in calcular_ataques(armas=armas_arremesso, bpa=1, mod_for=2, mod_des=1)}
        for aid in arremesso_ids:
            a = atqs_pos[aid]
            self.assertEqual(a["tipo"], "distancia")
            self.assertEqual(a["mod_ataque"], 1)
            self.assertEqual(a["mod_dano"], 2)
            self.assertEqual(a["total_dano"], f"{catalogo[aid]['dano']}+2")

        # 2. Arremesso com FOR negativa (-1) e DES (+2)
        atqs_neg = {a["id"]: a for a in calcular_ataques(armas=armas_arremesso, bpa=1, mod_for=-1, mod_des=2)}
        for aid in arremesso_ids:
            a = atqs_neg[aid]
            self.assertEqual(a["tipo"], "distancia")
            self.assertEqual(a["mod_ataque"], 2)
            self.assertEqual(a["mod_dano"], -1)
            self.assertEqual(a["total_dano"], f"{catalogo[aid]['dano']}-1")

        # 3. Projéteis mecânicos e de sopro continuam com mod_dano = 0
        armas_mec = [catalogo[aid] for aid in mecanicos_ids]
        atqs_mec = {a["id"]: a for a in calcular_ataques(armas=armas_mec, bpa=1, mod_for=3, mod_des=2)}
        for aid in mecanicos_ids:
            a = atqs_mec[aid]
            self.assertEqual(a["tipo"], "distancia")
            self.assertEqual(a["mod_ataque"], 2)
            self.assertEqual(a["mod_dano"], 0)
            self.assertEqual(a["total_dano"], str(catalogo[aid]["dano"]))

        # 4. Integração em gerar_ficha_cc com FOR +2 (16)
        ficha = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 1,
                "metodo_geracao": "distribuido_62",
                "atributos_base": {
                    "forca": 16,
                    "destreza": 14,
                    "constituicao": 10,
                    "inteligencia": 8,
                    "sabedoria": 7,
                    "carisma": 7,
                },
                "ouro_manual_po": 200,
                "armas_ids": ["arpao", "dardo", "arco_longo"],
                "seed": 99,
            }
        )
        por_id = {a["id"]: a for a in ficha["combate"]["ataques"]}
        self.assertEqual(por_id["arpao"]["mod_dano"], 2)
        self.assertEqual(por_id["arpao"]["total_dano"], "1d6+2")
        self.assertEqual(por_id["dardo"]["mod_dano"], 2)
        self.assertEqual(por_id["dardo"]["total_dano"], "1d3+2")
        self.assertEqual(por_id["arco_longo"]["mod_dano"], 0)
        self.assertEqual(por_id["arco_longo"]["total_dano"], "1d6")


if __name__ == "__main__":
    unittest.main()
