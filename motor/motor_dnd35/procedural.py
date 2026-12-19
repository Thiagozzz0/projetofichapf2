"""Orquestrador completo de ficha (Manual/Híbrida) e Gerador Procedural de Nível 1 (D&D 3.5)."""

from __future__ import annotations

import random
from typing import Any

from .atributos import (
    aumentos_permitidos_por_nivel,
    calcular_atributos_finais,
    calcular_custo_point_buy,
    rolar_atributos_dnd35,
    sugerir_alocacao_atributos,
    sugerir_point_buy,
)
from .bonus import Modificador
from .classes import (
    REGRAS_PV_DND35,
    calcular_classe,
    calcular_nivel_conjurador,
    calcular_pontos_pericia,
    obter_classe,
)
from .combate import calcular_combate
from .dados import (
    carregar_descricao,
    carregar_equipamentos,
    carregar_pericias,
    listar_classes,
    listar_dominios,
    listar_metodos_atributos,
    listar_pericias,
    listar_racas,
    listar_talentos,
    mapa_metodos_atributos,
)
from .equipamentos import calcular_equipamento_e_carga
from .magias import (
    calcular_conjuracao,
    calcular_falha_magia_arcana,
    listar_magias_classe,
    sugerir_magias,
)
from .pericias import calcular_pericias_personagem, sugerir_distribuicao_pericias
from .racas import obter_raca
from .talentos import sugerir_talentos, validar_selecao_talentos
from .validacoes import coletar_avisos_regras_nivel_1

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
            "operar_mecanismo",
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


def _serializar_modificadores(mods: Any) -> Any:
    """Converte instâncias de Modificador em dicionários JSON-compatíveis."""
    if isinstance(mods, Modificador):
        return mods.to_dict()
    if isinstance(mods, list):
        return [_serializar_modificadores(item) for item in mods]
    if isinstance(mods, tuple):
        return [_serializar_modificadores(item) for item in mods]
    if isinstance(mods, dict):
        return {k: _serializar_modificadores(v) for k, v in mods.items()}
    return mods


def _rotulo_metodo_atributos(metodo_id: str) -> str:
    if metodo_id == "manual":
        return "Manual (Valores Informados)"
    mapa = mapa_metodos_atributos()
    if metodo_id in mapa:
        return str(mapa[metodo_id].get("nome") or metodo_id)
    return metodo_id


