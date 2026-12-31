"""Testes da fundação isolada da Área do Mestre (Castle Keeper) de C&C (/cc/mestre)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from app import app
from motor.motor_cc.mestre import (
    BIOMAS_AMBIENTE,
    DADOS_VALIDOS,
    DIR_DADOS_MESTRE,
    FORMATOS_ESTALAGEM,
    LIMITE_QUANTIDADE,
    MODOS_MASMORRA,
    MODOS_ORACULO,
    MODOS_ROLAGEM,
    PROBABILIDADES_ORACULO,
    STATUS_FERRAMENTA,
    TEMAS_MASMORRA,
    TIPOS_BLOCO,
    TIPOS_ESTABELECIMENTO,
    TIPOS_GERACAO_NOMES,
    VERSAO_CONTRATO,
    ContratoInvalido,
    bloco,
    carregar_dados_ambientes,
    carregar_dados_lugares,
    carregar_dados_masmorra,
    carregar_dados_nomes,
    carregar_dados_npcs_civis,
    carregar_dados_oraculo,
    carregar_registro_ferramentas,
    catalogo_ambientes,
    catalogo_lugares,
    catalogo_masmorra,
    catalogo_npcs_civis,
    catalogo_oraculo,
    criar_resultado,
    gerar_ambientes,
    gerar_lugares,
    gerar_masmorra,
    gerar_nomes,
    gerar_npcs_civis,
    gerar_oraculo,
    gerar_texto_copiavel,
    listar_secoes_com_ferramentas,
    montar_resposta,
    opcoes_nomes,
    referencia_escudo,
    resultado_exemplo,
    rolar_dados_mestre,
    validar_resultado,
)

RAIZ = Path(__file__).resolve().parent.parent.parent
SECOES_ESPERADAS = ["improvisacao", "combate_regras", "ritmo_mesa"]


def _autenticar_cliente(client) -> None:
    with client.session_transaction() as sess:
        sess["cc_mestre_ok"] = True


class TestCCMestreFundacao(unittest.TestCase):
    def setUp(self) -> None:
        self.client = app.test_client()
        _autenticar_cliente(self.client)

    def test_registro_ferramentas_valido_com_3_secoes_e_13_cards(self) -> None:
        registro = carregar_registro_ferramentas()
        secoes = listar_secoes_com_ferramentas()
        self.assertEqual([s["id"] for s in secoes], SECOES_ESPERADAS)
        ids = [f["id"] for f in registro["ferramentas"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 13)
        for f in registro["ferramentas"]:
            self.assertIn(f["status"], STATUS_FERRAMENTA)
            self.assertTrue(f["titulo"].strip())
            self.assertTrue(f["subtitulo"].strip())
            self.assertRegex(f["id"], r"^[a-z0-9_]+$")

    def test_dados_do_mestre_ficam_em_pasta_propria(self) -> None:
        self.assertEqual(DIR_DADOS_MESTRE, RAIZ / "dados" / "cc" / "mestre")
        json.loads((DIR_DADOS_MESTRE / "ferramentas.json").read_text(encoding="utf-8"))

    def test_rota_cc_mestre_renderiza_secoes_e_cards(self) -> None:
        resp = self.client.get("/cc/mestre")
        self.assertEqual(resp.status_code, 200)
        html = resp.get_data(as_text=True)
        for sid in SECOES_ESPERADAS:
            self.assertIn(f'id="ccm-secao-{sid}"', html)
        self.assertEqual(html.count("data-ccm-ferramenta="), 13)
        self.assertIn("css/cc/mestre.css", html)
        self.assertIn("js/cc/mestre/app.js", html)
        self.assertIn('id="ccm-link-voltar-fichas"', html)
        self.assertIn('id="btn-alternar-tema"', html)

    def test_api_ferramentas_retorna_registro(self) -> None:
        resp = self.client.get("/api/cc/mestre/ferramentas")
        self.assertEqual(resp.status_code, 200)
        dados = resp.get_json()
        self.assertEqual(dados["versao_registro"], 1)
        self.assertEqual([s["id"] for s in dados["secoes"]], SECOES_ESPERADAS)

    def test_cc_expoe_acesso_ao_escudo_do_mestre(self) -> None:
        html = self.client.get("/cc").get_data(as_text=True)
        self.assertIn('id="btn-cc-abrir-mestre"', html)
        self.assertIn('href="/cc/mestre"', html)

    def test_outros_sistemas_continuam_respondendo(self) -> None:
        for rota in ("/", "/cc", "/pf2", "/dnd35"):
            with self.subTest(rota=rota):
                self.assertEqual(self.client.get(rota).status_code, 200)

    def test_isolamento_jogador_nao_importa_mestre_e_css_prefixado(self) -> None:
        for arquivo in (RAIZ / "motor" / "motor_cc").glob("*.py"):
            self.assertNotIn("motor_cc.mestre", arquivo.read_text(encoding="utf-8"), arquivo.name)
        self.assertNotIn("cc_mestre", (RAIZ / "rotas" / "cc.py").read_text(encoding="utf-8"))
        import re

        css = (RAIZ / "static" / "css" / "cc" / "mestre.css").read_text(encoding="utf-8")
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)

        seletores_classe = set(re.findall(r"\.([a-zA-Z][\w-]*)\s*[{,:\s]", css))
        permitidos_herdados = {"btn-tema", "cc-topbar", "cc-logo", "cc-marca"}
        for classe in seletores_classe:
            if classe in permitidos_herdados:
                continue
            self.assertTrue(classe.startswith("ccm-"), f"Classe sem prefixo ccm-: .{classe}")


class TestCCMestreContrato(unittest.TestCase):
    """Passo 2 — contrato único de resultado dos geradores + renderizador único no JS."""

    def setUp(self) -> None:
        self.client = app.test_client()
        _autenticar_cliente(self.client)

    def _valido(self, **alteracoes):
        base = resultado_exemplo()
        base.update(alteracoes)
        return base

    def test_resultado_exemplo_segue_contrato_e_gera_texto_copiavel(self) -> None:
        r = resultado_exemplo()
        validar_resultado(r)
        self.assertEqual(r["versao_contrato"], VERSAO_CONTRATO)
        self.assertEqual(
            list(r.keys()),
            ["versao_contrato", "ferramenta", "titulo", "subtitulo", "blocos", "texto_copiavel", "parametros"],
        )
        self.assertEqual(
            r["texto_copiavel"].splitlines(),
            [
                "Haldor, o Moleiro (Desconfiado)",
                "Aparência: Mãos enfarinhadas, barba grisalha",
                "Trejeito: Fala baixo e olha para os lados",
                "Bolsos: 3 pc; Chave de ferro torta",
            ],
        )
        json.dumps(r)  # sempre serializável

    def test_bloco_normaliza_tipos_texto_e_lista(self) -> None:
        self.assertEqual(bloco(" Raça ", " Ano "), {"rotulo": "Raça", "valor": "Ano", "tipo": "texto"})
        self.assertEqual(
            bloco("Itens", ["Corda", "", " Tocha "]),
            {"rotulo": "Itens", "valor": ["Corda", "Tocha"], "tipo": "lista"},
        )
        self.assertEqual(bloco("Nível", 3)["valor"], "3")
        self.assertEqual(set(TIPOS_BLOCO), {"texto", "lista"})

    def test_criar_resultado_minimo_e_texto_copiavel_manual(self) -> None:
        r = criar_resultado("nomes", "Isolda")
        self.assertEqual((r["subtitulo"], r["blocos"], r["parametros"]), ("", [], {}))
        self.assertEqual(r["texto_copiavel"], "Isolda")
        r2 = criar_resultado("nomes", "Isolda", texto_copiavel="Isolda, filha de Bran")
        self.assertEqual(r2["texto_copiavel"], "Isolda, filha de Bran")
        self.assertEqual(gerar_texto_copiavel("A", "", [{"rotulo": "X", "valor": ""}]), "A")

    def test_validar_rejeita_resultados_fora_do_contrato(self) -> None:
        bloco_ok = {"rotulo": "R", "valor": "v", "tipo": "texto"}
        invalidos = {
            "nao_dict": [],
            "versao": self._valido(versao_contrato=2),
            "ferramenta_vazia": self._valido(ferramenta=""),
            "ferramenta_fora_registro": self._valido(ferramenta="inexistente"),
            "titulo_vazio": self._valido(titulo="  "),
            "titulo_nao_texto": self._valido(titulo=5),
            "copiavel_vazio": self._valido(texto_copiavel=""),
            "blocos_nao_lista": self._valido(blocos={}),
            "bloco_sem_tipo": self._valido(blocos=[{"rotulo": "R", "valor": "v"}]),
            "bloco_tipo_invalido": self._valido(blocos=[{**bloco_ok, "tipo": "html"}]),
            "bloco_rotulo_vazio": self._valido(blocos=[{**bloco_ok, "rotulo": ""}]),
            "bloco_texto_com_lista": self._valido(blocos=[{**bloco_ok, "valor": ["a"]}]),
            "bloco_lista_com_texto": self._valido(blocos=[{**bloco_ok, "tipo": "lista"}]),
            "parametros_nao_dict": self._valido(parametros=[]),
            "parametro_aninhado": self._valido(parametros={"x": {"y": 1}}),
        }
        faltando = resultado_exemplo()
        del faltando["parametros"]
        invalidos["campo_ausente"] = faltando
        invalidos["campo_extra"] = self._valido(html="<b>x</b>")
        for nome, r in invalidos.items():
            with self.subTest(caso=nome):
                with self.assertRaises(ContratoInvalido):
                    validar_resultado(r)
        validar_resultado(self._valido(ferramenta="inexistente"), verificar_registro=False)

    def test_todas_as_ferramentas_registradas_aceitam_o_contrato(self) -> None:
        for f in carregar_registro_ferramentas()["ferramentas"]:
            with self.subTest(ferramenta=f["id"]):
                validar_resultado(criar_resultado(f["id"], f["titulo"]))

    def test_montar_resposta_envelope_padrao(self) -> None:
        resp = montar_resposta("npcs_civis", [resultado_exemplo(), resultado_exemplo()])
        self.assertEqual(resp["versao_contrato"], VERSAO_CONTRATO)
        self.assertEqual(resp["ferramenta"], "npcs_civis")
        self.assertEqual(len(resp["resultados"]), 2)
        with self.assertRaises(ContratoInvalido):
            montar_resposta("npcs_civis", [])
        with self.assertRaises(ContratoInvalido):
            montar_resposta("nomes", [resultado_exemplo()])  # ferramenta trocada
        with self.assertRaises(ContratoInvalido):
            montar_resposta("nomes", [criar_resultado("nomes", "X")] * 51)

    def test_responder_resultados_traduz_erros_em_http(self) -> None:
        from rotas.cc_mestre import responder_resultados

        def gerador_invalido():
            raise ValueError("Gênero inválido.")

        with app.test_request_context():
            ok, status_ok = responder_resultados("nomes", lambda: [criar_resultado("nomes", "Bran")])
            self.assertEqual(status_ok, 200)
            self.assertEqual(ok.get_json()["resultados"][0]["titulo"], "Bran")

            erro, status_erro = responder_resultados("nomes", gerador_invalido)
            self.assertEqual((status_erro, erro.get_json()), (400, {"erro": "Gênero inválido."}))

            quebrado, status_quebrado = responder_resultados("nomes", lambda: [{"titulo": "x"}])
            self.assertEqual(status_quebrado, 500)
            self.assertIn("contrato", quebrado.get_json()["erro"])

    def test_api_contrato_publica_versao_tipos_e_exemplo_valido(self) -> None:
        resp = self.client.get("/api/cc/mestre/contrato")
        self.assertEqual(resp.status_code, 200)
        dados = resp.get_json()
        self.assertEqual(dados["versao_contrato"], VERSAO_CONTRATO)
        self.assertEqual(dados["tipos_bloco"], list(TIPOS_BLOCO))
        self.assertEqual(len(dados["exemplo"]["resultados"]), 1)
        validar_resultado(dados["exemplo"]["resultados"][0])

    def test_renderizador_unico_no_js_carregado_e_seguro(self) -> None:
        html = self.client.get("/cc/mestre").get_data(as_text=True)
        pos_app = html.index("js/cc/mestre/app.js")
        pos_resultado = html.index("js/cc/mestre/resultado.js")
        self.assertLess(pos_app, pos_resultado, "resultado.js deve carregar depois de app.js")

        app_js = (RAIZ / "static" / "js" / "cc" / "mestre" / "app.js").read_text(encoding="utf-8")
        self.assertIn('definir("VERSAO_CONTRATO", 1)', app_js)
        self.assertIn("/api/cc/mestre/", app_js)

        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "resultado.js").read_text(encoding="utf-8")
        self.assertIn('definirModulo("resultado"', js)
        for funcao in ("renderizar", "normalizar", "textoCopiavel", "copiar", "executar"):
            self.assertIn(f"function {funcao}(", js)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
            self.assertNotIn(proibido, js, f"renderizador não pode usar {proibido}")
        self.assertEqual(VERSAO_CONTRATO, 1)


class TestCCMestreNavegacao(unittest.TestCase):
    """Passo 3 — navegação focada por hash (#<id>) com ← Voltar e suporte ao Voltar do celular."""

    def setUp(self) -> None:
        self.client = app.test_client()

    def test_template_carrega_navegacao_apos_resultado_e_marca_inicio(self) -> None:
        html = self.client.get("/cc/mestre").get_data(as_text=True)
        self.assertIn('id="ccm-tela-inicio"', html)
        self.assertIn('data-ccm-tela="inicio"', html)
        self.assertLess(
            html.index("js/cc/mestre/resultado.js"),
            html.index("js/cc/mestre/navegacao.js"),
            "navegacao.js deve carregar depois de resultado.js",
        )

    def test_template_renderiza_tela_focada_e_card_clicavel_para_ferramenta_ativa(self) -> None:
        from unittest.mock import patch

        secoes_fake = [
            {
                "id": "improvisacao",
                "titulo": "Improvisação",
                "ferramentas": [
                    {
                        "id": "nomes",
                        "secao": "improvisacao",
                        "ordem": 1,
                        "titulo": "Gerador de Nomes",
                        "subtitulo": "Por raça e gênero",
                        "status": "ativo",
                    },
                    {
                        "id": "npcs_civis",
                        "secao": "improvisacao",
                        "ordem": 2,
                        "titulo": "NPCs Civis",
                        "subtitulo": "Gente do cotidiano",
                        "status": "em_breve",
                    },
                ],
            }
        ]
        with patch("rotas.cc_mestre.listar_secoes_com_ferramentas", return_value=secoes_fake):
            html = self.client.get("/cc/mestre").get_data(as_text=True)

        self.assertIn('<a href="#nomes" class="ccm-card" data-ccm-ferramenta="nomes">', html)
        self.assertIn('id="ccm-tela-nomes"', html)
        self.assertIn('data-ccm-tela="nomes"', html)
        self.assertIn("data-ccm-voltar", html)
        self.assertIn('data-ccm-corpo="nomes"', html)
        self.assertNotIn('id="ccm-tela-npcs_civis"', html)

    def test_navegacao_js_expoe_api_segura_e_css_oculta_telas_hidden(self) -> None:
        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "navegacao.js").read_text(encoding="utf-8")
        self.assertIn('definirModulo("navegacao"', js)
        for termo in ("hashchange", "history.back", "lerHash", "mostrarTela", "irPara", "voltar"):
            self.assertIn(termo, js)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
            self.assertNotIn(proibido, js, f"navegacao.js não pode usar {proibido}")

        css = (RAIZ / "static" / "css" / "cc" / "mestre.css").read_text(encoding="utf-8")
        self.assertIn(".ccm-tela[hidden]", css)
        self.assertIn(".ccm-tela-cab", css)
        self.assertIn(".ccm-btn-voltar", css)

    def test_navegacao_aguarda_pin_liberado_antes_de_montar_e_focar(self) -> None:
        import shutil
        import subprocess

        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js não disponível no ambiente.")

        js_dir = str((RAIZ / "static" / "js" / "cc" / "mestre").resolve())
        script = r"""
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const jsDir = process.argv[1];
const listeners = {};
let aberturas = 0;
let focos = 0;
const mainEl = { hidden: true };
const corpoEl = { tagName: "DIV" };
const botaoVoltar = { focus() { focos += 1; } };
const telas = ["inicio", "nomes"].map((id) => ({
  dataset: { ccmTela: id },
  hidden: id !== "inicio",
  classList: { toggle() {} },
  querySelector(sel) {
    if (sel === "[data-ccm-corpo]") return corpoEl;
    if (sel === "[data-ccm-voltar]") return botaoVoltar;
    return null;
  },
}));
const sandbox = {
  window: {
    location: { hash: "#nomes", pathname: "/cc/mestre", search: "" },
    history: { replaceState() {}, back() {} },
    addEventListener(ev, fn) { (listeners[ev] = listeners[ev] || []).push(fn); },
    scrollTo() {},
  },
  document: {
    readyState: "complete",
    querySelectorAll: () => telas,
    getElementById: (id) => (id === "ccm-main" ? mainEl : null),
    addEventListener() {},
  },
  console,
};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(path.join(jsDir, "app.js"), "utf8"), sandbox, { filename: "app.js" });
sandbox.window.CCMestre.registrarFerramenta("nomes", { aoAbrir() { aberturas += 1; } });
vm.runInContext(fs.readFileSync(path.join(jsDir, "navegacao.js"), "utf8"), sandbox, { filename: "navegacao.js" });
const antes = { aberturas, focos, atual: sandbox.window.CCMestre.navegacao.obterTelaAtual() };
mainEl.hidden = false;
(listeners["ccm:pin-liberado"] || []).forEach((fn) => fn());
const depois = { aberturas, focos, atual: sandbox.window.CCMestre.navegacao.obterTelaAtual() };
process.stdout.write(JSON.stringify({ antes, depois }));
"""
        proc = subprocess.run(
            [node, "-e", script, js_dir],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=f"Erro no Node: {proc.stderr}")
        res = json.loads(proc.stdout)
        self.assertEqual(res["antes"], {"aberturas": 0, "focos": 0, "atual": "inicio"})
        self.assertEqual(res["depois"], {"aberturas": 1, "focos": 1, "atual": "nomes"})


