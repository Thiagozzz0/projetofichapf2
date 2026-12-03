"""Testes rigorosos de proficiências de equipamentos das 13 classes (e multi-classe) de C&C."""

from __future__ import annotations

import unittest

from app import app
from motor.motor_cc import (
    obter_proficiencias_classe_cc,
    obter_proficiencias_combinadas_cc,
)
from motor.motor_cc.dados import carregar_equipamentos, listar_classes


class TestCCProficienciasEquipamentos(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()
        eq = carregar_equipamentos()
        self.todos_arm = {x["id"] for x in eq.get("armaduras", [])}
        self.todos_esc = {x["id"] for x in eq.get("escudos", [])}
        self.todos_elm = {x["id"] for x in eq.get("elmos", [])}
        self.todas_armas = {x["id"] for x in eq.get("armas_corpo_a_corpo", [])} | {
            x["id"] for x in eq.get("armas_projeteis", [])
        }

    def test_todas_13_classes_possuem_ids_validos_no_catalogo(self) -> None:
        """Garante que todas as 13 classes possuem proficiências com IDs existentes em equipamentos.json."""
        classes = listar_classes()
        self.assertEqual(len(classes), 13)
        for cls in classes:
            p = obter_proficiencias_classe_cc(cls["id"])
            self.assertTrue(set(p["armaduras"]).issubset(self.todos_arm), cls["id"])
            self.assertTrue(set(p["escudos"]).issubset(self.todos_esc), cls["id"])
            self.assertTrue(set(p["elmos"]).issubset(self.todos_elm), cls["id"])
            self.assertTrue(set(p["armas"]).issubset(self.todas_armas), cls["id"])
            self.assertGreater(len(p["armas"]), 0, cls["id"])

        with self.assertRaises(ValueError):
            obter_proficiencias_classe_cc("classe_inexistente")

    def test_druida_apenas_naturais_sem_metal(self) -> None:
        """Druida vê apenas armaduras naturais (couro/peles), escudos de madeira e capuz de couro."""
        p = obter_proficiencias_classe_cc("druida")
        self.assertEqual(
            set(p["armaduras"]),
            {"armadura_de_couro", "casaco_de_couro", "couro_cozido", "laminar_de_couro", "peles"},
        )
        for metal in ("peitoral_de_aco", "peitoral_de_bronze", "camisa_de_cota_de_malha", "cota_de_escamas", "armadura_completa"):
            self.assertNotIn(metal, p["armaduras"])

        self.assertEqual(
            set(p["escudos"]),
            {"escudo_pequeno_de_madeira", "escudo_medio_de_madeira", "escudo_grande_de_madeira"},
        )
        self.assertNotIn("escudo_medio_de_aco", p["escudos"])
        self.assertNotIn("broquel", p["escudos"])

        self.assertEqual(p["elmos"], ["coifa_de_couro"])
        self.assertNotIn("elmo_normal", p["elmos"])

    def test_mago_ilusionista_lutador_sem_armadura_e_isolamento(self) -> None:
        """Mago, Ilusionista e Lutador não permitem armaduras, escudos ou elmos, sem vazar para outras classes."""
        for cid in ("mago", "ilusionista", "lutador"):
            p = obter_proficiencias_classe_cc(cid)
            self.assertEqual(p["armaduras"], [], cid)
            self.assertEqual(p["escudos"], [], cid)
            self.assertEqual(p["elmos"], [], cid)

        for arc in ("mago", "ilusionista"):
            self.assertEqual(set(obter_proficiencias_classe_cc(arc)["armas"]), {"adaga", "cajado", "clava", "lanca", "lanca_leve"})
            self.assertNotIn("espada_longa", obter_proficiencias_classe_cc(arc)["armas"])

        # Lutador possui armas marciais específicas como punhos_de_bronze e alabarda, sem espada_longa
        armas_lut = obter_proficiencias_classe_cc("lutador")["armas"]
        self.assertIn("punhos_de_bronze", armas_lut)
        self.assertIn("alabarda", armas_lut)
        self.assertNotIn("espada_longa", armas_lut)

    def test_demais_classes_regras_proprias_sem_mistura(self) -> None:
        """Valida regras específicas de Combatente, Bárbaro, Paladino, Cavaleiro, Clérigo, Bardo, Explorador, Trapaceiro e Assassino."""
        # Combatente, Bárbaro, Paladino: tudo liberado
        for full_cls in ("combatente", "barbaro", "paladino"):
            p = obter_proficiencias_classe_cc(full_cls)
            self.assertEqual(set(p["armaduras"]), self.todos_arm)
            self.assertEqual(set(p["escudos"]), self.todos_esc)
            self.assertEqual(set(p["elmos"]), self.todos_elm)
            self.assertEqual(set(p["armas"]), self.todas_armas)

        # Cavaleiro: todas armaduras/escudos/elmos, mas código veta chicote/gato_de_nove_caudas/porrete
        p_cav = obter_proficiencias_classe_cc("cavaleiro")
        self.assertEqual(set(p_cav["armaduras"]), self.todos_arm)
        for proib in ("chicote", "gato_de_nove_caudas", "porrete"):
            self.assertNotIn(proib, p_cav["armas"])
        self.assertIn("espada_longa", p_cav["armas"])

        # Clérigo: todas armaduras/escudos/elmos, armas clericais (sem espadas/arcos)
        p_cle = obter_proficiencias_classe_cc("clerigo")
        self.assertEqual(set(p_cle["armaduras"]), self.todos_arm)
        self.assertIn("maca_pesada", p_cle["armas"])
        self.assertIn("martelo_guerra", p_cle["armas"])
        self.assertNotIn("espada_longa", p_cle["armas"])

        # Explorador: todas as armas, escudos até médio, sem armadura completa
        p_exp = obter_proficiencias_classe_cc("explorador")
        self.assertEqual(set(p_exp["armas"]), self.todas_armas)
        self.assertIn("cota_de_escamas", p_exp["armaduras"])
        self.assertNotIn("armadura_completa", p_exp["armaduras"])
        self.assertIn("escudo_medio_de_aco", p_exp["escudos"])
        self.assertNotIn("escudo_grande_de_aco", p_exp["escudos"])

        # Bardo: camisa de malha permitida, placas bloqueada, escudo médio ok
        p_bar = obter_proficiencias_classe_cc("bardo")
        self.assertIn("camisa_de_cota_de_malha", p_bar["armaduras"])
        self.assertNotIn("armadura_completa", p_bar["armaduras"])
        self.assertIn("espada_rapieira", p_bar["armas"])

        # Trapaceiro e Assassino: armaduras leves/escudos pequenos/coifa de couro; Assassino usa todas as armas
        for furt in ("trapaceiro", "assassino"):
            pf = obter_proficiencias_classe_cc(furt)
            self.assertIn("armadura_de_couro", pf["armaduras"])
            self.assertNotIn("camisa_de_cota_de_malha", pf["armaduras"])
            self.assertIn("escudo_pequeno_de_aco", pf["escudos"])
            self.assertNotIn("escudo_medio_de_aco", pf["escudos"])
            self.assertEqual(pf["elmos"], ["coifa_de_couro"])
        self.assertEqual(set(obter_proficiencias_classe_cc("assassino")["armas"]), self.todas_armas)
        self.assertNotIn("espada_duas_maos", obter_proficiencias_classe_cc("trapaceiro")["armas"])

    def test_combinacao_multiclasse_e_classe_e_meia(self) -> None:
        """Multiclasse une tudo; Classe-e-Meia une armas/armaduras mas mantém escudo só da classe principal."""
        p_multi = obter_proficiencias_combinadas_cc("multiclasse", ["mago", "combatente"])
        self.assertIn("armadura_completa", p_multi["armaduras"])
        self.assertIn("escudo_grande_de_aco", p_multi["escudos"])
        self.assertIn("espada_longa", p_multi["armas"])

        # Mago principal / Combatente apoio => armas de Combatente liberadas, escudos vazios (Mago não usa escudo!)
        p_meia_mago = obter_proficiencias_combinadas_cc("classe_e_meia", ["mago", "combatente"])
        self.assertIn("espada_longa", p_meia_mago["armas"])
        self.assertEqual(p_meia_mago["escudos"], [])

        # Combatente principal / Mago apoio => escudos de Combatente mantidos
        p_meia_comb = obter_proficiencias_combinadas_cc("classe_e_meia", ["combatente", "mago"])
        self.assertIn("escudo_grande_de_aco", p_meia_comb["escudos"])

    def test_api_opcoes_e_ui_filtragem_proficiencias(self) -> None:
        """Verifica proficiencias_ids em /api/cc/opcoes e filtros de proficiência em /cc + equipamentos.js."""
        with self.client.get("/api/cc/opcoes") as r_op:
            self.assertEqual(r_op.status_code, 200)
            op = r_op.get_json()
        self.assertEqual(len(op["classes"]), 13)
        mapa_op = {c["id"]: c for c in op["classes"]}
        for cid, cls_op in mapa_op.items():
            self.assertIn("proficiencias_ids", cls_op, cid)
            self.assertIn("armaduras", cls_op["proficiencias_ids"])
            self.assertIn("armas", cls_op["proficiencias_ids"])
        self.assertNotIn("peitoral_de_aco", mapa_op["druida"]["proficiencias_ids"]["armaduras"])

        with self.client.get("/cc") as r_cc:
            self.assertIn('id="cc-loja-prof-info"', r_cc.get_data(as_text=True))
        with self.client.get("/static/js/cc/equipamentos.js") as r_js:
            js_txt = r_js.get_data(as_text=True)
            self.assertIn("obterProficienciasPermitidasCliente", js_txt)
            self.assertIn("sanitizarEquipamentosPorProficiencia", js_txt)

    def test_regressao_procedural_respeita_proficiencias_e_magias(self) -> None:
        """Garante que o procedural respeita 100% das proficiências nas 13 classes e que todos os feitiços têm descrição."""
        from motor.motor_cc import gerar_personagem_procedural_cc
        from motor.motor_cc.dados import carregar_listas_magias, mapa_magias
        from motor.motor_cc.procedural import _MAGIAS_FAVORITAS

        for cls in listar_classes():
            cid = cls["id"]
            prof = obter_proficiencias_classe_cc(cid)
            for seed in range(1, 13):
                f = gerar_personagem_procedural_cc({"classe_id": cid, "nivel": 3, "seed": seed})
                eq = f["equipamentos"]
                if eq["armadura"]:
                    self.assertIn(eq["armadura"]["id"], prof["armaduras"], (cid, seed, eq["armadura"]["id"]))
                if eq["escudo"]:
                    self.assertIn(eq["escudo"]["id"], prof["escudos"], (cid, seed, eq["escudo"]["id"]))
                if eq["elmo"]:
                    self.assertIn(eq["elmo"]["id"], prof["elmos"], (cid, seed, eq["elmo"]["id"]))
                for arma in eq["armas"]:
                    self.assertIn(arma["id"], prof["armas"], (cid, seed, arma["id"]))

        listas = carregar_listas_magias()
        mapa_m = mapa_magias()
        for cid, circs in _MAGIAS_FAVORITAS.items():
            for circ, fids in circs.items():
                valid = {f["id"] for f in listas.get(cid, {}).get(circ, [])}
                for fid in fids:
                    self.assertIn(fid, valid, (cid, circ, fid))

        for cid, circs in listas.items():
            for circ, lst in circs.items():
                for entry in lst:
                    self.assertIn(entry["id"], mapa_m, (cid, circ, entry["id"]))
                    self.assertTrue(str(mapa_m[entry["id"]].get("descricao") or "").strip(), entry["id"])


if __name__ == "__main__":
    unittest.main()
