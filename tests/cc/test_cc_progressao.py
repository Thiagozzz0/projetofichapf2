"""Testes unitários e de integração da progressão de nível (1º ao 24º) e botão Subir de Nível em C&C."""

from __future__ import annotations

import io
import unittest
import zipfile

import pymupdf

from app import app
from motor.motor_cc import (
    exportar_ficha_cc_docx,
    exportar_ficha_cc_pdf,
    exportar_ficha_cc_txt,
    gerar_ficha_cc,
    subir_nivel_ficha_cc,
)


class TestCCProgressaoNivel(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def _ficha_combatente_nv1(self) -> dict:
        return gerar_ficha_cc(
            {
                "nome": "Gareth",
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 1,
                "regra_pv": "maximo_cheio",
                "atributos_base": {
                    "forca": 16,
                    "destreza": 12,
                    "constituicao": 16,
                    "inteligencia": 10,
                    "sabedoria": 10,
                    "carisma": 10,
                },
                "armas_ids": ["espada_longa"],
                "seed": 42,
            }
        )

    def test_evolucao_sequencial_1_ate_24_preserva_hp_e_pos10(self) -> None:
        """Evolução 1 -> 2 -> 10 -> 11 -> 24 preserva rolagens anteriores e aplica PV fixo pós-10 sem Mod CON."""
        f1 = self._ficha_combatente_nv1()
        self.assertEqual(f1["cabecalho"]["nivel"], 1)
        # Combatente DV d10 máximo (10) + CON 16 (+2) = 12
        self.assertEqual(f1["combate"]["pv"]["total"], 12)
        pv_nv1_entrada = dict(f1["combate"]["pv"]["por_nivel"][0])

        # 1 -> 2
        f2 = subir_nivel_ficha_cc(f1, seed=101)
        self.assertEqual(f2["cabecalho"]["nivel"], 2)
        self.assertEqual(f2["combate"]["pv"]["por_nivel"][0], pv_nv1_entrada)
        ent_nv2 = f2["combate"]["pv"]["por_nivel"][1]
        self.assertEqual(ent_nv2["nivel"], 2)
        self.assertEqual(ent_nv2["mod_con"], 2)
        self.assertEqual(ent_nv2["pv"], max(1, ent_nv2["rolagem"] + 2))
        self.assertEqual(f2["combate"]["pv"]["total"], pv_nv1_entrada["pv"] + ent_nv2["pv"])
        self.assertEqual(f2["combate"]["bpa"], 2)
        self.assertEqual(f2["combate"]["ataques"][0]["bpa"], 2)
        self.assertGreater(f2["ultimo_avanco_nivel"]["bpa_novo"], f2["ultimo_avanco_nivel"]["bpa_anterior"])

        # 2 -> 10 -> 11 -> 24
        f10 = subir_nivel_ficha_cc(f2, novo_nivel=10, seed=102)
        self.assertEqual(f10["cabecalho"]["nivel"], 10)
        self.assertEqual(len(f10["combate"]["pv"]["por_nivel"]), 10)
        self.assertEqual(f10["combate"]["pv"]["por_nivel"][0], pv_nv1_entrada)
        self.assertEqual(f10["combate"]["pv"]["por_nivel"][1], ent_nv2)

        f11 = subir_nivel_ficha_cc(f10, seed=103)
        self.assertEqual(f11["cabecalho"]["nivel"], 11)
        ent_nv11 = f11["combate"]["pv"]["por_nivel"][10]
        self.assertEqual(ent_nv11["origem"], "fixo_pos_10")
        self.assertEqual(ent_nv11["mod_con"], 0)
        self.assertEqual(ent_nv11["pv"], 4)  # Combatente pv_apos_nivel_10 == 4

        f24 = subir_nivel_ficha_cc(f11, novo_nivel=24, seed=104)
        self.assertEqual(f24["cabecalho"]["nivel"], 24)
        self.assertIsNone(f24["cabecalho"]["prox_exp"])
        self.assertEqual(len(f24["combate"]["pv"]["por_nivel"]), 24)
        for p in f24["combate"]["pv"]["por_nivel"][10:]:
            self.assertEqual(p["origem"], "fixo_pos_10")
            self.assertEqual(p["mod_con"], 0)
            self.assertEqual(p["pv"], 4)
        self.assertEqual(
            f24["combate"]["pv"]["total"],
            sum(p["pv"] for p in f24["combate"]["pv"]["por_nivel"]),
        )
        # No 24º nível não pode subir mais
        with self.assertRaises(ValueError):
            subir_nivel_ficha_cc(f24)

    def test_conjurador_preserva_feiticos_e_desbloqueia_novos_circulos(self) -> None:
        """Mago subindo do Nv. 1 ao Nv. 3 mantém seus feitiços antigos e desbloqueia espaços/círculo 2."""
        f1 = gerar_ficha_cc(
            {
                "nome": "Alatar",
                "raca_id": "elfo",
                "classe_id": "mago",
                "nivel": 1,
                "atributos_base": {
                    "forca": 8,
                    "destreza": 14,
                    "constituicao": 12,
                    "inteligencia": 16,
                    "sabedoria": 11,
                    "carisma": 10,
                },
                "feiticos_escolhidos": {
                    "0": ["discernir_magia", "alcance_arcano", "luz"],
                    "1": ["misseis_arcanos", "sono"],
                },
                "seed": 31,
            }
        )
        ids_nv1_c0 = [f["id"] for f in f1["magias"]["feiticos_por_circulo"]["0"]]
        ids_nv1_c1 = [f["id"] for f in f1["magias"]["feiticos_por_circulo"]["1"]]
        self.assertEqual(ids_nv1_c0, ["discernir_magia", "alcance_arcano", "luz"])
        self.assertEqual(ids_nv1_c1, ["misseis_arcanos", "sono"])

        f3 = subir_nivel_ficha_cc(f1, novo_nivel=3, seed=32)
        self.assertEqual(f3["cabecalho"]["nivel"], 3)
        # Todos os feitiços anteriores permanecem presentes
        ids_nv3_c0 = [f["id"] for f in f3["magias"]["feiticos_por_circulo"]["0"]]
        ids_nv3_c1 = [f["id"] for f in f3["magias"]["feiticos_por_circulo"]["1"]]
        for fid in ids_nv1_c0:
            self.assertIn(fid, ids_nv3_c0)
        for fid in ids_nv1_c1:
            self.assertIn(fid, ids_nv3_c1)
        # 2º círculo desbloqueado e preenchido no Nv. 3
        self.assertIn("2", f3["magias"]["espacos_por_circulo"])
        self.assertGreater(len(f3["magias"]["feiticos_por_circulo"]["2"]), 0)
        self.assertIn("2", f3["ultimo_avanco_nivel"]["novos_espacos_magia"])

    def test_classe_e_meia_subir_nivel_apoio_nv0_para_nv1(self) -> None:
        """Classe-e-Meia (Combatente / ½ Mago) Nv. 1 -> Nv. 2: apoio sobe de Nv. 0 para Nv. 1 mantendo DV d8/3."""
        f1 = gerar_ficha_cc(
            {
                "nome": "Kaelen",
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "mago",
                "nivel": 1,
                "atributos_base": {
                    "forca": 15,
                    "destreza": 13,
                    "constituicao": 14,
                    "inteligencia": 15,
                    "sabedoria": 10,
                    "carisma": 10,
                },
                "auto_completar_feiticos": True,
                "seed": 55,
            }
        )
        self.assertEqual(f1["cabecalho"]["nivel_apoio"], 0)
        self.assertEqual(f1["combate"]["pv"]["dado_vida"], "d8")
        self.assertNotIn("1", f1["magias"]["espacos_por_circulo"])

        f2 = subir_nivel_ficha_cc(f1, seed=56)
        self.assertEqual(f2["cabecalho"]["nivel"], 2)
        self.assertEqual(f2["cabecalho"]["nivel_apoio"], 1)
        self.assertEqual(f2["combate"]["pv"]["dado_vida"], "d8")
        # Apoio Mago Nv. 1 desbloqueia 1º círculo!
        self.assertIn("1", f2["magias"]["espacos_por_circulo"])
        self.assertEqual(f2["ultimo_avanco_nivel"]["nivel_apoio_anterior"], 0)
        self.assertEqual(f2["ultimo_avanco_nivel"]["nivel_apoio_novo"], 1)

    def test_rota_flask_subir_nivel_exportadores_e_ui(self) -> None:
        """Endpoint POST /api/cc/subir-nivel, validação Nv. 24, exportadores e botão na UI /cc."""
        f1 = self._ficha_combatente_nv1()
        resp = self.client.post("/api/cc/subir-nivel", json={"ficha": f1, "seed": 77})
        self.assertEqual(resp.status_code, 200)
        f2 = resp.get_json()
        self.assertEqual(f2["cabecalho"]["nivel"], 2)
        self.assertEqual(len(f2["combate"]["pv"]["por_nivel"]), 2)

        # Exporta ficha evoluída em TXT, DOCX e PDF Oficial
        self.assertIn("Nível: 2", exportar_ficha_cc_txt(f2))
        docx_bytes = exportar_ficha_cc_docx(f2)
        with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
            self.assertIn("Nv. 2", zf.read("word/document.xml").decode("utf-8"))
        pdf_bytes = exportar_ficha_cc_pdf(f2)
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        try:
            self.assertIn(str(f2["combate"]["pv"]["total"]), doc[0].get_text("text"))
        finally:
            doc.close()

        # Limite Nv. 24 retorna HTTP 400
        f24 = subir_nivel_ficha_cc(f1, novo_nivel=24, seed=88)
        resp_err = self.client.post("/api/cc/subir-nivel", json={"ficha": f24})
        self.assertEqual(resp_err.status_code, 400)
        self.assertIn("24", resp_err.get_json()["erro"])

        # Front-end possui o botão e endpoint wired
        with self.client.get("/static/js/cc/render_ficha.js") as r_ren:
            self.assertEqual(r_ren.status_code, 200)
            self.assertIn("btn-cc-subir-nivel", r_ren.get_data(as_text=True))
            self.assertIn("cc-avanco-nivel-banner", r_ren.get_data(as_text=True))
        with self.client.get("/static/js/cc/app.js") as r_app:
            self.assertEqual(r_app.status_code, 200)
            self.assertIn("/api/cc/subir-nivel", r_app.get_data(as_text=True))

    def test_multiclasse_duas_conjuradoras_nao_duplica_feiticos_ao_subir_nivel(self) -> None:
        """Multiclasse Clérigo + Mago subindo do Nv. 1 até o Nv. 12 mantém contagem exata de espaços sem duplicação."""
        ficha = gerar_ficha_cc(
            {
                "nome": "Theron",
                "raca_id": "humano",
                "classe_id": "clerigo",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["mago"],
                "nivel": 1,
                "atributos_base": {
                    "forca": 10,
                    "destreza": 12,
                    "constituicao": 12,
                    "inteligencia": 15,
                    "sabedoria": 15,
                    "carisma": 10,
                },
                "auto_completar_feiticos": True,
                "seed": 123,
            }
        )
        for nv in range(2, 13):
            ficha = subir_nivel_ficha_cc(ficha, novo_nivel=nv, seed=100 + nv)
            self.assertEqual(ficha["cabecalho"]["nivel"], nv)
            mag = ficha["magias"]
            for circ, esp in mag["espacos_por_circulo"].items():
                self.assertEqual(
                    len(mag["feiticos_por_circulo"].get(circ, [])),
                    esp["total"],
                    f"Contagem divergente no nível {nv}, círculo {circ}",
                )
            avisos_excesso = [a for a in ficha.get("avisos", []) if "limite diário" in a]
            self.assertEqual(avisos_excesso, [])

    def test_classe_e_meia_duas_conjuradoras_nao_duplica_ao_subir_nivel(self) -> None:
        """Classe-e-Meia (Clérigo/Mago e Mago/Ilusionista) Nv. 1 -> Nv. 8 sem duplicação exponencial."""
        combinacoes = [
            ("clerigo", "mago"),
            ("mago", "ilusionista"),
        ]
        for principal, apoio in combinacoes:
            with self.subTest(principal=principal, apoio=apoio):
                ficha = gerar_ficha_cc(
                    {
                        "nome": "Elara",
                        "raca_id": "humano",
                        "classe_id": principal,
                        "modo_classe": "classe_e_meia",
                        "classe_apoio_id": apoio,
                        "nivel": 1,
                        "atributos_base": {
                            "forca": 9,
                            "destreza": 12,
                            "constituicao": 12,
                            "inteligencia": 15,
                            "sabedoria": 15,
                            "carisma": 11,
                        },
                        "auto_completar_feiticos": True,
                        "seed": 200,
                    }
                )
                for nv in range(2, 9):
                    ficha = subir_nivel_ficha_cc(ficha, novo_nivel=nv, seed=200 + nv)
                    mag = ficha["magias"]
                    for circ, esp in mag["espacos_por_circulo"].items():
                        self.assertEqual(
                            len(mag["feiticos_por_circulo"].get(circ, [])),
                            esp["total"],
                            f"{principal}/{apoio} nível {nv}, círculo {circ}",
                        )
                    avisos_excesso = [a for a in ficha.get("avisos", []) if "limite diário" in a]
                    self.assertEqual(avisos_excesso, [])

    def test_selecao_manual_duas_conjuradoras_com_feitico_compartilhado(self) -> None:
        """Seleção manual com feitiço compartilhado ('luz') para Clérigo + Mago Nv. 1 não duplica."""
        ficha = gerar_ficha_cc(
            {
                "nome": "Aldric",
                "raca_id": "humano",
                "classe_id": "clerigo",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["mago"],
                "nivel": 1,
                "atributos_base": {
                    "forca": 10,
                    "destreza": 12,
                    "constituicao": 12,
                    "inteligencia": 12,
                    "sabedoria": 12,
                    "carisma": 10,
                },
                "modo_feiticos": "manual",
                "feiticos_escolhidos": {
                    "0": [
                        "criar_agua",
                        "discernir_disposicao",
                        "luz",
                        "abrir_fechar",
                        "alcance_arcano",
                        "consertar",
                        "mensagem",
                    ],
                },
                "seed": 77,
            }
        )
        circ0 = ficha["magias"]["feiticos_por_circulo"]["0"]
        self.assertEqual(len(circ0), 7)
        self.assertEqual(sum(1 for f in circ0 if f["id"] == "luz"), 1)
        por_classe = {
            gr["classe_conjuradora_id"]: gr["feiticos_por_circulo"].get("0", [])
            for gr in ficha["magias"]["conjuracoes_por_classe"]
        }
        self.assertEqual(len(por_classe["clerigo"]), 3)
        self.assertEqual(len(por_classe["mago"]), 4)
        avisos_excesso = [a for a in ficha.get("avisos", []) if "limite diário" in a]
        self.assertEqual(avisos_excesso, [])

    def test_subir_nivel_subseeds_determinismo_e_system_random_sem_seed(self) -> None:
        base = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "clerigo",
                "nivel": 1,
                "atributos_base": {
                    "forca": 10,
                    "destreza": 10,
                    "constituicao": 12,
                    "inteligencia": 10,
                    "sabedoria": 16,
                    "carisma": 12,
                },
                "modo_feiticos": "manual",
                "feiticos_escolhidos": {"0": ["luz"], "1": ["curar_ferimentos_leves"]},
                "seed": 101,
            }
        )

        # Com seed explícita: determinístico e reproduzível
        ev1 = subir_nivel_ficha_cc(base, novo_nivel=5, seed=999, auto_completar_novos_feiticos=True)
        ev2 = subir_nivel_ficha_cc(base, novo_nivel=5, seed=999, auto_completar_novos_feiticos=True)
        self.assertEqual(ev1["combate"]["pv"]["por_nivel"], ev2["combate"]["pv"]["por_nivel"])
        self.assertEqual(ev1["magias"]["feiticos_por_circulo"], ev2["magias"]["feiticos_por_circulo"])

        # Sem seed (SystemRandom): produz resultados válidos e dentro do DV da classe (d8)
        ev_sys = subir_nivel_ficha_cc(base, novo_nivel=5, seed=None, auto_completar_novos_feiticos=True)
        self.assertEqual(ev_sys["cabecalho"]["nivel"], 5)
        for entrada in ev_sys["combate"]["pv"]["por_nivel"][1:]:
            self.assertGreaterEqual(int(entrada["rolagem"]), 1)
            self.assertLessEqual(int(entrada["rolagem"]), 8)

    def test_subir_nivel_adotar_classe_e_meia_tardia(self) -> None:
        from motor.motor_cc.dados import mapa_classes

        base = gerar_ficha_cc(
            {
                "nome": "Sir Cedric",
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 3,
                "atributos_base": {
                    "forca": 15,
                    "destreza": 12,
                    "constituicao": 14,
                    "inteligencia": 14,
                    "sabedoria": 10,
                    "carisma": 10,
                },
                "armadura_id": "cota_de_escamas",
                "escudo_id": "escudo_medio_de_aco",
                "seed": 10,
            }
        )
        self.assertEqual(base["cabecalho"]["modo_classe"], "simples")

        # 1. Adoção via POST /api/cc/subir-nivel ao subir Nv. 3 -> Nv. 4
        resp = self.client.post(
            "/api/cc/subir-nivel",
            json={"ficha": base, "adotar_classe_apoio_id": "mago", "seed": 20},
        )
        self.assertEqual(resp.status_code, 200)
        f4 = resp.get_json()
        cab4 = f4["cabecalho"]
        self.assertEqual(cab4["nivel"], 4)
        self.assertEqual(cab4["modo_classe"], "classe_e_meia_tardia")
        self.assertEqual(cab4["rotulo_modo_classe"], "Classe-e-Meia Tardia")
        self.assertEqual(cab4["classe_nome"], "Combatente / ½ Mago")
        self.assertEqual(cab4["classe_apoio_id"], "mago")
        self.assertEqual(cab4["nivel_entrada_apoio"], 4)
        self.assertEqual(cab4["nivel_apoio"], 0)

        # PV no nível de entrada (4º) ainda rola em d10; dado_vida_evolucao vira d8 para próximos níveis
        self.assertEqual(f4["combate"]["pv"]["dado_vida"], "d10→d8")
        self.assertEqual(f4["combate"]["pv"]["dado_vida_evolucao"], "d8")
        self.assertEqual(len(f4["combate"]["pv"]["por_nivel"]), 4)
        for p in f4["combate"]["pv"]["por_nivel"][:3]:
            self.assertEqual(p, base["combate"]["pv"]["por_nivel"][p["nivel"] - 1])

        # PPE no Nv. 4 é igual ao do Combatente Nv. 4 (sem dívida retroativa)
        cls_map = mapa_classes()
        ppe_comb_4 = next(l["ppe"] for l in cls_map["combatente"]["progressao"] if l["nivel"] == 4)
        self.assertEqual(cab4["exp"], ppe_comb_4)

        # Magias no Nv. 0 de apoio: 2 truques completados + aviso de armadura para Mago
        self.assertTrue(f4["magias"]["conjurador"])
        self.assertEqual(f4["magias"]["espacos_por_circulo"], {"0": {"base": 2, "bonus_atributo": 0, "total": 2}})
        self.assertEqual(len(f4["magias"]["feiticos_por_circulo"]["0"]), 2)
        self.assertTrue(any("armadura" in av.lower() for av in f4.get("avisos", [])))

        # Banner de avanço registra a adoção
        self.assertEqual(f4["ultimo_avanco_nivel"]["adotou_classe_apoio"], "Mago")
        self.assertEqual(f4["ultimo_avanco_nivel"]["nivel_entrada_apoio"], 4)

        # 2. Próximo avanço Nv. 4 -> Nv. 5: apoio sobe para Nv. 1, PV rola d8 e desbloqueia 1º círculo
        f5 = subir_nivel_ficha_cc(f4, seed=21)
        self.assertEqual(f5["cabecalho"]["nivel"], 5)
        self.assertEqual(f5["cabecalho"]["nivel_apoio"], 1)
        self.assertEqual(f5["cabecalho"]["exp"], cab4["prox_exp"])
        self.assertLessEqual(int(f5["combate"]["pv"]["por_nivel"][4]["rolagem"]), 8)
        self.assertEqual(f5["magias"]["espacos_por_circulo"]["1"]["total"], 3)

        # 3. Rejeições esperadas (já possui apoio, Paladino como apoio, Bárbaro + Mago)
        with self.assertRaises(ValueError):
            subir_nivel_ficha_cc(f4, adotar_classe_apoio_id="clerigo")
        r_pal = self.client.post(
            "/api/cc/subir-nivel",
            json={"ficha": base, "adotar_classe_apoio_id": "paladino"},
        )
        self.assertEqual(r_pal.status_code, 400)

        barbaro = gerar_ficha_cc({"raca_id": "humano", "classe_id": "barbaro", "nivel": 2, "seed": 5})
        with self.assertRaises(ValueError):
            subir_nivel_ficha_cc(barbaro, adotar_classe_apoio_id="mago")

    def test_subir_nivel_escolhas_epicas_nv15_19_20_e_modal_ui(self) -> None:
        """Valida endpoint POST /api/cc/subir-nivel com escolhas épicas (Nv. 15, 19, 20) e presença do modal na UI."""
        # 1. Combatente Humano Nv. 14 -> 15 escolhendo Primário alternativo (constituicao)
        comb14 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "nivel": 14,
                "metodo_geracao": "distribuido_62",
                "atributos_base": {
                    "forca": 16,
                    "destreza": 14,
                    "constituicao": 12,
                    "inteligencia": 8,
                    "sabedoria": 6,
                    "carisma": 6,
                },
                "primarios_escolhidos": ["constituicao", "destreza"],
                "seed": 31,
            }
        )
        con_antes = int(comb14["atributos"]["atributos"]["constituicao"]["valor"])
        r15 = self.client.post(
            "/api/cc/subir-nivel",
            json={"ficha": comb14, "bonus_atributo_nv15": "constituicao", "seed": 32},
        )
        self.assertEqual(r15.status_code, 200)
        comb15 = r15.get_json()
        self.assertEqual(comb15["cabecalho"]["bonus_atributo_nv15"], "constituicao")
        self.assertEqual(int(comb15["atributos"]["atributos"]["constituicao"]["valor"]), con_antes + 1)

        # 2. Combatente Nv. 18 -> 19 escolhendo Destreza (+1 permanente)
        comb18 = subir_nivel_ficha_cc(comb15, novo_nivel=18, seed=33)
        des_antes = int(comb18["atributos"]["atributos"]["destreza"]["valor"])
        r19 = self.client.post(
            "/api/cc/subir-nivel",
            json={"ficha": comb18, "bonus_atributo_nv19_combatente": "destreza", "seed": 34},
        )
        self.assertEqual(r19.status_code, 200)
        comb19 = r19.get_json()
        self.assertEqual(comb19["cabecalho"]["bonus_atributo_nv19_combatente"], "destreza")
        self.assertEqual(int(comb19["atributos"]["atributos"]["destreza"]["valor"]), des_antes + 1)

        # 3. Lutador Nv. 19 -> 20 escolhendo arma de Maestria em Armas (cajado)
        lut19 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "lutador",
                "nivel": 19,
                "armas_ids": ["cajado"],
                "seed": 41,
            }
        )
        r20 = self.client.post(
            "/api/cc/subir-nivel",
            json={"ficha": lut19, "maestria_arma_id": "cajado", "seed": 42},
        )
        self.assertEqual(r20.status_code, 200)
        lut20 = r20.get_json()
        self.assertEqual(lut20["cabecalho"]["maestria_arma_id"], "cajado")
        self.assertEqual(lut20["combate"]["lutador"]["maestria_arma_id"], "cajado")
        atq_cajado = next(a for a in lut20["combate"]["ataques"] if a["id"] == "cajado")
        self.assertEqual(atq_cajado["especializacao_bonus"], 1)

        # 4. Presença do modal e fluxo JS na UI /cc
        with self.client.get("/cc") as r_html:
            self.assertEqual(r_html.status_code, 200)
            html_txt = r_html.get_data(as_text=True)
        for id_el in (
            "cc-modal-epico-nivel",
            "cc-epico-select-nv15",
            "cc-epico-select-nv19",
            "cc-epico-select-nv20",
            "btn-cc-confirmar-epico-modal",
        ):
            self.assertIn(id_el, html_txt)

        with self.client.get("/static/js/cc/app.js") as r_js:
            self.assertEqual(r_js.status_code, 200)
            js_txt = r_js.get_data(as_text=True)
        self.assertIn("abrirModalEscolhasEpicasNivel", js_txt)
        self.assertIn("continuarSubirNivelComEscolhasEpicas", js_txt)


if __name__ == "__main__":
    unittest.main()
