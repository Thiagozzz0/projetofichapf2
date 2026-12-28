"""Gerador de nomes da Área do Mestre (Castle Keeper) de Castles & Crusades."""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.mestre.contrato import criar_resultado
from motor.motor_cc.mestre.dados import _ler_json

GENEROS_VALIDOS = ("aleatorio", "masculino", "feminino")
ROTULOS_GENERO = {"masculino": "Masculino", "feminino": "Feminino"}
LIMITE_QUANTIDADE = 20
_MAX_TENTATIVAS_POR_ITEM = 12


def carregar_dados_nomes() -> dict[str, Any]:
    """Lê e mantém em cache o banco `dados/cc/mestre/nomes.json`."""
    return _ler_json("nomes.json")


def opcoes_nomes() -> dict[str, Any]:
    """Lista os filtros suportados pelo Gerador de Nomes (raças, gêneros e quantidades)."""
    dados = carregar_dados_nomes()
    racas = [{"id": "aleatoria", "rotulo": "Qualquer raça"}]
    for rid, info in dados["racas"].items():
        racas.append({"id": rid, "rotulo": info["rotulo"]})
    generos = [
        {"id": "aleatorio", "rotulo": "Qualquer"},
        {"id": "masculino", "rotulo": "Masculino"},
        {"id": "feminino", "rotulo": "Feminino"},
    ]
    return {"racas": racas, "generos": generos, "quantidades": [1, 3, 5]}


def _validar_quantidade(quantidade: Any) -> int:
    if isinstance(quantidade, bool) or not isinstance(quantidade, int):
        raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")
    if quantidade < 1 or quantidade > LIMITE_QUANTIDADE:
        raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")
    return quantidade


def gerar_nomes(
    raca: str = "aleatoria",
    genero: str = "aleatorio",
    incluir_alcunha: bool = False,
    quantidade: int = 1,
    rng: random.Random | None = None,
) -> list[dict[str, Any]]:
    """Gera de 1 a 20 nomes no contrato único de resultado da Área do Mestre."""
    dados = carregar_dados_nomes()
    racas = dados["racas"]
    alcunhas_banco = dados["alcunhas"]

    raca_norm = str(raca or "aleatoria").strip().lower()
    if raca_norm != "aleatoria" and raca_norm not in racas:
        raise ValueError(f"Raça inválida: {raca!r}.")

    genero_norm = str(genero or "aleatorio").strip().lower()
    if genero_norm not in GENEROS_VALIDOS:
        raise ValueError(f"Gênero inválido: {genero!r}.")

    qtd = _validar_quantidade(quantidade)
    usar_alcunha = bool(incluir_alcunha)
    gerador = rng if rng is not None else random.Random()

    ids_racas = list(racas.keys())
    parametros = {
        "raca": raca_norm,
        "genero": genero_norm,
        "incluir_alcunha": usar_alcunha,
        "quantidade": qtd,
    }

    resultados: list[dict[str, Any]] = []
    titulos_vistos: set[str] = set()

    for _ in range(qtd):
        escolhido: tuple[str, str, str, str, str] | None = None
        for _tentativa in range(_MAX_TENTATIVAS_POR_ITEM):
            raca_id = gerador.choice(ids_racas) if raca_norm == "aleatoria" else raca_norm
            info_raca = racas[raca_id]
            gen_sorteado = (
                gerador.choice(("masculino", "feminino"))
                if genero_norm == "aleatorio"
                else genero_norm
            )
            nome = gerador.choice(info_raca[gen_sorteado])
            sobrenome = gerador.choice(info_raca["sobrenomes"])
            if usar_alcunha:
                pool_alcunhas = list(alcunhas_banco[gen_sorteado]) + list(alcunhas_banco["neutro"])
                alcunha = gerador.choice(pool_alcunhas)
                titulo = f"{nome} {sobrenome}, {alcunha}"
            else:
                alcunha = ""
                titulo = f"{nome} {sobrenome}"

            escolhido = (raca_id, info_raca["rotulo"], gen_sorteado, alcunha, titulo)
            if titulo not in titulos_vistos:
                break

        assert escolhido is not None
        _raca_id, rotulo_raca, gen_sorteado, alcunha, titulo = escolhido
        titulos_vistos.add(titulo)

        rotulo_gen = ROTULOS_GENERO[gen_sorteado]
        blocos = [
            {"rotulo": "Raça", "valor": rotulo_raca},
            {"rotulo": "Gênero", "valor": rotulo_gen},
        ]
        if usar_alcunha and alcunha:
            blocos.append({"rotulo": "Alcunha", "valor": alcunha})

        resultados.append(
            criar_resultado(
                ferramenta="nomes",
                titulo=titulo,
                subtitulo=f"{rotulo_raca} • {rotulo_gen}",
                blocos=blocos,
                parametros=parametros,
            )
        )

    return resultados
