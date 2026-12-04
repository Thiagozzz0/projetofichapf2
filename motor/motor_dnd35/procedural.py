"""Orquestrador completo de ficha (Manual/Híbrida) e Gerador Procedural de Nível 1 (D&D 3.5)."""

from __future__ import annotations

import random
from typing import Any

from .atributos import (
    calcular_atributos_finais,
    rolar_atributos_dnd35,
    sugerir_alocacao_atributos,
    sugerir_point_buy,
)
from .classes import (
    calcular_classe_nivel_1,
    calcular_pontos_pericia_nivel_1,
    obter_classe,
)
from .combate import calcular_combate_nivel_1
from .dados import listar_classes, listar_racas
from .equipamentos import calcular_equipamento_e_carga
from .magias import calcular_falha_magia_arcana, sugerir_magias_nivel_1
from .pericias import calcular_pericias_personagem, sugerir_distribuicao_pericias
from .racas import obter_raca
from .talentos import sugerir_talentos_nivel_1, validar_selecao_talentos

_PERFIS_CLASSE_NV1: dict[str, dict[str, Any]] = {
    "barbaro": {
        "prioridades_atributos": ("forca", "constituicao", "destreza", "sabedoria", "inteligencia", "carisma"),
        "prioridades_pericias": ("sobrevivencia", "saltar", "intimidacao", "ouvir", "escalar"),
        "tendencia_padrao": "CN",
        "armadura": "gibao_de_peles",
        "escudo": None,
        "armas": ("machado_grande", "azagaia"),
    },
    "bardo": {
        "prioridades_atributos": ("carisma", "destreza", "inteligencia", "constituicao", "sabedoria", "forca"),
        "prioridades_pericias": ("atuacao", "diplomacia", "blefar", "concentracao", "usar_instrumento_magico", "ouvir"),
        "tendencia_padrao": "CB",
        "armadura": "couro_batido",
        "escudo": None,
        "armas": ("sabre", "arco_curto"),
    },
    "clerigo": {
        "prioridades_atributos": ("sabedoria", "constituicao", "forca", "carisma", "destreza", "inteligencia"),
        "prioridades_pericias": ("concentracao", "cura", "conhecimento_religiao", "diplomacia"),
        "tendencia_padrao": "NB",
        "armadura": "brunea",
        "escudo": "escudo_grande_de_madeira",
        "armas": ("maca_pesada", "besta_leve"),
    },
    "druida": {
        "prioridades_atributos": ("sabedoria", "constituicao", "destreza", "inteligencia", "forca", "carisma"),
        "prioridades_pericias": ("concentracao", "sobrevivencia", "conhecimento_natureza", "adestrar_animais", "ouvir"),
        "tendencia_padrao": "N",
        "armadura": "couro",
        "escudo": "escudo_pequeno_de_madeira",
        "armas": ("cimitarra", "funda"),
    },
    "feiticeiro": {
        "prioridades_atributos": ("carisma", "destreza", "constituicao", "inteligencia", "sabedoria", "forca"),
        "prioridades_pericias": ("concentracao", "identificar_magia", "blefar", "conhecimento_arcano"),
        "tendencia_padrao": "CB",
        "armadura": None,
        "escudo": None,
        "armas": ("besta_leve", "adaga"),
    },
    "guerreiro": {
        "prioridades_atributos": ("forca", "constituicao", "destreza", "sabedoria", "inteligencia", "carisma"),
        "prioridades_pericias": ("intimidacao", "escalar", "saltar", "natacao"),
        "tendencia_padrao": "LN",
        "armadura": "brunea",
        "escudo": "escudo_grande_de_metal",
        "armas": ("espada_longa", "arco_curto"),
    },
    "ladino": {
        "prioridades_atributos": ("destreza", "inteligencia", "constituicao", "carisma", "sabedoria", "forca"),
        "prioridades_pericias": (
            "abrir_fechaduras",
            "desarmar_dispositivos",
            "esconder_se",
            "furtividade",
            "procurar",
            "observar",
            "ouvir",
            "acrobacia",
        ),
        "tendencia_padrao": "CN",
        "armadura": "couro",
        "escudo": None,
        "armas": ("espada_curta", "arco_curto", "adaga"),
    },
    "mago": {
        "prioridades_atributos": ("inteligencia", "destreza", "constituicao", "sabedoria", "carisma", "forca"),
        "prioridades_pericias": ("concentracao", "identificar_magia", "conhecimento_arcano", "decifrar_escrita"),
        "tendencia_padrao": "NB",
        "armadura": None,
        "escudo": None,
        "armas": ("besta_leve", "bordao"),
    },
    "monge": {
        "prioridades_atributos": ("sabedoria", "destreza", "forca", "constituicao", "inteligencia", "carisma"),
        "prioridades_pericias": ("acrobacia", "saltar", "esconder_se", "furtividade", "ouvir", "observar"),
        "tendencia_padrao": "LN",
        "armadura": None,
        "escudo": None,
        "armas": ("ataque_desarmado", "kama", "funda"),
    },
    "paladino": {
        "prioridades_atributos": ("forca", "carisma", "sabedoria", "constituicao", "destreza", "inteligencia"),
        "prioridades_pericias": ("concentracao", "cura", "diplomacia", "cavalgar", "conhecimento_religiao"),
        "tendencia_padrao": "LB",
        "armadura": "brunea",
        "escudo": "escudo_grande_de_metal",
        "armas": ("espada_longa", "adaga"),
    },
    "ranger": {
        "prioridades_atributos": ("destreza", "sabedoria", "constituicao", "forca", "inteligencia", "carisma"),
        "prioridades_pericias": ("sobrevivencia", "esconder_se", "furtividade", "observar", "ouvir", "procurar"),
        "tendencia_padrao": "NB",
        "armadura": "couro_batido",
        "escudo": None,
        "armas": ("arco_longo", "espada_curta"),
    },
}

