"""Gerador e catálogo de Masmorras da Área do Mestre (Castle Keeper) de C&C."""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.mestre.contrato import criar_resultado
from motor.motor_cc.mestre.dados import _ler_json
from motor.motor_cc.mestre.nomes import LIMITE_QUANTIDADE

MODOS_MASMORRA = (
    "sala",
    "area_inicial",
    "passagem",
    "porta",
    "armadilha",
    "detalhes",
)
ROTULOS_MODO = {
    "sala": "Câmara Completa",
    "area_inicial": "Área Inicial",
    "passagem": "Passagem",
    "porta": "Porta",
    "armadilha": "Armadilha / Arapuca",
    "detalhes": "Detalhes & Mobília",
}
TEMAS_MASMORRA = (
    "geral",
    "armadilha_mortal",
    "covil",
    "labirinto",
    "mina",
    "portal_planar",
    "fortaleza",
    "templo_ou_santuario",
    "tumba",
    "camara_de_tesouro",
)


def carregar_dados_masmorra() -> dict[str, Any]:
    """Lê e mantém em cache o banco `dados/cc/mestre/masmorra.json`."""
    return _ler_json("masmorra.json")


def _validar_quantidade(quantidade: Any) -> int:
    if isinstance(quantidade, bool) or not isinstance(quantidade, int):
        raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")
    if quantidade < 1 or quantidade > LIMITE_QUANTIDADE:
        raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")
    return quantidade


def _sortear_faixa(tabela: dict[str, Any], rng: random.Random) -> dict[str, Any]:
    """Sorteia uma entrada respeitando as faixas contíguas `min..max` da tabela."""
    itens = tabela.get("itens") or []
    if not itens:
        return {"min": 1, "max": 1, "texto": "—"}
    topo = max(int(i.get("max", 1)) for i in itens)
    rolagem = rng.randint(1, max(1, topo))
    for item in itens:
        if int(item.get("min", 1)) <= rolagem <= int(item.get("max", 1)):
            return item
    return itens[-1]


def _texto_faixa(tabela: dict[str, Any], rng: random.Random) -> str:
    return str(_sortear_faixa(tabela, rng).get("texto") or "").strip()


def _rotulo_tema(dados: dict[str, Any], tema_id: str) -> str:
    titulo = str(dados["propositos_camara"][tema_id].get("titulo") or tema_id).strip()
    if titulo.startswith("Masmorra: "):
        return titulo[len("Masmorra: "):]
    if titulo == "Câmaras da Masmorra em Geral":
        return "Geral"
    return titulo


def _formatar_armadilha(enc: dict[str, Any], rng: random.Random) -> str:
    gatilho = _texto_faixa(enc["armadilha_gatilho"], rng)
    gravidade = _texto_faixa(enc["armadilha_gravidade"], rng)
    efeito = _texto_faixa(enc["armadilha_efeitos"], rng)
    return f"Gatilho: {gatilho} | Gravidade: {gravidade} | Efeito: {efeito}"


def _formatar_arapuca(enc: dict[str, Any], rng: random.Random) -> str:
    objeto = _texto_faixa(enc["arapuca_objetos"], rng)
    efeito = _texto_faixa(enc["arapuca_efeitos"], rng)
    return f"Objeto: {objeto} | Efeito: {efeito}"


def _serializar_tabela(tabela_id: str, tabela: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": tabela_id,
        "titulo": str(tabela.get("titulo") or tabela_id),
        "dado": str(tabela.get("dado") or ""),
        "nota": str(tabela.get("nota") or ""),
        "itens": tabela.get("itens") or [],
    }


def catalogo_masmorra() -> dict[str, Any]:
    """Retorna modos, temas e todas as 40 tabelas organizadas em 5 categorias para consulta."""
    dados = carregar_dados_masmorra()
    categorias = [
        {
            "id": "estrutura",
            "titulo": "Estrutura (10)",
            "tabelas": [
                _serializar_tabela(tid, tbl)
                for tid, tbl in dados["estrutura"].items()
            ],
        },
        {
            "id": "propositos_camara",
            "titulo": "Propósitos de Câmara (10)",
            "tabelas": [
                _serializar_tabela(tid, tbl)
                for tid, tbl in dados["propositos_camara"].items()
            ],
        },
        {
            "id": "estado_conteudo",
            "titulo": "Estado & Conteúdo (2)",
            "tabelas": [
                _serializar_tabela("estado_atual_camara", dados["estado_atual_camara"]),
                _serializar_tabela("conteudo_camara", dados["conteudo_camara"]),
            ],
        },
        {
            "id": "encontros_e_desafios",
            "titulo": "Encontros & Desafios (8)",
            "tabelas": [
                _serializar_tabela(tid, tbl)
                for tid, tbl in dados["encontros_e_desafios"].items()
            ],
        },
        {
            "id": "diversidades",
            "titulo": "Diversidades & Mobílias (10)",
            "tabelas": [
                _serializar_tabela(tid, tbl)
                for tid, tbl in dados["diversidades"].items()
            ],
        },
    ]

    return {
        "modos": [
            {"id": mid, "rotulo": ROTULOS_MODO[mid]}
            for mid in MODOS_MASMORRA
        ],
        "temas": [
            {"id": tid, "rotulo": _rotulo_tema(dados, tid)}
            for tid in TEMAS_MASMORRA
        ],
        "quantidades": [1, 3, 5],
        "categorias": categorias,
    }