def _aplicar_magias_escolhidas(
    classe_id: str,
    atributos_finais: dict[str, Any],
    dominios_ids: list[str] | tuple[str, ...] | None,
    magias_escolhidas: dict[str, Any],
    magias_preparadas: dict[str, Any] | None = None,
    nivel: int = 1,
) -> dict[str, Any]:
    """Valida e aplica seleção manual de magias (círculos 0 a 3) sobre a conjuração."""
    if not isinstance(magias_escolhidas, dict):
        raise TypeError("magias_escolhidas deve ser um dicionário indexado por círculo ('0', '1', ...).")

    doms_uso = list(dominios_ids) if dominios_ids else ([] if classe_id != "clerigo" else ["da_cura", "do_bem"])
    info = calcular_conjuracao(
        classe_id=classe_id,
        atributos_finais=atributos_finais,
        dominios_ids=doms_uso if classe_id == "clerigo" else None,
        nivel=nivel,
    )
    if not info.get("conjura"):
        return {
            **info,
            "conhecidas_sugeridas": {},
            "preparadas_sugeridas": {},
        }

    estilo = str(info.get("estilo") or "")
    conhecidas_max = info.get("magias_conhecidas_max")
    espacos = info["espacos_por_circulo"]
    conhecidas_res: dict[str, list[dict[str, Any]]] = {}
    preparadas_res: dict[str, list[dict[str, Any]]] = {}

    for circ_str, dados_esp in espacos.items():
        circ = int(circ_str)
        escolhidas_raw = magias_escolhidas.get(circ_str)
        if escolhidas_raw is None:
            escolhidas_raw = magias_escolhidas.get(circ)  # type: ignore[arg-type]
        escolhidas_ids = [str(x).strip().lower() for x in (escolhidas_raw or []) if str(x).strip()]

        if dados_esp["bloqueado_por_atributo"]:
            if escolhidas_ids:
                raise ValueError(
                    f"Atributo insuficiente para o {circ}º círculo (mínimo {dados_esp['atributo_minimo']})."
                )
            conhecidas_res[circ_str] = []
            preparadas_res[circ_str] = []
            continue

        lista_classe = listar_magias_classe(classe_id, circulo=circ)
        por_id = {str(m.get("magia_id") or m.get("id")): m for m in lista_classe}
        itens_escolhidos: list[dict[str, Any]] = []
        for mid in escolhidas_ids:
            if mid not in por_id:
                raise ValueError(f"Magia '{mid}' não pertence à lista de {circ}º círculo de {classe_id}.")
            itens_escolhidos.append(por_id[mid])

        if isinstance(conhecidas_max, dict):
            limite_conh = int(conhecidas_max.get(circ_str) or 0)
            if len(set(escolhidas_ids)) != len(escolhidas_ids):
                raise ValueError(f"Magias conhecidas do {circ}º círculo não podem se repetir.")
            if len(itens_escolhidos) > limite_conh:
                raise ValueError(
                    f"Excesso de magias conhecidas no {circ}º círculo: {len(itens_escolhidos)} > {limite_conh}."
                )
            conhecidas_res[circ_str] = itens_escolhidos
        else:
            conhecidas_res[circ_str] = lista_classe

        if estilo == "preparada_grimorio":
            qtd_prep = (
                0
                if dados_esp.get("sem_espacos_bonus")
                else (int(dados_esp["espacos_base"]) + int(dados_esp["espacos_bonus"]))
            )
            prep_raw = None
            if isinstance(magias_preparadas, dict):
                prep_raw = magias_preparadas.get(circ_str) or magias_preparadas.get(circ)  # type: ignore[arg-type]
            if prep_raw is not None:
                prep_ids = [str(x).strip().lower() for x in prep_raw if str(x).strip()]
                if len(prep_ids) > qtd_prep:
                    raise ValueError(
                        f"Excesso de magias preparadas no {circ}º círculo: {len(prep_ids)} > {qtd_prep}."
                    )
                grimorio_ids = {str(m.get("magia_id") or m.get("id")) for m in conhecidas_res[circ_str]}
                for pid in prep_ids:
                    if pid not in grimorio_ids:
                        raise ValueError(f"Magia preparada '{pid}' não consta no grimório do {circ}º círculo.")
                preparadas_res[circ_str] = [por_id[pid] for pid in prep_ids]
            else:
                preparadas_res[circ_str] = itens_escolhidos[:qtd_prep]
        elif estilo.startswith("preparada"):
            qtd_prep = (
                0
                if dados_esp.get("sem_espacos_bonus")
                else (int(dados_esp["espacos_base"]) + int(dados_esp["espacos_bonus"]))
            )
            if len(itens_escolhidos) > qtd_prep:
                raise ValueError(
                    f"Excesso de magias preparadas no {circ}º círculo: {len(itens_escolhidos)} > {qtd_prep}."
                )
            preparadas_res[circ_str] = itens_escolhidos

    return {
        **info,
        "conhecidas_sugeridas": conhecidas_res,
        "preparadas_sugeridas": preparadas_res,
    }