class TestCCMestreArmazenamento(unittest.TestCase):
    """Passo 4 — localStorage versionado (cc_mestre_v1) e integração padrão com ☆ Salvar."""

    def setUp(self) -> None:
        self.client = app.test_client()

    def test_template_carrega_armazenamento_entre_resultado_e_navegacao(self) -> None:
        html = self.client.get("/cc/mestre").get_data(as_text=True)
        pos_resultado = html.index("js/cc/mestre/resultado.js")
        pos_armazenamento = html.index("js/cc/mestre/armazenamento.js")
        pos_navegacao = html.index("js/cc/mestre/navegacao.js")
        self.assertLess(pos_resultado, pos_armazenamento)
        self.assertLess(pos_armazenamento, pos_navegacao)

    def test_armazenamento_js_expoe_api_versionada_e_segura(self) -> None:
        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "armazenamento.js").read_text(encoding="utf-8")
        self.assertIn('definirModulo("armazenamento"', js)
        self.assertIn("VERSAO_STORAGE", js)
        for funcao in (
            "disponivel",
            "listarSalvos",
            "salvar",
            "removerSalvo",
            "limparSalvos",
            "lerEstado",
            "gravarEstado",
            "limparEstado",
            "exportar",
            "limparTudo",
        ):
            self.assertIn(f"function {funcao}(", js)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(proibido, js, f"armazenamento.js não pode usar {proibido}")

    def test_resultado_integra_armazenamento_por_padrao(self) -> None:
        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "resultado.js").read_text(encoding="utf-8")
        self.assertIn("CCMestre.armazenamento", js)
        self.assertIn("opcoes.aoSalvar === false", js)