_NOMES_FALLBACK = (
    "Aldric",
    "Lyra",
    "Thorin",
    "Elara",
    "Garrick",
    "Seraphina",
    "Kaelen",
    "Rowan",
    "Dorian",
    "Miriel",
)


def _escolher_nome_sugerido(raca_id: str, rng: random.Random) -> str:
    raca = obter_raca(raca_id)
    nomes_cfg = raca.get("nomes_sugeridos") or {}
    candidatos: list[str] = []
    if isinstance(nomes_cfg, dict):
        for lista in nomes_cfg.values():
            if isinstance(lista, list):
                candidatos.extend(str(n) for n in lista if str(n).strip())
    elif isinstance(nomes_cfg, list):
        candidatos.extend(str(n) for n in nomes_cfg if str(n).strip())

    if not candidatos:
        candidatos = list(_NOMES_FALLBACK)
    return rng.choice(candidatos)


def gerar_ficha_dnd35_nivel_1(payload: dict[str, Any]) -> dict[str, Any]:
    """Monta e valida uma ficha completa de D&D 3.5 no 1º nível (manual ou híbrida)."""
    if not isinstance(payload, dict):
        raise TypeError("payload deve ser um dicionário.")

    classe_id = str(payload.get("classe_id") or "guerreiro").strip().lower()
    raca_id = str(payload.get("raca_id") or "humano").strip().lower()
    classe = obter_classe(classe_id)
    raca = obter_raca(raca_id)
    perfil = _PERFIS_CLASSE_NV1[classe["id"]]

    nome = str(payload.get("nome") or f"{raca['nome']} {classe['nome']}").strip()
    tendencia = str(payload.get("tendencia") or perfil["tendencia_padrao"]).strip().upper()
    metodo_atributos = str(payload.get("metodo_atributos") or "manual").strip()

    atributos_base = payload.get("atributos_base")
    if atributos_base is None:
        pb = sugerir_point_buy(perfil["prioridades_atributos"], pontos_disponiveis=25)
        atributos_base = pb["atributos"]

    atributos_finais = calcular_atributos_finais(
        atributos_base=atributos_base,
        raca_id=raca["id"],
        nivel=1,
    )

    bba = int(classe["progressao"][0]["bba"])
    mod_int = int(atributos_finais["atributos"]["inteligencia"]["modificador"])
    pontos_pericia_total = calcular_pontos_pericia_nivel_1(
        classe["id"], mod_inteligencia=mod_int, raca_id=raca["id"]
    )["total"]

    graduacoes_input = payload.get("graduacoes_pericias")
    if graduacoes_input is None:
        graduacoes_uso = sugerir_distribuicao_pericias(
            classe["id"],
            pontos_disponiveis=pontos_pericia_total,
            prioridades=perfil["prioridades_pericias"],
            nivel=1,
        )["graduacoes"]
    else:
        graduacoes_uso = dict(graduacoes_input)

    # Talentos: valida seleção manual se informada, caso contrário sugere automaticamente
    if "talentos_escolhidos" in payload or "talento_bonus_classe" in payload:
        talentos_res = validar_selecao_talentos(
            classe_id=classe["id"],
            atributos_finais=atributos_finais,
            bba=bba,
            talentos_escolhidos=payload.get("talentos_escolhidos") or [],
            raca_id=raca["id"],
            nivel=1,
            graduacoes_pericias=graduacoes_uso,
            talento_bonus_classe=payload.get("talento_bonus_classe"),
        )
    else:
        talentos_res = sugerir_talentos_nivel_1(
            classe_id=classe["id"],
            atributos_finais=atributos_finais,
            bba=bba,
            raca_id=raca["id"],
            graduacoes_pericias=graduacoes_uso,
        )

    mods_tal = talentos_res["modificadores"]

    armadura_id = payload.get("armadura_id") if "armadura_id" in payload else perfil["armadura"]
    escudo_id = payload.get("escudo_id") if "escudo_id" in payload else perfil["escudo"]
    armas_ids = list(payload.get("armas_ids")) if "armas_ids" in payload else list(perfil["armas"])
    peso_extra_kg = float(payload.get("peso_extra_kg") or 0.0)

    equip_previa = calcular_equipamento_e_carga(
        forca=int(atributos_finais["atributos"]["forca"]["total"]),
        raca_id=raca["id"],
        classe_id=classe["id"],
        armadura_id=armadura_id,
        escudo_id=escudo_id,
        armas_ids=armas_ids,
        peso_extra_kg=peso_extra_kg,
    )

    classe_res = calcular_classe_nivel_1(
        classe_id=classe["id"],
        atributos_finais=atributos_finais,
        raca_id=raca["id"],
        tendencia=tendencia,
        modo_ouro=str(payload.get("modo_ouro") or "media"),
        seed_ouro=payload.get("seed_ouro"),
        modificadores_pv=mods_tal["pv"],
        modificadores_resistencias=mods_tal["resistencias"],
    )

    pericias_res = calcular_pericias_personagem(
        classe_id=classe["id"],
        atributos_finais=atributos_finais,
        graduacoes=graduacoes_uso,
        raca_id=raca["id"],
        nivel=1,
        penalidade_armadura=equip_previa["penalidade_armadura_efetiva"],
        modificadores_extras=mods_tal["pericias"],
        pontos_disponiveis=classe_res["pontos_pericia"]["total"],
    )

    combate_res = calcular_combate_nivel_1(
        atributos_finais=atributos_finais,
        bba=bba,
        raca_id=raca["id"],
        classe_id=classe["id"],
        armadura_id=armadura_id,
        escudo_id=escudo_id,
        armas_ids=armas_ids,
        peso_extra_kg=peso_extra_kg,
        talentos_possuidos=talentos_res["talentos_finais"],
        modificadores_ca=mods_tal["ca"],
        modificadores_iniciativa=mods_tal["iniciativa"],
    )

    magia_res = sugerir_magias_nivel_1(
        classe_id=classe["id"],
        atributos_finais=atributos_finais,
        dominios_ids=payload.get("dominios_ids"),
    )
    if magia_res.get("conjura"):
        magia_res["falha_magia_arcana_pct"] = calcular_falha_magia_arcana(
            classe["id"], armadura_id=armadura_id, escudo_id=escudo_id
        )

    return {
        "sistema": "D&D 3.5",
        "marco": "nivel_1",
        "cabecalho": {
            "nome": nome,
            "raca_id": raca["id"],
            "raca_nome": raca["nome"],
            "classe_id": classe["id"],
            "classe_nome": classe["nome"],
            "nivel": 1,
            "tendencia": tendencia,
            "metodo_atributos": metodo_atributos,
            "tamanho": raca["tamanho"],
        },
        "atributos": atributos_finais,
        "classe": classe_res,
        "pericias": pericias_res,
        "talentos": talentos_res,
        "combate": combate_res,
        "magia": magia_res,
    }


