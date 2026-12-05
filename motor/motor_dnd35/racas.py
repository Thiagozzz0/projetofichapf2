"""Regras raciais, tamanho, deslocamento, idiomas e bônus de D&D 3.5."""

from __future__ import annotations

from typing import Any

from .bonus import Modificador
from .dados import mapa_racas

_MAPA_BONUS_RESISTENCIA = {
    "todos": (
        ("fortitude", "reflexos", "vontade"),
        "racial",
        None,
    ),
    "medo_moral": (
        ("vontade",),
        "moral",
        "contra medo",
    ),
    "veneno": (
        ("fortitude",),
        "racial",
        "contra venenos",
    ),
    "magias_e_similares": (
        ("fortitude", "reflexos", "vontade"),
        "racial",
        "contra magias e efeitos similares",
    ),
    "encantamento": (
        ("vontade",),
        "racial",
        "contra encantamentos",
    ),
    "ilusoes": (
        ("fortitude", "reflexos", "vontade"),
        "racial",
        "contra ilusões",
    ),
}


def obter_raca(raca_id: str) -> dict[str, Any]:
    """Retorna os dados brutos de uma raça ou lança ValueError se desconhecida."""
    chave = str(raca_id or "").strip().lower()
    racas = mapa_racas()
    if chave not in racas:
        raise ValueError(f"Raça desconhecida: {raca_id!r}")
    return racas[chave]


def modificadores_resistencia_raciais(raca_id: str) -> dict[str, list[Modificador]]:
    """Converte ``bonus_resistencias`` da raça em modificadores tipados por resistência."""
    raca = obter_raca(raca_id)
    nome = str(raca.get("nome") or raca_id)
    fonte = f"Raça: {nome}"
    resultado: dict[str, list[Modificador]] = {
        "fortitude": [],
        "reflexos": [],
        "vontade": [],
    }

    bonus_res = raca.get("bonus_resistencias") or {}
    for chave, valor in bonus_res.items():
        val_int = int(valor)
        if val_int == 0:
            continue
        regra = _MAPA_BONUS_RESISTENCIA.get(str(chave))
        if regra is None:
            raise ValueError(f"Chave desconhecida em bonus_resistencias de {raca_id!r}: {chave!r}")
        alvos, tipo, condicao = regra
        for alvo in alvos:
            resultado[alvo].append(
                Modificador(valor=val_int, tipo=tipo, fonte=fonte, condicao=condicao)
            )
    return resultado


def calcular_tracos_raciais(
    raca_id: str,
    mod_inteligencia: int = 0,
    nivel: int = 1,
) -> dict[str, Any]:
    """Consolida os traços, idiomas, tamanho, deslocamento e bônus de uma raça."""
    niv = int(nivel)
    if niv < 1:
        raise ValueError(f"Nível inválido: {nivel!r}. Deve ser >= 1.")

    raca = obter_raca(raca_id)
    extras_nv1 = int(raca.get("pontos_pericia_extras_nivel_1") or 0)
    extras_por_nivel = int(raca.get("pontos_pericia_extras_por_nivel") or 0)
    extras_total = extras_nv1 + extras_por_nivel * (niv - 1)

    raw_idiomas_perm = raca.get("idiomas_adicionais_permitidos")
    if isinstance(raw_idiomas_perm, str):
        idiomas_perm = [raw_idiomas_perm] if raw_idiomas_perm.strip() else []
    elif isinstance(raw_idiomas_perm, list):
        idiomas_perm = [str(x) for x in raw_idiomas_perm if str(x).strip()]
    else:
        idiomas_perm = []

    raw_hsm = raca.get("habilidades_similares_magia")
    if isinstance(raw_hsm, dict):
        habilidades_similares: dict[str, Any] | list[Any] | None = dict(raw_hsm)
    elif isinstance(raw_hsm, list):
        habilidades_similares = list(raw_hsm)
    else:
        habilidades_similares = None

    mods_res = modificadores_resistencia_raciais(raca_id)
    return {
        "id": raca["id"],
        "nome": raca["nome"],
        "tamanho": raca["tamanho"],
        "modificadores_tamanho": dict(raca.get("modificadores_tamanho") or {}),
        "deslocamento_m": raca.get("deslocamento_m"),
        "ignora_penalidade_deslocamento_armadura_carga": bool(
            raca.get("ignora_penalidade_deslocamento_armadura_carga")
        ),
        "visao": raca.get("visao"),
        "classe_favorecida": raca.get("classe_favorecida"),
        "talento_adicional_nivel_1": int(raca.get("talento_adicional_nivel_1") or 0),
        "pontos_pericia_extras_nivel_1": extras_nv1,
        "pontos_pericia_extras_total": extras_total,
        "idiomas_basicos": list(raca.get("idiomas_basicos") or []),
        "idiomas_adicionais_qtd": max(0, int(mod_inteligencia)),
        "idiomas_adicionais_permitidos": idiomas_perm,
        "proficiencias_armas_raciais": list(raca.get("proficiencias_armas_raciais") or []),
        "familiaridade_armas": list(raca.get("familiaridade_armas") or []),
        "imunidades": list(raca.get("imunidades") or []),
        "habilidades_similares_magia": habilidades_similares,
        "bonus_pericias": dict(raca.get("bonus_pericias") or {}),
        "bonus_resistencias_modificadores": {
            res_nome: [m.to_dict() for m in lista]
            for res_nome, lista in mods_res.items()
        },
        "bonus_ataque_especial": list(raca.get("bonus_ataque_especial") or []),
        "bonus_ca_esquiva_especial": list(raca.get("bonus_ca_esquiva_especial") or []),
        "tracos_raciais": list(raca.get("tracos_raciais") or []),
    }
