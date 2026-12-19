"""Testes unitários do Orquestrador e Gerador Procedural Nível 1 (D&D 3.5)."""

from __future__ import annotations

import unittest

from motor.motor_dnd35 import (
    gerar_ficha_dnd35_nivel_1,
    gerar_personagem_procedural_dnd35,
    listar_classes,
    listar_racas,
)


class TestProceduralDnd35(unittest.TestCase):
    """Valida integração completa entre módulos na geração manual/híbrida e procedural."""

    def test_gerar_ficha_manual_integra_modificadores_entre_modulos(self) -> None:
        # Guerreiro Humano com Vitalidade (+3 PV) e Iniciativa Aprimorada (+4 Iniciativa) e Cota de Malha (-5 pen.)
        ficha = gerar_ficha_dnd35_nivel_1(
            {
                "nome": "Sir Aldric",
                "classe_id": "guerreiro",
                "raca_id": "humano",
                "tendencia": "LB",
                "atributos_base": {
                    "forca": 16,
                    "destreza": 14,
                    "constituicao": 14,
                    "inteligencia": 10,
                    "sabedoria": 10,
                    "carisma": 8,
                },
                "talento_bonus_classe": "foco_em_arma",
                "talentos_escolhidos": ["vitalidade", "iniciativa_aprimorada"],
                "armadura_id": "cota_de_malha",
                "escudo_id": "escudo_grande_de_metal",
                "armas_ids": ["espada_longa"],
                "modo_ouro": "maximo",
            }
        )

        # PV: 10 (d10) + 2 (CON) + 3 (Vitalidade) = 15
        self.assertEqual(ficha["classe"]["pv"]["total"], 15)
        # Iniciativa: +2 (DES) + 4 (Iniciativa Aprimorada) = +6
        self.assertEqual(ficha["combate"]["iniciativa"]["total"], 6)
        # Penalidade de armadura efetiva (cota_de_malha -5 + escudo_grande_de_metal -2 = -7) afeta Natação (x2 = -14)
        natacao = ficha["pericias"]["pericias"]["natacao"]
        self.assertEqual(natacao["calculo"]["bonus_total"], 3 - 14)  # +3 FOR -14 armadura = -11
        self.assertTrue(ficha["talentos"]["valido"])
        self.assertTrue(ficha["pericias"]["validacao"]["valido"])
        self.assertEqual(ficha["classe"]["ouro_inicial"]["total_po"], 240.0)

    def test_gerador_procedural_todas_11_classes_e_7_racas(self) -> None:
        classes = [c["id"] for c in listar_classes()]
        racas = [r["id"] for r in listar_racas()]

        for idx, cid in enumerate(classes):
            rid = racas[idx % len(racas)]
            f1 = gerar_personagem_procedural_dnd35(
                classe_id=cid,
                raca_id=rid,
                metodo_atributos="padrao_4d6_descarta_menor",
                seed=100 + idx,
            )
            f2 = gerar_personagem_procedural_dnd35(
                classe_id=cid,
                raca_id=rid,
                metodo_atributos="padrao_4d6_descarta_menor",
                seed=100 + idx,
            )
            self.assertEqual(f1, f2, f"Procedural não foi determinístico para {cid}/{rid}")
            self.assertEqual(f1["cabecalho"]["nivel"], 1)
            self.assertTrue(f1["talentos"]["valido"], f"Talentos inválidos em {cid}: {f1['talentos']['erros']}")
            self.assertTrue(f1["pericias"]["validacao"]["valido"], f"Perícias inválidas em {cid}")
            self.assertGreaterEqual(f1["classe"]["pv"]["total"], 1)
            self.assertGreaterEqual(f1["combate"]["ca"]["normal"], 8)

    def test_procedural_com_point_buy_e_valores_de_elite(self) -> None:
        pb = gerar_personagem_procedural_dnd35(
            classe_id="mago",
            raca_id="elfo",
            metodo_atributos="compra_por_pontos_padrao",
            seed=7,
        )
        self.assertTrue(pb["magia"]["conjura"])
        self.assertGreaterEqual(pb["magia"]["valor_atributo"], 15)

        elite = gerar_personagem_procedural_dnd35(
            classe_id="clerigo",
            raca_id="anao",
            metodo_atributos="valores_de_elite",
            seed=9,
        )
        self.assertEqual(elite["rolagem_atributos"]["valores"], [15, 14, 13, 12, 10, 8])
        self.assertTrue(elite["magia"]["conjura"])
        self.assertEqual(len(elite["magia"]["dominios"]), 2)

    def test_monge_com_agarrar_aprimorado_e_dano_desarmado_na_ficha(self) -> None:
        ficha_monge = gerar_ficha_dnd35_nivel_1(
            {
                "nome": "Shen",
                "classe_id": "monge",
                "raca_id": "humano",
                "tendencia": "LN",
                "atributos_base": {
                    "forca": 14,
                    "destreza": 14,
                    "constituicao": 12,
                    "inteligencia": 10,
                    "sabedoria": 15,
                    "carisma": 8,
                },
                "talento_bonus_classe": "agarrar_aprimorado",
                "talentos_escolhidos": ["iniciativa_aprimorada", "esquiva"],
                "armas_ids": ["ataque_desarmado"],
            }
        )
        # Agarrar: BBA 0 + FOR +2 + Agarrar Aprimorado +4 = +6
        self.assertEqual(ficha_monge["combate"]["agarrar"]["total"], 6)
        self.assertEqual(ficha_monge["combate"]["ataques"][0]["dano_texto"], "1d6+2")

    def test_orquestrador_propaga_especializacoes_tiro_certeiro_e_magias_em_combate(self) -> None:
        ficha = gerar_ficha_dnd35_nivel_1(
            {
                "nome": "Aramil",
                "classe_id": "guerreiro",
                "raca_id": "humano",
                "tendencia": "NB",
                "atributos_base": {
                    "forca": 14,
                    "destreza": 16,
                    "constituicao": 12,
                    "inteligencia": 10,
                    "sabedoria": 10,
                    "carisma": 8,
                },
                "graduacoes_pericias": {"escalar": 4, "saltar": 4, "intimidacao": 4},
                "talento_bonus_classe": "foco_em_arma",
                "talentos_escolhidos": ["foco_em_pericia", "tiro_certeiro"],
                "talentos_especializacoes": {
                    "foco_em_arma": ["arco_longo"],
                    "foco_em_pericia": ["escalar"],
                },
                "armadura_id": "couro_batido",
                "escudo_id": None,
                "armas_ids": ["arco_longo"],
            }
        )
        # Escalar: 4 grad + FOR 2 + Foco em Perícia +3 - Pen. Armadura 1 = 8
        self.assertEqual(ficha["pericias"]["pericias"]["escalar"]["total"], 8)
        # Arco Longo: BBA 1 + DES 3 + Foco em Arma 1 = +5 (e Tiro Certeiro +1 condicional)
        atq_arco = ficha["combate"]["ataques"][0]
        self.assertEqual(atq_arco["bonus_ataque"], 5)
        self.assertTrue(
            any("Tiro Certeiro" in c["fonte"] for c in atq_arco["calculo_ataque"]["condicionais"])
        )

        # Conjurador de 1º nível com Escrever Pergaminho + Magias em Combate condicional
        ficha_clerigo = gerar_ficha_dnd35_nivel_1(
            {
                "nome": "Aldric",
                "classe_id": "clerigo",
                "raca_id": "humano",
                "tendencia": "LB",
                "deus": "Heironeous",
                "dominios_ids": ["da_guerra", "do_bem"],
                "atributos_base": {
                    "forca": 14,
                    "destreza": 10,
                    "constituicao": 12,
                    "inteligencia": 10,
                    "sabedoria": 15,
                    "carisma": 12,
                },
                "graduacoes_pericias": {"concentracao": 4, "cura": 4, "conhecimento_religiao": 4},
                "talentos_escolhidos": ["escrever_pergaminho", "magias_em_combate"],
                "armadura_id": None,
                "escudo_id": None,
                "armas_ids": ["espada_longa"],
            }
        )
        self.assertTrue(ficha_clerigo["talentos"]["valido"])
        conc = ficha_clerigo["pericias"]["pericias"]["concentracao"]
        # 4 grad + CON 1 = 5 (Magias em Combate +4 fica apenas em condicionais)
        self.assertEqual(conc["total"], 5)
        self.assertEqual(len(conc["calculo"]["condicionais"]), 1)
        # Domínio da Guerra com Heironeous: FOR +2 + Foco em Arma (+1) = +3
        self.assertEqual(ficha_clerigo["combate"]["ataques"][0]["bonus_ataque"], 3)

    def test_api_procedural_preserva_rolagem_unica(self) -> None:
        from app import app

        client = app.test_client()

        # 1. Método livre (4d6 descarta menor) com valores pré-rolados
        vals = [17, 15, 13, 12, 10, 9]
        r_livre = client.post(
            "/api/dnd35/procedural",
            json={
                "classe_id": "guerreiro",
                "raca_id": "humano",
                "nivel": 1,
                "metodo_atributos": "padrao_4d6_descarta_menor",
                "valores_rolados": vals,
                "seed": 42,
            },
        )
        self.assertEqual(r_livre.status_code, 200)
        f_livre = r_livre.get_json()
        self.assertTrue(f_livre["rolagem_atributos"]["pre_rolado"])
        self.assertEqual(f_livre["rolagem_atributos"]["valores"], vals)
        bases_livre = [v["base"] for v in f_livre["atributos"]["atributos"].values()]
        self.assertEqual(sorted(bases_livre, reverse=True), sorted(vals, reverse=True))
        self.assertEqual(f_livre["atributos"]["atributos"]["forca"]["base"], 17)

        # 2. Método em ordem (3d6 em ordem) preservando posição exata
        em_ordem = {
            "forca": 14,
            "destreza": 9,
            "constituicao": 12,
            "inteligencia": 16,
            "sabedoria": 11,
            "carisma": 8,
        }
        r_ord = client.post(
            "/api/dnd35/procedural",
            json={
                "classe_id": "mago",
                "raca_id": "humano",
                "nivel": 1,
                "metodo_atributos": "personagens_padrao_aleatorios",
                "atributos_em_ordem": em_ordem,
                "seed": 7,
            },
        )
        self.assertEqual(r_ord.status_code, 200)
        f_ord = r_ord.get_json()
        self.assertTrue(f_ord["rolagem_atributos"]["pre_rolado"])
        for k, val_esperado in em_ordem.items():
            self.assertEqual(f_ord["atributos"]["atributos"][k]["base"], val_esperado)

        # 3. Rejeita valores fora da faixa 3..18 ou lista incompleta
        r_inv1 = client.post(
            "/api/dnd35/procedural",
            json={
                "metodo_atributos": "padrao_4d6_descarta_menor",
                "valores_rolados": [19, 14, 13, 12, 10, 8],
            },
        )
        self.assertEqual(r_inv1.status_code, 400)

        r_inv2 = client.post(
            "/api/dnd35/procedural",
            json={
                "metodo_atributos": "personagens_padrao_aleatorios",
                "atributos_em_ordem": {"forca": 10},
            },
        )
        self.assertEqual(r_inv2.status_code, 400)

        r_inv3 = client.post(
            "/api/dnd35/procedural",
            json={
                "metodo_atributos": "padrao_4d6_descarta_menor",
                "atributos_em_ordem": em_ordem,
            },
        )
        self.assertEqual(r_inv3.status_code, 400)