def gerar_personagem_procedural_dnd35(
    classe_id: str | None = None,
    raca_id: str | None = None,
    metodo_atributos: str = "padrao_4d6_descarta_menor",
    orcamento_pontos: int | None = None,
    seed: int | str | None = None,
    nome: str | None = None,
) -> dict[str, Any]:
    """Gera um personagem completo pronto para jogo no 1º nível de forma reproduzível."""
    rng = random.Random(seed)
    classes_disp = [c["id"] for c in listar_classes()]
    racas_disp = [r["id"] for r in listar_racas()]

    cid = str(classe_id).strip().lower() if classe_id else rng.choice(classes_disp)
    rid = str(raca_id).strip().lower() if raca_id else rng.choice(racas_disp)
    obter_classe(cid)
    obter_raca(rid)

    perfil = _PERFIS_CLASSE_NV1[cid]
    nome_final = nome or _escolher_nome_sugerido(rid, rng)
    seed_sub = rng.randint(1, 10_000_000)

    rolagem = rolar_atributos_dnd35(
        metodo=metodo_atributos,
        seed=seed_sub,
        orcamento_pontos=orcamento_pontos,
    )
    categoria = rolagem["categoria"]

    if categoria == "compra_pontos":
        pb = sugerir_point_buy(
            perfil["prioridades_atributos"],
            pontos_disponiveis=int(rolagem["pontos_disponiveis"]),
        )
        atributos_base = pb["atributos"]
    elif "atributos_em_ordem" in rolagem:
        atributos_base = dict(rolagem["atributos_em_ordem"])
    else:
        atributos_base = sugerir_alocacao_atributos(
            rolagem["valores"],
            perfil["prioridades_atributos"],
        )

    ficha = gerar_ficha_dnd35_nivel_1(
        {
            "nome": nome_final,
            "classe_id": cid,
            "raca_id": rid,
            "tendencia": perfil["tendencia_padrao"],
            "metodo_atributos": metodo_atributos,
            "atributos_base": atributos_base,
            "modo_ouro": "rolar",
            "seed_ouro": seed_sub,
        }
    )
    ficha["rolagem_atributos"] = rolagem
    return ficha