def gerar_ficha_dnd35(payload: dict[str, Any]) -> dict[str, Any]:
    """Monta e valida uma ficha completa de D&D 3.5 para níveis 1 a 5 (manual ou híbrida)."""
    if not isinstance(payload, dict):
        raise TypeError("payload deve ser um dicionário.")

    niv = int(payload.get("nivel") or 1)
    if not (1 <= niv <= 5):
        raise ValueError(f"Nível inválido ({niv}); o marco atual suporta níveis de 1 a 5.")

    classe_id = str(payload.get("classe_id") or "guerreiro").strip().lower()
    raca_id = str(payload.get("raca_id") or "humano").strip().lower()
    classe = obter_classe(classe_id)
    raca = obter_raca(raca_id)
    perfil = _PERFIS_CLASSE_NV1[classe["id"]]

    regra_pv = str(payload.get("regra_pv") or "dado_cheio").strip().lower()
    if regra_pv not in REGRAS_PV_DND35:
        raise ValueError(f"Regra de PV inválida: {regra_pv!r}. Opções: {sorted(REGRAS_PV_DND35)}.")

    nome = str(payload.get("nome") or f"{raca['nome']} {classe['nome']}").strip()
    tendencia = str(payload.get("tendencia") or perfil["tendencia_padrao"]).strip().upper()
    metodo_atributos = str(payload.get("metodo_atributos") or "manual").strip()
    metodo_atributos_nome = _rotulo_metodo_atributos(metodo_atributos)
    jogador = str(payload.get("jogador") or "").strip()
    deus = str(payload.get("deus") or "").strip()
    idade = str(payload.get("idade") or "").strip()
    sexo = str(payload.get("sexo") or "").strip()
    altura = str(payload.get("altura") or "").strip()
    peso = str(payload.get("peso") or "").strip()
    olhos = str(payload.get("olhos") or "").strip()
    cabelo = str(payload.get("cabelo") or "").strip()
    pele = str(payload.get("pele") or "").strip()

    atributos_base = payload.get("atributos_base")
    orcamento_pb: int | None = None
    if metodo_atributos == "compra_por_pontos_padrao":
        orcamento_pb = 25
    elif metodo_atributos == "compra_por_pontos_opcional":
        orc_raw = payload.get("orcamento_pontos")
        orcamento_pb = int(orc_raw) if orc_raw not in (None, "") else 28
        permitidos_pb = [int(p) for p in (mapa_metodos_atributos()["compra_por_pontos_opcional"]["parametros"]["pontos_disponiveis"])]
        if orcamento_pb not in permitidos_pb:
            raise ValueError(
                f"Orçamento {orcamento_pb} inválido para 'compra_por_pontos_opcional'; permitidos: {permitidos_pb}."
            )

    if atributos_base is None:
        pb = sugerir_point_buy(perfil["prioridades_atributos"], pontos_disponiveis=orcamento_pb or 25)
        atributos_base = pb["atributos"]
    elif orcamento_pb is not None:
        pb_val = calcular_custo_point_buy(atributos_base, pontos_disponiveis=orcamento_pb)
        if not pb_val["valido"]:
            raise ValueError("; ".join(pb_val["erros"]))

    aumentos_nivel_raw = payload.get("aumentos_nivel")
    aumento_atr_nv4 = str(payload.get("aumento_atributo_nv4") or "").strip().lower()
    aumentos_uso: dict[str, int] | None = None
    max_aumentos = aumentos_permitidos_por_nivel(niv)
    if isinstance(aumentos_nivel_raw, dict) and sum(int(v or 0) for v in aumentos_nivel_raw.values()) > 0:
        aumentos_uso = {str(k): int(v) for k, v in aumentos_nivel_raw.items() if int(v or 0) > 0}
    elif max_aumentos > 0:
        if aumento_atr_nv4:
            aumentos_uso = {aumento_atr_nv4: max_aumentos}
        else:
            aumentos_uso = {perfil["prioridades_atributos"][0]: max_aumentos}

    atributos_finais = calcular_atributos_finais(
        atributos_base=atributos_base,
        raca_id=raca["id"],
        nivel=niv,
        aumentos_nivel=aumentos_uso,
    )

    bba = int(classe["progressao"][niv - 1]["bba"])
    mod_int = int(atributos_finais["atributos"]["inteligencia"]["modificador"])
    pontos_pericia_total = calcular_pontos_pericia(
        classe["id"], mod_inteligencia=mod_int, raca_id=raca["id"], nivel=niv
    )["total"]

    graduacoes_input = payload.get("graduacoes_pericias")
    if graduacoes_input is None:
        graduacoes_uso = sugerir_distribuicao_pericias(
            classe["id"],
            pontos_disponiveis=pontos_pericia_total,
            prioridades=perfil["prioridades_pericias"],
            nivel=niv,
        )["graduacoes"]
    else:
        graduacoes_uso = dict(graduacoes_input)

    # Talentos: valida seleção manual se informada, caso contrário sugere automaticamente
    nivel_conjurador = calcular_nivel_conjurador(classe["id"], nivel=niv)
    talentos_especializacoes = payload.get("talentos_especializacoes")
    tem_bonus_manual = ("talentos_bonus_classe" in payload) or ("talento_bonus_classe" in payload)
    if (
        "talentos_escolhidos" in payload
        or tem_bonus_manual
        or talentos_especializacoes is not None
    ):
        talentos_res = validar_selecao_talentos(
            classe_id=classe["id"],
            atributos_finais=atributos_finais,
            bba=bba,
            talentos_escolhidos=payload.get("talentos_escolhidos") or [],
            raca_id=raca["id"],
            nivel=niv,
            nivel_conjurador=nivel_conjurador,
            graduacoes_pericias=graduacoes_uso,
            talento_bonus_classe=payload.get("talento_bonus_classe"),
            talentos_bonus_classe=payload.get("talentos_bonus_classe"),
            talentos_especializacoes=talentos_especializacoes,
        )
    else:
        talentos_res = sugerir_talentos(
            classe_id=classe["id"],
            atributos_finais=atributos_finais,
            bba=bba,
            raca_id=raca["id"],
            nivel=niv,
            nivel_conjurador=nivel_conjurador,
            graduacoes_pericias=graduacoes_uso,
        )

    mods_tal = talentos_res["modificadores"]

    dominios_uso = (
        list(payload.get("dominios_ids"))
        if payload.get("dominios_ids")
        else (["da_cura", "do_bem"] if classe["id"] == "clerigo" else [])
    )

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
        nivel=niv,
    )

    seed_pv = payload.get("seed_pv") if payload.get("seed_pv") is not None else payload.get("seed_ouro")
    classe_res = calcular_classe(
        classe_id=classe["id"],
        atributos_finais=atributos_finais,
        raca_id=raca["id"],
        nivel=niv,
        tendencia=tendencia,
        regra_pv=regra_pv,
        seed_pv=seed_pv,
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
        nivel=niv,
        penalidade_armadura=equip_previa["penalidade_armadura_efetiva"],
        modificadores_extras=mods_tal["pericias"],
        pontos_disponiveis=classe_res["pontos_pericia"]["total"],
        deslocamento_efetivo_m=equip_previa["deslocamento"]["deslocamento_efetivo_m"],
    )

    combate_res = calcular_combate(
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
        modificadores_agarrar=mods_tal["agarrar"],
        dominios_ids=dominios_uso,
        deus=deus,
        modificadores_ataque_armas=mods_tal.get("ataque_armas"),
        modificadores_dano_armas=mods_tal.get("dano_armas"),
        modificadores_ataque_distancia=mods_tal.get("ataque_distancia"),
        modificadores_dano_distancia=mods_tal.get("dano_distancia"),
        talentos_especializacoes=talentos_res.get("talentos_especializacoes"),
        equip_carga_precalculado=equip_previa,
        nivel=niv,
    )

    if payload.get("magias_escolhidas") is not None:
        magia_res = _aplicar_magias_escolhidas(
            classe_id=classe["id"],
            atributos_finais=atributos_finais,
            dominios_ids=dominios_uso,
            magias_escolhidas=payload["magias_escolhidas"],
            magias_preparadas=payload.get("magias_preparadas"),
            nivel=niv,
        )
    else:
        magia_res = sugerir_magias(
            classe_id=classe["id"],
            atributos_finais=atributos_finais,
            dominios_ids=dominios_uso,
            armadura_id=armadura_id,
            escudo_id=escudo_id,
            nivel=niv,
        )

    if magia_res.get("conjura"):
        magia_res["falha_magia_arcana_pct"] = calcular_falha_magia_arcana(
            classe["id"], armadura_id=armadura_id, escudo_id=escudo_id
        )

    idiomas_extras = [str(i).strip() for i in (payload.get("idiomas_extras") or []) if str(i).strip()]
    if idiomas_extras and isinstance(classe_res.get("tracos_raciais"), dict):
        classe_res["tracos_raciais"]["idiomas_escolhidos"] = idiomas_extras

    talentos_serializado = {
        **talentos_res,
        "modificadores": _serializar_modificadores(mods_tal),
    }

    dominios_finais = [d["id"] for d in (magia_res.get("dominios") or [])]
    avisos = coletar_avisos_regras_nivel_1(
        classe_id=classe["id"],
        raca_id=raca["id"],
        tendencia=tendencia,
        deus=deus,
        armadura_id=armadura_id,
        escudo_id=escudo_id,
        armas_ids=armas_ids,
        talentos_possuidos=talentos_res["talentos_finais"],
        dominios_ids=dominios_finais,
        talentos_especializacoes=talentos_res.get("talentos_especializacoes"),
    )

    return {
        "sistema": "D&D 3.5",
        "marco": f"nivel_{niv}",
        "avisos": avisos,
        "cabecalho": {
            "nome": nome,
            "jogador": jogador,
            "raca_id": raca["id"],
            "raca_nome": raca["nome"],
            "classe_id": classe["id"],
            "classe_nome": classe["nome"],
            "nivel": niv,
            "regra_pv": classe_res["pv"]["regra_pv"],
            "rotulo_pv": classe_res["pv"]["rotulo_pv"],
            "aumentos_atributo_nivel": aumentos_uso or {},
            "tendencia": tendencia,
            "deus": deus,
            "idade": idade,
            "sexo": sexo,
            "altura": altura,
            "peso": peso,
            "olhos": olhos,
            "cabelo": cabelo,
            "pele": pele,
            "metodo_atributos": metodo_atributos,
            "metodo_atributos_nome": metodo_atributos_nome,
            "orcamento_pontos": orcamento_pb,
            "tamanho": raca["tamanho"],
        },
        "atributos": atributos_finais,
        "classe": classe_res,
        "pericias": pericias_res,
        "talentos": talentos_serializado,
        "combate": combate_res,
        "magia": magia_res,
    }


