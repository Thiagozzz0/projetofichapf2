"""Mapeamento oficial e isolado de proficiências de equipamentos por classe em Castles & Crusades (1ª Ed. BR)."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from motor.motor_cc.dados import carregar_equipamentos, mapa_classes

_TODOS = "__TODOS__"

_ARMAS_MAGO_ILUSIONISTA: tuple[str, ...] = (
    "adaga",
    "cajado",
    "clava",
    "lanca",
    "lanca_leve",
)

_ARMAS_CLERIGO: tuple[str, ...] = (
    "adaga",
    "cajado",
    "clava",
    "clava_pesada",
    "maca_estrela",
    "maca_grande",
    "maca_leve",
    "maca_pesada",
    "mangual_leve",
    "mangual_pesado",
    "martelo_guerra",
    "martelo_leve",
    "picareta_de_guerra",
    "picareta_leve",
    "picareta_pesada",
)

_ARMAS_DRUIDA: tuple[str, ...] = (
    "adaga",
    "arco_curto",
    "arco_curto_composto",
    "arco_longo",
    "arco_longo_composto",
    "cajado",
    "clava",
    "clava_pesada",
    "dardo",
    "espada_bastarda",
    "espada_cimitarra",
    "espada_cimitarra_grande",
    "espada_curta",
    "espada_duas_maos",
    "espada_falcione",
    "espada_flamberg",
    "espada_gancho",
    "espada_larga",
    "espada_larga_9_aneis",
    "espada_longa",
    "espada_rapieira",
    "flechas_12",
    "flechas_20",
    "flechas_prata_2",
    "foice_curta",
    "foice_longa",
    "funda",
    "lanca",
    "lanca_de_lobo",
    "lanca_leve",
    "lanca_longa",
    "lanca_pesada",
    "machado_mao_arremesso",
    "malho",
    "martelo_de_lucerna",
    "martelo_guerra",
    "martelo_leve",
    "pedra",
)

_ARMAS_BARDO: tuple[str, ...] = (
    "adaga",
    "arco_curto",
    "arco_curto_composto",
    "arco_longo",
    "arco_longo_composto",
    "cajado",
    "clava",
    "dardo",
    "espada_cimitarra",
    "espada_curta",
    "espada_larga",
    "espada_longa",
    "espada_rapieira",
    "flechas_12",
    "flechas_20",
    "flechas_prata_2",
    "funda",
    "lanca",
    "lanca_leve",
    "machado_mao_arremesso",
    "martelo_guerra",
    "martelo_leve",
    "pedra",
)

_ARMAS_TRAPACEIRO: tuple[str, ...] = (
    "adaga",
    "arco_curto",
    "arco_curto_composto",
    "azagaia",
    "besta_de_mao",
    "besta_leve",
    "cajado",
    "cestus",
    "chicote",
    "clava",
    "espada_curta",
    "espada_larga",
    "espada_longa",
    "faca",
    "flechas_12",
    "flechas_20",
    "flechas_prata_2",
    "foice_curta",
    "funda",
    "gato_de_nove_caudas",
    "lanca_leve",
    "maca_leve",
    "machado_mao_arremesso",
    "main_gauche",
    "manopla_farpada",
    "martelo_leve",
    "pedra",
    "porrete",
    "sodegarami",
    "virotes_12",
    "zarabatana",
)

_ARMAS_LUTADOR: tuple[str, ...] = (
    "aclis",
    "adaga",
    "alabarda",
    "arco_curto",
    "arco_curto_composto",
    "arco_longo",
    "arco_longo_composto",
    "azagaia",
    "bardiche",
    "bico_de_corvo",
    "boleadeira",
    "cajado",
    "cestus",
    "chicote",
    "clava",
    "cutelo",
    "cutelo_longo",
    "espada_cimitarra",
    "espada_cimitarra_grande",
    "espada_falcione",
    "espada_gancho",
    "espada_larga_9_aneis",
    "faca",
    "fauchard",
    "fauchard_2",
    "flechas_12",
    "flechas_20",
    "flechas_prata_2",
    "foice_curta",
    "foice_longa",
    "forcado_militar",
    "funda",
    "gancho_haste",
    "gato_de_nove_caudas",
    "glaive",
    "glaive_2",
    "guisarme",
    "katar",
    "lanca",
    "lanca_de_lobo",
    "lanca_leve",
    "lanca_longa",
    "lanca_pesada",
    "maca_leve",
    "machado_mao_arremesso",
    "mangual_leve",
    "manopla_farpada",
    "martelo_de_lucerna",
    "partisan",
    "pedra",
    "pique",
    "podao_ou_gancho",
    "poniard",
    "porrete",
    "punhal",
    "punho",
    "punhos_de_bronze",
    "ranseur",
    "sodegarami",
    "tridente",
    "zarabatana",
)

_ARMADURAS_DRUIDA: tuple[str, ...] = (
    "armadura_de_couro",
    "casaco_de_couro",
    "couro_cozido",
    "laminar_de_couro",
    "peles",
)

_ESCUDOS_DRUIDA: tuple[str, ...] = (
    "escudo_grande_de_madeira",
    "escudo_medio_de_madeira",
    "escudo_pequeno_de_madeira",
)

_ARMADURAS_BARDO: tuple[str, ...] = (
    "armadura_acolchoada",
    "armadura_de_couro",
    "camisa_de_cota_de_malha",
    "casaco_de_couro",
    "conjunto_grego",
    "conjunto_grego_2",
    "cota_de_aneis",
    "couro_cozido",
    "couro_tachado",
    "laminar_de_couro",
    "peitoral_de_aco",
    "peitoral_de_bronze",
    "peles",
)

_ARMADURAS_EXPLORADOR: tuple[str, ...] = (
    "armadura_de_couro",
    "camisa_de_cota_de_malha",
    "casaco_de_couro",
    "conjunto_grego",
    "conjunto_grego_2",
    "cota_de_aneis",
    "cota_de_escamas",
    "cota_de_malha_completa",
    "couro_cozido",
    "couro_tachado",
    "loriga_de_cota_de_malha",
    "peitoral_de_aco",
    "peitoral_de_bronze",
    "peles",
)

_ESCUDOS_ATE_MEDIO: tuple[str, ...] = (
    "broquel",
    "escudo_medio_de_aco",
    "escudo_medio_de_madeira",
    "escudo_pequeno_de_aco",
    "escudo_pequeno_de_madeira",
)

_ELMOS_BARDO: tuple[str, ...] = (
    "casquete",
    "coifa_cota_de_malha",
    "coifa_de_couro",
    "elmo_normal",
    "elmo_normando",
)

_ELMOS_ATE_NORMAL: tuple[str, ...] = (
    "barbuta",
    "benin",
    "casquete",
    "chapeu_de_guerra",
    "coifa_cota_de_malha",
    "coifa_de_couro",
    "elmo_de_pote",
    "elmo_normal",
    "elmo_normando",
)

_ARMADURAS_FURTIVO: tuple[str, ...] = (
    "armadura_acolchoada",
    "armadura_de_couro",
    "casaco_de_couro",
    "peles",
)

_ESCUDOS_PEQUENOS: tuple[str, ...] = (
    "broquel",
    "escudo_pequeno_de_aco",
    "escudo_pequeno_de_madeira",
)

_REGRAS_CLASSES: dict[str, dict[str, Any]] = {
    "barbaro": {
        "armaduras": _TODOS,
        "escudos": _TODOS,
        "elmos": _TODOS,
        "armas": _TODOS,
    },
    "bardo": {
        "armaduras": _ARMADURAS_BARDO,
        "escudos": _ESCUDOS_ATE_MEDIO,
        "elmos": _ELMOS_BARDO,
        "armas": _ARMAS_BARDO,
    },
    "cavaleiro": {
        "armaduras": _TODOS,
        "escudos": _TODOS,
        "elmos": _TODOS,
        "armas": _TODOS,
        "armas_excluidas": ("chicote", "gato_de_nove_caudas", "porrete"),
    },
    "clerigo": {
        "armaduras": _TODOS,
        "escudos": _TODOS,
        "elmos": _TODOS,
        "armas": _ARMAS_CLERIGO,
    },
    "combatente": {
        "armaduras": _TODOS,
        "escudos": _TODOS,
        "elmos": _TODOS,
        "armas": _TODOS,
    },
    "druida": {
        "armaduras": _ARMADURAS_DRUIDA,
        "escudos": _ESCUDOS_DRUIDA,
        "elmos": ("coifa_de_couro",),
        "armas": _ARMAS_DRUIDA,
    },
    "explorador": {
        "armaduras": _ARMADURAS_EXPLORADOR,
        "escudos": _ESCUDOS_ATE_MEDIO,
        "elmos": _ELMOS_ATE_NORMAL,
        "armas": _TODOS,
    },
    "ilusionista": {
        "armaduras": (),
        "escudos": (),
        "elmos": (),
        "armas": _ARMAS_MAGO_ILUSIONISTA,
    },
    "lutador": {
        "armaduras": (),
        "escudos": (),
        "elmos": (),
        "armas": _ARMAS_LUTADOR,
    },
    "mago": {
        "armaduras": (),
        "escudos": (),
        "elmos": (),
        "armas": _ARMAS_MAGO_ILUSIONISTA,
    },
    "paladino": {
        "armaduras": _TODOS,
        "escudos": _TODOS,
        "elmos": _TODOS,
        "armas": _TODOS,
    },
    "trapaceiro": {
        "armaduras": _ARMADURAS_FURTIVO,
        "escudos": _ESCUDOS_PEQUENOS,
        "elmos": ("coifa_de_couro",),
        "armas": _ARMAS_TRAPACEIRO,
    },
    "assassino": {
        "armaduras": _ARMADURAS_FURTIVO,
        "escudos": _ESCUDOS_PEQUENOS,
        "elmos": ("coifa_de_couro",),
        "armas": _TODOS,
    },
}


def _resolver_categoria(regra_val: Any, ids_catalogo: list[str], excluidos: tuple[str, ...] = ()) -> list[str]:
    excl = set(excluidos)
    if regra_val == _TODOS:
        return [iid for iid in ids_catalogo if iid not in excl]
    validos = set(ids_catalogo)
    permitidos = set(regra_val)
    return [iid for iid in ids_catalogo if iid in permitidos and iid not in excl and iid in validos]


@lru_cache(maxsize=16)
def obter_proficiencias_classe_cc(classe_id: str) -> dict[str, list[str]]:
    """Retorna os IDs exatos de armaduras, escudos, elmos e armas permitidos para uma classe."""
    cid = str(classe_id or "").strip().lower()
    if cid not in _REGRAS_CLASSES:
        raise ValueError(f"Classe desconhecida para proficiências C&C: {classe_id!r}")

    eq = carregar_equipamentos()
    ids_armaduras = [it["id"] for it in eq.get("armaduras", [])]
    ids_escudos = [it["id"] for it in eq.get("escudos", [])]
    ids_elmos = [it["id"] for it in eq.get("elmos", [])]
    ids_armas = [it["id"] for it in eq.get("armas_corpo_a_corpo", [])] + [
        it["id"] for it in eq.get("armas_projeteis", [])
    ]

    regra = _REGRAS_CLASSES[cid]
    return {
        "armaduras": _resolver_categoria(regra["armaduras"], ids_armaduras),
        "escudos": _resolver_categoria(regra["escudos"], ids_escudos),
        "elmos": _resolver_categoria(regra["elmos"], ids_elmos),
        "armas": _resolver_categoria(regra["armas"], ids_armas, regra.get("armas_excluidas", ())),
    }


def obter_proficiencias_combinadas_cc(modo_classe: str, classes_ids: list[str]) -> dict[str, list[str]]:
    """Combina proficiências conforme Classe Única, Multiclasse ou Classe-e-Meia (escudo apenas pela principal)."""
    classes = mapa_classes()
    validas = [cid for cid in classes_ids if cid in classes]
    if not validas:
        raise ValueError("Nenhuma classe válida informada para combinar proficiências.")

    modo = str(modo_classe or "simples").strip().lower()
    if modo == "simples" or len(validas) == 1:
        return obter_proficiencias_classe_cc(validas[0])

    eq = carregar_equipamentos()
    ordem_cat = {
        "armaduras": [it["id"] for it in eq.get("armaduras", [])],
        "escudos": [it["id"] for it in eq.get("escudos", [])],
        "elmos": [it["id"] for it in eq.get("elmos", [])],
        "armas": [it["id"] for it in eq.get("armas_corpo_a_corpo", [])] + [
            it["id"] for it in eq.get("armas_projeteis", [])
        ],
    }

    conjuntos: dict[str, set[str]] = {"armaduras": set(), "escudos": set(), "elmos": set(), "armas": set()}
    for idx, cid in enumerate(validas):
        prof = obter_proficiencias_classe_cc(cid)
        conjuntos["armaduras"].update(prof["armaduras"])
        conjuntos["elmos"].update(prof["elmos"])
        conjuntos["armas"].update(prof["armas"])
        if modo != "classe_e_meia" or idx == 0:
            conjuntos["escudos"].update(prof["escudos"])

    return {
        cat: [iid for iid in ordem_cat[cat] if iid in conjuntos[cat]]
        for cat in ("armaduras", "escudos", "elmos", "armas")
    }
