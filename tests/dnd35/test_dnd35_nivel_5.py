"""Testes completos do Marco Nível 5 (progressão níveis 1 a 5) para D&D 3.5."""

from __future__ import annotations

import io
import unittest
import xml.etree.ElementTree as ET
import zipfile

import pymupdf

from app import criar_app
from motor.motor_dnd35 import (
    REGRAS_PV_DND35,
    calcular_atributos_finais,
    calcular_classe,
    calcular_combate,
    calcular_conjuracao,
    calcular_equipamento_e_carga,
    calcular_pericias_personagem,
    calcular_pontos_pericia,
    calcular_pv_por_nivel,
    exportar_ficha_dnd35_docx,
    exportar_ficha_dnd35_pdf,
    exportar_ficha_dnd35_txt,
    gerar_ficha_dnd35,
    gerar_personagem_procedural_dnd35,
    listar_classes,
    slots_talentos,
    validar_selecao_talentos,
)


def _attrs_base(**overrides: int) -> dict[str, int]:
    base = {
        "forca": 14,
        "destreza": 14,
        "constituicao": 14,
        "inteligencia": 14,
        "sabedoria": 14,
        "carisma": 14,
    }
    base.update(overrides)
    return base


class TestDnd35Nivel5Motor(unittest.TestCase):
    """Testa matemática e regras do motor de D&D 3.5 do 1º ao 5º nível."""

    def test_tres_regras_pv_e_piso_minimo(self) -> None:
        self.assertEqual(set(REGRAS_PV_DND35.keys()), {"dado_cheio", "rolar", "rolar_2x_maior"})
        with self.assertRaises(ValueError):
            calcular_pv_por_nivel("guerreiro", nivel=5, mod_constituicao=2, regra_pv="maximo")

        pv_cheio = calcular_pv_por_nivel(
            "guerreiro", nivel=5, mod_constituicao=2, regra_pv="dado_cheio", seed=42
        )
        # Dado Cheio: 1º nível máximo (10 + 2 = 12), níveis 2-5 rolados 1x
        self.assertEqual(len(pv_cheio["por_nivel"]), 5)
        self.assertEqual(pv_cheio["por_nivel"][0]["rolagem"], 10)
        self.assertEqual(pv_cheio["por_nivel"][0]["pv"], 12)
        for item in pv_cheio["por_nivel"][1:]:
            self.assertEqual(item["origem"], "rolar")
            self.assertNotIn("rolagens", item)
            self.assertEqual(item["pv"], max(1, item["rolagem"] + 2))

        pv_r1 = calcular_pv_por_nivel(
            "guerreiro", nivel=5, mod_constituicao=2, regra_pv="rolar", seed=42
        )
        pv_r1_repeat = calcular_pv_por_nivel(
            "guerreiro", nivel=5, mod_constituicao=2, regra_pv="rolar", seed=42
        )
        self.assertEqual(pv_r1["total"], pv_r1_repeat["total"])
        for item in pv_r1["por_nivel"]:
            self.assertGreaterEqual(item["rolagem"], 1)
            self.assertLessEqual(item["rolagem"], 10)
            self.assertEqual(item["pv"], item["rolagem"] + 2)

        pv_r2 = calcular_pv_por_nivel(
            "guerreiro", nivel=5, mod_constituicao=2, regra_pv="rolar_2x_maior", seed=42
        )
        # Rolar 2x vale somente no 1º nível; níveis 2-5 rolam 1x
        self.assertEqual(len(pv_r2["por_nivel"][0]["rolagens"]), 2)
        self.assertEqual(pv_r2["por_nivel"][0]["rolagem"], max(pv_r2["por_nivel"][0]["rolagens"]))
        for item in pv_r2["por_nivel"][1:]:
            self.assertEqual(item["origem"], "rolar")
            self.assertNotIn("rolagens", item)

        # Piso mínimo: pelo menos 1 PV ganho por nível mesmo com CON muito negativa
        pv_piso = calcular_pv_por_nivel(
            "mago", nivel=5, mod_constituicao=-4, regra_pv="rolar", seed=7
        )
        for item in pv_piso["por_nivel"]:
            self.assertGreaterEqual(item["pv"], 1)
        self.assertGreaterEqual(pv_piso["total"], 5)

    def test_aumento_atributo_nivel_4_manual_auto_e_erros(self) -> None:
        base = _attrs_base(forca=15)
        atr_nv4 = calcular_atributos_finais(base, raca_id="humano", nivel=4, aumentos_nivel={"forca": 1})
        self.assertEqual(atr_nv4["atributos"]["forca"]["total"], 16)
        self.assertEqual(atr_nv4["aumentos_utilizados"], 1)

        with self.assertRaises(ValueError):
            calcular_atributos_finais(base, raca_id="humano", nivel=3, aumentos_nivel={"forca": 1})

        with self.assertRaises(ValueError):
            calcular_atributos_finais(base, raca_id="humano", nivel=5, aumentos_nivel={"forca": 2})

        # Ficha no nível 4/5 aplica +1 automaticamente no atributo primário se omitido
        ficha_auto = gerar_ficha_dnd35(
            {
                "classe_id": "guerreiro",
                "raca_id": "humano",
                "nivel": 4,
                "regra_pv": "dado_cheio",
                "atributos_base": base,
            }
        )
        self.assertEqual(ficha_auto["atributos"]["atributos"]["forca"]["total"], 16)
        self.assertEqual(ficha_auto["cabecalho"]["aumentos_atributo_nivel"], {"forca": 1})

    def test_pericias_limites_sinergias_e_druida_senso_natureza(self) -> None:
        pts_hum_lad5 = calcular_pontos_pericia("ladino", mod_inteligencia=2, raca_id="humano", nivel=5)
        # (8 + 2) * 8 + 8 (humano) = 88
        self.assertEqual(pts_hum_lad5["total"], 88)

        # 5 graduações em Blefar (+2 Diplomacia, Disfarces, Intimidação, Prestidigitação)
        # e 5 em Acrobacia (+2 Equilíbrio, Saltar)
        atrs = calcular_atributos_finais(_attrs_base(), raca_id="humano", nivel=5, aumentos_nivel={"sabedoria": 1})
        res_lad = calcular_pericias_personagem(
            "ladino",
            atributos_finais=atrs,
            graduacoes={
                "blefar": 8,
                "acrobacia": 8,
                "diplomacia": 5,
                "saltar": 5,
                "adestrar_animais": 2.5,
            },
            raca_id="humano",
            nivel=5,
        )
        self.assertTrue(res_lad["validacao"]["valido"], res_lad["validacao"]["erros"])
        # Diplomacia: 5 grad + 2 CAR + 2 sinergia Blefar = +9
        self.assertEqual(res_lad["pericias"]["diplomacia"]["total"], 9)
        # Saltar: 5 grad + 2 FOR + 2 sinergia Acrobacia = +9
        self.assertEqual(res_lad["pericias"]["saltar"]["total"], 9)

        # Bardo com 5 graduações em Conhecimento (História) -> sinergia habilidade_classe conhecimento_de_bardo
        res_bard = calcular_pericias_personagem(
            "bardo",
            atributos_finais=atrs,
            graduacoes={"conhecimento_historia": 5},
            raca_id="humano",
            nivel=5,
        )
        self.assertTrue(res_bard["validacao"]["valido"], res_bard["validacao"]["erros"])
        self.assertTrue(
            any(
                s["destino"] == "conhecimento_de_bardo"
                for s in res_bard["sinergias_habilidades_classe"]
            )
        )

        # Limite excedido (> 8 de classe ou > 4 cruzada no nível 5)
        res_err = calcular_pericias_personagem(
            "ladino",
            atributos_finais=atrs,
            graduacoes={"blefar": 9},
            raca_id="humano",
            nivel=5,
        )
        self.assertFalse(res_err["validacao"]["valido"])

        # Druida: +2 em Conhecimento (Natureza) e Sobrevivência
        res_dru = calcular_pericias_personagem(
            "druida",
            atributos_finais=atrs,
            graduacoes={"conhecimento_natureza": 5, "sobrevivencia": 5},
            raca_id="humano",
            nivel=5,
        )
        # Conh. Natureza: 5 + 2 INT + 2 Senso da Natureza + 2 sinergia incondicional de Sobrevivência (5+ grad) = +11
        self.assertEqual(res_dru["pericias"]["conhecimento_natureza"]["total"], 11)
        # Sobrevivência: 5 + 2 SAB (14+1=15 -> +2) + 2 Senso da Natureza + 2 sinergia Conh. Natureza condicional
        self.assertEqual(res_dru["pericias"]["sobrevivencia"]["total"], 9)
        self.assertTrue(
            any(
                m["tipo"] == "sinergia"
                for m in res_dru["pericias"]["sobrevivencia"]["calculo"]["condicionais"]
            )
        )

    def test_paladino_graca_divina_expulsar_e_conjuracao_nivel_4(self) -> None:
        # Carisma 16 (+3), Sabedoria 14 (+2)
        atrs_sab14 = calcular_atributos_finais(
            _attrs_base(sabedoria=14, carisma=16),
            raca_id="humano",
            nivel=4,
            aumentos_nivel={"sabedoria": 1},
        )
        cls_pal = calcular_classe("paladino", atrs_sab14, raca_id="humano", nivel=4, tendencia="LB")
        # Nível 4 Paladino base: Fort +4, Ref +1, Von +1; +2 CON/+2 DES/+2 SAB +3 Graça Divina CAR
        self.assertEqual(cls_pal["resistencias"]["fortitude"]["total"], 4 + 2 + 3)
        self.assertEqual(cls_pal["resistencias"]["reflexos"]["total"], 1 + 2 + 3)
        self.assertEqual(cls_pal["resistencias"]["vontade"]["total"], 1 + 2 + 3)
        hab_ids = {h["id"] for h in cls_pal["habilidades_classe"]}
        self.assertIn("graca_divina", hab_ids)
        self.assertIn("expulsar_mortos_vivos", hab_ids)

        # Paladino 4 possui Expulsar -> pode pegar Expulsão Adicional
        val_tal = validar_selecao_talentos(
            "paladino",
            atributos_finais=atrs_sab14,
            bba=4,
            talentos_escolhidos=["ataque_poderoso", "vitalidade", "expulsao_adicional"],
            raca_id="humano",
            nivel=4,
        )
        self.assertTrue(val_tal["valido"], val_tal["erros"])

        # Conjuração Paladino nível 4: base 0 no 1º círculo -> 1 espaço bônus se SAB >= 12, 0 se SAB 11
        conj_ok = calcular_conjuracao("paladino", atrs_sab14, nivel=4)
        self.assertTrue(conj_ok["conjura"])
        self.assertEqual(conj_ok["espacos_por_circulo"]["1"]["espacos_total"], 1)
        self.assertFalse(conj_ok["espacos_por_circulo"]["1"]["sem_espacos_bonus"])

        atrs_sab11 = calcular_atributos_finais(
            _attrs_base(sabedoria=11), raca_id="humano", nivel=4, aumentos_nivel={"forca": 1}
        )
        conj_zero = calcular_conjuracao("paladino", atrs_sab11, nivel=4)
        self.assertTrue(conj_zero["conjura"])
        self.assertEqual(conj_zero["espacos_por_circulo"]["1"]["espacos_total"], 0)
        self.assertTrue(conj_zero["espacos_por_circulo"]["1"]["sem_espacos_bonus"])

    def test_guerreiro_3_talentos_bonus_e_especializacao_arma(self) -> None:
        slots = slots_talentos("guerreiro", raca_id="humano", nivel=5)
        self.assertEqual(slots["gerais"], 2)
        self.assertEqual(slots["raciais"], 1)
        self.assertEqual(len(slots["bonus_classe"]), 3)

        atrs = calcular_atributos_finais(_attrs_base(forca=16), raca_id="humano", nivel=5, aumentos_nivel={"forca": 1})
        val = validar_selecao_talentos(
            "guerreiro",
            atributos_finais=atrs,
            bba=5,
            talentos_escolhidos=["iniciativa_aprimorada", "fortitude_maior", "vitalidade"],
            talentos_bonus_classe=["foco_em_arma", "ataque_poderoso", "especializacao_em_arma"],
            talentos_especializacoes={"foco_em_arma": ["espada_longa"], "especializacao_em_arma": ["espada_longa"]},
            raca_id="humano",
            nivel=5,
        )
        self.assertTrue(val["valido"], val["erros"])
        mods = val["modificadores"]
        comb = calcular_combate(
            atributos_finais=atrs,
            bba=5,
            raca_id="humano",
            classe_id="guerreiro",
            armas_ids=["espada_longa"],
            talentos_possuidos=val["talentos_finais"],
            modificadores_ataque_armas=mods["ataque_armas"],
            modificadores_dano_armas=mods["dano_armas"],
            talentos_especializacoes=val["talentos_especializacoes"],
            nivel=5,
        )
        espada = comb["ataques"][0]
        # FOR 17 -> +3 | BBA +5 + Foco +1 + FOR +3 = +9 ataque | Dano +3 FOR + 2 Especialização = 1d8+5
        self.assertEqual(espada["bonus_ataque"], 9)
        self.assertEqual(espada["bonus_dano"], 5)
        self.assertEqual(espada["dano_texto"], "1d8+5")

    def test_monge_ranger_barbaro_ladino_druida_e_mago_ate_nivel_5(self) -> None:
        # 1) Monge nível 5: 2 bônus (nv 1 e nv 2), +3m desl, 1d8 desarmado, +1 CA nível 5, Mente Tranquila +2 cond.
        atrs_monge = calcular_atributos_finais(
            _attrs_base(destreza=14, sabedoria=16),
            raca_id="humano",
            nivel=5,
            aumentos_nivel={"sabedoria": 1},
        )
        eq_monge = calcular_equipamento_e_carga(forca=14, raca_id="humano", classe_id="monge", nivel=5)
        self.assertEqual(eq_monge["deslocamento"]["deslocamento_efetivo_m"], 12.0)

        val_monge = validar_selecao_talentos(
            "monge",
            atributos_finais=atrs_monge,
            bba=3,
            talentos_escolhidos=["esquiva", "iniciativa_aprimorada", "vitalidade"],
            talentos_bonus_classe=["ataque_atordoante", "desviar_objetos"],
            raca_id="humano",
            nivel=5,
        )
        self.assertTrue(val_monge["valido"], val_monge["erros"])
        comb_monge = calcular_combate(
            atributos_finais=atrs_monge,
            bba=3,
            raca_id="humano",
            classe_id="monge",
            armas_ids=["ataque_desarmado"],
            talentos_possuidos=val_monge["talentos_finais"],
            nivel=5,
        )
        # CA: 10 + DES(+2) + SAB(17 -> +3) + Bônus CA Monge nv5 (+1) = 16
        self.assertEqual(comb_monge["ca"]["normal"], 16)
        self.assertEqual(comb_monge["ataques"][0]["dano_dado"], "1d8")

        cls_monge = calcular_classe("monge", atrs_monge, raca_id="humano", nivel=5, tendencia="LN")
        self.assertTrue(
            any(
                "encantamento" in str(c.get("condicao") or "").lower()
                for c in cls_monge["resistencias"]["vontade"]["calculo"]["condicionais"]
            )
        )

        # 2) Ranger nível 4: Tolerância automática (nv3), Estilo de Combate (nv2), Conjuração (nv4)
        slots_ran = slots_talentos("ranger", raca_id="humano", nivel=4)
        self.assertEqual(slots_ran["automaticos_classe"], ["rastrear", "tolerancia"])
        self.assertEqual(len(slots_ran["bonus_classe"]), 1)

        # 3) Bárbaro & Ladino nível 3-5: Sentir Armadilhas na CA (Esquiva cond.) e Reflexos (cond.)
        comb_lad = calcular_combate(
            atributos_finais=atrs_monge, bba=3, raca_id="humano", classe_id="ladino", nivel=5
        )
        self.assertTrue(
            any(
                "armadilhas" in str(c.get("condicao") or "").lower()
                for c in comb_lad["ca"]["detalhes"]["normal"]["condicionais"]
            )
        )
        cls_barb = calcular_classe("barbaro", atrs_monge, raca_id="humano", nivel=3, tendencia="CN")
        self.assertTrue(
            any(
                "armadilhas" in str(c.get("condicao") or "").lower()
                for c in cls_barb["resistencias"]["reflexos"]["calculo"]["condicionais"]
            )
        )

        # 4) Druida nível 5: Forma Selvagem desbloqueia Magia Natural + Resistência à Natureza
        val_dru = validar_selecao_talentos(
            "druida",
            atributos_finais=atrs_monge,
            bba=3,
            talentos_escolhidos=["foco_em_magia", "magia_natural"],
            raca_id="elfo",
            nivel=5,
        )
        self.assertTrue(val_dru["valido"], val_dru["erros"])
        cls_dru = calcular_classe("druida", atrs_monge, raca_id="elfo", nivel=5, tendencia="N")
        self.assertTrue(
            any(
                "fada" in str(c.get("condicao") or "").lower()
                for c in cls_dru["resistencias"]["fortitude"]["calculo"]["condicionais"]
            )
        )

        # 5) Mago nível 5: talento adicional nível 5 + grimório até 3º círculo
        slots_mag = slots_talentos("mago", raca_id="humano", nivel=5)
        self.assertEqual(len(slots_mag["bonus_classe"]), 1)
        self.assertEqual(slots_mag["bonus_classe"][0]["filtro"], "talento_adicional_mago")
        conj_mag = calcular_conjuracao("mago", atrs_monge, nivel=5)
        self.assertEqual(set(conj_mag["espacos_por_circulo"].keys()), {"0", "1", "2", "3"})
        # INT 14 (+2) -> nv1: (3+2)+2=7, nv2: 4, nv3: 2
        self.assertEqual(conj_mag["magias_conhecidas_max"]["1"], 7)
        self.assertEqual(conj_mag["magias_conhecidas_max"]["2"], 4)
        self.assertEqual(conj_mag["magias_conhecidas_max"]["3"], 2)


