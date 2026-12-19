"""Testes unitários e de API para o gerador procedural de Castles & Crusades."""

from __future__ import annotations

import unittest

from app import app
from motor.motor_cc import (
    METODOS_GERACAO,
    PAPEIS_POR_CLASSE,
    PAPEIS_PROCEDURAIS,
    exportar_ficha_cc_docx,
    exportar_ficha_cc_pdf,
    exportar_ficha_cc_txt,
    gerar_ficha_cc,
    gerar_personagem_procedural_cc,
    obter_proficiencias_classe_cc,
)
from motor.motor_cc.dados import mapa_classes, mapa_todos_equipamentos
from motor.motor_cc.atributos import ORDEM_ATRIBUTOS, rolar_atributos


class TestCCProcedural(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def test_todos_os_4_estilos_de_atributos_e_aleatoriedade_pura(self) -> None:
        for metodo in METODOS_GERACAO:
            ficha = gerar_personagem_procedural_cc({"metodo_geracao": metodo, "seed": 1234, "nivel": 1})
            self.assertEqual(ficha["cabecalho"]["metodo_geracao"], metodo)
            self.assertEqual(ficha["cabecalho"]["rotulo_metodo"], METODOS_GERACAO[metodo]["rotulo_ficha"])
            self.assertEqual(ficha["equipamentos"]["avisos"], [])
            self.assertGreaterEqual(ficha["equipamentos"]["moedas_restantes"]["total_pc"], 0)

            base_vals = [ficha["atributos"]["atributos"][a]["base"] for a in ORDEM_ATRIBUTOS]
            for v in base_vals:
                self.assertGreaterEqual(v, 3)
                self.assertLessEqual(v, 18)

            if metodo == "distribuido_62":
                self.assertEqual(sum(base_vals), 62)

            if metodo == "old_school_3d6_ordem":
                # Confirma aleatoriedade pura na ordem fixa FOR..CAR exatamente igual a rolar_atributos
                rol_direta = rolar_atributos("old_school_3d6_ordem", seed=1234 ^ 0x5A5A5A)
                for a in ORDEM_ATRIBUTOS:
                    self.assertEqual(
                        ficha["atributos"]["atributos"][a]["base"],
                        rol_direta["valores"][a],
                    )

        # Múltiplas seeds no 3d6 em ordem devem produzir valores variados (incluindo valores baixos/altos naturais)
        somas = set()
        for sd in range(1, 20):
            f = gerar_personagem_procedural_cc({"metodo_geracao": "old_school_3d6_ordem", "seed": sd})
            somas.add(f["atributos"]["soma_base"])
        self.assertGreater(len(somas), 5)

    def test_reprodutibilidade_com_seed(self) -> None:
        f1 = gerar_personagem_procedural_cc({"metodo_geracao": "classico_3d6_livre", "seed": 999, "nivel": 3})
        f2 = gerar_personagem_procedural_cc({"metodo_geracao": "classico_3d6_livre", "seed": 999, "nivel": 3})
        self.assertEqual(f1["cabecalho"], f2["cabecalho"])
        self.assertEqual(f1["atributos"], f2["atributos"])
        self.assertEqual(f1["equipamentos"]["todos_itens_resumo"], f2["equipamentos"]["todos_itens_resumo"])

    def test_coerencia_restricoes_classe_e_papeis(self) -> None:
        # Paladino sempre Lei/Bem
        pal = gerar_personagem_procedural_cc({"classe_id": "paladino", "metodo_geracao": "heroico_4d6", "seed": 11})
        self.assertEqual(pal["cabecalho"]["disposicao_id"], "lei_bem")

        # Druida nunca fora das disposições neutras
        for sd in range(10, 20):
            dru = gerar_personagem_procedural_cc({"classe_id": "druida", "seed": sd})
            self.assertIn("neutr", dru["cabecalho"]["disposicao_id"])

        # Assassino nunca Boa
        for sd in range(10, 20):
            ass = gerar_personagem_procedural_cc({"classe_id": "assassino", "seed": sd})
            self.assertNotIn("bem", ass["cabecalho"]["disposicao_id"])

        # Mago, Ilusionista e Lutador sem armadura
        for cls_id in ("mago", "ilusionista", "lutador"):
            f = gerar_personagem_procedural_cc({"classe_id": cls_id, "nivel": 5, "seed": 77})
            self.assertIsNone(f["equipamentos"]["armadura"])
            self.assertIsNone(f["equipamentos"]["escudo"])

        # Todos os 6 papéis retornam classe válida do grupo
        for papel_id, info in PAPEIS_PROCEDURAIS.items():
            f = gerar_personagem_procedural_cc({"papel": papel_id, "seed": 55, "nivel": 4})
            self.assertIn(f["cabecalho"]["classe_id"], info["classes"])

        # Papel Social & Carisma sorteia apenas classes de Carisma com carisma primário
        for sd in (10, 20, 30, 40):
            f_soc = gerar_personagem_procedural_cc({"papel": "social_carisma", "seed": sd, "nivel": 3})
            self.assertIn(f_soc["cabecalho"]["classe_id"], ("bardo", "cavaleiro", "paladino"))
            self.assertTrue(f_soc["atributos"]["atributos"]["carisma"]["primario"])

    def test_exportacao_e_rota_flask_procedural(self) -> None:
        r_op = self.client.get("/api/cc/opcoes")
        self.assertEqual(r_op.status_code, 200)
        self.assertEqual(len(r_op.get_json()["papeis_procedurais"]), 6)

        r_ui = self.client.get("/cc")
        self.assertEqual(r_ui.status_code, 200)
        self.assertIn('id="cc-painel-procedural"', r_ui.get_data(as_text=True))

        for metodo in METODOS_GERACAO:
            r = self.client.post("/api/cc/procedural", json={"metodo_geracao": metodo, "papel": "arcano", "nivel": 5, "seed": 321})
            self.assertEqual(r.status_code, 200)
            ficha = r.get_json()
            self.assertIn(ficha["cabecalho"]["classe_id"], ("mago", "ilusionista"))
            self.assertIn("meta_procedural", ficha)

            rotulo = METODOS_GERACAO[metodo]["rotulo_ficha"]
            self.assertIn(rotulo, exportar_ficha_cc_txt(ficha))
            self.assertTrue(exportar_ficha_cc_docx(ficha).startswith(b"PK"))
            self.assertTrue(exportar_ficha_cc_pdf(ficha).startswith(b"%PDF"))

        r_err = self.client.post("/api/cc/procedural", json={"metodo_geracao": "inexistente"})
        self.assertEqual(r_err.status_code, 400)

    def test_opcoes_aleatorio_totais_procedural_gerador_e_ui(self) -> None:
        # 1. Tudo "aleatorio" em gerar_personagem_procedural_cc com várias seeds
        metodos_vistos = set()
        racas_vistas = set()
        classes_vistas = set()
        for sd in range(100, 125):
            f = gerar_personagem_procedural_cc(
                {
                    "metodo_geracao": "aleatorio",
                    "raca_id": "aleatorio",
                    "classe_id": "aleatorio",
                    "nivel": "aleatorio",
                    "disposicao_id": "aleatorio",
                    "regra_pv": "aleatorio",
                    "modo_equipamentos": "aleatorio",
                    "modo_feiticos": "aleatorio",
                    "seed": sd,
                }
            )
            self.assertEqual(f["equipamentos"]["avisos"], [])
            self.assertGreaterEqual(f["cabecalho"]["nivel"], 1)
            self.assertLessEqual(f["cabecalho"]["nivel"], 12)
            metodos_vistos.add(f["cabecalho"]["metodo_geracao"])
            racas_vistas.add(f["cabecalho"]["raca_id"])
            classes_vistas.add(f["cabecalho"]["classe_id"])

        self.assertGreaterEqual(len(metodos_vistos), 3)
        self.assertGreaterEqual(len(racas_vistas), 3)
        self.assertGreaterEqual(len(classes_vistas), 4)

        # 2. Suporte a "aleatorio" em gerar_ficha_cc e /api/cc/gerar (estilo PF2e)
        r_ger = self.client.post(
            "/api/cc/gerar",
            json={
                "raca_id": "aleatorio",
                "classe_id": "aleatorio",
                "nivel": "aleatorio_24",
                "disposicao_id": "aleatorio",
                "regra_pv": "aleatorio",
                "metodo_geracao": "aleatorio",
                "modo_equipamentos": "aleatorio",
                "modo_feiticos": "aleatorio",
                "seed": 42,
            },
        )
        self.assertEqual(r_ger.status_code, 200)
        ficha_g = r_ger.get_json()
        self.assertGreaterEqual(ficha_g["cabecalho"]["nivel"], 1)
        self.assertLessEqual(ficha_g["cabecalho"]["nivel"], 24)

        # 3. Controles "Aleatório" presentes em GET /cc
        r_ui = self.client.get("/cc")
        self.assertEqual(r_ui.status_code, 200)
        html = r_ui.get_data(as_text=True)
        for elem_id in (
            'id="btn-cc-aleatorio-total"',
            'id="cc-modo-equipamentos"',
            'id="cc-modo-feiticos"',
            'id="btn-cc-gerar-aleatorio"',
        ):
            self.assertIn(elem_id, html)

    def test_procedural_nao_spawna_sobrecarregado_em_100_seeds(self) -> None:
        for sd in range(1, 101):
            f = gerar_personagem_procedural_cc({"metodo_geracao": "aleatorio", "seed": sd})
            self.assertNotEqual(
                f["equipamentos"]["sobrecarga"]["categoria_id"],
                "sobrecarregado",
                f"Seed {sd} ({f['cabecalho']['raca_nome']} {f['cabecalho']['classe_nome']}) ficou sobrecarregada",
            )
            self.assertGreater(
                f["cabecalho"]["movimento_m"],
                1.5,
                f"Seed {sd} ficou com movimento 1,5 m",
            )

    def test_procedural_suporta_multiclasse_e_classe_e_meia(self) -> None:
        # 1. Multiclasse com raça humana e não-humana (e via rota Flask)
        for raca_id, classe_id in (("humano", "combatente"), ("anao", "combatente"), ("elfo", "mago")):
            with self.subTest(modo="multiclasse", raca_id=raca_id, classe_id=classe_id):
                resp = self.client.post(
                    "/api/cc/procedural",
                    json={
                        "modo_classe": "multiclasse",
                        "raca_id": raca_id,
                        "classe_id": classe_id,
                        "nivel": 3,
                        "seed": 123,
                    },
                )
                self.assertEqual(resp.status_code, 200)
                ficha = resp.get_json()
                self.assertEqual(ficha["cabecalho"]["modo_classe"], "multiclasse")
                self.assertEqual(len(ficha["cabecalho"]["classes_ids"]), 2)
                self.assertEqual(ficha["cabecalho"]["classes_ids"][0], classe_id)
                self.assertTrue(ficha["meta_procedural"]["payload_gerado"]["classes_secundarias_ids"])

        # 2. Classe-e-Meia respeitando restrições oficiais e conjuração de apoio (Nv. 1 e Nv. 4)
        for classe_id in ("barbaro", "cavaleiro", "paladino", "clerigo", "combatente"):
            for nv in (1, 4):
                with self.subTest(modo="classe_e_meia", classe_id=classe_id, nivel=nv):
                    ficha = gerar_personagem_procedural_cc(
                        {
                            "modo_classe": "classe_e_meia",
                            "classe_id": classe_id,
                            "raca_id": "humano",
                            "nivel": nv,
                            "seed": 456 + nv,
                        }
                    )
                    self.assertEqual(ficha["cabecalho"]["modo_classe"], "classe_e_meia")
                    self.assertEqual(len(ficha["cabecalho"]["classes_ids"]), 2)
                    self.assertIsNotNone(ficha["cabecalho"]["classe_apoio_id"])
                    self.assertEqual(ficha["cabecalho"]["nivel_apoio"], nv // 2)
                    if ficha["magias"].get("conjurador"):
                        for circ, esp in ficha["magias"]["espacos_por_circulo"].items():
                            self.assertEqual(
                                len(ficha["magias"]["feiticos_por_circulo"].get(circ, [])),
                                esp["total"],
                            )

        # 3. Modo aleatório gera ficha válida e modo inválido retorna 400
        f_aleat = gerar_personagem_procedural_cc({"modo_classe": "aleatorio", "seed": 789})
        self.assertIn(f_aleat["cabecalho"]["modo_classe"], ("simples", "multiclasse", "classe_e_meia"))

        resp_inv = self.client.post("/api/cc/procedural", json={"modo_classe": "invalido"})
        self.assertEqual(resp_inv.status_code, 400)
        self.assertIn("erro", resp_inv.get_json())

    def test_procedural_gera_equipamentos_em_unidades_sem_pacotes(self) -> None:
        ids_proibidos = {
            "racoes_1_semana",
            "flechas_20",
            "flechas_12",
            "flechas_prata_2",
            "virotes_12",
            "vela_5_unidades",
            "papel_10_folhas",
            "pergaminho_10_folhas",
            "velino_10_folhas",
            "bandagens_2_ferimentos",
        }
        # Explorador com arco longo (seed determinística com ouro bom para comprar kit completo)
        ficha = gerar_personagem_procedural_cc(
            {
                "classe_id": "explorador",
                "raca_id": "humano",
                "metodo_geracao": "heroico_4d6",
                "seed": 77,
            }
        )
        resumo = {it["id"]: it for it in ficha["equipamentos"]["todos_itens_resumo"]}
        self.assertFalse(ids_proibidos.intersection(resumo.keys()))
        if "racoes_1_dia" in resumo:
            self.assertGreaterEqual(resumo["racoes_1_dia"]["quantidade"], 2)
            self.assertIn(":", resumo["racoes_1_dia"]["nome"])
        if "tocha" in resumo:
            self.assertGreaterEqual(resumo["tocha"]["quantidade"], 2)
            self.assertIn(":", resumo["tocha"]["nome"])
        if "flecha" in resumo:
            self.assertGreaterEqual(resumo["flecha"]["quantidade"], 12)
            self.assertIn("Flecha:", resumo["flecha"]["nome"])

    def test_papeis_por_classe_e_ordem_ui_procedural(self) -> None:
        # 1. Todas as 13 classes possuem exatamente 4 papéis em PAPEIS_POR_CLASSE e em /api/cc/opcoes
        classes_ids = set(mapa_classes().keys())
        self.assertEqual(set(PAPEIS_POR_CLASSE.keys()), classes_ids)
        catalogo = mapa_todos_equipamentos()

        r_op = self.client.get("/api/cc/opcoes")
        self.assertEqual(r_op.status_code, 200)
        papeis_op = r_op.get_json()["papeis_por_classe"]
        self.assertEqual(set(papeis_op.keys()), classes_ids)

        for cid in classes_ids:
            lista = PAPEIS_POR_CLASSE[cid]
            self.assertEqual(len(lista), 4, f"Classe {cid} deveria ter 4 papéis")
            self.assertEqual(len(papeis_op[cid]), 4)
            prof = obter_proficiencias_classe_cc(cid)
            prof_armas = set(prof["armas"])
            prof_armaduras = set(prof["armaduras"])
            prof_escudos = set(prof["escudos"])
            for p, p_op in zip(lista, papeis_op[cid]):
                self.assertEqual(len(p["prioridade_atributos"]), 6)
                self.assertEqual(set(p["prioridade_atributos"]), set(ORDEM_ATRIBUTOS))
                self.assertTrue(str(p.get("descricao") or "").strip(), f"Sem descrição em {cid}/{p['id']}")
                self.assertTrue(str(p.get("foco") or "").strip(), f"Sem foco em {cid}/{p['id']}")
                self.assertTrue(str(p.get("equipamentos_resumo") or "").strip(), f"Sem resumo eq em {cid}/{p['id']}")
                self.assertEqual(len(p_op["atributos_destaque"]), 3)
                self.assertTrue(str(p_op["foco"]).strip())
                self.assertTrue(str(p_op["equipamentos_resumo"]).strip())
                for arm_id in p.get("armaduras_preferidas", []):
                    self.assertIn(arm_id, catalogo, f"Armadura inexistente {arm_id} em {cid}/{p['id']}")
                    self.assertIn(arm_id, prof_armaduras, f"Armadura sem proficiência {arm_id} em {cid}/{p['id']}")
                for esc_id in p.get("escudos_preferidos", []):
                    self.assertIn(esc_id, catalogo, f"Escudo inexistente {esc_id} em {cid}/{p['id']}")
                    self.assertIn(esc_id, prof_escudos, f"Escudo sem proficiência {esc_id} em {cid}/{p['id']}")
                for arma_id in [*p["armas_primarias"], *p["armas_secundarias"]]:
                    self.assertIn(arma_id, catalogo, f"Arma inexistente {arma_id} em {cid}/{p['id']}")
                    self.assertIn(arma_id, prof_armas, f"Arma sem proficiência {arma_id} em {cid}/{p['id']}")

        # 2. Combatente Arqueiro prioriza Destreza e usa arco sem escudo; Baluarte usa escudo e arma corpo a corpo
        arq = gerar_personagem_procedural_cc(
            {"classe_id": "combatente", "papel_classe": "arqueiro", "metodo_geracao": "heroico_4d6", "seed": 50}
        )
        self.assertEqual(arq["meta_procedural"]["papel_classe"], "arqueiro")
        self.assertIsNone(arq["equipamentos"]["escudo"])
        self.assertTrue(any(a["id"] in ("arco_longo", "arco_curto") for a in arq["equipamentos"]["armas"]))
        self.assertGreaterEqual(arq["atributos"]["atributos"]["destreza"]["base"], arq["atributos"]["atributos"]["forca"]["base"])

        bal = gerar_personagem_procedural_cc(
            {"classe_id": "combatente", "papel_classe": "baluarte", "metodo_geracao": "heroico_4d6", "seed": 50}
        )
        self.assertEqual(bal["meta_procedural"]["papel_classe"], "baluarte")
        self.assertIsNotNone(bal["equipamentos"]["escudo"])

        # 2b. Paladino Cruzado Protetor prioriza FOR/CON/CAR, usa armadura + escudo e popula cabecalho['conceito']
        cruz = gerar_personagem_procedural_cc(
            {"classe_id": "paladino", "papel_classe": "cruzado_escudo", "metodo_geracao": "heroico_4d6", "seed": 60}
        )
        self.assertEqual(cruz["cabecalho"]["papel_classe"], "cruzado_escudo")
        self.assertEqual(cruz["cabecalho"]["conceito"]["atributos_destaque"], ["FOR", "CON", "CAR"])
        self.assertIsNotNone(cruz["equipamentos"]["armadura"])
        self.assertIsNotNone(cruz["equipamentos"]["escudo"])
        self.assertIn("Conceito & Papel na Mesa", exportar_ficha_cc_txt(cruz))

        # 2c. Bárbaro Saqueador Tribal (Machado & Escudo) agora equipa escudo
        saq = gerar_personagem_procedural_cc(
            {"classe_id": "barbaro", "papel_classe": "saqueador", "metodo_geracao": "heroico_4d6", "seed": 60}
        )
        self.assertIsNotNone(saq["equipamentos"]["escudo"])

        # 2d. gerar_ficha_cc manual com papel_classe + modo_equipamentos='procedural' aplica conceito
        f_manual_conc = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "paladino",
                "papel_classe": "cruzado_escudo",
                "modo_equipamentos": "procedural",
                "modo_ouro": "maximo",
                "seed": 70,
            }
        )
        self.assertEqual(f_manual_conc["cabecalho"]["conceito"]["id"], "cruzado_escudo")
        self.assertIsNotNone(f_manual_conc["equipamentos"]["escudo"])

        # 3. papel_classe='aleatorio' sorteia um papel válido e papel inválido retorna 400
        aleat = gerar_personagem_procedural_cc({"classe_id": "mago", "papel_classe": "aleatorio", "seed": 77})
        self.assertIn(aleat["meta_procedural"]["papel_classe"], [p["id"] for p in PAPEIS_POR_CLASSE["mago"]])

        r_inv = self.client.post("/api/cc/procedural", json={"classe_id": "mago", "papel_classe": "invalido"})
        self.assertEqual(r_inv.status_code, 400)
        self.assertIn("erro", r_inv.get_json())

        # 4. Na UI /cc, Classe aparece antes de Papel na Mesa (somente no Gerador Rápido Procedural) e card fica entre Papel e Raça
        html = self.client.get("/cc").get_data(as_text=True)
        self.assertIn('class="cc-grid-3 cc-proc-grid"', html)
        self.assertIn('id="cc-box-proc-papel" class="cc-campo oculto"', html)
        self.assertNotIn('id="cc-conceito-classe"', html)
        self.assertNotIn('id="cc-box-conceito-classe"', html)
        self.assertLess(html.index('id="cc-proc-classe"'), html.index('id="cc-box-proc-papel"'))
        self.assertLess(html.index('id="cc-box-proc-papel"'), html.index('id="cc-proc-papel-card"'))
        self.assertLess(html.index('id="cc-proc-papel-card"'), html.index('id="cc-proc-raca"'))

    def test_equipamentos_procedurais_criaturas_pequenas_e_proficiencia_estrita(self) -> None:
        from motor.motor_cc.procedural import _ARMAS_GRANDES_IDS_PEQUENO, _eh_arma_grande_para_pequeno
        from motor.motor_cc.proficiencias import obter_proficiencias_combinadas_cc

        catalogo = mapa_todos_equipamentos()

        # 1. Raças pequenas (pequenino, gnomo) evitam armas gigantes/duas mãos/haste mesmo em papéis pesados
        cenarios_pequenos = [
            ("pequenino", "combatente", "duas_maos"),
            ("pequenino", "combatente", "arqueiro"),
            ("pequenino", "barbaro", "berserker"),
            ("gnomo", "paladino", "vingador_sagrado"),
            ("gnomo", "cavaleiro", "lanceiro"),
        ]
        for raca_id, classe_id, papel_classe in cenarios_pequenos:
            prof = obter_proficiencias_classe_cc(classe_id)
            for sd in (10, 21, 50, 77):
                f = gerar_personagem_procedural_cc(
                    {
                        "raca_id": raca_id,
                        "classe_id": classe_id,
                        "papel_classe": papel_classe,
                        "metodo_geracao": "heroico_4d6",
                        "modo_equipamentos": "procedural",
                        "seed": sd,
                    }
                )
                eq = f["equipamentos"]
                if eq["armadura"]:
                    self.assertIn(eq["armadura"]["id"], prof["armaduras"], (raca_id, classe_id, sd))
                if eq["escudo"]:
                    self.assertIn(eq["escudo"]["id"], prof["escudos"], (raca_id, classe_id, sd))
                    self.assertIn(
                        eq["escudo"]["id"],
                        {"escudo_pequeno_de_aco", "escudo_pequeno_de_madeira", "broquel"},
                        (raca_id, classe_id, sd),
                    )
                for arma in eq["armas"]:
                    self.assertIn(arma["id"], prof["armas"], (raca_id, classe_id, sd, arma["id"]))
                    self.assertNotIn(arma["id"], _ARMAS_GRANDES_IDS_PEQUENO, (raca_id, classe_id, papel_classe, arma["id"]))
                    self.assertFalse(_eh_arma_grande_para_pequeno(catalogo[arma["id"]]), (raca_id, classe_id, arma["id"]))

        # 1b. Anão é exceção e pode usar armas pesadas/duas mãos normalmente como raças médias
        f_anao_2m = gerar_personagem_procedural_cc(
            {
                "raca_id": "anao",
                "classe_id": "combatente",
                "papel_classe": "duas_maos",
                "metodo_geracao": "heroico_4d6",
                "modo_equipamentos": "procedural",
                "seed": 50,
            }
        )
        self.assertTrue(
            any(
                catalogo[a["id"]].get("duas_maos") or catalogo[a["id"]].get("arma_de_haste") or a["id"] in _ARMAS_GRANDES_IDS_PEQUENO
                for a in f_anao_2m["equipamentos"]["armas"]
            ),
            f"Anão Destruidor deveria poder comprar arma pesada/duas mãos (armas={f_anao_2m['equipamentos']['armas']})",
        )

        # 2. gerar_ficha_cc com modo_equipamentos='procedural' e 'aleatorio' também respeita porte e proficiência
        for modo_eq in ("procedural", "aleatorio"):
            f_mago = gerar_ficha_cc(
                {
                    "raca_id": "pequenino",
                    "classe_id": "mago",
                    "modo_equipamentos": modo_eq,
                    "modo_ouro": "rolar",
                    "seed": 33,
                }
            )
            prof_mago = obter_proficiencias_classe_cc("mago")
            self.assertIsNone(f_mago["equipamentos"]["armadura"])
            self.assertIsNone(f_mago["equipamentos"]["escudo"])
            for arma in f_mago["equipamentos"]["armas"]:
                self.assertIn(arma["id"], prof_mago["armas"])
                self.assertFalse(_eh_arma_grande_para_pequeno(catalogo[arma["id"]]))

            f_comb = gerar_ficha_cc(
                {
                    "raca_id": "pequenino",
                    "classe_id": "combatente",
                    "modo_equipamentos": modo_eq,
                    "modo_ouro": "rolar",
                    "seed": 44,
                }
            )
            prof_comb = obter_proficiencias_classe_cc("combatente")
            for arma in f_comb["equipamentos"]["armas"]:
                self.assertIn(arma["id"], prof_comb["armas"])
                self.assertFalse(_eh_arma_grande_para_pequeno(catalogo[arma["id"]]))

        # 3. Multiclasse (clerigo + mago) respeita proficiências combinadas e porte pequeno
        f_multi = gerar_personagem_procedural_cc(
            {
                "raca_id": "gnomo",
                "classe_id": "clerigo",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["mago"],
                "modo_equipamentos": "procedural",
                "seed": 55,
            }
        )
        prof_comb_multi = obter_proficiencias_combinadas_cc("multiclasse", ["clerigo", "mago"])
        eq_m = f_multi["equipamentos"]
        if eq_m["armadura"]:
            self.assertIn(eq_m["armadura"]["id"], prof_comb_multi["armaduras"])
        if eq_m["escudo"]:
            self.assertIn(eq_m["escudo"]["id"], prof_comb_multi["escudos"])
        for arma in eq_m["armas"]:
            self.assertIn(arma["id"], prof_comb_multi["armas"])
            self.assertFalse(_eh_arma_grande_para_pequeno(catalogo[arma["id"]]))

    def test_procedural_escolha_explicita_multiclasse_e_classe_e_meia(self) -> None:
        # 1. Multiclasse com 2 classes fixas via API
        resp_2 = self.client.post(
            "/api/cc/procedural",
            json={
                "modo_classe": "multiclasse",
                "classe_id": "combatente",
                "classes_secundarias_ids": ["mago"],
                "raca_id": "elfo",
                "nivel": 3,
                "seed": 101,
            },
        )
        self.assertEqual(resp_2.status_code, 200)
        ficha_2 = resp_2.get_json()
        self.assertEqual(ficha_2["cabecalho"]["modo_classe"], "multiclasse")
        self.assertEqual(ficha_2["cabecalho"]["classes_ids"], ["combatente", "mago"])

        # 2. Multiclasse com 3 classes fixas e raça aleatória -> força Humano
        ficha_3 = gerar_personagem_procedural_cc(
            {
                "modo_classe": "multiclasse",
                "classe_id": "combatente",
                "classes_secundarias_ids": ["mago", "trapaceiro"],
                "raca_id": None,
                "nivel": 4,
                "seed": 202,
            }
        )
        self.assertEqual(ficha_3["cabecalho"]["raca_id"], "humano")
        self.assertEqual(ficha_3["cabecalho"]["classes_ids"], ["combatente", "mago", "trapaceiro"])

        # 3. Multiclasse com classe principal aleatória e 2ª classe fixa -> nunca repete "mago"
        for sd in range(1, 15):
            f_alt = gerar_personagem_procedural_cc(
                {
                    "modo_classe": "multiclasse",
                    "classe_id": None,
                    "classes_secundarias_ids": ["mago"],
                    "nivel": 2,
                    "seed": sd,
                }
            )
            self.assertEqual(len(f_alt["cabecalho"]["classes_ids"]), 2)
            self.assertEqual(f_alt["cabecalho"]["classes_ids"][1], "mago")
            self.assertNotEqual(f_alt["cabecalho"]["classes_ids"][0], "mago")

        # 4. Classe-e-Meia e Classe-e-Meia Tardia com classe de apoio explícita
        f_meia = gerar_personagem_procedural_cc(
            {
                "modo_classe": "classe_e_meia",
                "classe_id": "combatente",
                "classe_apoio_id": "mago",
                "raca_id": "humano",
                "nivel": 4,
                "seed": 303,
            }
        )
        self.assertEqual(f_meia["cabecalho"]["modo_classe"], "classe_e_meia")
        self.assertEqual(f_meia["cabecalho"]["classe_apoio_id"], "mago")
        self.assertEqual(f_meia["cabecalho"]["nivel_apoio"], 2)

        f_tardia = gerar_personagem_procedural_cc(
            {
                "modo_classe": "classe_e_meia_tardia",
                "classe_id": "combatente",
                "classe_apoio_id": "trapaceiro",
                "raca_id": "humano",
                "nivel": 5,
                "nivel_entrada_apoio": 3,
                "seed": 404,
            }
        )
        self.assertEqual(f_tardia["cabecalho"]["modo_classe"], "classe_e_meia_tardia")
        self.assertEqual(f_tardia["cabecalho"]["classe_apoio_id"], "trapaceiro")
        self.assertEqual(f_tardia["cabecalho"]["nivel_entrada_apoio"], 3)

        # 5. Classe-e-Meia com classe principal aleatória e apoio="mago" -> nunca escolhe mago nem barbaro
        for sd in range(1, 15):
            f_ap = gerar_personagem_procedural_cc(
                {
                    "modo_classe": "classe_e_meia",
                    "classe_id": None,
                    "classe_apoio_id": "mago",
                    "nivel": 3,
                    "seed": sd,
                }
            )
            self.assertEqual(f_ap["cabecalho"]["classe_apoio_id"], "mago")
            self.assertNotIn(f_ap["cabecalho"]["classe_id"], {"mago", "barbaro"})

        # 6. Cavaleiro + apoio Mago com raça aleatória -> escolhe Elfo ou Meio-Elfo (linhagem élfica)
        for sd in range(1, 10):
            f_cav = gerar_personagem_procedural_cc(
                {
                    "modo_classe": "classe_e_meia",
                    "classe_id": "cavaleiro",
                    "classe_apoio_id": "mago",
                    "raca_id": None,
                    "nivel": 2,
                    "seed": sd,
                }
            )
            self.assertIn(f_cav["cabecalho"]["raca_id"], {"elfo", "meio_elfo"})
            if f_cav["cabecalho"]["raca_id"] == "meio_elfo":
                self.assertEqual(f_cav["meta_procedural"]["payload_gerado"]["linhagem_meio_elfo"], "elfica")

        # 7. UI /cc contém os seletores de Multiclasse e Classe-e-Meia dentro do Gerador Procedural
        html = self.client.get("/cc").get_data(as_text=True)
        for elem_id in (
            'id="cc-proc-box-multiclasse"',
            'id="cc-proc-conceito-multiclasse"',
            'id="cc-proc-classe-sec-1"',
            'id="cc-proc-classe-sec-2"',
            'id="cc-proc-box-classe-e-meia"',
            'id="cc-proc-conceito-classe-meia"',
            'id="cc-proc-classe-apoio"',
            'id="cc-proc-nivel-entrada-apoio"',
        ):
            self.assertIn(elem_id, html)

        # 8. Bloqueio de pares incompatíveis em Multiclasse procedural e filtragem automática
        resp_pal_trap = self.client.post(
            "/api/cc/procedural",
            json={
                "modo_classe": "multiclasse",
                "classe_id": "paladino",
                "classes_secundarias_ids": ["trapaceiro"],
                "raca_id": "humano",
                "nivel": 1,
            },
        )
        self.assertEqual(resp_pal_trap.status_code, 400)

        for sd in range(1, 16):
            f_trap = gerar_personagem_procedural_cc(
                {
                    "modo_classe": "multiclasse",
                    "classe_id": None,
                    "classes_secundarias_ids": ["trapaceiro"],
                    "nivel": 1,
                    "seed": sd,
                }
            )
            self.assertNotIn(f_trap["cabecalho"]["classe_id"], {"paladino", "cavaleiro"})

        for sd in range(1, 10):
            f_pal_mago = gerar_personagem_procedural_cc(
                {
                    "modo_classe": "multiclasse",
                    "classe_id": "paladino",
                    "classes_secundarias_ids": ["mago"],
                    "raca_id": None,
                    "nivel": 1,
                    "seed": sd,
                }
            )
            self.assertIn(f_pal_mago["cabecalho"]["raca_id"], {"elfo", "meio_elfo"})
            if f_pal_mago["cabecalho"]["raca_id"] == "meio_elfo":
                self.assertEqual(f_pal_mago["meta_procedural"]["payload_gerado"]["linhagem_meio_elfo"], "elfica")

    def test_old_school_atributos_pre_rolados_e_ui_imediata(self) -> None:
        attrs_custom = {
            "forca": 16,
            "destreza": 11,
            "constituicao": 14,
            "inteligencia": 9,
            "sabedoria": 12,
            "carisma": 7,
        }
        rolagens_custom = [
            {"dados": [6, 5, 5], "descartado": None, "total": 16},
            {"dados": [4, 4, 3], "descartado": None, "total": 11},
            {"dados": [5, 5, 4], "descartado": None, "total": 14},
            {"dados": [3, 3, 3], "descartado": None, "total": 9},
            {"dados": [5, 4, 3], "descartado": None, "total": 12},
            {"dados": [2, 2, 3], "descartado": None, "total": 7},
        ]

        # 1. Com classe fixa
        resp_fixa = self.client.post(
            "/api/cc/procedural",
            json={
                "metodo_geracao": "old_school_3d6_ordem",
                "classe_id": "mago",
                "raca_id": "humano",
                "nivel": 1,
                "atributos_base": attrs_custom,
                "rolagens": rolagens_custom,
                "seed": 123,
            },
        )
        self.assertEqual(resp_fixa.status_code, 200)
        f_fixa = resp_fixa.get_json()
        self.assertEqual(f_fixa["meta_procedural"]["payload_gerado"]["atributos_base"], attrs_custom)
        self.assertEqual(f_fixa["meta_procedural"]["rolagens"], rolagens_custom)
        self.assertEqual(f_fixa["cabecalho"]["classe_id"], "mago")

        # 2. Com classe automática (prioriza maior atributo: FOR 16 -> classe de FOR)
        resp_auto = self.client.post(
            "/api/cc/procedural",
            json={
                "metodo_geracao": "old_school_3d6_ordem",
                "raca_id": "humano",
                "nivel": 1,
                "atributos_base": attrs_custom,
                "seed": 456,
            },
        )
        self.assertEqual(resp_auto.status_code, 200)
        f_auto = resp_auto.get_json()
        self.assertEqual(f_auto["meta_procedural"]["payload_gerado"]["atributos_base"], attrs_custom)
        self.assertIn(f_auto["cabecalho"]["classe_id"], {"combatente", "explorador"})

        # 3. Valores fora de 3..18 retornam 400
        attrs_invalidos = dict(attrs_custom, forca=20)
        resp_inv = self.client.post(
            "/api/cc/procedural",
            json={
                "metodo_geracao": "old_school_3d6_ordem",
                "atributos_base": attrs_invalidos,
            },
        )
        self.assertEqual(resp_inv.status_code, 400)

        # 4. Elementos e ordem na UI /cc
        html = self.client.get("/cc").get_data(as_text=True)
        for id_el in (
            'id="cc-proc-box-old-school"',
            'id="cc-proc-old-school-grid"',
            'id="btn-cc-proc-rolar-3d6"',
            'id="cc-etapa1-old-school-box"',
            'id="cc-etapa1-old-school-grid"',
            'id="btn-cc-etapa1-rolar-3d6"',
        ):
            self.assertIn(id_el, html)
        self.assertLess(html.index('id="cc-proc-metodo"'), html.index('id="cc-proc-box-old-school"'))
        self.assertLess(html.index('id="cc-proc-box-old-school"'), html.index('id="cc-proc-classe"'))

    def test_classico_e_heroico_preservam_atributos_pre_rolados(self) -> None:
        attrs_pre = {
            "forca": 10,
            "destreza": 12,
            "constituicao": 15,
            "inteligencia": 17,
            "sabedoria": 11,
            "carisma": 9,
        }
        esperado_ordenado = sorted(attrs_pre.values(), reverse=True)
        for metodo in ("classico_3d6_livre", "heroico_4d6"):
            resp = self.client.post(
                "/api/cc/procedural",
                json={
                    "metodo_geracao": metodo,
                    "classe_id": "mago",
                    "raca_id": "humano",
                    "nivel": 1,
                    "atributos_base": attrs_pre,
                    "seed": 99,
                },
            )
            self.assertEqual(resp.status_code, 200)
            ficha = resp.get_json()
            base_gerado = ficha["meta_procedural"]["payload_gerado"]["atributos_base"]
            self.assertEqual(sorted(base_gerado.values(), reverse=True), esperado_ordenado)
            # Para Mago, o maior valor (17) deve ser alocado em Inteligência
            self.assertEqual(base_gerado["inteligencia"], 17)

        # Valor fora da faixa 3..18 retorna 400
        resp_inv = self.client.post(
            "/api/cc/procedural",
            json={
                "metodo_geracao": "heroico_4d6",
                "classe_id": "mago",
                "atributos_base": dict(attrs_pre, inteligencia=22),
            },
        )
        self.assertEqual(resp_inv.status_code, 400)


if __name__ == "__main__":
    unittest.main()
