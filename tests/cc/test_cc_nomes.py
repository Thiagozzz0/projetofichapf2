"""Testes do banco de nomes, sobrenomes e títulos vinculados por classe em C&C."""

from __future__ import annotations

import random
import unittest

from app import app
from motor.motor_cc import (
    exportar_ficha_cc_txt,
    gerar_ficha_cc,
    gerar_personagem_procedural_cc,
    sortear_alcunha_cc,
    sortear_identidade_cc,
    sortear_nome_cc,
    sortear_titulo_cc,
)
from motor.motor_cc.conceitos import (
    listar_nomes_por_classe,
    listar_sobrenomes_por_classe,
    listar_titulos_por_classe,
)
from motor.motor_cc.dados import carregar_nomes, carregar_nomes_titulos, mapa_classes, pool_alcunhas_cc, pool_nomes_cc


class TestCCNomesTitulos(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()

    def test_catalogo_json_integridade_e_cobertura(self) -> None:
        dados = carregar_nomes_titulos()
        classes_validas = set(mapa_classes().keys())
        self.assertEqual(len(classes_validas), 13)

        for chave in ("nomes", "sobrenomes", "titulos"):
            lista = dados.get(chave)
            self.assertIsInstance(lista, list)
            self.assertGreaterEqual(len(lista), 50, f"{chave} deve ter ao menos 50 entradas")
            textos = [item["texto"] for item in lista]
            self.assertEqual(len(textos), len(set(textos)), f"{chave} não deve ter textos duplicados")
            for item in lista:
                self.assertTrue(str(item.get("texto") or "").strip())
                cls_item = set(item.get("classes") or [])
                self.assertTrue(cls_item, f"Entrada {item['texto']!r} sem classes")
                self.assertTrue(
                    cls_item.issubset(classes_validas),
                    f"Classes inválidas em {item['texto']!r}: {cls_item - classes_validas}",
                )

        for cid in sorted(classes_validas):
            self.assertGreaterEqual(len(listar_nomes_por_classe(cid)), 8, f"Poucos nomes para {cid}")
            self.assertGreaterEqual(len(listar_sobrenomes_por_classe(cid)), 8, f"Poucos sobrenomes para {cid}")
            self.assertGreaterEqual(len(listar_titulos_por_classe(cid)), 6, f"Poucos títulos para {cid}")

    def test_sorteio_por_classe_coerente_e_deterministico(self) -> None:
        primeiros, sobrenomes = pool_nomes_cc()
        conj_primeiros = set(primeiros)
        conj_sobrenomes = set(sobrenomes)
        self.assertGreaterEqual(len(conj_primeiros), 2000)
        self.assertGreaterEqual(len(conj_sobrenomes), 2000)
        self.assertIn("racas", carregar_nomes())

        for cid in ("barbaro", "mago", "cavaleiro", "trapaceiro"):
            nome_a = sortear_nome_cc(cid, random.Random(42))
            nome_b = sortear_nome_cc(cid, random.Random(42))
            titulo_a = sortear_titulo_cc(cid, random.Random(42))
            titulo_b = sortear_titulo_cc(cid, random.Random(42))
            self.assertEqual(nome_a, nome_b)
            self.assertEqual(titulo_a, titulo_b)

            partes = nome_a.split(" ", 1)
            self.assertEqual(len(partes), 2)
            self.assertNotEqual(partes[0].casefold(), partes[1].casefold())
            self.assertIn(partes[0], conj_primeiros)
            self.assertIn(partes[1], conj_sobrenomes)
            self.assertIn(titulo_a, listar_titulos_por_classe(cid))

            id_nome, id_titulo = sortear_identidade_cc(cid, random.Random(99))
            self.assertTrue(id_nome)
            self.assertTrue(id_titulo)

    def test_procedural_sorteia_nome_e_titulo_por_classe_e_respeita_edicao(self) -> None:
        primeiros, sobrenomes = pool_nomes_cc()
        ficha = gerar_personagem_procedural_cc(
            {
                "classe_id": "mago",
                "raca_id": "humano",
                "metodo_geracao": "distribuido_62",
                "seed": 1234,
            }
        )
        cab = ficha["cabecalho"]
        p_nome, p_sobre = cab["nome"].split(" ", 1)
        self.assertNotEqual(p_nome.casefold(), p_sobre.casefold())
        self.assertIn(p_nome, primeiros)
        self.assertIn(p_sobre, sobrenomes)
        self.assertIn(cab["titulos"], listar_titulos_por_classe("mago"))

        ficha_editada = gerar_personagem_procedural_cc(
            {
                "classe_id": "barbaro",
                "raca_id": "humano",
                "nome": "Conan Personalizado",
                "titulos": "Rei da Ciméria",
                "seed": 1234,
            }
        )
        self.assertEqual(ficha_editada["cabecalho"]["nome"], "Conan Personalizado")
        self.assertEqual(ficha_editada["cabecalho"]["titulos"], "Rei da Ciméria")

    def test_passo_a_passo_sorteia_quando_vazio_ou_aleatorio_e_preserva_personalizado(self) -> None:
        primeiros, sobrenomes = pool_nomes_cc()
        base_payload = {
            "raca_id": "humano",
            "classe_id": "barbaro",
            "nivel": 1,
            "disposicao_id": "caotico",
            "metodo_geracao": "distribuido_62",
            "regra_pv": "padrao",
            "atributos_base": {
                "forca": 15,
                "destreza": 12,
                "constituicao": 14,
                "inteligencia": 7,
                "sabedoria": 8,
                "carisma": 6,
            },
            "primarios_escolhidos": ["forca", "constituicao"],
            "seed": 77,
        }

        f_vazio = gerar_ficha_cc({**base_payload, "nome": "", "titulos": ""})
        p_nome, p_sobre = f_vazio["cabecalho"]["nome"].split(" ", 1)
        self.assertNotEqual(p_nome.casefold(), p_sobre.casefold())
        self.assertIn(p_nome, primeiros)
        self.assertIn(p_sobre, sobrenomes)
        self.assertEqual(f_vazio["cabecalho"]["titulos"], "")

        f_aleatorio = gerar_ficha_cc({**base_payload, "nome": "aleatorio", "titulos": "aleatorio"})
        self.assertIn(f_aleatorio["cabecalho"]["titulos"], listar_titulos_por_classe("barbaro"))

        f_custom = gerar_ficha_cc({**base_payload, "nome": "Bardo Livre", "titulos": "Meu Título"})
        self.assertEqual(f_custom["cabecalho"]["nome"], "Bardo Livre")
        self.assertEqual(f_custom["cabecalho"]["titulos"], "Meu Título")

    def test_rotas_opcoes_e_pagina_cc_expoem_nomes_titulos_e_botoes(self) -> None:
        resp_op = self.client.get("/api/cc/opcoes")
        self.assertEqual(resp_op.status_code, 200)
        op = resp_op.get_json()
        self.assertIn("nomes_titulos", op)
        self.assertGreaterEqual(len(op["nomes_titulos"].get("nomes", [])), 50)
        self.assertGreaterEqual(len(op["nomes_titulos"].get("sobrenomes", [])), 50)
        self.assertGreaterEqual(len(op["nomes_titulos"].get("titulos", [])), 50)
        self.assertIn("banco_nomes", op)
        self.assertGreaterEqual(len(op["banco_nomes"].get("primeiros", [])), 2000)
        self.assertGreaterEqual(len(op["banco_nomes"].get("sobrenomes", [])), 2000)
        self.assertGreaterEqual(len(op["banco_nomes"].get("alcunhas", [])), 250)

        resp_html = self.client.get("/cc")
        self.assertEqual(resp_html.status_code, 200)
        html = resp_html.get_data(as_text=True)
        self.assertIn('id="btn-cc-sortear-nome"', html)
        self.assertIn('id="btn-cc-sortear-titulo"', html)
        self.assertIn('id="cc-alcunha"', html)
        self.assertIn('id="btn-cc-sortear-alcunha"', html)
        self.assertIn('id="cc-proc-alcunha"', html)
        self.assertIn('id="btn-cc-proc-sortear-alcunha"', html)
        self.assertIn("Gerador de Alcunha", html)
        self.assertNotIn('value="Aldric de Castelhano"', html)

    def test_gerador_alcunha_exclusivo_e_anexado_ao_nome_na_ficha_e_exportadores(self) -> None:
        alcunhas = pool_alcunhas_cc()
        esperadas_neutro = []
        vistos = set()
        for item in carregar_nomes()["alcunhas"]["neutro"]:
            limpo = item.strip()
            if limpo and limpo.casefold() not in vistos:
                vistos.add(limpo.casefold())
                esperadas_neutro.append(limpo)

        self.assertGreaterEqual(len(alcunhas), 250)
        self.assertEqual(list(alcunhas), esperadas_neutro)

        alc_a = sortear_alcunha_cc(random.Random(42))
        alc_b = sortear_alcunha_cc(random.Random(42))
        self.assertEqual(alc_a, alc_b)
        self.assertIn(alc_a, alcunhas)

        base_payload = {
            "raca_id": "humano",
            "classe_id": "combatente",
            "nivel": 1,
            "disposicao_id": "neutro",
            "metodo_geracao": "distribuido_62",
            "regra_pv": "padrao",
            "atributos_base": {
                "forca": 15,
                "destreza": 12,
                "constituicao": 14,
                "inteligencia": 7,
                "sabedoria": 8,
                "carisma": 6,
            },
            "primarios_escolhidos": ["forca", "constituicao"],
            "seed": 77,
        }

        f_sem = gerar_ficha_cc({**base_payload, "nome": "Aldric Thorin"})
        self.assertEqual(f_sem["cabecalho"]["alcunha"], "")
        self.assertEqual(f_sem["cabecalho"]["nome"], "Aldric Thorin")

        f_com = gerar_ficha_cc({**base_payload, "nome": "Aldric Thorin", "alcunha": "Barba-de-Ferro"})
        self.assertEqual(f_com["cabecalho"]["alcunha"], "Barba-de-Ferro")
        self.assertEqual(f_com["cabecalho"]["nome"], "Aldric Thorin Barba-de-Ferro")
        txt = exportar_ficha_cc_txt(f_com)
        self.assertIn("Aldric Thorin Barba-de-Ferro", txt)

        f_proc = gerar_personagem_procedural_cc(
            {
                "classe_id": "combatente",
                "raca_id": "humano",
                "metodo_geracao": "distribuido_62",
                "alcunha": "aleatorio",
                "seed": 321,
            }
        )
        self.assertIn(f_proc["cabecalho"]["alcunha"], alcunhas)
        self.assertTrue(f_proc["cabecalho"]["nome"].endswith(f" {f_proc['cabecalho']['alcunha']}"))
