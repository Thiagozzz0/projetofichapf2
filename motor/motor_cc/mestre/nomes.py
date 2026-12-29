"""Gerador rápido de nomes (Masculino, Feminino e Alcunha) da Área do Mestre e Índice de C&C."""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.mestre.contrato import criar_resultado
from motor.motor_cc.mestre.dados import _ler_json

TIPOS_GERACAO_NOMES = ("masculino", "feminino", "alcunha")
ROTULOS_TIPO = {
    "masculino": "Masculino",
    "feminino": "Feminino",
    "alcunha": "Alcunha",
}
LIMITE_QUANTIDADE = 20
_MAX_TENTATIVAS_POR_ITEM = 12


def carregar_dados_nomes() -> dict[str, Any]:
    """Lê e mantém em cache o banco `dados/cc/mestre/nomes.json`."""
    return _ler_json("nomes.json")


def _deduplicar(itens: list[str]) -> list[str]:
    vistos: set[str] = set()
    saida: list[str] = []
    for item in itens:
        limpo = str(item).strip()
        chave = limpo.casefold()
        if limpo and chave not in vistos:
            vistos.add(chave)
            saida.append(limpo)
    return saida


def _pool_masculino(dados: dict[str, Any]) -> list[str]:
    nomes: list[str] = []
    for info in dados["racas"].values():
        nomes.extend(info.get("masculino", []))
    return _deduplicar(nomes)


def _pool_feminino(dados: dict[str, Any]) -> list[str]:
    nomes: list[str] = []
    for info in dados["racas"].values():
        nomes.extend(info.get("feminino", []))
    return _deduplicar(nomes)


def _pool_todos_nomes(dados: dict[str, Any]) -> list[str]:
    nomes: list[str] = []
    for info in dados["racas"].values():
        nomes.extend(info.get("masculino", []))
        nomes.extend(info.get("feminino", []))
        nomes.extend(info.get("crianca", []))
    return _deduplicar(nomes)


def _pool_alcunhas(dados: dict[str, Any]) -> list[str]:
    alc = dados.get("alcunhas", {})
    itens: list[str] = []
    itens.extend(alc.get("masculino", []))
    itens.extend(alc.get("feminino", []))
    itens.extend(alc.get("neutro", []))
    return _deduplicar(itens)


def opcoes_nomes() -> dict[str, Any]:
    """Lista os tipos de sorteio e quantidades suportados pelo Gerador de Nomes."""
    return {
        "tipos": [
            {"id": tid, "rotulo": ROTULOS_TIPO[tid]}
            for tid in TIPOS_GERACAO_NOMES
        ],
        "quantidades": [1, 3, 5],
    }


def _validar_quantidade(quantidade: Any) -> int:
    if isinstance(quantidade, bool) or not isinstance(quantidade, int):
        raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")
    if quantidade < 1 or quantidade > LIMITE_QUANTIDADE:
        raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")
    return quantidade


def gerar_nomes(
    tipo: str = "masculino",
    quantidade: int = 1,
    rng: random.Random | None = None,
) -> list[dict[str, Any]]:
    """Gera de 1 a 20 nomes ou alcunhas no contrato único da Área do Mestre."""
    dados = carregar_dados_nomes()

    tipo_norm = str(tipo or "masculino").strip().lower()
    if tipo_norm not in TIPOS_GERACAO_NOMES:
        raise ValueError(f"Tipo inválido: {tipo!r}. Use masculino, feminino ou alcunha.")

    qtd = _validar_quantidade(quantidade)
    gerador = rng if rng is not None else random.Random()
    parametros = {"tipo": tipo_norm, "quantidade": qtd}
    rotulo_tipo = ROTULOS_TIPO[tipo_norm]

    resultados: list[dict[str, Any]] = []
    titulos_vistos: set[str] = set()

    if tipo_norm == "alcunha":
        pool_alcunhas = _pool_alcunhas(dados)
        if not pool_alcunhas:
            raise ValueError("Nenhuma alcunha disponível no banco de nomes.")

        for _ in range(qtd):
            escolhido = pool_alcunhas[0]
            for _tentativa in range(_MAX_TENTATIVAS_POR_ITEM):
                candidato = gerador.choice(pool_alcunhas)
                escolhido = candidato
                if candidato not in titulos_vistos:
                    break
            titulos_vistos.add(escolhido)
            resultados.append(
                criar_resultado(
                    ferramenta="nomes",
                    titulo=escolhido,
                    subtitulo=rotulo_tipo,
                    blocos=[{"rotulo": "Alcunha", "valor": escolhido}],
                    parametros=parametros,
                )
            )
        return resultados

    pool_primeiros = _pool_masculino(dados) if tipo_norm == "masculino" else _pool_feminino(dados)
    pool_sobrenomes = _pool_todos_nomes(dados)
    if not pool_primeiros or len(pool_sobrenomes) < 2:
        raise ValueError("Banco de nomes insuficiente para sorteio.")

    for _ in range(qtd):
        primeiro = pool_primeiros[0]
        sobrenome = pool_sobrenomes[1]
        titulo = f"{primeiro} {sobrenome}"

        for _tentativa in range(_MAX_TENTATIVAS_POR_ITEM):
            p = gerador.choice(pool_primeiros)
            s = gerador.choice(pool_sobrenomes)
            while s.casefold() == p.casefold():
                s = gerador.choice(pool_sobrenomes)
            t = f"{p} {s}"
            primeiro, sobrenome, titulo = p, s, t
            if titulo not in titulos_vistos:
                break

        titulos_vistos.add(titulo)
        resultados.append(
            criar_resultado(
                ferramenta="nomes",
                titulo=titulo,
                subtitulo=rotulo_tipo,
                blocos=[
                    {"rotulo": "Nome", "valor": primeiro},
                    {"rotulo": "Sobrenome", "valor": sobrenome},
                ],
                parametros=parametros,
            )
        )

    return resultados
