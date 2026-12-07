"""Testes de regressão da camada HTTP compartilhada e tratamento de erros nas rotas."""

from __future__ import annotations

import unittest

from app import criar_app


class TestRotasComumValidacaoHTTP(unittest.TestCase):
    """Valida extração de payload JSON, tipos de entrada e proteção contra HTTP 500."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.app = criar_app()
        cls.client = cls.app.test_client()

    def test_json_malformado_e_null_retornam_400(self) -> None:
        rotas = [
            "/api/cc/procedural",
            "/api/cc/rolar-atributos",
            "/api/dnd35/procedural",
            "/api/gerar",
            "/api/regras-casa/validar-senha",
        ]
        for rota in rotas:
            for corpo in ("{invalido", "null", "[]", "123"):
                with self.subTest(rota=rota, corpo=corpo):
                    resp = self.client.post(
                        rota,
                        data=corpo,
                        content_type="application/json",
                    )
                    self.assertEqual(resp.status_code, 400)
                    dados = resp.get_json()
                    self.assertIsInstance(dados, dict)
                    self.assertIn("erro", dados)

    def test_corpo_vazio_json_continua_aceito(self) -> None:
        for rota in ("/api/cc/procedural", "/api/dnd35/procedural"):
            with self.subTest(rota=rota):
                resp = self.client.post(
                    rota,
                    data="",
                    content_type="application/json",
                )
                self.assertEqual(resp.status_code, 200)

    def test_exportacao_pf2_nivel_invalido_retorna_400_sem_500(self) -> None:
        opcoes = self.client.get("/api/opcoes").get_json()
        anc = opcoes["ancestralidades"][0]
        classe = opcoes["classes"][0]
        conc_id = classe["conceitos"][0]["id"]

        resp_gerar = self.client.post(
            "/api/gerar",
            json={
                "ancestralidade_id": anc["id"],
                "heranca_id": anc["herancas"][0]["id"],
                "classe_id": classe["id"],
                "conceito_id": conc_id,
                "nivel": 1,
                "seed": 42,
            },
        )
        self.assertEqual(resp_gerar.status_code, 200)
        resultado = resp_gerar.get_json()
        resultado["ficha"]["cabecalho"]["nivel"] = "abc"

        for rota in ("/api/exportar/txt", "/api/exportar/docx", "/api/exportar/pdf"):
            with self.subTest(rota=rota):
                resp = self.client.post(rota, json=resultado)
                self.assertEqual(resp.status_code, 400)
                dados = resp.get_json()
                self.assertIsInstance(dados, dict)
                self.assertIn("erro", dados)

    def test_exportacao_cc_nivel_invalido_retorna_400_sem_500(self) -> None:
        resp_proc = self.client.post("/api/cc/procedural", json={"seed": 42})
        self.assertEqual(resp_proc.status_code, 200)
        ficha = resp_proc.get_json()
        ficha["cabecalho"]["nivel"] = "abc"

        for rota in (
            "/api/cc/exportar/txt",
            "/api/cc/exportar/docx",
            "/api/cc/exportar/pdf",
            "/api/cc/exportar/txt-pdf",
        ):
            with self.subTest(rota=rota):
                resp = self.client.post(rota, json={"ficha": ficha})
                self.assertEqual(resp.status_code, 400)
                dados = resp.get_json()
                self.assertIsInstance(dados, dict)
                self.assertIn("erro", dados)

    def test_cc_rolar_ouro_classes_secundarias_tipo_invalido_retorna_400(self) -> None:
        for valor in (123, "mago"):
            with self.subTest(valor=valor):
                resp = self.client.post(
                    "/api/cc/rolar-ouro",
                    json={
                        "classe_id": "combatente",
                        "modo_classe": "multiclasse",
                        "classes_secundarias_ids": valor,
                    },
                )
                self.assertEqual(resp.status_code, 400)
                dados = resp.get_json()
                self.assertIsInstance(dados, dict)
                self.assertIn("erro", dados)


if __name__ == "__main__":
    unittest.main()