def gerar_ficha_dnd35_nivel_1(payload: dict[str, Any]) -> dict[str, Any]:
    """Compatibilidade retroativa para geração de ficha de D&D 3.5 (1º nível)."""
    if not isinstance(payload, dict):
        raise TypeError("payload deve ser um dicionário.")
    return gerar_ficha_dnd35({**payload, "nivel": int(payload.get("nivel") or 1)})


def obter_opcoes_criacao_dnd35() -> dict[str, Any]:
    """Retorna os catálogos compactos necessários para criação de personagens no front-end."""
    desc = carregar_descricao()
    equip = carregar_equipamentos()

    racas_resumo = [
        {
            "id": r["id"],
            "nome": r["nome"],
            "tamanho": r["tamanho"],
            "deslocamento_m": r["deslocamento_m"],
            "ajustes_atributos": r.get("ajustes_atributos") or {},
            "classe_favorecida": r.get("classe_favorecida"),
            "talento_adicional_nivel_1": bool(r.get("talento_adicional_nivel_1")),
            "pontos_pericia_extras_nivel_1": int(r.get("pontos_pericia_extras_nivel_1") or 0),
            "visao": r.get("visao"),
            "idiomas_basicos": r.get("idiomas_basicos") or [],
            "tracos_raciais": r.get("tracos_raciais") or [],
        }
        for r in listar_racas()
    ]

    classes_resumo = [
        {
            "id": c["id"],
            "nome": c["nome"],
            "abreviacao": c.get("abreviacao"),
            "funcao": c.get("funcao"),
            "dado_vida": c["dado_vida"],
            "dado_vida_lados": int(c["dado_vida_lados"]),
            "bba_tipo": c.get("bba_tipo"),
            "bba_nivel_1": int(c["progressao"][0]["bba"]),
            "nivel_conjurador_nivel_1": calcular_nivel_conjurador(c["id"], nivel=1),
            "progressao": c["progressao"][:5],
            "habilidades": [h for h in (c.get("habilidades") or []) if int(h.get("nivel_aquisicao") or 1) <= 5],
            "resistencias_boas": c.get("resistencias_boas") or [],
            "pericias_por_nivel": int(c["pericias_por_nivel"]),
            "pericias_de_classe_ids": c.get("pericias_de_classe_ids") or [],
            "habilidades_chave": c.get("habilidades_chave") or [],
            "tendencia": c.get("tendencia") or {},
            "proficiencias": c.get("proficiencias") or {},
            "conjuracao": c.get("conjuracao"),
        }
        for c in listar_classes()
    ]

    metodos_resumo = [
        {
            "id": m["id"],
            "nome": m["nome"],
            "categoria": m.get("categoria"),
            "subtitulo": m.get("subtitulo"),
            "resumo": m.get("resumo"),
            "valores_fixos": m.get("valores_fixos"),
            "orcamento_padrao": m.get("orcamento_padrao"),
            "orcamentos_disponiveis": m.get("orcamentos_disponiveis"),
            "atribuicao_livre": m.get("atribuicao_livre", True),
        }
        for m in listar_metodos_atributos()
    ]

    tendencias_resumo = [
        {
            "id": t["id"],
            "sigla": t["sigla"],
            "nome": t["nome"],
            "arquetipo": t.get("arquetipo"),
            "recomendada_para_pjs": bool(t.get("recomendada_para_pjs")),
        }
        for t in (desc.get("tendencias", {}).get("lista") or [])
    ]

    deuses_resumo = [
        {
            "id": d["id"],
            "nome": d["nome"],
            "tendencia_sigla": d.get("tendencia_sigla"),
            "funcao": d.get("funcao"),
            "dominios": d.get("dominios") or [],
            "arma_predileta_texto": d.get("arma_predileta_texto"),
        }
        for d in (desc.get("religiao", {}).get("deuses") or [])
    ]

    pericias_resumo = [
        {
            "id": p["id"],
            "nome": p["nome"],
            "atributo_chave": p["atributo_chave"],
            "somente_treinado": bool(p.get("somente_treinado")),
            "penalidade_armadura": p.get("penalidade_armadura"),
            "resumo": p.get("resumo"),
        }
        for p in listar_pericias()
    ]

    talentos_resumo = [
        {
            "id": t["id"],
            "nome": t["nome"],
            "tipo": t.get("tipo"),
            "talento_adicional_guerreiro": bool(t.get("talento_adicional_guerreiro")),
            "talento_adicional_mago": bool(t.get("talento_adicional_mago")),
            "multiplas_escolhas": bool(t.get("multiplas_escolhas")),
            "requer_escolha_alvo": t.get("requer_escolha_alvo"),
            "pre_requisitos": t.get("pre_requisitos") or {},
            "resumo": t.get("resumo"),
            "paginas_livro": t.get("paginas_livro"),
        }
        for t in listar_talentos()
    ]

    dominios_resumo = [
        {
            "id": dom["id"],
            "nome": dom["nome"],
            "poder_concedido": dom.get("poder_concedido"),
            "magia_nivel_1": next((m for m in (dom.get("magias") or []) if int(m.get("circulo") or 0) == 1), None),
            "magias_por_circulo": {
                str(int(m["circulo"])): m
                for m in (dom.get("magias") or [])
                if m.get("circulo") is not None and int(m["circulo"]) <= 3
            },
        }
        for dom in listar_dominios()
    ]

    armas_resumo = [
        {
            "id": a["id"],
            "nome": a["nome"],
            "proficiencia": a.get("proficiencia"),
            "categoria_uso": a.get("categoria_uso"),
            "dano_p": a.get("dano_p"),
            "dano_m": a.get("dano_m"),
            "decisivo": a.get("decisivo"),
            "incremento_distancia_m": a.get("incremento_distancia_m"),
            "peso_kg": a.get("peso_kg"),
            "custo_po": a.get("custo_po"),
        }
        for a in (equip.get("armas") or [])
    ]

    armaduras_resumo = [
        {
            "id": a["id"],
            "nome": a["nome"],
            "categoria": a.get("categoria"),
            "bonus_ca": a.get("bonus_ca"),
            "bonus_max_destreza": a.get("bonus_max_destreza"),
            "penalidade_armadura": a.get("penalidade_armadura"),
            "falha_magia_arcana_pct": a.get("falha_magia_arcana_pct"),
            "peso_kg": a.get("peso_kg"),
            "custo_po": a.get("custo_po"),
        }
        for a in (equip.get("armaduras") or [])
    ]

    escudos_resumo = [
        {
            "id": e["id"],
            "nome": e["nome"],
            "bonus_ca": e.get("bonus_ca"),
            "bonus_max_destreza": e.get("bonus_max_destreza"),
            "penalidade_armadura": e.get("penalidade_armadura"),
            "falha_magia_arcana_pct": e.get("falha_magia_arcana_pct"),
            "peso_kg": e.get("peso_kg"),
            "custo_po": e.get("custo_po"),
        }
        for e in (equip.get("escudos") or [])
    ]

    return {
        "marco": "nivel_5",
        "nivel_maximo": 5,
        "regras_pv": [dict(v) for v in REGRAS_PV_DND35.values()],
        "sinergias_pericias": list((carregar_pericias().get("regras_gerais") or {}).get("sinergias") or []),
        "racas": racas_resumo,
        "classes": classes_resumo,
        "metodos_atributos": metodos_resumo,
        "tendencias": tendencias_resumo,
        "deuses": deuses_resumo,
        "pericias": pericias_resumo,
        "talentos": talentos_resumo,
        "dominios": dominios_resumo,
        "armas": armas_resumo,
        "armaduras": armaduras_resumo,
        "escudos": escudos_resumo,
        "perfis_classe": {
            cid: {
                "prioridades_atributos": list(p["prioridades_atributos"]),
                "prioridades_pericias": list(p["prioridades_pericias"]),
                "tendencia_padrao": p["tendencia_padrao"],
                "armadura": p["armadura"],
                "escudo": p["escudo"],
                "armas": list(p["armas"]),
            }
            for cid, p in _PERFIS_CLASSE_NV1.items()
        },
    }


