"""Testes da Gestão Inteligente de Recipientes e Capacidade (SB/CS) em Castles & Crusades."""

from __future__ import annotations

import unittest

from app import app
from motor.motor_cc import gerar_ficha_cc
from motor.motor_cc.equipamentos import processar_equipamentos


class TestCCRecipientesCapacidade(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def test_mitigacao_sb_por_recipiente_e_guardado_em(self) -> None:
        """Itens com SB < capacidade entram na Mochila e mitigam sua SB integralmente."""
        res = processar_equipamentos(
            classe_id="combatente",
            valor_forca=10,
            forca_primario=False,
            constituicao_primario=False,
            movimento_base_m=9.0,
            itens_ids=["mochila", "armadilha_pequena_de_metal", "bandolim", "algemas"],
        )
        sc = res["sobrecarga"]
        gestao = sc["gestao_recipientes"]

        # Mochila (SB 2, Cap 8) guarda armadilha (3), bandolim (2) e algemas (1) => 6 SB mitigada
        self.assertEqual(sc["sb_bruta"], 8.0)
        self.assertEqual(sc["sb_total"], 2.0)
        self.assertEqual(sc["sb_mitigada"], 6.0)
        self.assertEqual(gestao["capacidade_total_slots"], 8)
        self.assertEqual(gestao["capacidade_usada_slots"], 3)
        self.assertEqual(len(gestao["recipientes"]), 1)
        self.assertEqual(gestao["recipientes"][0]["usados"], 3)
        self.assertEqual(gestao["recipientes"][0]["sb_mitigada"], 6.0)
        self.assertEqual(gestao["avulsos_fora"], [])

        guardados = [it["guardado_em"] for it in res["todos_itens_resumo"] if it["id"] != "mochila"]
        self.assertEqual(guardados, ["Mochila", "Mochila", "Mochila"])

    def test_item_sb_maior_ou_igual_capacidade_fica_fora(self) -> None:
        """Item com SB >= capacidade do recipiente não entra e aparece em avulsos_fora com motivo."""
        res = processar_equipamentos(
            classe_id="combatente",
            valor_forca=12,
            forca_primario=True,
            constituicao_primario=False,
            movimento_base_m=9.0,
            itens_ids=["mochila", "lenha_por_dia", "corrente_6_metros"],
        )
        gestao = res["sobrecarga"]["gestao_recipientes"]
        self.assertEqual(gestao["capacidade_usada_slots"], 0)
        self.assertEqual(len(gestao["avulsos_fora"]), 2)
        for fora in gestao["avulsos_fora"]:
            self.assertEqual(fora["motivo"], "SB igual ou maior que a capacidade dos recipientes")
        # Mochila (2) + lenha (8) + corrente (12) = 22
        self.assertEqual(res["sobrecarga"]["sb_total"], 22.0)

    def test_regra_nota_asterisco_itens_miudos(self) -> None:
        """Nota '*': até 10 itens sem SB apreciável = 0 SB; acima de 10 soma +1 SB por bloco de 10."""
        res_10 = processar_equipamentos(
            classe_id="trapaceiro",
            valor_forca=10,
            forca_primario=False,
            constituicao_primario=False,
            movimento_base_m=9.0,
            itens_ids=["apito"] * 10,
        )
        self.assertEqual(res_10["sobrecarga"]["sb_total"], 0.0)
        self.assertEqual(res_10["sobrecarga"]["gestao_recipientes"]["sb_itens_miudos"], 0)
        self.assertEqual(res_10["sobrecarga"]["gestao_recipientes"]["alertas"], [])

        res_11 = processar_equipamentos(
            classe_id="trapaceiro",
            valor_forca=10,
            forca_primario=False,
            constituicao_primario=False,
            movimento_base_m=9.0,
            itens_ids=["apito"] * 11,
        )
        self.assertEqual(res_11["sobrecarga"]["sb_total"], 1.0)
        self.assertEqual(res_11["sobrecarga"]["gestao_recipientes"]["sb_itens_miudos"], 1)
        self.assertEqual(len(res_11["sobrecarga"]["gestao_recipientes"]["alertas"]), 1)

        res_20 = processar_equipamentos(
            classe_id="trapaceiro",
            valor_forca=10,
            forca_primario=False,
            constituicao_primario=False,
            movimento_base_m=9.0,
            itens_ids=["apito"] * 20,
        )
        self.assertEqual(res_20["sobrecarga"]["sb_total"], 2.0)
        self.assertEqual(res_20["sobrecarga"]["gestao_recipientes"]["sb_itens_miudos"], 2)

    def test_regra_nota_2_limite_bolsas_no_cinto(self) -> None:
        """Nota '2': mais de 2 bolsas grandes ou 1 bolsa pequena gera alerta oficial."""
        res_ok = processar_equipamentos(
            classe_id="explorador",
            valor_forca=12,
            forca_primario=True,
            constituicao_primario=False,
            movimento_base_m=9.0,
            itens_ids=["bolsa_de_cinto_grande", "bolsa_de_cinto_grande", "bolsa_de_cinto_pequena"],
        )
        self.assertEqual(res_ok["sobrecarga"]["gestao_recipientes"]["alertas"], [])

        res_excesso_g = processar_equipamentos(
            classe_id="explorador",
            valor_forca=12,
            forca_primario=True,
            constituicao_primario=False,
            movimento_base_m=9.0,
            itens_ids=["bolsa_de_cinto_grande"] * 3,
        )
        self.assertTrue(any("Limite de cinto excedido" in a for a in res_excesso_g["sobrecarga"]["gestao_recipientes"]["alertas"]))
        self.assertTrue(any("Limite de cinto excedido" in a for a in res_excesso_g["avisos"]))

        res_excesso_p = processar_equipamentos(
            classe_id="explorador",
            valor_forca=12,
            forca_primario=True,
            constituicao_primario=False,
            movimento_base_m=9.0,
            itens_ids=["bolsa_de_cinto_pequena"] * 2,
        )
        self.assertTrue(any("Limite de cinto excedido" in a for a in res_excesso_p["sobrecarga"]["gestao_recipientes"]["alertas"]))

    def test_recuperacao_sobrecarga_ao_adicionar_recipiente(self) -> None:
        """Adicionar Saco Grande reduz carga de Carregado/Sobrecarregado para Descarregado na ficha."""
        # 5x armadilha_pequena_de_metal (SB 3 cada = 15 SB > CS 12) -> Carregado
        base_payload = {
            "raca_id": "humano",
            "classe_id": "mago",
            "primarios_escolhidos": ["inteligencia", "destreza", "sabedoria"],
            "atributos_base": {"forca": 9, "destreza": 12, "constituicao": 10, "inteligencia": 16, "sabedoria": 10, "carisma": 10},
            "modo_equipamentos": "manual",
            "itens_ids": ["armadilha_pequena_de_metal"] * 5,
        }
        ficha_sem = gerar_ficha_cc(base_payload)
        self.assertEqual(ficha_sem["equipamentos"]["sobrecarga"]["categoria_id"], "carregado")
        self.assertEqual(ficha_sem["cabecalho"]["movimento_m"], 6.0)

        # Com saco_grande (SB 2, Cap 10), os 5 itens entram => SB total cai de 15 para 2 (Descarregado)
        payload_com = dict(base_payload)
        payload_com["itens_ids"] = ["saco_grande"] + ["armadilha_pequena_de_metal"] * 5
        ficha_com = gerar_ficha_cc(payload_com)
        self.assertEqual(ficha_com["equipamentos"]["sobrecarga"]["categoria_id"], "descarregado")
        self.assertEqual(ficha_com["equipamentos"]["sobrecarga"]["sb_total"], 2.0)
        self.assertEqual(ficha_com["cabecalho"]["movimento_m"], 9.0)

    def test_rota_cc_expoe_painel_recipientes_e_aba(self) -> None:
        """GET /cc deve conter o painel de gestão de recipientes e a aba Recipientes na Lojinha."""
        resp = self.client.get("/cc")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        self.assertIn('id="cc-gestao-recipientes-painel"', html)
        self.assertIn('data-loja-cat="recipientes"', html)


if __name__ == "__main__":
    unittest.main()