def _gerar_sala(
    dados: dict[str, Any],
    tema: str,
    incluir_detalhes: bool,
    rng: random.Random,
    parametros: dict[str, Any],
) -> dict[str, Any]:
    est = dados["estrutura"]
    enc = dados["encontros_e_desafios"]
    div = dados["diversidades"]

    camara = _sortear_faixa(est["camaras"], rng)
    porte = str(camara.get("porte") or "normal")
    desc_camara = str(camara.get("texto") or "").strip()
    tema_rotulo = _rotulo_tema(dados, tema)

    proposito = _texto_faixa(dados["propositos_camara"][tema], rng)
    estado_atual = _texto_faixa(dados["estado_atual_camara"], rng)

    saida_item = _sortear_faixa(est["saidas_camara"], rng)
    qtd_saidas = saida_item.get(porte, saida_item.get("normal", 0))
    if str(qtd_saidas).strip() != "0":
        loc_saida = _texto_faixa(est["localizacao_saida"], rng)
        tipo_saida = _texto_faixa(est["tipo_saida"], rng)
        saidas_txt = f"{qtd_saidas} saída(s) — {loc_saida} ({tipo_saida})"
    else:
        saidas_txt = "Nenhuma saída adicional"

    conteudo = _texto_faixa(dados["conteudo_camara"], rng)
    conteudo_low = conteudo.casefold()

    blocos: list[dict[str, Any]] = [
        {"rotulo": "Câmara", "valor": desc_camara},
        {"rotulo": "Estado", "valor": estado_atual},
        {"rotulo": "Saídas", "valor": saidas_txt},
        {"rotulo": "Conteúdo", "valor": conteudo},
    ]

    if "monstro" in conteudo_low:
        blocos.append({"rotulo": "Motivação", "valor": _texto_faixa(enc["motivacao_monstro"], rng)})
    if "perigo" in conteudo_low:
        blocos.append({"rotulo": "Perigo", "valor": _texto_faixa(enc["perigos"], rng)})
    if "obstáculo" in conteudo_low or "obstaculo" in conteudo_low:
        blocos.append({"rotulo": "Obstáculo", "valor": _texto_faixa(enc["obstaculos"], rng)})
    if "armadilha" in conteudo_low:
        blocos.append({"rotulo": "Armadilha", "valor": _formatar_armadilha(enc, rng)})
    if "arapuca" in conteudo_low:
        blocos.append({"rotulo": "Arapuca", "valor": _formatar_arapuca(enc, rng)})

    if incluir_detalhes:
        ar = _texto_faixa(div["ar"], rng)
        odor = _texto_faixa(div["odores"], rng)
        barulho = _texto_faixa(div["barulhos"], rng)
        blocos.append({"rotulo": "Ambiente", "valor": f"Ar: {ar} | Odor: {odor} | Som: {barulho}"})

        if tema in ("templo_ou_santuario", "tumba"):
            mobilia = _texto_faixa(div["mobilias_religiosas"], rng)
        elif tema == "portal_planar":
            mobilia = _texto_faixa(div["mobilias_arcanas"], rng)
        else:
            mobilia = _texto_faixa(div["decoracoes_e_mobilias"], rng)
        carac = _texto_faixa(div["caracteristicas_gerais"], rng)
        blocos.append({"rotulo": "Mobília / Detalhe", "valor": f"{mobilia} • {carac}"})

    return criar_resultado(
        ferramenta="masmorra",
        titulo=proposito,
        subtitulo=f"{desc_camara} ({tema_rotulo})",
        blocos=blocos,
        parametros=parametros,
    )