class TestCCMestreNomes(unittest.TestCase):
    """Gerador rápido de nomes (Masculino, Feminino e Alcunha) sem filtro de raça/etnia."""

    RACAS_ESPERADAS = {"humano", "anao", "elfo", "gnomo", "halfling", "meio_elfo", "meio_orc"}

    def setUp(self) -> None:
        self.client = app.test_client()
        _autenticar_cliente(self.client)

    def test_dados_nomes_sem_sobrenomes_e_alcunhas_ampliadas(self) -> None:
        dados = carregar_dados_nomes()
        self.assertEqual(dados["versao"], 1)
        self.assertEqual(set(dados["racas"].keys()), self.RACAS_ESPERADAS)
        for rid, info in dados["racas"].items():
            with self.subTest(raca=rid):
                self.assertTrue(info["rotulo"].strip())
                self.assertNotIn("sobrenomes", info)
                self.assertGreaterEqual(len(info["masculino"]), 16)
                self.assertGreaterEqual(len(info["feminino"]), 16)
        self.assertEqual(list(dados["alcunhas"].keys()), ["neutro"])
        self.assertGreaterEqual(len(dados["alcunhas"]["neutro"]), 150)

    def test_gerar_nomes_deterministico_e_no_contrato(self) -> None:
        import random

        lote1 = gerar_nomes(tipo="masculino", quantidade=5, rng=random.Random(42))
        lote2 = gerar_nomes(tipo="masculino", quantidade=5, rng=random.Random(42))
        self.assertEqual(lote1, lote2)
        self.assertEqual(len(lote1), 5)
        titulos = [r["titulo"] for r in lote1]
        self.assertEqual(len(titulos), len(set(titulos)))
        for r in lote1:
            validar_resultado(r)
            self.assertEqual(r["ferramenta"], "nomes")
            self.assertEqual(r["subtitulo"], "Masculino")
            self.assertEqual(r["parametros"], {"tipo": "masculino", "quantidade": 5})
            blocos_map = {b["rotulo"]: b["valor"] for b in r["blocos"]}
            self.assertIn("Nome", blocos_map)
            self.assertIn("Sobrenome", blocos_map)
            self.assertNotEqual(blocos_map["Nome"].casefold(), blocos_map["Sobrenome"].casefold())

        lote_alc = gerar_nomes(tipo="alcunha", quantidade=5, rng=random.Random(7))
        self.assertEqual(len(lote_alc), 5)
        for r in lote_alc:
            validar_resultado(r)
            self.assertEqual(r["subtitulo"], "Alcunha")
            self.assertEqual(r["parametros"], {"tipo": "alcunha", "quantidade": 5})
            self.assertEqual([b["rotulo"] for b in r["blocos"]], ["Alcunha"])

    def test_gerar_nomes_rejeita_parametros_invalidos(self) -> None:
        self.assertEqual(set(TIPOS_GERACAO_NOMES), {"masculino", "feminino", "alcunha"})
        self.assertEqual(LIMITE_QUANTIDADE, 20)
        casos = [
            {"tipo": "dragao"},
            {"tipo": "raca"},
            {"quantidade": 0},
            {"quantidade": 21},
            {"quantidade": True},
            {"quantidade": "3"},
        ]
        for kwargs in casos:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    gerar_nomes(**kwargs)

    def test_api_get_nomes_opcoes(self) -> None:
        resp = self.client.get("/api/cc/mestre/nomes/opcoes")
        self.assertEqual(resp.status_code, 200)
        dados = resp.get_json()
        self.assertEqual(dados, opcoes_nomes())
        self.assertEqual([t["id"] for t in dados["tipos"]], ["masculino", "feminino", "alcunha"])
        self.assertEqual(dados["quantidades"], [1, 3, 5])

    def test_api_post_nomes_ponta_a_ponta(self) -> None:
        r_padrao = self.client.post("/api/cc/mestre/nomes", json={})
        self.assertEqual(r_padrao.status_code, 200)
        d_padrao = r_padrao.get_json()
        self.assertEqual(d_padrao["versao_contrato"], VERSAO_CONTRATO)
        self.assertEqual(d_padrao["ferramenta"], "nomes")
        self.assertEqual(len(d_padrao["resultados"]), 1)
        validar_resultado(d_padrao["resultados"][0])

        for tipo, rotulo in (("masculino", "Masculino"), ("feminino", "Feminino"), ("alcunha", "Alcunha")):
            with self.subTest(tipo=tipo):
                r_lote = self.client.post(
                    "/api/cc/mestre/nomes",
                    json={"tipo": tipo, "quantidade": 3},
                )
                self.assertEqual(r_lote.status_code, 200)
                resultados = r_lote.get_json()["resultados"]
                self.assertEqual(len(resultados), 3)
                for item in resultados:
                    validar_resultado(item)
                    self.assertEqual(item["subtitulo"], rotulo)

        for invalido in (
            {"tipo": "invalido"},
            {"quantidade": 0},
            {"quantidade": 99},
            {"quantidade": "abc"},
            {"quantidade": True},
        ):
            with self.subTest(payload=invalido):
                resp = self.client.post("/api/cc/mestre/nomes", json=invalido)
                self.assertEqual(resp.status_code, 400)
                self.assertIn("erro", resp.get_json())

        r_lista = self.client.post("/api/cc/mestre/nomes", json=["nao-dict"])
        self.assertEqual(r_lista.status_code, 400)

    def test_nomes_ativo_no_html_e_js_seguro(self) -> None:
        html = self.client.get("/cc/mestre").get_data(as_text=True)
        self.assertIn('<a href="#nomes" class="ccm-card" data-ccm-ferramenta="nomes">', html)
        self.assertIn('id="ccm-tela-nomes"', html)
        self.assertLess(html.index("js/cc/mestre/navegacao.js"), html.index("js/cc/mestre/nomes.js"))

        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "nomes.js").read_text(encoding="utf-8")
        self.assertIn('CCMestre.registrarFerramenta(ID', js)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(proibido, js, f"nomes.js não pode usar {proibido}")


class TestCCMestreIntegracaoFundacao(unittest.TestCase):
    """Testes ampliados da fundação (consistência registro ↔ template ↔ JS ↔ CSS mobile-first)."""

    def setUp(self) -> None:
        self.client = app.test_client()
        _autenticar_cliente(self.client)

    def test_toda_ferramenta_ativa_tem_tela_e_script_no_template(self) -> None:
        html = self.client.get("/cc/mestre").get_data(as_text=True)
        ativas = [
            f for f in carregar_registro_ferramentas()["ferramentas"] if f.get("status") == "ativo"
        ]
        self.assertGreaterEqual(len(ativas), 1)
        for f in ativas:
            fid = f["id"]
            with self.subTest(ferramenta=fid):
                self.assertIn(f'<a href="#{fid}" class="ccm-card" data-ccm-ferramenta="{fid}">', html)
                self.assertIn(f'id="ccm-tela-{fid}"', html)
                self.assertIn(f'data-ccm-corpo="{fid}"', html)
                self.assertIn(f"js/cc/mestre/{fid}.js", html)
                self.assertTrue((RAIZ / "static" / "js" / "cc" / "mestre" / f"{fid}.js").exists())

    def test_controles_mobile_first_em_mestre_css(self) -> None:
        css = (RAIZ / "static" / "css" / "cc" / "mestre.css").read_text(encoding="utf-8")
        self.assertIn(".ccm-select", css)
        self.assertIn("font-size: 16px;", css)
        self.assertIn("min-height: 44px;", css)


