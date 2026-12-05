"""Catálogo de combate, capacidade de carga, penalidades e deslocamento em D&D 3.5."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from .classes import obter_classe
from .dados import carregar_equipamentos
from .racas import obter_raca

# Tabela 9-1 (PHB 3.5 PT-BR, carga em kg = 0.5 * lb) para Força 1..29
# Cada entrada: (leve_max_kg, media_max_kg, pesada_max_kg)
_TABELA_CARGA_KG: dict[int, tuple[float, float, float]] = {
    1: (1.5, 3.0, 5.0),
    2: (3.0, 6.5, 10.0),
    3: (5.0, 10.0, 15.0),
    4: (6.5, 13.0, 20.0),
    5: (8.0, 16.5, 25.0),
    6: (10.0, 20.0, 30.0),
    7: (11.5, 23.0, 35.0),
    8: (13.0, 26.5, 40.0),
    9: (15.0, 30.0, 45.0),
    10: (16.5, 33.0, 50.0),
    11: (19.0, 38.0, 57.5),
    12: (21.5, 43.0, 65.0),
    13: (25.0, 50.0, 75.0),
    14: (29.0, 58.0, 87.5),
    15: (33.0, 66.5, 100.0),
    16: (38.0, 76.5, 115.0),
    17: (43.0, 86.5, 130.0),
    18: (50.0, 100.0, 150.0),
    19: (58.0, 116.5, 175.0),
    20: (66.5, 133.0, 200.0),
    21: (76.5, 153.0, 230.0),
    22: (86.5, 173.0, 260.0),
    23: (100.0, 200.0, 300.0),
    24: (116.5, 233.0, 350.0),
    25: (133.0, 266.5, 400.0),
    26: (153.0, 306.5, 460.0),
    27: (173.0, 346.5, 520.0),
    28: (200.0, 400.0, 600.0),
    29: (233.0, 466.5, 700.0),
}

_MULT_CARGA_TAMANHO: dict[str, float] = {
    "miudo": 0.5,
    "pequeno": 0.75,
    "medio": 1.0,
    "grande": 2.0,
    "enorme": 4.0,
}

_REDUCAO_DESLOCAMENTO: dict[float, float] = {
    6.0: 4.5,
    9.0: 6.0,
    12.0: 9.0,
}


@lru_cache(maxsize=1)
def mapa_armas() -> dict[str, dict[str, Any]]:
    """Mapeia ``id`` -> arma em ``equipamentos.json``."""
    return {str(item["id"]): item for item in carregar_equipamentos().get("armas", [])}


@lru_cache(maxsize=1)
def mapa_armaduras() -> dict[str, dict[str, Any]]:
    """Mapeia ``id`` -> armadura em ``equipamentos.json``."""
    return {str(item["id"]): item for item in carregar_equipamentos().get("armaduras", [])}


@lru_cache(maxsize=1)
def mapa_escudos() -> dict[str, dict[str, Any]]:
    """Mapeia ``id`` -> escudo em ``equipamentos.json``."""
    return {str(item["id"]): item for item in carregar_equipamentos().get("escudos", [])}


def obter_arma(arma_id: str) -> dict[str, Any]:
    """Retorna os dados de uma arma ou lança ValueError se desconhecida."""
    chave = str(arma_id or "").strip().lower()
    armas = mapa_armas()
    if chave not in armas:
        raise ValueError(f"Arma desconhecida: {arma_id!r}")
    return armas[chave]


def obter_armadura(armadura_id: str) -> dict[str, Any]:
    """Retorna os dados de uma armadura ou lança ValueError se desconhecida."""
    chave = str(armadura_id or "").strip().lower()
    armaduras = mapa_armaduras()
    if chave not in armaduras:
        raise ValueError(f"Armadura desconhecida: {armadura_id!r}")
    return armaduras[chave]


def obter_escudo(escudo_id: str) -> dict[str, Any]:
    """Retorna os dados de um escudo ou lança ValueError se desconhecido."""
    chave = str(escudo_id or "").strip().lower()
    escudos = mapa_escudos()
    if chave not in escudos:
        raise ValueError(f"Escudo desconhecido: {escudo_id!r}")
    return escudos[chave]


def _normalizar_tamanho(tamanho: str) -> str:
    return (
        str(tamanho or "Medio")
        .strip()
        .lower()
        .replace("é", "e")
        .replace("ú", "u")
    )


def capacidade_carga_forca(forca: int, tamanho: str = "Medio") -> dict[str, float]:
    """Calcula limites de carga leve/média/pesada (kg) pela Tabela 9-1."""
    forca_int = max(1, int(forca))
    fator_10 = 1
    forca_base = forca_int
    while forca_base > 29:
        forca_base -= 10
        fator_10 *= 4

    leve, media, pesada = _TABELA_CARGA_KG[forca_base]
    mult_tam = _MULT_CARGA_TAMANHO.get(_normalizar_tamanho(tamanho), 1.0)
    fator = fator_10 * mult_tam

    leve_kg = round(leve * fator, 2)
    media_kg = round(media * fator, 2)
    pesada_kg = round(pesada * fator, 2)
    return {
        "leve_max_kg": leve_kg,
        "media_max_kg": media_kg,
        "pesada_max_kg": pesada_kg,
        "levantar_acima_cabeca_kg": pesada_kg,
        "erguer_do_chao_kg": round(pesada_kg * 2.0, 2),
        "empurrar_arrastar_kg": round(pesada_kg * 5.0, 2),
    }


def avaliar_carga(
    peso_total_kg: float,
    forca: int,
    tamanho: str = "Medio",
    raca_id: str | None = None,
) -> dict[str, Any]:
    """Classifica o peso carregado e retorna limites de Destreza e penalidades."""
    peso = max(0.0, float(peso_total_kg))
    limites = capacidade_carga_forca(forca, tamanho=tamanho)
    ignora_desl = False
    if raca_id:
        ignora_desl = bool(
            obter_raca(raca_id).get("ignora_penalidade_deslocamento_armadura_carga")
        )

    if peso <= limites["leve_max_kg"]:
        categoria = "leve"
        des_max: int | None = None
        penalidade = 0
        reduz_deslocamento = False
    elif peso <= limites["media_max_kg"]:
        categoria = "media"
        des_max = 3
        penalidade = -3
        reduz_deslocamento = not ignora_desl
    elif peso <= limites["pesada_max_kg"]:
        categoria = "pesada"
        des_max = 1
        penalidade = -6
        reduz_deslocamento = not ignora_desl
    else:
        categoria = "sobrecarregado"
        des_max = 0
        penalidade = -6
        reduz_deslocamento = True

    return {
        "peso_total_kg": round(peso, 2),
        "categoria": categoria,
        "bonus_max_destreza": des_max,
        "penalidade_carga": penalidade,
        "reduz_deslocamento": reduz_deslocamento,
        "limites": limites,
    }


def _reduzir_velocidade(velocidade_m: float) -> float:
    if velocidade_m in _REDUCAO_DESLOCAMENTO:
        return _REDUCAO_DESLOCAMENTO[velocidade_m]
    return round(velocidade_m * (2.0 / 3.0), 1)


def calcular_deslocamento(
    raca_id: str,
    armadura_id: str | None = None,
    categoria_carga: str = "leve",
    classe_id: str | None = None,
    nivel: int = 1,
) -> dict[str, Any]:
    """Calcula o deslocamento tático em metros (raça, Bárbaro/Monge, armadura e carga)."""
    raca = obter_raca(raca_id)
    base_m = float(raca.get("deslocamento_m") or 9.0)
    ignora_pen = bool(raca.get("ignora_penalidade_deslocamento_armadura_carga"))

    armadura = obter_armadura(armadura_id) if armadura_id else None
    cat_arm = str(armadura.get("categoria") or "").lower() if armadura else ""
    cat_carga = str(categoria_carga or "leve").strip().lower()
    cid = str(classe_id or "").strip().lower()
    niv = max(1, int(nivel))

    bonus_classe_m = 0.0
    if cid == "barbaro" and cat_arm != "pesada" and cat_carga not in {"pesada", "sobrecarregado"}:
        bonus_classe_m = 3.0
    elif cid == "monge" and armadura is None and cat_carga == "leve":
        prog_monge = obter_classe("monge")["progressao"]
        idx = min(niv, len(prog_monge)) - 1
        bonus_classe_m = float(prog_monge[idx].get("bonus_deslocamento_m") or 0.0)

    desl = base_m + bonus_classe_m
    armadura_reduz = cat_arm in {"media", "pesada"}
    carga_reduz = cat_carga in {"media", "pesada", "sobrecarregado"}
    reducao_aplicada = False

    if cat_carga == "sobrecarregado":
        desl = 1.5
        reducao_aplicada = True
    elif (armadura_reduz or carga_reduz) and not ignora_pen:
        desl = _reduzir_velocidade(desl)
        reducao_aplicada = True

    return {
        "base_racial_m": base_m,
        "bonus_classe_m": bonus_classe_m,
        "deslocamento_efetivo_m": desl,
        "reducao_aplicada": reducao_aplicada,
        "ignora_penalidade_armadura_carga": ignora_pen,
    }


def _menor_nao_nulo(*valores: int | None) -> int | None:
    ativos = [int(v) for v in valores if v is not None]
    return min(ativos) if ativos else None


def calcular_equipamento_e_carga(
    forca: int,
    raca_id: str = "humano",
    classe_id: str | None = None,
    armadura_id: str | None = None,
    escudo_id: str | None = None,
    armas_ids: list[str] | tuple[str, ...] | None = None,
    peso_extra_kg: float = 0.0,
    nivel: int = 1,
) -> dict[str, Any]:
    """Consolida pesos, carga, penalidade efetiva, teto de Destreza, falha arcana e deslocamento."""
    raca = obter_raca(raca_id)
    armadura = obter_armadura(armadura_id) if armadura_id else None
    escudo = obter_escudo(escudo_id) if escudo_id else None
    armas = [obter_arma(aid) for aid in (armas_ids or ())]

    fator_peso = 0.5 if _normalizar_tamanho(str(raca.get("tamanho") or "Medio")) == "pequeno" else 1.0
    peso_armadura = (float(armadura["peso_kg"]) * fator_peso) if armadura else 0.0
    peso_escudo = (float(escudo["peso_kg"]) * fator_peso) if escudo else 0.0
    peso_armas = sum(float(a.get("peso_kg") or 0.0) * fator_peso for a in armas)
    peso_total = peso_armadura + peso_escudo + peso_armas + float(peso_extra_kg)

    carga = avaliar_carga(
        peso_total_kg=peso_total,
        forca=forca,
        tamanho=str(raca.get("tamanho") or "Medio"),
        raca_id=raca["id"],
    )

    pen_arm = int(armadura["penalidade_armadura"]) if armadura else 0
    pen_esc = int(escudo["penalidade_armadura"]) if escudo else 0
    pen_equipamento = pen_arm + pen_esc
    pen_efetiva = min(pen_equipamento, int(carga["penalidade_carga"]))

    des_max_efetivo = _menor_nao_nulo(
        armadura.get("bonus_max_destreza") if armadura else None,
        escudo.get("bonus_max_destreza") if escudo else None,
        carga["bonus_max_destreza"],
    )

    falha_arm = int(armadura["falha_magia_arcana_pct"]) if armadura else 0
    falha_esc = int(escudo["falha_magia_arcana_pct"]) if escudo else 0
    falha_arcana = falha_arm + falha_esc

    cid_norm = str(classe_id or "").strip().lower()
    cat_arm = str(armadura.get("categoria") or "").strip().lower() if armadura else ""
    if cid_norm in {"clerigo", "druida", "paladino", "ranger"}:
        falha_arcana_efetiva = 0
    elif cid_norm == "bardo" and cat_arm == "leve":
        falha_arcana_efetiva = falha_esc
    else:
        falha_arcana_efetiva = falha_arcana

    deslocamento = calcular_deslocamento(
        raca_id=raca["id"],
        armadura_id=armadura["id"] if armadura else None,
        categoria_carga=carga["categoria"],
        classe_id=classe_id,
        nivel=nivel,
    )

    return {
        "armadura": armadura,
        "escudo": escudo,
        "armas": armas,
        "fator_peso_tamanho": fator_peso,
        "peso_total_kg": round(peso_total, 2),
        "carga": carga,
        "penalidade_armadura_equipamento": pen_equipamento,
        "penalidade_armadura_efetiva": pen_efetiva,
        "bonus_max_destreza_efetivo": des_max_efetivo,
        "falha_magia_arcana_pct": falha_arcana,
        "falha_magia_arcana_efetiva_pct": falha_arcana_efetiva,
        "deslocamento": deslocamento,
    }