def gerar_personagem_procedural_dnd35(
    classe_id: str | None = None,
    raca_id: str | None = None,
    metodo_atributos: str = "padrao_4d6_descarta_menor",
    orcamento_pontos: int | None = None,
    seed: int | str | None = None,
    nome: str | None = None,
    nivel: int = 1,
    regra_pv: str = "dado_cheio",
    valores_rolados_forcados: list[int] | None = None,
    atributos_em_ordem_forcados: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Gera um personagem completo pronto para jogo (níveis 1 a 5) de forma reproduzível."""
    niv = int(nivel)
    if not (1 <= niv <= 5):
        raise ValueError(f"Nível inválido ({niv}); o marco atual suporta níveis de 1 a 5.")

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

    ordem_attrs = ("forca", "destreza", "constituicao", "inteligencia", "sabedoria", "carisma")
    meta_metodo = mapa_metodos_atributos().get(metodo_atributos)
    if meta_metodo and meta_metodo.get("categoria") == "rolagem" and atributos_em_ordem_forcados is not None:
        if not isinstance(atributos_em_ordem_forcados, dict) or not all(k in atributos_em_ordem_forcados for k in ordem_attrs):
            raise ValueError("atributos_em_ordem inválido: informe os 6 atributos.")
        if not meta_metodo.get("ordem_fixa"):
            raise ValueError(f"Método {metodo_atributos!r} não usa ordem fixa.")
        atributos_base = {}
        for k in ordem_attrs:
            val = int(atributos_em_ordem_forcados[k])
            if val < 3 or val > 18:
                raise ValueError(f"Atributo {k!r} fora da faixa (3–18): {val}")
            atributos_base[k] = val
        rolagem = {
            "metodo": metodo_atributos,
            "categoria": "rolagem",
            "atributos_em_ordem": dict(atributos_base),
            "valores": [atributos_base[k] for k in ordem_attrs],
            "pre_rolado": True,
        }
        categoria = "rolagem"
    elif meta_metodo and meta_metodo.get("categoria") == "rolagem" and valores_rolados_forcados is not None:
        if not isinstance(valores_rolados_forcados, list) or len(valores_rolados_forcados) != 6:
            raise ValueError("valores_rolados inválido: informe uma lista com 6 valores.")
        valores_int: list[int] = []
        for v in valores_rolados_forcados:
            vi = int(v)
            if vi < 3 or vi > 18:
                raise ValueError(f"Valor rolado fora da faixa (3–18): {vi}")
            valores_int.append(vi)
        rolagem = {
            "metodo": metodo_atributos,
            "categoria": "rolagem",
            "valores": list(valores_int),
            "pre_rolado": True,
        }
        categoria = "rolagem"
        atributos_base = sugerir_alocacao_atributos(
            valores_int,
            perfil["prioridades_atributos"],
        )
    else:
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

    ficha = gerar_ficha_dnd35(
        {
            "nome": nome_final,
            "classe_id": cid,
            "raca_id": rid,
            "nivel": niv,
            "regra_pv": regra_pv,
            "tendencia": perfil["tendencia_padrao"],
            "metodo_atributos": metodo_atributos,
            "orcamento_pontos": int(rolagem["pontos_disponiveis"]) if categoria == "compra_pontos" else None,
            "atributos_base": atributos_base,
            "modo_ouro": "rolar",
            "seed_ouro": seed_sub,
            "seed_pv": seed_sub,
        }
    )
    ficha["rolagem_atributos"] = rolagem
    return ficha