class TestCCMestreNpcsCivis(unittest.TestCase):
    """Gerador de NPCs Civis (#npcs_civis) + consulta das tabelas oficiais."""

    def setUp(self) -> None:
        self.client = app.test_client()
        _autenticar_cliente(self.client)

    def test_dados_e_catalogo_npcs_civis_completos(self) -> None:
        dados = carregar_dados_npcs_civis()
        self.assertEqual(dados["versao"], 1)
        self.assertEqual(len(dados["profissoes"]["itens"]), 134)
        for chave in ("caracteristicas_fisicas", "personalidades"):
            total = sum(len(v) for v in dados[chave]["colunas"].values())
            self.assertEqual(total, 76)

        cat = catalogo_npcs_civis()
        self.assertEqual([g["id"] for g in cat["generos"]], ["aleatorio", "masculino", "feminino"])
        self.assertEqual(cat["quantidades"], [1, 3, 5])
        self.assertEqual(len(cat["profissoes"]["itens"]), 134)

    def test_gerar_npcs_civis_deterministico_profissao_alcunha_e_contrato(self) -> None:
        import random

        lote1 = gerar_npcs_civis(genero="masculino", quantidade=3, rng=random.Random(7))
        lote2 = gerar_npcs_civis(genero="masculino", quantidade=3, rng=random.Random(7))
        self.assertEqual(lote1, lote2)
        self.assertEqual(len(lote1), 3)
        for item in lote1:
            validar_resultado(item)
            self.assertEqual(item["ferramenta"], "npcs_civis")
            rotulos = [b["rotulo"] for b in item["blocos"]]
            self.assertEqual(
                rotulos,
                ["Profissão", "Classe", "Aparência", "Personalidade", "Quer ou esconde", "Nos bolsos"],
            )

        npc_fixo = gerar_npcs_civis(
            genero="feminino",
            quantidade=1,
            profissao="Boticário",
            incluir_alcunha=True,
            rng=random.Random(99),
        )[0]
        validar_resultado(npc_fixo)
        self.assertTrue(npc_fixo["subtitulo"].startswith("Boticário"))
        self.assertGreaterEqual(len(npc_fixo["titulo"].split()), 3)

    def test_classes_de_trabalho_cobrem_todas_as_profissoes(self) -> None:
        profissoes = catalogo_npcs_civis()["profissoes"]
        ids = [c["id"] for c in profissoes["classes_trabalho"]]
        self.assertEqual(
            ids,
            ["miseravel", "bracal", "oficio_simples", "artesao", "especialista", "elite", "por_servico"],
        )
        usadas = [item["classe"] for item in profissoes["itens"]]
        self.assertEqual([usadas.count(i) for i in ids], [1, 14, 38, 53, 21, 5, 2])

        for profissao, esperado in (
            ("Mendigo", "Miserável (diária: 1–5 pc)"),
            ("Ferreiro", "Artesão (diária: 1–2 po)"),
            ("Espião", "Por serviço (10–200 po)"),
            ("Assassino", "Por serviço (50–500 po)"),
        ):
            with self.subTest(profissao=profissao):
                npc = gerar_npcs_civis(profissao=profissao)[0]
                blocos = {b["rotulo"]: b["valor"] for b in npc["blocos"]}
                self.assertEqual(blocos["Classe"], esperado)
                self.assertIn(f"Classe: {esperado}", npc["texto_copiavel"])

    def test_filtro_por_classe_de_trabalhador(self) -> None:
        profissoes = catalogo_npcs_civis()["profissoes"]
        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "npcs_civis.js").read_text(encoding="utf-8")
        for classe in profissoes["classes_trabalho"]:
            with self.subTest(classe=classe["id"]):
                self.assertIn(f'{{ id: "{classe["id"]}", rotulo: "{classe["nome"]}" }}', js)
                resp = self.client.post(
                    "/api/cc/mestre/npcs_civis", json={"classe": classe["id"], "quantidade": 20}
                )
                self.assertEqual(resp.status_code, 200)
                for npc in resp.get_json()["resultados"]:
                    blocos = {b["rotulo"]: b["valor"] for b in npc["blocos"]}
                    self.assertTrue(blocos["Classe"].startswith(f"{classe['nome']} ("))
                    self.assertEqual(npc["parametros"]["classe"], classe["id"])

        # Profissão fixa prevalece sobre a classe.
        npc = gerar_npcs_civis(profissao="Ferreiro", classe="elite")[0]
        self.assertTrue(npc["subtitulo"].startswith("Ferreiro"))
        self.assertEqual(npc["parametros"]["classe"], "aleatorio")

    def test_frequencia_das_classes_segue_os_pesos(self) -> None:
        import random
        from collections import Counter

        from motor.motor_cc.mestre.npcs_civis import _sortear_profissao

        profissoes = catalogo_npcs_civis()["profissoes"]
        classes = {c["id"]: c for c in profissoes["classes_trabalho"]}
        self.assertEqual([c["peso"] for c in classes.values()], [5, 35, 30, 20, 7, 2, 1])

        rng = random.Random(148)
        contagem = Counter(
            _sortear_profissao(profissoes["itens"], classes, "aleatorio", rng)["classe"]
            for _ in range(10_000)
        )
        for cid, classe in classes.items():
            with self.subTest(classe=cid):
                self.assertGreater(contagem[cid], 0)
                self.assertAlmostEqual(contagem[cid] / 100, classe["peso"], delta=2)

    def test_gancho_e_bolsos_por_classe_nos_npcs_civis(self) -> None:
        import random
        import re

        dados = carregar_dados_npcs_civis()
        cat = catalogo_npcs_civis()
        for chave in ("ganchos", "objetos_bolso"):
            itens = dados[chave]
            self.assertEqual(len(itens), 40)
            self.assertEqual(len({i.casefold() for i in itens}), 40)
            self.assertEqual(cat[chave], itens)

        self.assertIn("Deve dinheiro ao taberneiro", dados["ganchos"])
        self.assertIn("Viu algo no moinho e tem medo de contar", dados["ganchos"])

        classes = dados["profissoes"]["classes_trabalho"]
        regras_moedas = {
            "miseravel": {"pc"},
            "bracal": {"pp", "pc"},
            "oficio_simples": {"pp", "pc"},
            "artesao": {"po", "pp"},
            "especialista": {"po", "pp"},
            "elite": {"po", "pp"},
            "por_servico": {"po", "pp"},
        }
        ganchos_set = set(dados["ganchos"])
        objetos_set = set(dados["objetos_bolso"])

        for classe in classes:
            cid = classe["id"]
            self.assertTrue(classe.get("bolso_moedas"), f"Classe {cid} sem bolso_moedas")
            with self.subTest(classe=cid):
                lote = gerar_npcs_civis(classe=cid, quantidade=10, rng=random.Random(42))
                for npc in lote:
                    validar_resultado(npc)
                    blocos = {b["rotulo"]: b["valor"] for b in npc["blocos"]}
                    self.assertIn(blocos["Quer ou esconde"], ganchos_set)
                    self.assertIn(f"Quer ou esconde: {blocos['Quer ou esconde']}", npc["texto_copiavel"])
                    self.assertIn(f"Nos bolsos: {blocos['Nos bolsos']}", npc["texto_copiavel"])

                    moedas_txt, objeto_txt = blocos["Nos bolsos"].split("; ", 1)
                    self.assertIn(objeto_txt, objetos_set)
                    if moedas_txt == "Nenhuma moeda":
                        self.assertEqual(cid, "miseravel")
                    else:
                        encontradas = re.findall(r"\b(\d+)\s+(po|pp|pc)\b", moedas_txt)
                        self.assertTrue(encontradas, f"Formato de moedas inesperado: {moedas_txt!r}")
                        for qtd_str, moeda in encontradas:
                            self.assertGreater(int(qtd_str), 0)
                            self.assertIn(moeda, regras_moedas[cid])

    def test_api_catalogo_e_post_npcs_civis(self) -> None:
        r_cat = self.client.get("/api/cc/mestre/npcs_civis/catalogo")
        self.assertEqual(r_cat.status_code, 200)
        self.assertEqual(len(r_cat.get_json()["profissoes"]["itens"]), 134)

        r_ok = self.client.post(
            "/api/cc/mestre/npcs_civis",
            json={"genero": "aleatorio", "quantidade": 3, "incluir_alcunha": True},
        )
        self.assertEqual(r_ok.status_code, 200)
        corpo = r_ok.get_json()
        self.assertEqual(corpo["ferramenta"], "npcs_civis")
        self.assertEqual(len(corpo["resultados"]), 3)
        for r in corpo["resultados"]:
            validar_resultado(r)

        for invalido in (
            {"genero": "outro"},
            {"profissao": "Profissao Inexistente"},
            {"classe": "nobreza"},
            {"quantidade": 0},
            {"quantidade": 99},
            {"incluir_alcunha": "sim"},
        ):
            with self.subTest(payload=invalido):
                resp = self.client.post("/api/cc/mestre/npcs_civis", json=invalido)
                self.assertEqual(resp.status_code, 400)
                self.assertIn("erro", resp.get_json())

    def test_npcs_civis_ativo_no_html_e_js_seguro(self) -> None:
        html = self.client.get("/cc/mestre").get_data(as_text=True)
        self.assertIn('<a href="#npcs_civis" class="ccm-card" data-ccm-ferramenta="npcs_civis">', html)
        self.assertIn('id="ccm-tela-npcs_civis"', html)
        self.assertIn("js/cc/mestre/npcs_civis.js", html)

        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "npcs_civis.js").read_text(encoding="utf-8")
        self.assertIn("CCMestre.registrarFerramenta(ID", js)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(proibido, js, f"npcs_civis.js não pode usar {proibido}")

    def test_botao_reacao_inicial_em_npcs_civis(self) -> None:
        js_npc = (RAIZ / "static" / "js" / "cc" / "mestre" / "npcs_civis.js").read_text(encoding="utf-8")
        self.assertIn("acoesExtras", js_npc)
        self.assertIn('CCMestre.gerar("oraculo", { modo: "reacao", modificador: 0 })', js_npc)
        self.assertIn('helpers.definirBloco("Reação inicial"', js_npc)
        self.assertIn("ccm-btn--reacao", js_npc)

        js_res = (RAIZ / "static" / "js" / "cc" / "mestre" / "resultado.js").read_text(encoding="utf-8")
        self.assertIn("acoesExtras", js_res)
        self.assertIn("definirBloco", js_res)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(proibido, js_res, f"resultado.js não pode usar {proibido}")

        css = (RAIZ / "static" / "css" / "cc" / "mestre.css").read_text(encoding="utf-8")
        self.assertIn(".ccm-btn--reacao", css)

        resp = self.client.post(
            "/api/cc/mestre/oraculo", json={"modo": "reacao", "modificador": 0}
        )
        self.assertEqual(resp.status_code, 200)
        reacao = resp.get_json()["resultados"][0]
        validar_resultado(reacao)
        self.assertTrue(reacao["titulo"])
        rotulos = [b["rotulo"] for b in reacao["blocos"]]
        self.assertIn("Rolagem", rotulos)
        self.assertIn("Orientação de Mesa", rotulos)


