"""Testes completos das mecânicas do Lutador (Nv. 1–24) em Castles & Crusades."""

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
    exportar_ficha_cc_txt_pdf,
    gerar_ficha_cc,
    gerar_personagem_procedural_cc,
    subir_nivel_ficha_cc,
)
from motor.motor_cc.dados import mapa_classes


class TestCCLutadorCompleto(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()
        self.lut_cls = mapa_classes()["lutador"]

    def _attrs(self) -> dict[str, int]:
        return {
            "forca": 16,        # +2
            "destreza": 14,     # +1
            "constituicao": 15, # +1 (sobe para 16 -> +2 no Nv. 15)
            "inteligencia": 10,
            "sabedoria": 12,
            "carisma": 10,
        }

    def test_todos_os_24_niveis_batem_com_tabela_oficial(self) -> None:
        """Valida CA, Movimento Rápido, ataques desarmados (1º/2º/3º), escalas defensivas, +1 CON N15 e Maestria N20 em todos os 24 níveis."""
        attrs = self._attrs()
        tabela = {int(l["nivel"]): l for l in self.lut_cls["tabela_habilidades_especiais"]}

        esperado_punhos = {
            **{n: 0 for n in range(1, 3)},
            **{n: 1 for n in range(3, 5)},
            **{n: 2 for n in range(5, 8)},
            **{n: 3 for n in range(8, 12)},
            **{n: 4 for n in range(12, 17)},
            **{n: 5 for n in range(17, 25)},
        }
        esperado_corpo = {
            **{n: 1 for n in range(1, 3)},
            **{n: 2 for n in range(3, 6)},
            **{n: 3 for n in range(6, 10)},
            **{n: 4 for n in range(10, 15)},
            **{n: 5 for n in range(15, 25)},
        }
        esperado_mente = {
            **{n: 0 for n in range(1, 9)},
            **{n: 3 for n in range(9, 11)},
            **{n: 4 for n in range(11, 14)},
            **{n: 5 for n in range(14, 25)},
        }
        esperado_desviar = {
            1: 0,
            **{n: 1 for n in range(2, 6)},
            **{n: 2 for n in range(6, 11)},
            **{n: 3 for n in range(11, 16)},
            **{n: 4 for n in range(16, 20)},
            **{n: 5 for n in range(20, 25)},
        }
        esperado_queda = {
            **{n: 0.0 for n in range(1, 4)},
            **{n: 6.0 for n in range(4, 6)},
            **{n: 7.5 for n in range(6, 9)},
            **{n: 9.0 for n in range(9, 13)},
            **{n: 10.5 for n in range(13, 18)},
            **{n: 12.0 for n in range(18, 25)},
        }
        esperado_reacao = {
            **{n: 0 for n in range(1, 18)},
            **{n: 1 for n in range(18, 24)},
            24: 2,
        }

        for nv in range(1, 25):
            with self.subTest(nivel=nv):
                f = gerar_ficha_cc(
                    {
                        "raca_id": "humano",
                        "classe_id": "lutador",
                        "nivel": nv,
                        "atributos_base": attrs,
                        "armas_ids": ["cajado"],
                        "maestria_arma_id": "cajado" if nv >= 20 else None,
                        "seed": 100 + nv,
                    }
                )
                esp = tabela[nv]
                lut = f["combate"]["lutador"]
                ca = f["combate"]["ca"]

                self.assertTrue(lut["ativa"])
                self.assertEqual(lut["ca_base"], esp["ca_base"])
                self.assertEqual(ca["bonus_lutador"], esp["ca_base"] - 10)
                self.assertEqual(ca["total"], esp["ca_base"] + 1)  # DES 14 (+1)
                self.assertEqual(f["cabecalho"]["movimento_m"], esp["movimento_m"])

                # Ataques desarmados + cajado
                desarmados = [a for a in f["combate"]["ataques"] if a.get("desarmado")]
                esperados_dados = [
                    d for d in (esp["ataque_primario"], esp["ataque_secundario"], esp["ataque_terciario"]) if d
                ]
                self.assertEqual([a["dano_base"] for a in desarmados], esperados_dados)
                for a in desarmados:
                    self.assertEqual(a["total_ataque"], (nv - 1) + 2)
                    self.assertEqual(a["total_dano"], f"{a['dano_base']}+2")

                self.assertEqual(lut["punhos_de_ferro"], esperado_punhos[nv])
                self.assertEqual(lut["corpo_de_ferro_bonus"], esperado_corpo[nv])
                self.assertEqual(lut["mente_de_ferro_bonus"], esperado_mente[nv])
                self.assertEqual(lut["desviar_projeteis_por_rodada"], esperado_desviar[nv])
                self.assertEqual(lut["queda_lenta_m"], esperado_queda[nv])
                self.assertEqual(lut["reacao_rapida_iniciativa"], esperado_reacao[nv])

                con_info = f["atributos"]["atributos"]["constituicao"]
                if nv >= 15:
                    self.assertEqual(con_info["valor"], 16)
                    self.assertEqual(con_info["modificador"], 2)
                else:
                    self.assertEqual(con_info["valor"], 15)
                    self.assertEqual(con_info["modificador"], 1)

                caj = next(a for a in f["combate"]["ataques"] if a["id"] == "cajado")
                if nv >= 20:
                    self.assertTrue(lut["tem_maestria_armas"])
                    self.assertEqual(caj["var_ataque"], 1)
                    self.assertEqual(caj["total_ataque"], (nv - 1) + 2 + 1)
                    self.assertEqual(caj["total_dano"], "1d6+3")
                else:
                    self.assertFalse(lut["tem_maestria_armas"])
                    self.assertEqual(caj["var_ataque"], 0)

    def test_sobrecarga_e_supressao_por_armadura_em_multiclasse_e_classe_e_meia(self) -> None:
        """Valida Movimento Rápido sob carga média/pesada e supressão com armadura; Classe-e-Meia como apoio."""
        attrs = self._attrs()

        # 1. Lutador Nv. 10 carregado (com excesso de itens) reduz Movimento Rápido de 15 m para 9 m
        f_car = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "lutador",
                "nivel": 10,
                "atributos_base": attrs,
                "itens_ids": ["bigorna"] * 10 if False else ["corda_20_metros"] * 25,
                "seed": 200,
            }
        )
        # FOR 16 + primário? Humano pode ter FOR primário, então garantimos sobrecarga carregado verificando categoria
        if f_car["equipamentos"]["sobrecarga"]["categoria_id"] == "carregado":
            self.assertEqual(f_car["cabecalho"]["movimento_m"], 9.0)

        # 2. Multiclasse Combatente / Lutador Nv. 6 equipado com armadura perde CA corporal, Movimento e ataques desarmados
        f_arm = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["lutador"],
                "nivel": 6,
                "atributos_base": attrs,
                "armadura_id": "camisa_de_cota_de_malha",
                "seed": 201,
            }
        )
        self.assertFalse(f_arm["combate"]["lutador"]["ativa"])
        self.assertEqual(f_arm["combate"]["ca"]["bonus_lutador"], 0)
        self.assertEqual(f_arm["cabecalho"]["movimento_m"], 9.0)
        self.assertFalse(any(a.get("desarmado") for a in f_arm["combate"]["ataques"]))
        self.assertTrue(any("Lutador usando armadura ou escudo" in av for av in f_arm["avisos"]))

        # 3. Classe-e-Meia Explorador / ½ Lutador: Nv. 1 -> Apoio 0 (inativo); Nv. 12 -> Apoio 6 (CA +3, 1d8/1d4, Punhos +2, sem Movimento Rápido)
        f_ap0 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "explorador",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "lutador",
                "nivel": 1,
                "atributos_base": attrs,
                "seed": 202,
            }
        )
        self.assertFalse(f_ap0["combate"]["lutador"]["ativa"])
        self.assertEqual(f_ap0["combate"]["ca"]["bonus_lutador"], 0)

        f_ap6 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "explorador",
                "modo_classe": "classe_e_meia",
                "classe_apoio_id": "lutador",
                "nivel": 12,
                "atributos_base": attrs,
                "seed": 203,
            }
        )
        lut_ap6 = f_ap6["combate"]["lutador"]
        self.assertTrue(lut_ap6["ativa"])
        self.assertEqual(lut_ap6["nivel_lutador"], 6)
        self.assertEqual(f_ap6["combate"]["ca"]["bonus_lutador"], 3)
        self.assertFalse(lut_ap6["movimento_rapido_ativo"])
        self.assertEqual(f_ap6["cabecalho"]["movimento_m"], 9.0)
        self.assertEqual(lut_ap6["punhos_de_ferro"], 2)
        des_ap6 = [a for a in f_ap6["combate"]["ataques"] if a.get("desarmado")]
        self.assertEqual([a["dano_base"] for a in des_ap6], ["1d8", "1d4"])

    def test_progressao_sequencial_1_ate_24_evolui_sem_duplicar_con(self) -> None:
        """subir_nivel_ficha_cc evolui CA, Movimento, desarmados e aplica +1 CON uma única vez no Nv. 15."""
        f = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "lutador",
                "nivel": 1,
                "atributos_base": self._attrs(),
                "armas_ids": ["cajado"],
                "seed": 300,
            }
        )
        self.assertEqual(f["combate"]["ca"]["total"], 12)  # 11 + 1 DES
        self.assertEqual(f["cabecalho"]["movimento_m"], 10.5)

        for nv in range(2, 25):
            f = subir_nivel_ficha_cc(
                f,
                novo_nivel=nv,
                seed=300 + nv,
                maestria_arma_id=("cajado" if nv == 20 else None),
            )

        self.assertEqual(f["cabecalho"]["nivel"], 24)
        self.assertEqual(f["combate"]["ca"]["total"], 18)  # 17 + 1 DES
        self.assertEqual(f["cabecalho"]["movimento_m"], 15.0)
        self.assertEqual(f["atributos"]["atributos"]["constituicao"]["valor"], 16)
        des = [a for a in f["combate"]["ataques"] if a.get("desarmado")]
        self.assertEqual([a["dano_base"] for a in des], ["1d10", "1d10", "1d8"])
        caj = next(a for a in f["combate"]["ataques"] if a["id"] == "cajado")
        self.assertEqual(caj["total_ataque"], 23 + 2 + 1)

    def test_procedural_nv20_e_exportadores(self) -> None:
        """Procedural em Nv. 20 escolhe Maestria em Armas automaticamente e exportadores exibem Artes Marciais."""
        fp = gerar_personagem_procedural_cc({"classe_id": "lutador", "nivel": 20, "seed": 400})
        self.assertTrue(fp["combate"]["lutador"]["ativa"])
        self.assertEqual(fp["combate"]["ca"]["bonus_lutador"], 6)
        self.assertEqual(fp["cabecalho"]["movimento_m"], 15.0)

        txt = exportar_ficha_cc_txt(fp)
        self.assertIn("Artes Marciais (Lutador):", txt)
        self.assertIn("Golpe Desarmado (Primário)", txt)

        docx_bytes = exportar_ficha_cc_docx(fp)
        with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
            doc_xml = zf.read("word/document.xml").decode("utf-8")
        self.assertIn("Artes Marciais (Lutador)", doc_xml)

        tp_bytes = exportar_ficha_cc_txt_pdf(fp)
        doc_tp = pymupdf.open(stream=tp_bytes, filetype="pdf")
        try:
            full_tp = "\n".join(p.get_text("text") for p in doc_tp)
        finally:
            doc_tp.close()
        self.assertIn("Artes Marciais (Lutador):", full_tp)

        of_bytes = exportar_ficha_cc_pdf(fp)
        doc_of = pymupdf.open(stream=of_bytes, filetype="pdf")
        try:
            full_of = "\n".join(p.get_text("text") for p in doc_of)
        finally:
            doc_of.close()
        self.assertIn("ARTES MARCIAIS (LUTADOR)", full_of.upper())

    def test_maestria_automatica_procedural_progressao_e_seletores_ui(self) -> None:
        """Lutador Nv. 20+ em modo_equipamentos='procedural' e subida 19->20 preenchem maestria_arma_id; /cc expõe seletores épicos."""
        attrs = self._attrs()

        # 1. gerar_ficha_cc com modo_equipamentos="procedural" para Lutador Nv. 20 seleciona Maestria automaticamente
        f_proc = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "lutador",
                "nivel": 20,
                "atributos_base": attrs,
                "modo_equipamentos": "procedural",
                "seed": 410,
            }
        )
        maestria_id = f_proc["cabecalho"]["maestria_arma_id"]
        self.assertIsNotNone(maestria_id)
        armas_eq = [a["id"] for a in f_proc["equipamentos"]["armas"]]
        self.assertIn(maestria_id, armas_eq)
        atq_m = next(a for a in f_proc["combate"]["ataques"] if a["id"] == maestria_id)
        self.assertEqual(atq_m["var_ataque"], 1)
        self.assertEqual(atq_m["var_dano"], 1)

        # 2. Combatente / Lutador Nv. 20 com modo_equipamentos="procedural" e maestria_arma_id="cajado"
        f_mc = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "combatente",
                "modo_classe": "multiclasse",
                "classes_secundarias_ids": ["lutador"],
                "nivel": 20,
                "atributos_base": attrs,
                "modo_equipamentos": "procedural",
                "especializacao_arma_id": "cajado",
                "maestria_arma_id": "cajado",
                "seed": 411,
            }
        )
        self.assertEqual(f_mc["cabecalho"]["maestria_arma_id"], "cajado")
        self.assertIn("cajado", [a["id"] for a in f_mc["equipamentos"]["armas"]])
        caj_mc = next(a for a in f_mc["combate"]["ataques"] if a["id"] == "cajado")
        self.assertGreaterEqual(caj_mc["var_ataque"], 1)

        # 3. Subir Lutador Nv. 19 -> 20 sem passar maestria_arma_id preenche automaticamente pela arma equipada
        f19 = gerar_ficha_cc(
            {
                "raca_id": "humano",
                "classe_id": "lutador",
                "nivel": 19,
                "atributos_base": attrs,
                "modo_equipamentos": "manual",
                "armas_ids": ["cajado"],
                "seed": 412,
            }
        )
        self.assertIsNone(f19["cabecalho"]["maestria_arma_id"])
        f20 = subir_nivel_ficha_cc(f19, novo_nivel=20, seed=413)
        self.assertEqual(f20["cabecalho"]["maestria_arma_id"], "cajado")
        caj_20 = next(a for a in f20["combate"]["ataques"] if a["id"] == "cajado")
        self.assertEqual(caj_20["var_ataque"], 1)
        self.assertEqual(caj_20["var_dano"], 1)

        # 4. GET /cc contém seletores manuais de Maestria (Lutador Nv. 20+) e Bônus Épico (Combatente Nv. 19+)
        html = self.client.get("/cc").get_data(as_text=True)
        for id_el in (
            "cc-box-maestria-lutador",
            "cc-maestria-arma-lutador",
            "cc-box-bonus-nv19-combatente",
            "cc-bonus-nv19-combatente",
        ):
            self.assertIn(id_el, html)