class TestDnd35Nivel5ApiEExportacao(unittest.TestCase):
    """Testa endpoints REST e exportação TXT/DOCX/PDF para todas as 11 classes no nível 5."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = criar_app()
        cls.client = cls.app.test_client()

    def test_status_opcoes_procedural_e_sugerir_etapa_nivel_5(self) -> None:
        st = self.client.get("/api/dnd35/status").get_json()
        self.assertEqual(st["marco_atual"], "nivel_5_completo")

        op = self.client.get("/api/dnd35/opcoes").get_json()
        self.assertEqual(op["marco"], "nivel_5")
        self.assertEqual(op["nivel_maximo"], 5)
        self.assertEqual(len(op["regras_pv"]), 3)
        self.assertGreaterEqual(len(op["sinergias_pericias"]), 29)

        # Procedural nível 5 com rolar_2x_maior
        resp_proc = self.client.post(
            "/api/dnd35/procedural",
            json={
                "classe_id": "mago",
                "raca_id": "elfo",
                "nivel": 5,
                "regra_pv": "rolar_2x_maior",
                "seed": 123,
            },
        )
        self.assertEqual(resp_proc.status_code, 200)
        ficha_proc = resp_proc.get_json()
        self.assertEqual(ficha_proc["cabecalho"]["nivel"], 5)
        self.assertEqual(ficha_proc["cabecalho"]["regra_pv"], "rolar_2x_maior")
        self.assertIn("3", ficha_proc["magia"]["espacos_por_circulo"])

        # Sugerir etapa talentos nível 5 para guerreiro
        resp_sug = self.client.post(
            "/api/dnd35/sugerir-etapa",
            json={"etapa": "talentos", "classe_id": "guerreiro", "raca_id": "humano", "nivel": 5},
        )
        self.assertEqual(resp_sug.status_code, 200)
        sug = resp_sug.get_json()
        self.assertEqual(len(sug["talentos_bonus_classe"]), 3)
        self.assertEqual(len(sug["talentos_escolhidos"]), 3)

    def test_exportacoes_todas_11_classes_nivel_5(self) -> None:
        classes = listar_classes()
        self.assertEqual(len(classes), 11)
        for cls in classes:
            cid = cls["id"]
            with self.subTest(classe=cid):
                ficha = gerar_personagem_procedural_dnd35(
                    classe_id=cid,
                    raca_id="humano",
                    metodo_atributos="valores_de_elite",
                    seed=77,
                    nivel=5,
                    regra_pv="dado_cheio",
                )
                self.assertEqual(ficha["cabecalho"]["nivel"], 5)
                self.assertEqual(ficha["classe"]["pv"]["regra_pv"], "dado_cheio")

                txt = exportar_ficha_dnd35_txt(ficha)
                self.assertIn("Nv. 5", txt)
                self.assertIn("Regra de PV: Dado Cheio (1º Nv.)", txt)

                docx_bytes = exportar_ficha_dnd35_docx(ficha)
                with zipfile.ZipFile(io.BytesIO(docx_bytes)) as zf:
                    doc_xml = zf.read("word/document.xml").decode("utf-8")
                    root = ET.fromstring(doc_xml)
                    self.assertTrue(root.tag.endswith("document"))
                    self.assertIn("Nv. 5", doc_xml)

                pdf_bytes = exportar_ficha_dnd35_pdf(ficha)
                doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
                try:
                    self.assertEqual(len(doc), 2)
                    p1_txt = doc[0].get_text()
                    self.assertIn("5", p1_txt)
                    self.assertIn("PV: Dado Cheio (1º Nv.)", p1_txt)
                    if cid in {"clerigo", "druida", "mago"}:
                        p2_txt = doc[1].get_text()
                        # Deve conter magias até 3º círculo preenchidas
                        self.assertGreater(len(p2_txt), 100)
                finally:
                    doc.close()


if __name__ == "__main__":
    unittest.main()