class TestCCMestrePin(unittest.TestCase):
    """Bloqueio por PIN de 4 dígitos para acesso ao Escudo do Mestre (/cc/mestre)."""

    def setUp(self) -> None:
        self.client = app.test_client()

    def test_api_pin_valida_correto_incorreto_e_invalido(self) -> None:
        r_ok = self.client.post("/api/cc/mestre/pin", json={"pin": "0009"})
        self.assertEqual(r_ok.status_code, 200)
        self.assertEqual(r_ok.get_json(), {"autorizado": True})

        r_err = self.client.post("/api/cc/mestre/pin", json={"pin": "1234"})
        self.assertEqual(r_err.status_code, 403)
        d_err = r_err.get_json()
        self.assertFalse(d_err["autorizado"])
        self.assertIn("erro", d_err)

        for invalido in ({"pin": "12"}, {"pin": "abcd"}, {"pin": "00099"}, {}):
            with self.subTest(payload=invalido):
                resp = self.client.post("/api/cc/mestre/pin", json=invalido)
                self.assertEqual(resp.status_code, 400)
                self.assertIn("erro", resp.get_json())

        self.assertEqual(self.client.post("/api/cc/mestre/pin", json=["lista"]).status_code, 400)

    def test_tela_pin_no_html_sem_expor_codigo_e_js_seguro(self) -> None:
        html = self.client.get("/cc/mestre").get_data(as_text=True)
        self.assertIn('id="ccm-pin-gate"', html)
        self.assertIn('id="ccm-pin-input"', html)
        self.assertIn("js/cc/mestre/pin.js", html)
        self.assertNotIn("0009", html)

        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "pin.js").read_text(encoding="utf-8")
        self.assertNotIn("0009", js)
        self.assertNotIn("sessionStorage", js)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(proibido, js, f"pin.js não pode usar {proibido}")

    def test_apis_mestre_exigem_sessao_pin(self) -> None:
        html_bloq = self.client.get("/cc/mestre").get_data(as_text=True)
        self.assertIn('id="ccm-main" hidden', html_bloq)
        self.assertIn('id="ccm-btn-trancar" class="btn-tema" hidden', html_bloq)

        self.assertEqual(self.client.get("/api/cc/mestre/pin/status").get_json(), {"autorizado": False})
        for metodo, url, body in (
            ("GET", "/api/cc/mestre/ferramentas", None),
            ("POST", "/api/cc/mestre/nomes", {"tipo": "masculino"}),
            ("GET", "/api/cc/mestre/masmorra/catalogo", None),
            ("POST", "/api/cc/mestre/oraculo", {"modo": "reacao"}),
        ):
            with self.subTest(bloqueado=url):
                resp = self.client.get(url) if metodo == "GET" else self.client.post(url, json=body)
                self.assertEqual(resp.status_code, 401)
                self.assertFalse(resp.get_json()["autorizado"])

        self.assertEqual(self.client.post("/api/cc/mestre/pin", json={"pin": "0009"}).status_code, 200)
        self.assertEqual(self.client.get("/api/cc/mestre/pin/status").get_json(), {"autorizado": True})

        html_lib = self.client.get("/cc/mestre").get_data(as_text=True)
        self.assertIn('id="ccm-pin-gate" class="ccm-pin-gate" aria-labelledby="ccm-pin-titulo" hidden', html_lib)
        self.assertNotIn('id="ccm-main" hidden', html_lib)
        self.assertIn('id="ccm-btn-trancar" class="btn-tema">🔒 Trancar</button>', html_lib)

        for metodo, url, body in (
            ("GET", "/api/cc/mestre/ferramentas", None),
            ("POST", "/api/cc/mestre/nomes", {"tipo": "masculino"}),
            ("GET", "/api/cc/mestre/masmorra/catalogo", None),
            ("POST", "/api/cc/mestre/oraculo", {"modo": "reacao"}),
        ):
            with self.subTest(liberado=url):
                resp = self.client.get(url) if metodo == "GET" else self.client.post(url, json=body)
                self.assertEqual(resp.status_code, 200)

        self.assertEqual(self.client.post("/api/cc/mestre/pin/sair").get_json(), {"autorizado": False})
        self.assertEqual(self.client.get("/api/cc/mestre/ferramentas").status_code, 401)

    def test_sessao_expirada_401_reabre_pin_no_node(self) -> None:
        import shutil
        import subprocess

        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js não disponível no ambiente.")

        js_dir = str((RAIZ / "static" / "js" / "cc" / "mestre").resolve())
        script = r"""
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const jsDir = process.argv[1];
const listeners = {};
const els = {
  "ccm-pin-gate": { hidden: true },
  "ccm-main": { hidden: false },
  "ccm-pin-form": { addEventListener() {} },
  "ccm-pin-input": { value: "", addEventListener() {}, focus() {} },
  "ccm-pin-erro": { textContent: "", hidden: true },
  "ccm-pin-entrar": { disabled: false },
  "ccm-btn-trancar": { hidden: false, disabled: false, addEventListener() {} },
};
const sandbox = {
  CustomEvent: class CustomEvent { constructor(type) { this.type = type; } },
  window: {
    addEventListener(ev, fn) { (listeners[ev] = listeners[ev] || []).push(fn); },
    dispatchEvent(ev) { (listeners[ev.type] || []).forEach((fn) => fn(ev)); return true; },
  },
  document: {
    readyState: "complete",
    getElementById: (id) => els[id] || null,
    addEventListener() {},
  },
  fetch: () => Promise.resolve({
    ok: false,
    status: 401,
    json: () => Promise.resolve({ erro: "Acesso restrito ao Mestre." }),
  }),
  console,
};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(path.join(jsDir, "app.js"), "utf8"), sandbox, { filename: "app.js" });
vm.runInContext(fs.readFileSync(path.join(jsDir, "pin.js"), "utf8"), sandbox, { filename: "pin.js" });
sandbox.window.CCMestre.gerar("nomes", { tipo: "masculino" })
  .then(() => { process.exit(1); })
  .catch(() => {
    process.stdout.write(JSON.stringify({
      gateHidden: els["ccm-pin-gate"].hidden,
      mainHidden: els["ccm-main"].hidden,
      trancarHidden: els["ccm-btn-trancar"].hidden,
      erroMsg: els["ccm-pin-erro"].textContent,
    }));
  });
"""
        proc = subprocess.run(
            [node, "-e", script, js_dir],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=f"Erro no Node: {proc.stderr}")
        res = json.loads(proc.stdout)
        self.assertFalse(res["gateHidden"])
        self.assertTrue(res["mainHidden"])
        self.assertTrue(res["trancarHidden"])
        self.assertIn("Sessão expirada", res["erroMsg"])