def gerar_masmorra(
    modo: str = "sala",
    tema: str = "geral",
    quantidade: int = 1,
    incluir_detalhes: bool = True,
    rng: random.Random | None = None,
) -> list[dict[str, Any]]:
    """Gera de 1 a 20 resultados de masmorra no contrato único da Área do Mestre."""
    dados = carregar_dados_masmorra()

    modo_norm = str(modo or "sala").strip().lower()
    if modo_norm not in MODOS_MASMORRA:
        raise ValueError(f"Modo inválido: {modo!r}. Use um de {MODOS_MASMORRA}.")

    tema_norm = str(tema or "geral").strip().lower()
    if tema_norm not in TEMAS_MASMORRA:
        raise ValueError(f"Tema inválido: {tema!r}. Use um de {TEMAS_MASMORRA}.")

    qtd = _validar_quantidade(quantidade)
    detalhes_flag = bool(incluir_detalhes)
    gerador = rng if rng is not None else random.Random()
    parametros = {
        "modo": modo_norm,
        "tema": tema_norm,
        "quantidade": qtd,
        "incluir_detalhes": detalhes_flag,
    }

    est = dados["estrutura"]
    enc = dados["encontros_e_desafios"]
    div = dados["diversidades"]
    resultados: list[dict[str, Any]] = []

    for _ in range(qtd):
        if modo_norm == "sala":
            resultados.append(_gerar_sala(dados, tema_norm, detalhes_flag, gerador, parametros))
            continue

        if modo_norm == "area_inicial":
            area = _texto_faixa(est["area_inicial"], gerador)
            estado = _texto_faixa(dados["estado_atual_camara"], gerador)
            blocos = [
                {"rotulo": "Estado", "valor": estado},
                {"rotulo": "Ar", "valor": _texto_faixa(div["ar"], gerador)},
                {"rotulo": "Odor", "valor": _texto_faixa(div["odores"], gerador)},
                {"rotulo": "Barulho", "valor": _texto_faixa(div["barulhos"], gerador)},
            ]
            resultados.append(
                criar_resultado(
                    ferramenta="masmorra",
                    titulo=area,
                    subtitulo="Área Inicial",
                    blocos=blocos,
                    parametros=parametros,
                )
            )
            continue

        if modo_norm == "passagem":
            passagem = _texto_faixa(est["passagem"], gerador)
            largura = _texto_faixa(est["largura_passagem"], gerador)
            blocos = [{"rotulo": "Largura", "valor": largura}]
            pass_low = passagem.casefold()
            if "escada" in pass_low:
                blocos.append({"rotulo": "Escadas", "valor": _texto_faixa(est["escadas"], gerador)})
            if "porta" in pass_low:
                blocos.append({"rotulo": "Porta", "valor": _texto_faixa(est["porta"], gerador)})
            resultados.append(
                criar_resultado(
                    ferramenta="masmorra",
                    titulo=passagem,
                    subtitulo=f"Passagem • {largura}",
                    blocos=blocos,
                    parametros=parametros,
                )
            )
            continue

        if modo_norm == "porta":
            porta = _texto_faixa(est["porta"], gerador)
            atras = _texto_faixa(est["atras_de_uma_porta"], gerador)
            resultados.append(
                criar_resultado(
                    ferramenta="masmorra",
                    titulo=porta,
                    subtitulo="Porta de Masmorra",
                    blocos=[{"rotulo": "Atrás da Porta", "valor": atras}],
                    parametros=parametros,
                )
            )
            continue

        if modo_norm == "armadilha":
            resultados.append(
                criar_resultado(
                    ferramenta="masmorra",
                    titulo="Armadilha & Arapuca",
                    subtitulo="Perigos Ocultos",
                    blocos=[
                        {"rotulo": "Armadilha", "valor": _formatar_armadilha(enc, gerador)},
                        {"rotulo": "Arapuca", "valor": _formatar_arapuca(enc, gerador)},
                    ],
                    parametros=parametros,
                )
            )
            continue

        # modo_norm == "detalhes"
        resultados.append(
            criar_resultado(
                ferramenta="masmorra",
                titulo="Detalhes & Mobília",
                subtitulo="Diversidades da Masmorra",
                blocos=[
                    {"rotulo": "Barulho", "valor": _texto_faixa(div["barulhos"], gerador)},
                    {"rotulo": "Ar", "valor": _texto_faixa(div["ar"], gerador)},
                    {"rotulo": "Odor", "valor": _texto_faixa(div["odores"], gerador)},
                    {"rotulo": "Característica", "valor": _texto_faixa(div["caracteristicas_gerais"], gerador)},
                    {"rotulo": "Mobília", "valor": _texto_faixa(div["decoracoes_e_mobilias"], gerador)},
                    {"rotulo": "Utensílio", "valor": _texto_faixa(div["utensilios_e_itens_pessoais"], gerador)},
                    {"rotulo": "Recipiente", "valor": _texto_faixa(div["conteudo_de_recipientes"], gerador)},
                    {"rotulo": "Leitura", "valor": _texto_faixa(div["livros_pergaminhos_e_tomos"], gerador)},
                ],
                parametros=parametros,
            )
        )

    return resultados
