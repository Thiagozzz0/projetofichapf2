"""Reação (2d6), Moral (2d6), Oráculo Sim/Não (1d20), Complicação e Cena Completa — Área do Mestre (C&C)."""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.mestre.ambientes import (
    BIOMAS_AMBIENTE,
    catalogo_ambientes,
    gerar_ambientes,
)
from motor.motor_cc.mestre.contrato import criar_resultado
from motor.motor_cc.mestre.dados import _ler_json
from motor.motor_cc.mestre.npcs_civis import gerar_npcs_civis

MODOS_ORACULO = ("reacao", "moral", "sim_nao", "complicacao", "cena_completa")
PROBABILIDADES_ORACULO = (
    "muito_improvavel",
    "improvavel",
    "equilibrado",
    "provavel",
    "muito_provavel",
)
MOD_CARISMA_MIN = -5
MOD_CARISMA_MAX = 5
MORAL_MIN = 2
MORAL_MAX = 12
MAX_PERGUNTA_CHARS = 140


def carregar_dados_oraculo() -> dict[str, Any]:
    """Lê e mantém em cache o banco `dados/cc/mestre/oraculo.json`."""
    return _ler_json("oraculo.json")


def _validar_inteiro(valor: Any, nome: str, minimo: int, maximo: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError(f"{nome} deve ser um número inteiro entre {minimo} e {maximo}.")
    if valor < minimo or valor > maximo:
        raise ValueError(f"{nome} deve ser um número inteiro entre {minimo} e {maximo}.")
    return valor


def _formatar_rolagem_2d6(d1: int, d2: int, modificador: int = 0) -> str:
    total = d1 + d2 + modificador
    if modificador > 0:
        return f"{d1} + {d2} (+{modificador}) = {total}"
    if modificador < 0:
        return f"{d1} + {d2} ({modificador}) = {total}"
    return f"{d1} + {d2} = {total}"


def _buscar_faixa_reacao(tabela: list[dict[str, Any]], total: int) -> dict[str, Any]:
    ajustado = max(2, min(12, total))
    for faixa in tabela:
        if int(faixa["min"]) <= ajustado <= int(faixa["max"]):
            return faixa
    return tabela[-1]


def _bloco_valor(resultado: dict[str, Any], rotulo: str) -> str:
    for b in resultado.get("blocos", []):
        if b.get("rotulo") == rotulo:
            val = b.get("valor", "")
            return "; ".join(val) if isinstance(val, list) else str(val)
    return ""


def catalogo_oraculo() -> dict[str, Any]:
    """Retorna tabelas de Reação, Moral, Oráculo Sim/Não, contagens e opções de bioma."""
    dados = carregar_dados_oraculo()
    return {
        "modos": list(MODOS_ORACULO),
        "reacao_2d6": dados["reacao_2d6"],
        "moral": dados["moral"],
        "oraculo_sim_nao": dados["oraculo_sim_nao"],
        "total_complicacoes": len(dados.get("complicacoes", [])),
        "total_detalhes_curiosos": len(dados.get("detalhes_curiosos", [])),
        "biomas_opcoes": catalogo_ambientes()["biomas_opcoes"],
    }


def _gerar_reacao(
    dados: dict[str, Any], modificador: int, rng: random.Random
) -> dict[str, Any]:
    mod = _validar_inteiro(modificador, "Modificador", MOD_CARISMA_MIN, MOD_CARISMA_MAX)
    d1, d2 = rng.randint(1, 6), rng.randint(1, 6)
    total = d1 + d2 + mod
    faixa = _buscar_faixa_reacao(dados["reacao_2d6"], total)
    rotulo = str(faixa["rotulo"])
    orientacao = str(faixa["orientacao"])
    rolagem_txt = _formatar_rolagem_2d6(d1, d2, mod)
    subtitulo = f"Reação (2d6) • {rolagem_txt}"
    return criar_resultado(
        ferramenta="oraculo",
        titulo=rotulo,
        subtitulo=subtitulo,
        blocos=[
            {"rotulo": "Rolagem", "valor": rolagem_txt},
            {"rotulo": "Atitude", "valor": f"{rotulo} (faixa {faixa['faixa']})"},
            {"rotulo": "Orientação de Mesa", "valor": orientacao},
        ],
        parametros={"modo": "reacao", "modificador": mod},
    )


def _gerar_moral(
    dados: dict[str, Any], valor_moral: int, rng: random.Random
) -> dict[str, Any]:
    moral_alvo = _validar_inteiro(valor_moral, "Moral", MORAL_MIN, MORAL_MAX)
    moral_dados = dados["moral"]
    d1, d2 = rng.randint(1, 6), rng.randint(1, 6)
    total = d1 + d2
    rolagem_txt = _formatar_rolagem_2d6(d1, d2, 0)

    if moral_alvo == 12:
        titulo = "Mantém a Posição"
        resultado_txt = "Destemido — nunca recua (Moral 12)."
        orientacao = "Continua lutando ou cumprindo sua ordem até ser destruído."
    elif total <= moral_alvo:
        titulo = "Mantém a Posição"
        resultado_txt = f"Passou ({total} ≤ Moral {moral_alvo})."
        orientacao = "O grupo sustenta o combate por enquanto. Teste novamente no próximo gatilho."
    else:
        titulo = "Moral Quebrada"
        resultado_txt = f"Falhou ({total} > Moral {moral_alvo})."
        orientacao = str(rng.choice(moral_dados["falha_reacoes"]))

    return criar_resultado(
        ferramenta="oraculo",
        titulo=titulo,
        subtitulo=f"Moral {moral_alvo} (2d6) • {rolagem_txt}",
        blocos=[
            {"rotulo": "Rolagem", "valor": rolagem_txt},
            {"rotulo": "Resultado", "valor": resultado_txt},
            {"rotulo": "Orientação de Mesa", "valor": orientacao},
        ],
        parametros={"modo": "moral", "valor_moral": moral_alvo},
    )


def _gerar_sim_nao(
    dados: dict[str, Any], probabilidade: str, pergunta: str, rng: random.Random
) -> dict[str, Any]:
    prob_norm = str(probabilidade or "equilibrado").strip().lower()
    if prob_norm not in PROBABILIDADES_ORACULO:
        raise ValueError(
            f"Probabilidade inválida: {probabilidade!r}. Use uma de {PROBABILIDADES_ORACULO}."
        )
    pergunta_limpa = str(pergunta or "").strip()[:MAX_PERGUNTA_CHARS]
    oraculo = dados["oraculo_sim_nao"]
    entry = next(p for p in oraculo["probabilidades"] if p["id"] == prob_norm)

    rolagem = rng.randint(1, 20)
    desfecho_id = "sim"
    for faixa in entry["faixas"]:
        if int(faixa["min"]) <= rolagem <= int(faixa["max"]):
            desfecho_id = str(faixa["desfecho"])
            break
    desfecho = oraculo["desfechos"][desfecho_id]

    blocos: list[dict[str, Any]] = []
    if pergunta_limpa:
        blocos.append({"rotulo": "Pergunta", "valor": pergunta_limpa})
    blocos.extend(
        [
            {"rotulo": "Rolagem", "valor": f"1d20 = {rolagem}"},
            {"rotulo": "Probabilidade", "valor": f"{entry['rotulo']} (Sim: {entry['alvo_sim']})"},
            {"rotulo": "Interpretação", "valor": str(desfecho["orientacao"])},
        ]
    )

    return criar_resultado(
        ferramenta="oraculo",
        titulo=str(desfecho["rotulo"]),
        subtitulo=f"Oráculo Sim/Não • {entry['rotulo']} (1d20 = {rolagem})",
        blocos=blocos,
        parametros={
            "modo": "sim_nao",
            "probabilidade": prob_norm,
            "pergunta": pergunta_limpa,
        },
    )


def _gerar_complicacao(dados: dict[str, Any], rng: random.Random) -> dict[str, Any]:
    complicacao = str(rng.choice(dados["complicacoes"])).strip()
    return criar_resultado(
        ferramenta="oraculo",
        titulo="Complicação Rápida",
        subtitulo="Ritmo de Mesa • Revés imediato",
        blocos=[
            {"rotulo": "O que acontece", "valor": complicacao},
        ],
        parametros={"modo": "complicacao"},
    )


def _gerar_cena_completa(
    dados: dict[str, Any], bioma: str, rng: random.Random
) -> dict[str, Any]:
    bioma_norm = str(bioma or "aleatorio").strip().lower()
    if bioma_norm not in BIOMAS_AMBIENTE:
        raise ValueError(f"Bioma inválido: {bioma!r}. Use um de {BIOMAS_AMBIENTE}.")

    ambiente = gerar_ambientes(
        bioma=bioma_norm, quantidade=1, incluir_subhex=False, rng=rng
    )[0]
    npc = gerar_npcs_civis(
        genero="aleatorio", quantidade=1, incluir_alcunha=False, rng=rng
    )[0]

    d1, d2 = rng.randint(1, 6), rng.randint(1, 6)
    total_reacao = d1 + d2
    faixa_reacao = _buscar_faixa_reacao(dados["reacao_2d6"], total_reacao)
    detalhe = str(rng.choice(dados["detalhes_curiosos"])).strip()

    veg = _bloco_valor(ambiente, "Vegetação")
    solo = _bloco_valor(ambiente, "Solo")
    clima = _bloco_valor(ambiente, "Clima")
    cheiro = _bloco_valor(ambiente, "Cheiro")
    aparencia = _bloco_valor(npc, "Aparência")
    personalidade = _bloco_valor(npc, "Personalidade")

    ambiente_txt = f"{ambiente['titulo']} — {solo}; {veg}"
    clima_txt = f"{clima} (Cheiro: {cheiro})" if cheiro else clima
    npc_txt = (
        f"{npc['titulo']} ({npc['subtitulo']}). "
        f"Aparência: {aparencia}. Personalidade: {personalidade}."
    )
    reacao_txt = (
        f"{d1} + {d2} = {total_reacao} — {faixa_reacao['rotulo']}. "
        f"{faixa_reacao['orientacao']}"
    )

    return criar_resultado(
        ferramenta="oraculo",
        titulo=f"Cena: {ambiente['titulo']}",
        subtitulo=f"{npc['titulo']} • Reação {total_reacao} ({faixa_reacao['rotulo']})",
        blocos=[
            {"rotulo": "Ambiente", "valor": ambiente_txt},
            {"rotulo": "Clima & Cheiro", "valor": clima_txt},
            {"rotulo": "Encontro / NPC", "valor": npc_txt},
            {"rotulo": "Reação Inicial (2d6)", "valor": reacao_txt},
            {"rotulo": "Detalhe Curioso", "valor": detalhe},
        ],
        parametros={"modo": "cena_completa", "bioma": bioma_norm},
    )


def gerar_oraculo(
    modo: str = "reacao",
    modificador: int = 0,
    valor_moral: int = 7,
    probabilidade: str = "equilibrado",
    pergunta: str = "",
    bioma: str = "aleatorio",
    rng: random.Random | None = None,
) -> list[dict[str, Any]]:
    """Executa Reação (2d6), Moral (2d6), Oráculo (1d20), Complicação ou Cena Completa."""
    modo_norm = str(modo or "reacao").strip().lower()
    if modo_norm not in MODOS_ORACULO:
        raise ValueError(f"Modo inválido: {modo!r}. Use um de {MODOS_ORACULO}.")

    dados = carregar_dados_oraculo()
    gerador = rng if rng is not None else random.Random()

    if modo_norm == "reacao":
        return [_gerar_reacao(dados, modificador, gerador)]
    if modo_norm == "moral":
        return [_gerar_moral(dados, valor_moral, gerador)]
    if modo_norm == "sim_nao":
        return [_gerar_sim_nao(dados, probabilidade, pergunta, gerador)]
    if modo_norm == "complicacao":
        return [_gerar_complicacao(dados, gerador)]
    return [_gerar_cena_completa(dados, bioma, gerador)]