class TestCCMestreMasmorra(unittest.TestCase):
    """Gerador de Masmorra (#masmorra) com as 40 tabelas oficiais."""

    def setUp(self) -> None:
        self.client = app.test_client()
        _autenticar_cliente(self.client)

    def test_dados_e_catalogo_masmorra_completos(self) -> None:
        dados = carregar_dados_masmorra()
        self.assertEqual(dados["versao"], 1)

        cat = catalogo_masmorra()
        self.assertEqual([m["id"] for m in cat["modos"]], list(MODOS_MASMORRA))
        self.assertEqual([t["id"] for t in cat["temas"]], list(TEMAS_MASMORRA))
        self.assertEqual(len(cat["categorias"]), 5)
        total_tabelas = sum(len(c["tabelas"]) for c in cat["categorias"])
        self.assertEqual(total_tabelas, 40)

    def test_gerar_masmorra_todos_os_modos_deterministico_e_no_contrato(self) -> None:
        import random

        for modo in MODOS_MASMORRA:
            with self.subTest(modo=modo):
                lote1 = gerar_masmorra(modo=modo, tema="geral", quantidade=2, rng=random.Random(11))
                lote2 = gerar_masmorra(modo=modo, tema="geral", quantidade=2, rng=random.Random(11))
                self.assertEqual(lote1, lote2)
                self.assertEqual(len(lote1), 2)
                for item in lote1:
                    validar_resultado(item)
                    self.assertEqual(item["ferramenta"], "masmorra")

        for tema in ("templo_ou_santuario", "portal_planar", "covil"):
            with self.subTest(tema=tema):
                r = gerar_masmorra(modo="sala", tema=tema, incluir_detalhes=False, rng=random.Random(5))[0]
                validar_resultado(r)
                rotulos = [b["rotulo"] for b in r["blocos"]]
                self.assertNotIn("Ambiente", rotulos)
                self.assertNotIn("Mobília / Detalhe", rotulos)

    def test_api_catalogo_e_post_masmorra(self) -> None:
        r_cat = self.client.get("/api/cc/mestre/masmorra/catalogo")
        self.assertEqual(r_cat.status_code, 200)
        cat = r_cat.get_json()
        self.assertEqual(sum(len(c["tabelas"]) for c in cat["categorias"]), 40)

        r_ok = self.client.post(
            "/api/cc/mestre/masmorra",
            json={"modo": "sala", "tema": "tumba", "quantidade": 3, "incluir_detalhes": True},
        )
        self.assertEqual(r_ok.status_code, 200)
        corpo = r_ok.get_json()
        self.assertEqual(corpo["ferramenta"], "masmorra")
        self.assertEqual(len(corpo["resultados"]), 3)
        for item in corpo["resultados"]:
            validar_resultado(item)

        for invalido in (
            {"modo": "inexistente"},
            {"tema": "inexistente"},
            {"quantidade": 0},
            {"quantidade": 99},
            {"incluir_detalhes": "sim"},
        ):
            with self.subTest(payload=invalido):
                resp = self.client.post("/api/cc/mestre/masmorra", json=invalido)
                self.assertEqual(resp.status_code, 400)
                self.assertIn("erro", resp.get_json())

    def test_masmorra_ativa_no_html_e_js_seguro(self) -> None:
        html = self.client.get("/cc/mestre").get_data(as_text=True)
        self.assertIn('<a href="#masmorra" class="ccm-card" data-ccm-ferramenta="masmorra">', html)
        self.assertIn('id="ccm-tela-masmorra"', html)
        self.assertIn("js/cc/mestre/masmorra.js", html)

        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "masmorra.js").read_text(encoding="utf-8")
        self.assertIn("CCMestre.registrarFerramenta(ID", js)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(proibido, js, f"masmorra.js não pode usar {proibido}")


class TestCCMestreAmbientes(unittest.TestCase):
    """Gerador de Ambientes & Viagem (#ambientes)."""

    def setUp(self) -> None:
        self.client = app.test_client()
        _autenticar_cliente(self.client)

    def test_dados_e_catalogo_ambientes_completos(self) -> None:
        dados = carregar_dados_ambientes()
        self.assertEqual(dados["versao"], 1)
        self.assertEqual(len(dados["biomas"]), 8)
        self.assertEqual(len(dados["clima_e_cheiros"]["itens"]), 10)
        self.assertEqual(len(dados["viagem_por_hex"]["terrenos"]), 8)
        self.assertEqual(len(dados["viagem_por_hex"]["regras_rapidas"]), 3)
        self.assertEqual(len(dados["dano_de_queda"]["tabela"]), 10)
        self.assertEqual(len(dados["diagrama_subhex"]["subhex_7"]), 7)
        self.assertEqual(len(dados["diagrama_subhex"]["direcoes_1d6"]), 6)

        cat = catalogo_ambientes()
        self.assertEqual(len(cat["biomas_opcoes"]), 9)
        self.assertEqual(cat["quantidades"], [1, 3, 5])

    def test_gerar_ambientes_todos_biomas_deterministico_e_subhex(self) -> None:
        import random

        for bid in BIOMAS_AMBIENTE:
            with self.subTest(bioma=bid):
                lote1 = gerar_ambientes(bioma=bid, quantidade=2, rng=random.Random(21))
                lote2 = gerar_ambientes(bioma=bid, quantidade=2, rng=random.Random(21))
                self.assertEqual(lote1, lote2)
                for item in lote1:
                    validar_resultado(item)
                    self.assertEqual(item["ferramenta"], "ambientes")

        com_subhex = gerar_ambientes(bioma="floresta", incluir_subhex=True, rng=random.Random(3))[0]
        validar_resultado(com_subhex)
        rotulos = [b["rotulo"] for b in com_subhex["blocos"]]
        self.assertIn("Subhex / Direção", rotulos)
        self.assertIn("Viagem (Hex)", rotulos)

    def test_api_catalogo_e_post_ambientes(self) -> None:
        r_cat = self.client.get("/api/cc/mestre/ambientes/catalogo")
        self.assertEqual(r_cat.status_code, 200)
        self.assertEqual(len(r_cat.get_json()["biomas"]), 8)

        r_ok = self.client.post(
            "/api/cc/mestre/ambientes",
            json={"bioma": "pantano", "quantidade": 3, "incluir_subhex": True},
        )
        self.assertEqual(r_ok.status_code, 200)
        corpo = r_ok.get_json()
        self.assertEqual(corpo["ferramenta"], "ambientes")
        self.assertEqual(len(corpo["resultados"]), 3)
        for item in corpo["resultados"]:
            validar_resultado(item)

        for invalido in (
            {"bioma": "vulcao"},
            {"quantidade": 0},
            {"quantidade": 99},
            {"incluir_subhex": "sim"},
        ):
            with self.subTest(payload=invalido):
                resp = self.client.post("/api/cc/mestre/ambientes", json=invalido)
                self.assertEqual(resp.status_code, 400)
                self.assertIn("erro", resp.get_json())

    def test_ambientes_ativo_no_html_e_js_seguro(self) -> None:
        html = self.client.get("/cc/mestre").get_data(as_text=True)
        self.assertIn('<a href="#ambientes" class="ccm-card" data-ccm-ferramenta="ambientes">', html)
        self.assertIn('id="ccm-tela-ambientes"', html)
        self.assertIn("js/cc/mestre/ambientes.js", html)

        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "ambientes.js").read_text(encoding="utf-8")
        self.assertIn("CCMestre.registrarFerramenta(ID", js)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(proibido, js, f"ambientes.js não pode usar {proibido}")


class TestCCMestreLugares(unittest.TestCase):
    """Gerador de Estalagem (#lugares) com as tabelas de lugares.json."""

    def setUp(self) -> None:
        self.client = app.test_client()
        _autenticar_cliente(self.client)

    def test_dados_e_catalogo_lugares_completos(self) -> None:
        dados = carregar_dados_lugares()
        self.assertEqual(dados["versao"], 1)
        self.assertIn("estabelecimentos", dados)
        self.assertIn("categorias_planejadas", dados)
        tav = dados["estabelecimentos"]["estalagens"]
        self.assertEqual(tav["status"], "ativo")
        self.assertEqual(len(tav["prefixos"]), 4)
        self.assertEqual(len(tav["formatos"]["itens"]), 4)
        for chave in ("objetos", "qualidades_objeto", "personagens", "qualidades_personagem"):
            itens = tav["tabelas"][chave]
            self.assertEqual(len(itens), 120)
            self.assertEqual(len({i.casefold() for i in itens}), 120)

        cat = catalogo_lugares()
        self.assertEqual(cat["categoria_padrao"], "estalagens")
        self.assertTrue(any(c["id"] == "estalagens" for c in cat["categorias"]))
        self.assertEqual([t["id"] for t in cat["tipos_estabelecimento"]], list(TIPOS_ESTABELECIMENTO))
        self.assertEqual(len(cat["formatos_opcoes"]), 5)
        self.assertEqual(cat["quantidades"], [1, 3, 5])

    def test_gerar_lugares_todos_formatos_e_tipos_deterministico(self) -> None:
        import random

        for fmt in FORMATOS_ESTALAGEM:
            with self.subTest(formato=fmt):
                lote1 = gerar_lugares(tipo="estalagem", formato=fmt, quantidade=3, rng=random.Random(19))
                lote2 = gerar_lugares(tipo="estalagem", formato=fmt, quantidade=3, rng=random.Random(19))
                self.assertEqual(lote1, lote2)
                self.assertEqual(len(lote1), 3)
                for item in lote1:
                    validar_resultado(item)
                    self.assertEqual(item["ferramenta"], "lugares")
                    self.assertTrue(item["titulo"].startswith("Estalagem "))

        for tipo in TIPOS_ESTABELECIMENTO:
            with self.subTest(tipo=tipo):
                r = gerar_lugares(tipo=tipo, formato="2", rng=random.Random(3))[0]
                validar_resultado(r)
                self.assertIn(" e ", r["titulo"])

    def test_api_catalogo_e_post_lugares(self) -> None:
        r_cat = self.client.get("/api/cc/mestre/lugares/catalogo")
        self.assertEqual(r_cat.status_code, 200)
        self.assertEqual(len(r_cat.get_json()["tavernas"]["tabelas"]["objetos"]), 120)

        r_ok = self.client.post(
            "/api/cc/mestre/lugares",
            json={"categoria": "estalagens", "tipo": "taverna", "formato": "1", "quantidade": 3},
        )
        self.assertEqual(r_ok.status_code, 200)
        corpo = r_ok.get_json()
        self.assertEqual(corpo["ferramenta"], "lugares")
        self.assertEqual(len(corpo["resultados"]), 3)
        for item in corpo["resultados"]:
            validar_resultado(item)

        for invalido in (
            {"categoria": "inexistente"},
            {"tipo": "castelo"},
            {"formato": "9"},
            {"quantidade": 0},
            {"quantidade": 99},
        ):
            with self.subTest(payload=invalido):
                resp = self.client.post("/api/cc/mestre/lugares", json=invalido)
                self.assertEqual(resp.status_code, 400)
                self.assertIn("erro", resp.get_json())

    def test_lugares_ativo_no_html_e_js_seguro(self) -> None:
        html = self.client.get("/cc/mestre").get_data(as_text=True)
        self.assertIn('<a href="#lugares" class="ccm-card" data-ccm-ferramenta="lugares">', html)
        self.assertIn('id="ccm-tela-lugares"', html)
        self.assertIn("Gerador de Estalagem", html)
        self.assertIn("js/cc/mestre/lugares.js", html)

        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "lugares.js").read_text(encoding="utf-8")
        self.assertIn("CCMestre.registrarFerramenta(ID", js)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(proibido, js, f"lugares.js não pode usar {proibido}")


