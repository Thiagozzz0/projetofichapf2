"""Gerador de Ambientes, Clima e Viagem por Hexágono da Área do Mestre (Castle Keeper) de C&C."""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.mestre.contrato import criar_resultado
from motor.motor_cc.mestre.dados import _ler_json
from motor.motor_cc.mestre.nomes import LIMITE_QUANTIDADE

BIOMAS_AMBIENTE = (
    "aleatorio",
    "oceano_costa",
    "geleira_tundra",
    "pantano",
    "floresta",
    "planicie",
    "deserto",
    "colina",
    "montanha",
)

_BIOMA_TERRENO_PADRAO = {
    "oceano_costa": "Aquático (Barco)",
    "geleira_tundra": "Ártico / Tundra",
    "pantano": "Pântano",
    "floresta": "Floresta Aberta / Colina",
    "planicie": "Planície / Campo",
    "deserto": "Deserto",
    "colina": "Floresta Aberta / Colina",
    "montanha": "Montanha",
}

_VEGETACAO_FLORESTA_DENSA = {"mata fechada e escura", "selva densa"}


def carregar_dados_ambientes() -> dict[str, Any]:
    """Lê e mantém em cache o banco `dados/cc/mestre/ambientes.json`."""
    return _ler_json("ambientes.json")


def _validar_quantidade(quantidade: Any) -> int:
    if isinstance(quantidade, bool) or not isinstance(quantidade, int):
        raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")
    if quantidade < 1 or quantidade > LIMITE_QUANTIDADE:
        raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")
    return quantidade


def _obter_terreno_viagem(
    dados: dict[str, Any],
    bioma_id: str,
    vegetacao: str,
) -> dict[str, Any] | None:
    nome_alvo = _BIOMA_TERRENO_PADRAO.get(bioma_id, "")
    if bioma_id == "floresta" and vegetacao.strip().casefold() in _VEGETACAO_FLORESTA_DENSA:
        nome_alvo = "Floresta Densa / Selva"
    for terreno in dados["viagem_por_hex"].get("terrenos", []):
        if str(terreno.get("terreno") or "").strip() == nome_alvo:
            return terreno
    return None


def catalogo_ambientes() -> dict[str, Any]:
    """Retorna opções, biomas, clima, viagem por hex, dano de queda e subhex para consulta."""
    dados = carregar_dados_ambientes()
    biomas = dados["biomas"]
    opcoes = [{"id": "aleatorio", "rotulo": "Qualquer Bioma (Aleatório)"}]
    for bid in BIOMAS_AMBIENTE[1:]:
        if bid in biomas:
            opcoes.append({"id": bid, "rotulo": str(biomas[bid].get("rotulo") or bid)})

    return {
        "biomas_opcoes": opcoes,
        "quantidades": [1, 3, 5],
        "biomas": biomas,
        "clima_e_cheiros": dados["clima_e_cheiros"],
        "viagem_por_hex": dados["viagem_por_hex"],
        "dano_de_queda": dados["dano_de_queda"],
        "diagrama_subhex": dados["diagrama_subhex"],
    }


def gerar_ambientes(
    bioma: str = "aleatorio",
    quantidade: int = 1,
    incluir_subhex: bool = False,
    rng: random.Random | None = None,
) -> list[dict[str, Any]]:
    """Gera de 1 a 20 ambientes de viagem no contrato único da Área do Mestre."""
    dados = carregar_dados_ambientes()

    bioma_norm = str(bioma or "aleatorio").strip().lower()
    if bioma_norm not in BIOMAS_AMBIENTE:
        raise ValueError(f"Bioma inválido: {bioma!r}. Use um de {BIOMAS_AMBIENTE}.")

    qtd = _validar_quantidade(quantidade)
    subhex_flag = bool(incluir_subhex)
    gerador = rng if rng is not None else random.Random()
    parametros = {
        "bioma": bioma_norm,
        "quantidade": qtd,
        "incluir_subhex": subhex_flag,
    }

    biomas = dados["biomas"]
    climas = dados["clima_e_cheiros"]["itens"]
    subhex_7 = list(dados["diagrama_subhex"]["subhex_7"].items())
    direcoes_6 = list(dados["diagrama_subhex"]["direcoes_1d6"].items())

    resultados: list[dict[str, Any]] = []
    for _ in range(qtd):
        bioma_efetivo = (
            gerador.choice(BIOMAS_AMBIENTE[1:]) if bioma_norm == "aleatorio" else bioma_norm
        )
        info = biomas[bioma_efetivo]
        rotulo = str(info.get("rotulo") or bioma_efetivo)
        vegetacao = str(gerador.choice(info["vegetacao"])).strip()
        solo = str(gerador.choice(info["solo"])).strip()
        clima = gerador.choice(climas)
        terreno = _obter_terreno_viagem(dados, bioma_efetivo, vegetacao)

        blocos: list[dict[str, Any]] = [
            {"rotulo": "Vegetação", "valor": vegetacao},
            {"rotulo": "Solo", "valor": solo},
            {"rotulo": "Clima", "valor": str(clima["clima_atmosfera"]).strip()},
            {"rotulo": "Cheiro", "valor": str(clima["cheiros"]).strip()},
        ]

        if terreno is not None:
            blocos.append(
                {
                    "rotulo": "Viagem (Hex)",
                    "valor": (
                        f"{terreno['ciclos']} ciclo(s) ({terreno['referencia_pratica']}) | "
                        f"Extremo: {terreno['clima_ruim_terreno_extremo']}"
                    ),
                }
            )

        if subhex_flag and subhex_7 and direcoes_6:
            k7, v7 = gerador.choice(subhex_7)
            k6, v6 = gerador.choice(direcoes_6)
            blocos.append(
                {
                    "rotulo": "Subhex / Direção",
                    "valor": f"Subhex {k7} ({v7}) • Direção 1d6: {k6} ({v6})",
                }
            )

        resultados.append(
            criar_resultado(
                ferramenta="ambientes",
                titulo=rotulo,
                subtitulo=f"{solo} • {vegetacao}",
                blocos=blocos,
                parametros=parametros,
            )
        )

    return resultados