class TestCCMestreEscudo(unittest.TestCase):
    """Escudo do CK (#escudo): rolador d4–d100 e referência SIEGE."""

    def setUp(self) -> None:
        self.client = app.test_client()
        _autenticar_cliente(self.client)

    def test_referencia_escudo_completa(self) -> None:
        ref = referencia_escudo()
        self.assertEqual(ref["dados_validos"], list(DADOS_VALIDOS))
        self.assertEqual([m["id"] for m in ref["modos_rolagem"]], list(MODOS_ROLAGEM))
        testes = ref["sistema_siege"]["testes_de_atributo"]
        self.assertEqual(testes["base_desafio_primario"], 12)
        self.assertEqual(testes["base_desafio_secundario"], 18)
        self.assertTrue(ref["tabela_modificadores"])
        self.assertIn("penalidade_arma_nao_proficiente", ref["classes_introducao"])

    def test_rolar_dados_mestre_todos_dados_e_modos_deterministico(self) -> None:
        import random

        for lados in DADOS_VALIDOS:
            for modo in MODOS_ROLAGEM:
                with self.subTest(lados=lados, modo=modo):
                    r1 = rolar_dados_mestre(lados=lados, quantidade=1, modificador=2, modo=modo, rng=random.Random(13))
                    r2 = rolar_dados_mestre(lados=lados, quantidade=1, modificador=2, modo=modo, rng=random.Random(13))
                    self.assertEqual(r1, r2)
                    self.assertEqual(len(r1), 1)
                    validar_resultado(r1[0])
                    self.assertEqual(r1[0]["ferramenta"], "escudo")

        r_neg = rolar_dados_mestre(lados=6, quantidade=3, modificador=-2, modo="soma", rng=random.Random(4))[0]
        validar_resultado(r_neg)
        self.assertIn("- 2", r_neg["subtitulo"])

    def test_api_referencia_e_post_escudo(self) -> None:
        r_ref = self.client.get("/api/cc/mestre/escudo/referencia")
        self.assertEqual(r_ref.status_code, 200)
        self.assertEqual(r_ref.get_json()["dados_validos"], list(DADOS_VALIDOS))

        r_ok = self.client.post(
            "/api/cc/mestre/escudo",
            json={"lados": 20, "quantidade": 1, "modificador": 3, "modo": "vantagem"},
        )
        self.assertEqual(r_ok.status_code, 200)
        corpo = r_ok.get_json()
        self.assertEqual(corpo["ferramenta"], "escudo")
        self.assertEqual(len(corpo["resultados"]), 1)
        validar_resultado(corpo["resultados"][0])

        for invalido in (
            {"lados": 7},
            {"lados": True},
            {"quantidade": 0},
            {"quantidade": 99},
            {"modo": "outro"},
            {"modificador": "++5"},
            {"modificador": "+-2"},
            {"modificador": "+"},
        ):
            with self.subTest(payload=invalido):
                resp = self.client.post("/api/cc/mestre/escudo", json=invalido)
                self.assertEqual(resp.status_code, 400)
                erro = resp.get_json()["erro"]
                self.assertNotIn("invalid literal", erro)

    def test_escudo_ativo_no_html_e_js_seguro(self) -> None:
        html = self.client.get("/cc/mestre").get_data(as_text=True)
        self.assertIn('<a href="#escudo" class="ccm-card" data-ccm-ferramenta="escudo">', html)
        self.assertIn('id="ccm-tela-escudo"', html)
        self.assertIn("Rolador de Dados", html)
        self.assertIn("js/cc/mestre/escudo.js", html)

        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "escudo.js").read_text(encoding="utf-8")
        self.assertIn("CCMestre.registrarFerramenta(ID", js)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(proibido, js, f"escudo.js não pode usar {proibido}")


class TestCCMestreSalvos(unittest.TestCase):
    """Tela de Favoritos da Sessão e Notas (#salvos)."""

    def setUp(self) -> None:
        self.client = app.test_client()

    def test_salvos_ativo_no_html_e_js_seguro(self) -> None:
        html = self.client.get("/cc/mestre").get_data(as_text=True)
        self.assertIn('<a href="#salvos" class="ccm-card" data-ccm-ferramenta="salvos">', html)
        self.assertIn('id="ccm-tela-salvos"', html)
        self.assertIn("js/cc/mestre/salvos.js", html)

        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "salvos.js").read_text(encoding="utf-8")
        self.assertIn("CCMestre.registrarFerramenta(ID", js)
        for esperado in ("listarSalvos", "removerSalvo", "limparSalvos"):
            self.assertIn(esperado, js)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(proibido, js, f"salvos.js não pode usar {proibido}")


class TestCCMestreOraculo(unittest.TestCase):
    """Testes de Reação (1d10), Moral (2d6), Oráculo (1d20), Complicação e Cena Completa."""

    def setUp(self) -> None:
        self.client = app.test_client()
        _autenticar_cliente(self.client)

    def test_dados_oraculo_estrutura_e_faixas_contiguas(self) -> None:
        dados = carregar_dados_oraculo()
        reacao = dados["reacao_1d10"]
        cobertos_reacao: list[int] = []
        for faixa in reacao:
            cobertos_reacao.extend(range(int(faixa["min"]), int(faixa["max"]) + 1))
        self.assertEqual(cobertos_reacao, list(range(1, 11)))
        self.assertEqual([f["id"] for f in reacao], ["hostil", "inamistoso", "neutro_agradavel"])

        moral = dados["moral"]
        self.assertEqual(len(moral["perfis"]), 6)
        self.assertTrue(moral["gatilhos"])
        self.assertTrue(moral["falha_reacoes"])

        orac = dados["oraculo_sim_nao"]
        desfechos = set(orac["desfechos"].keys())
        probs = orac["probabilidades"]
        self.assertEqual([p["id"] for p in probs], list(PROBABILIDADES_ORACULO))
        for p in probs:
            cobertos: list[int] = []
            for f in p["faixas"]:
                self.assertIn(f["desfecho"], desfechos)
                cobertos.extend(range(int(f["min"]), int(f["max"]) + 1))
            self.assertEqual(cobertos, list(range(1, 21)), p["id"])

        self.assertGreaterEqual(len(dados["complicacoes"]), 20)
        self.assertGreaterEqual(len(dados["detalhes_curiosos"]), 20)

    def test_gerar_oraculo_todos_os_modos_deterministico_e_contrato(self) -> None:
        import random

        for modo in MODOS_ORACULO:
            with self.subTest(modo=modo):
                r1 = gerar_oraculo(
                    modo=modo,
                    modificador=1,
                    valor_moral=8,
                    probabilidade="provavel",
                    bioma="floresta",
                    rng=random.Random(42),
                )
                r2 = gerar_oraculo(
                    modo=modo,
                    modificador=1,
                    valor_moral=8,
                    probabilidade="provavel",
                    bioma="floresta",
                    rng=random.Random(42),
                )
                self.assertEqual(r1, r2)
                self.assertEqual(len(r1), 1)
                self.assertEqual(r1[0]["ferramenta"], "oraculo")
                validar_resultado(r1[0])

        # Reação 1d10: -5 puxa para Hostil (1-2), +5 puxa para Neutro / Agradável (6-10)
        res_mod_neg = gerar_oraculo(modo="reacao", modificador=-5, rng=random.Random(1))[0]
        self.assertIn(res_mod_neg["titulo"], ("Hostil", "Inamistoso"))
        self.assertIn("1d10", res_mod_neg["blocos"][0]["valor"])
        res_mod_pos = gerar_oraculo(modo="reacao", modificador=5, rng=random.Random(1))[0]
        self.assertEqual(res_mod_pos["titulo"], "Neutro / Agradável")

        # Moral 12 nunca quebra
        res_destemido = gerar_oraculo(modo="moral", valor_moral=12, rng=random.Random(1))[0]
        self.assertEqual(res_destemido["titulo"], "Mantém a Posição")
        self.assertIn("Destemido", res_destemido["blocos"][1]["valor"])

        # Cena completa combina os 5 blocos esperados
        res_cena = gerar_oraculo(modo="cena_completa", bioma="pantano", rng=random.Random(9))[0]
        rotulos = [b["rotulo"] for b in res_cena["blocos"]]
        self.assertEqual(
            rotulos,
            ["Ambiente", "Clima & Cheiro", "Encontro / NPC", "Reação Inicial (1d10)", "Detalhe Curioso"],
        )

    def test_api_catalogo_e_post_oraculo(self) -> None:
        r_cat = self.client.get("/api/cc/mestre/oraculo/catalogo")
        self.assertEqual(r_cat.status_code, 200)
        cat = r_cat.get_json()
        self.assertEqual(cat["modos"], list(MODOS_ORACULO))
        self.assertGreaterEqual(len(cat["biomas_opcoes"]), 9)

        payloads_ok = [
            {},
            {"modo": "reacao", "modificador": -2},
            {"modo": "moral", "valor_moral": 9},
            {"modo": "sim_nao", "probabilidade": "equilibrado"},
            {"modo": "complicacao"},
            {"modo": "cena_completa", "bioma": "montanha"},
        ]
        for payload in payloads_ok:
            with self.subTest(payload_ok=payload):
                resp = self.client.post("/api/cc/mestre/oraculo", json=payload)
                self.assertEqual(resp.status_code, 200)
                corpo = resp.get_json()
                self.assertEqual(corpo["ferramenta"], "oraculo")
                self.assertEqual(len(corpo["resultados"]), 1)
                validar_resultado(corpo["resultados"][0])

        for invalido in (
            {"modo": "invalido"},
            {"modo": "reacao", "modificador": 9},
            {"modo": "reacao", "modificador": True},
            {"modo": "moral", "valor_moral": 1},
            {"modo": "moral", "valor_moral": 13},
            {"modo": "sim_nao", "probabilidade": "talvez"},
            {"modo": "cena_completa", "bioma": "vulcao"},
            {"modo": "reacao", "modificador": "++5"},
            {"modo": "reacao", "modificador": "+-2"},
            {"modo": "reacao", "modificador": "+"},
        ):
            with self.subTest(payload_invalido=invalido):
                resp = self.client.post("/api/cc/mestre/oraculo", json=invalido)
                self.assertEqual(resp.status_code, 400)
                erro = resp.get_json()["erro"]
                self.assertNotIn("invalid literal", erro)

    def test_oraculo_ativo_no_html_e_js_seguro(self) -> None:
        html = self.client.get("/cc/mestre").get_data(as_text=True)
        self.assertIn('<a href="#oraculo" class="ccm-card" data-ccm-ferramenta="oraculo">', html)
        self.assertIn('id="ccm-tela-oraculo"', html)
        self.assertIn("Reação, Moral e Oráculo", html)
        self.assertIn("js/cc/mestre/oraculo.js", html)

        js = (RAIZ / "static" / "js" / "cc" / "mestre" / "oraculo.js").read_text(encoding="utf-8")
        self.assertIn("CCMestre.registrarFerramenta(ID", js)
        self.assertNotIn("ccm-oraculo-pergunta", js)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(proibido, js, f"oraculo.js não pode usar {proibido}")

    def test_todas_ferramentas_ativas_montam_dom_no_node(self) -> None:
        import shutil
        import subprocess

        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js não disponível no ambiente.")

        ativos = [
            str(f["id"])
            for f in carregar_registro_ferramentas()["ferramentas"]
            if f.get("status") == "ativo"
        ]
        self.assertIn("oraculo", ativos)

        js_dir = str((RAIZ / "static" / "js" / "cc" / "mestre").resolve())
        script = r"""
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const ativos = JSON.parse(process.argv[1]);
const jsDir = process.argv[2];

function makeEl(tag) {
  return {
    tagName: String(tag).toUpperCase(),
    className: "",
    id: "",
    textContent: "",
    value: "",
    hidden: false,
    dataset: {},
    children: [],
    attrs: {},
    listeners: {},
    classList: { toggle() {}, add() {}, remove() {} },
    appendChild(c) { this.children.push(c); return c; },
    removeChild(c) { this.children = this.children.filter((x) => x !== c); },
    get firstChild() { return this.children[0] || null; },
    setAttribute(k, v) { this.attrs[k] = String(v); },
    getAttribute(k) { return this.attrs[k] || null; },
    addEventListener(ev, fn) { (this.listeners[ev] = this.listeners[ev] || []).push(fn); },
    querySelector(sel) { return sel === "[data-ccm-corpo]" ? this._corpo : null; },
    focus() {},
  };
}

const telas = ["inicio", ...ativos].map((id) => {
  const t = makeEl("section");
  t.dataset.ccmTela = id;
  t._corpo = makeEl("div");
  return t;
});

const sandbox = {
  window: {
    location: { hash: "", pathname: "/cc/mestre", search: "" },
    history: { replaceState() {}, back() {} },
    addEventListener() {},
    scrollTo() {},
    isSecureContext: false,
  },
  document: {
    readyState: "complete",
    createElement: makeEl,
    createTextNode: (t) => ({ nodeType: 3, textContent: String(t) }),
    querySelectorAll: () => telas,
    getElementById: () => null,
    addEventListener() {},
    body: makeEl("body"),
  },
  navigator: {},
  fetch: () => Promise.resolve({ ok: true, json: () => Promise.resolve({ versao_contrato: 1, ferramenta: "x", resultados: [] }) }),
  setTimeout,
  clearTimeout,
  console,
};
sandbox.window.document = sandbox.document;
vm.createContext(sandbox);

const arquivos = ["app.js", "ui.js", "resultado.js", "armazenamento.js", "navegacao.js", ...ativos.map((id) => `${id}.js`)];
for (const arquivo of arquivos) {
  vm.runInContext(fs.readFileSync(path.join(jsDir, arquivo), "utf8"), sandbox, { filename: arquivo });
}

const CCM = sandbox.window.CCMestre;
const relatorio = {};
for (const id of ativos) {
  const tela = telas.find((t) => t.dataset.ccmTela === id);
  const mod = CCM.obterFerramenta(id);
  CCM.navegacao.mostrarTela(id);
  const c1 = tela._corpo.children.length;
  CCM.navegacao.mostrarTela(null);
  CCM.navegacao.mostrarTela(id);
  const c2 = tela._corpo.children.length;
  relatorio[id] = { registrada: Boolean(mod), c1, c2 };
}
process.stdout.write(JSON.stringify(relatorio));
"""
        proc = subprocess.run(
            [node, "-e", script, json.dumps(ativos), js_dir],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=f"Erro no Node: {proc.stderr}")
        relatorio = json.loads(proc.stdout)
        for fid in ativos:
            with self.subTest(ferramenta=fid):
                info = relatorio[fid]
                self.assertTrue(info["registrada"], f"{fid} não foi registrada em CCMestre")
                self.assertGreater(info["c1"], 0, f"{fid} abriu em branco (0 elementos montados)")
                self.assertEqual(info["c1"], info["c2"], f"{fid} não é idempotente ao reabrir")

    def test_utilitarios_compartilhados_python_e_ui_js_seguro(self) -> None:
        from motor.motor_cc.mestre import (
            deduplicar_textos,
            validar_inteiro,
            validar_quantidade,
        )

        self.assertEqual(validar_inteiro(5, "Teste", 1, 10), 5)
        with self.assertRaises(ValueError):
            validar_inteiro(True, "Teste", 1, 10)
        with self.assertRaises(ValueError):
            validar_inteiro(11, "Teste", 1, 10)
        self.assertEqual(validar_quantidade(3), 3)
        with self.assertRaises(ValueError):
            validar_quantidade(0)
        self.assertEqual(deduplicar_textos([" Ana ", "ana", "", "Beto", "  "]), ["Ana", "Beto"])

        ui_js = (RAIZ / "static" / "js" / "cc" / "mestre" / "ui.js").read_text(encoding="utf-8")
        self.assertIn('definirModulo("ui"', ui_js)
        self.assertIn("fmtMod", ui_js)
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(proibido, ui_js, f"ui.js não pode usar {proibido}")

        html = self.client.get("/cc/mestre").get_data(as_text=True)
        self.assertIn("js/cc/mestre/ui.js", html)

    def test_layout_mobile_compacto_steppers_e_acoes_rapidas(self) -> None:
        """Steppers em 2 colunas e ações rápidas em 3 colunas já no mobile, com zerar no cabeçalho."""
        css = (RAIZ / "static" / "css" / "cc" / "mestre.css").read_text(encoding="utf-8")
        marcador_steppers = ".ccm-steppers-grid {"
        self.assertIn(marcador_steppers, css)
        bloco_steppers = css.split(marcador_steppers, 1)[1].split("}", 1)[0]
        self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr));", bloco_steppers)
        self.assertNotIn("grid-template-columns: 1fr;", bloco_steppers)
        self.assertIn(".ccm-campo-topo {", css)
        self.assertIn(".ccm-stepper-zerar {", css)
        self.assertNotIn("@media (max-width: 480px) {\n  .ccm-acoes-rapidas {", css)
        escudo_js = (RAIZ / "static" / "js" / "cc" / "mestre" / "escudo.js").read_text(encoding="utf-8")
        self.assertIn("ccm-campo-topo", escudo_js)
        self.assertIn("ccm-stepper-zerar", escudo_js)
        self.assertIn(".ccm-dado-btn:last-child {\n  grid-column: span 2;", css)
        self.assertIn("@media (min-width: 640px) {\n  .ccm-dados-grade {\n    grid-template-columns: repeat(7, minmax(0, 1fr));", css)
        self.assertIn("grid-template-columns: 36px minmax(0, 1fr) 36px;", css)
        self.assertIn(".ccm-bloco {\n    grid-template-columns: auto 1fr;", css)





if __name__ == "__main__":
    unittest.main()
