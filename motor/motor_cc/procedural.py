"""Gerador procedural de personagens para Castles & Crusades (1ª Edição Brasileira).

Suporta os 4 estilos de geração de atributos + seleção "aleatorio" em qualquer campo:
- old_school_3d6_ordem: rola 3d6 puro na ordem FOR -> DES -> CON -> INT -> SAB -> CAR e escolhe classe/raça compatíveis
- classico_3d6_livre: rola 3d6 puro x6 e aloca os resultados segundo a prioridade da classe
- heroico_4d6: rola 4d6 (descarta menor) puro x6 e aloca segundo a prioridade da classe
- distribuido_62: distribui exatamente 62 pontos (entre 3 e 18) com foco na classe e variação aleatória

Garantia de aleatoriedade: nas rolagens de dados e sorteios "aleatorio" não há reroll oculto,
piso artificial nem preferência por números.
"""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.atributos import (
    METODOS_GERACAO,
    ORDEM_ATRIBUTOS,
    VALOR_MAXIMO_BASE,
    VALOR_MINIMO_BASE,
    rolar_atributos,
)
from motor.motor_cc.combate import REGRAS_PV
from motor.motor_cc.conceitos import (
    _CLASSES_TIPICAS_MAPA,
    _MAGIAS_FAVORITAS,
    _VALORES_ALEATORIO,
    NOMES_POR_RACA,
    PAPEIS_POR_CLASSE,
    PAPEIS_PROCEDURAIS,
    PRIORIDADE_ATRIBUTOS_CLASSE,
    formatar_resumo_conceito_cc,
    obter_papel_classe,
    sortear_alcunha_cc,
    sortear_nome_cc,
    sortear_titulo_cc,
)
from motor.motor_cc.dados import (
    carregar_listas_magias,
    listar_disposicoes,
    listar_racas,
    mapa_classes,
    mapa_racas,
    mapa_todos_equipamentos,
)
from motor.motor_cc.equipamentos import (
    calcular_categoria_sobrecarga,
    calcular_sb_com_capacidade,
    obter_ouro_inicial,
)
from motor.motor_cc.multiclasse import (
    MODOS_CLASSE,
    calcular_nivel_apoio,
    eh_modo_classe_e_meia,
    obter_disposicoes_permitidas_classes,
    obter_ouro_inicial_combinado,
    validar_combinacao_classes,
    verificar_incompatibilidade_par_classes,
)
from motor.motor_cc.proficiencias import obter_proficiencias_combinadas_cc

_ARMAS_GRANDES_IDS_PEQUENO: frozenset[str] = frozenset(
    {
        "arco_longo",
        "arco_longo_composto",
        "besta_pesada",
        "lanca_pesada",
        "lanca_longa",
        "espada_bastarda",
    }
)


def _eh_arma_grande_para_pequeno(it: dict[str, Any]) -> bool:
    """Indica se uma arma é grande demais (duas mãos, haste ou arco/lança longa) para raças pequenas."""
    return bool(
        it.get("duas_maos")
        or it.get("arma_de_haste")
        or str(it.get("id") or "") in _ARMAS_GRANDES_IDS_PEQUENO
    )


def eh_aleatorio(valor: Any) -> bool:
    return str(valor or "").strip().lower() in _VALORES_ALEATORIO


def resolver_nivel_cc(nivel_raw: Any, rng: random.Random) -> int:
    s = str(nivel_raw if nivel_raw is not None else 1).strip().lower()
    if s in _VALORES_ALEATORIO:
        return rng.randint(1, 12)
    if s in {"aleatorio_24", "aleatorio_1_24"}:
        return rng.randint(1, 24)
    nv = int(nivel_raw)
    if nv < 1 or nv > 24:
        raise ValueError(f"Nível deve estar entre 1 e 24 (recebido: {nv}).")
    return nv


def _distribuir_62_aleatorio(prioridade: tuple[str, ...], rng: random.Random) -> dict[str, int]:
    """Gera 6 atributos somando exatamente 62 pontos, cada um entre 3 e 18, seguindo a prioridade da classe."""
    perfis_base = [15, 13, 11, 9, 8, 6]  # soma = 62
    valores = {attr: perfis_base[i] for i, attr in enumerate(prioridade)}

    for _ in range(14):
        origem, destino = rng.sample(ORDEM_ATRIBUTOS, 2)
        if valores[origem] > VALOR_MINIMO_BASE and valores[destino] < VALOR_MAXIMO_BASE:
            if origem == prioridade[0] and valores[origem] <= 13:
                continue
            valores[origem] -= 1
            valores[destino] += 1

    return valores


def _escolher_classe_e_atributos(
    metodo: str,
    papel: str,
    classe_forcada: str | None,
    rng: random.Random,
    seed_rolagem: int,
    papel_classe_id: str | None = None,
    excluir_classes: set[str] | None = None,
    valores_base_forcados: dict[str, int] | None = None,
    rolagens_forcadas: list[dict[str, Any]] | None = None,
) -> tuple[str, dict[str, Any] | None, dict[str, int], list[dict[str, Any]]]:
    """Define a classe, o conceito/papel da classe e os 6 valores base respeitando a aleatoriedade pura."""
    if papel not in PAPEIS_PROCEDURAIS:
        raise ValueError(f"Papel procedural inválido: {papel!r}. Use um de {list(PAPEIS_PROCEDURAIS)}")

    candidatas = list(PAPEIS_PROCEDURAIS[papel]["classes"])
    classes_map = mapa_classes()

    if classe_forcada and not eh_aleatorio(classe_forcada):
        if classe_forcada not in classes_map:
            raise ValueError(f"Classe desconhecida: {classe_forcada!r}")
        candidatas = [classe_forcada]
    elif excluir_classes:
        candidatas = [c for c in candidatas if c not in excluir_classes]
        if not candidatas:
            raise ValueError("Nenhuma classe principal compatível com a combinação selecionada.")

    if metodo == "old_school_3d6_ordem":
        if (
            isinstance(valores_base_forcados, dict)
            and all(attr in valores_base_forcados for attr in ORDEM_ATRIBUTOS)
        ):
            valores_base = {}
            for attr in ORDEM_ATRIBUTOS:
                val = int(valores_base_forcados[attr])
                if val < 3 or val > 18:
                    raise ValueError(f"Atributo {attr!r} fora da faixa 3d6 (3–18): {val}")
                valores_base[attr] = val
            rolagens_out = list(rolagens_forcadas) if isinstance(rolagens_forcadas, list) else []
        else:
            rol = rolar_atributos("old_school_3d6_ordem", seed=seed_rolagem)
            valores_base = dict(rol["valores"])
            rolagens_out = rol.get("rolagens", [])

        if len(candidatas) == 1:
            classe_id = candidatas[0]
        elif eh_aleatorio(classe_forcada):
            # Sorteio puramente aleatório quando explicitamente pedido "aleatorio"
            classe_id = rng.choice(candidatas)
        else:
            melhor_val = max(valores_base[classes_map[c]["atributo_principal"]] for c in candidatas)
            top = [c for c in candidatas if valores_base[classes_map[c]["atributo_principal"]] == melhor_val]
            classe_id = rng.choice(top)
        papel_classe_obj = obter_papel_classe(classe_id, papel_classe_id, rng)
        return classe_id, papel_classe_obj, valores_base, rolagens_out

    classe_id = rng.choice(candidatas)
    papel_classe_obj = obter_papel_classe(classe_id, papel_classe_id, rng)
    prioridade = (
        tuple(papel_classe_obj["prioridade_atributos"])
        if papel_classe_obj and papel_classe_obj.get("prioridade_atributos")
        else PRIORIDADE_ATRIBUTOS_CLASSE[classe_id]
    )

    if metodo == "distribuido_62":
        valores_base = _distribuir_62_aleatorio(prioridade, rng)
        return classe_id, papel_classe_obj, valores_base, []

    if (
        isinstance(valores_base_forcados, dict)
        and all(attr in valores_base_forcados for attr in ORDEM_ATRIBUTOS)
    ):
        valores_raw: list[int] = []
        for attr in ORDEM_ATRIBUTOS:
            val = int(valores_base_forcados[attr])
            if val < 3 or val > 18:
                raise ValueError(f"Atributo {attr!r} fora da faixa (3–18): {val}")
            valores_raw.append(val)
        totais_ordenados = sorted(valores_raw, reverse=True)
        valores_base = {attr: totais_ordenados[i] for i, attr in enumerate(prioridade)}
        rolagens_out = list(rolagens_forcadas) if isinstance(rolagens_forcadas, list) else []
        return classe_id, papel_classe_obj, valores_base, rolagens_out

    rol = rolar_atributos(metodo, seed=seed_rolagem)
    totais_ordenados = sorted(rol["valores_lista"], reverse=True)
    valores_base = {attr: totais_ordenados[i] for i, attr in enumerate(prioridade)}
    return classe_id, papel_classe_obj, valores_base, rol.get("rolagens", [])


def escolher_raca_cc(
    classe_id: str,
    raca_forcada: str | None,
    rng: random.Random,
    uniforme: bool = False,
) -> str:
    racas_map = mapa_racas()
    if raca_forcada and not eh_aleatorio(raca_forcada):
        if raca_forcada not in racas_map:
            raise ValueError(f"Raça desconhecida: {raca_forcada!r}")
        return raca_forcada

    if uniforme or eh_aleatorio(raca_forcada):
        return rng.choice(sorted(racas_map.keys()))

    pesos: list[str] = []
    for r in listar_racas():
        tipicas = [_CLASSES_TIPICAS_MAPA.get(x.lower(), "") for x in r.get("classes_tipicas", [])]
        peso = 3 if (classe_id in tipicas or r["id"] == "humano") else 1
        pesos.extend([r["id"]] * peso)
    return rng.choice(pesos)


def escolher_disposicao_cc(
    classe_id: str,
    disposicao_forcada: str | None,
    rng: random.Random,
    classes_ids: list[str] | None = None,
) -> str:
    validos = {d["id"] for d in listar_disposicoes()}
    if disposicao_forcada and not eh_aleatorio(disposicao_forcada):
        if disposicao_forcada not in validos:
            raise ValueError(f"Disposição inválida: {disposicao_forcada!r}")
        return disposicao_forcada

    ids_alvo = [str(cid).strip() for cid in (classes_ids or [classe_id]) if str(cid).strip()]
    permitidas = obter_disposicoes_permitidas_classes(ids_alvo)
    if permitidas:
        return rng.choice(permitidas)
    return rng.choice(sorted(validos))


def montar_kit_equipamentos(
    classe_id: str,
    saldo_inicial_pc: int,
    rng: random.Random,
    modo: str = "procedural",
    cs_max: int | None = None,
    papel_classe_obj: dict[str, Any] | None = None,
    raca_id: str | None = None,
    modo_classe: str = "simples",
    classes_ids: list[str] | None = None,
    arma_prioritaria_id: str | None = None,
) -> dict[str, Any]:
    """Seleciona armadura, escudo, armas e itens dentro das proficiências, porte da raça, orçamento e sobrecarga."""
    catalogo = mapa_todos_equipamentos()
    restante = int(saldo_inicial_pc)
    aleatorio = modo.strip().lower() in _VALORES_ALEATORIO
    limite_sb = (float(cs_max) * 3.0) if cs_max is not None else None

    cids_efetivos = [c for c in (classes_ids or []) if c] or [classe_id]
    prof = obter_proficiencias_combinadas_cc(modo_classe, cids_efetivos)
    prof_armaduras = set(prof["armaduras"])
    prof_escudos = set(prof["escudos"])
    prof_armas = set(prof["armas"])

    arma_prio_valida = (
        str(arma_prioritaria_id).strip()
        if arma_prioritaria_id and str(arma_prioritaria_id).strip() in prof_armas and str(arma_prioritaria_id).strip() in catalogo
        else None
    )

    # Anão é exceção de combate e usa equipamentos normalmente como raças médias
    eh_criatura_pequena = raca_id in {"pequenino", "gnomo"}

    def _custo(iid: str) -> int:
        return int(catalogo[iid].get("custo_pc") or 0) if iid in catalogo else 9999999

    def _cabe_no_orcamento_e_carga(
        cand_id: str,
        reserva_pc: int,
        eq_atuais: list[dict[str, Any]],
        outros_atuais: list[dict[str, Any]],
        eh_outro: bool = False,
    ) -> bool:
        if cand_id not in catalogo or _custo(cand_id) > (restante - reserva_pc):
            return False
        if limite_sb is None:
            return True
        obj = catalogo[cand_id]
        eq_sim = eq_atuais if eh_outro else [*eq_atuais, obj]
        out_sim = [*outros_atuais, obj] if eh_outro else outros_atuais
        sb_sim, _, _ = calcular_sb_com_capacidade(eq_sim, out_sim)
        return sb_sim <= limite_sb

    def _pegar_que_cabe(
        opcoes: list[str],
        reserva_pc: int = 0,
        eq_atuais: list[dict[str, Any]] | None = None,
        outros_atuais: list[dict[str, Any]] | None = None,
        eh_outro: bool = False,
    ) -> str | None:
        eq_l = eq_atuais or []
        out_l = outros_atuais or []
        viaveis = [
            iid
            for iid in opcoes
            if _cabe_no_orcamento_e_carga(iid, reserva_pc, eq_l, out_l, eh_outro=eh_outro)
        ]
        if not viaveis:
            return None
        return rng.choice(viaveis) if aleatorio else viaveis[0]

    itens_equipados_objs: list[dict[str, Any]] = []
    outros_objs: list[dict[str, Any]] = []

    # 1. Garante Mochila antes de outros itens gerais (ela acomoda os itens de aventura sem somar SB)
    itens_ids: list[str] = []
    if _cabe_no_orcamento_e_carga("mochila", 200, itens_equipados_objs, outros_objs, eh_outro=True):
        itens_ids.append("mochila")
        outros_objs.append(catalogo["mochila"])
        restante -= _custo("mochila")

    # 2. Armadura respeitando proficiência, preferências do conceito e interações multiclasse
    tem_druida = "druida" in cids_efetivos
    tem_furtivo = bool({"trapaceiro", "assassino"} & set(cids_efetivos))
    tem_arcano_restrito = bool({"mago", "ilusionista"} & set(cids_efetivos))

    if not prof_armaduras or classe_id == "lutador":
        opcoes_arm: list[str] = []
    elif tem_druida:
        opcoes_arm = ["armadura_de_couro", "peles", "casaco_de_couro", "couro_cozido", "laminar_de_couro"]
    elif tem_furtivo and (classe_id in {"trapaceiro", "assassino"} or not papel_classe_obj):
        opcoes_arm = ["armadura_de_couro", "armadura_acolchoada", "casaco_de_couro"]
    elif classe_id == "bardo" and modo_classe == "simples":
        opcoes_arm = ["camisa_de_cota_de_malha", "cota_de_aneis", "armadura_de_couro", "armadura_acolchoada"]
    elif classe_id == "explorador" and modo_classe == "simples":
        opcoes_arm = ["cota_de_escamas", "camisa_de_cota_de_malha", "armadura_de_couro"]
    else:
        opcoes_arm = ["camisa_de_cota_de_malha", "cota_de_escamas", "armadura_de_couro", "armadura_acolchoada"]

    if opcoes_arm and papel_classe_obj and papel_classe_obj.get("armaduras_preferidas"):
        prefs_arm = list(papel_classe_obj["armaduras_preferidas"])
        if tem_druida:
            from motor.motor_cc.proficiencias import obter_proficiencias_classe_cc

            arms_dr = set(obter_proficiencias_classe_cc("druida")["armaduras"])
            prefs_arm = [a for a in prefs_arm if a in arms_dr]
        if prefs_arm:
            opcoes_arm = list(dict.fromkeys([*prefs_arm, *opcoes_arm]))

    opcoes_arm = [aid for aid in opcoes_arm if aid in prof_armaduras]
    if not opcoes_arm and prof_armaduras and modo_classe != "simples" and classe_id != "lutador":
        opcoes_arm = [
            aid
            for aid in ("armadura_de_couro", "armadura_acolchoada", "peles", "casaco_de_couro")
            if aid in prof_armaduras
        ] or [sorted(prof_armaduras)[0]]

    permitir_escudo = (
        bool(prof_escudos)
        and classe_id != "lutador"
        and not tem_arcano_restrito
        and (True if not papel_classe_obj else bool(papel_classe_obj.get("usar_escudo", True)))
    )
    reserva_arma_prio = (_custo(arma_prio_valida) + 200) if arma_prio_valida else 0
    reserva_arm = max(1500 if permitir_escudo else 1000, reserva_arma_prio)
    armadura_id = _pegar_que_cabe(
        opcoes_arm,
        reserva_pc=reserva_arm,
        eq_atuais=itens_equipados_objs,
        outros_atuais=outros_objs,
    )
    if armadura_id:
        itens_equipados_objs.append(catalogo[armadura_id])
        restante -= _custo(armadura_id)

    # 3. Escudo (quando aplicável ao papel/classe, porte da raça, proficiência, interação multiclasse e carga)
    escudo_id: str | None = None
    if permitir_escudo and (
        classe_id in {"combatente", "cavaleiro", "paladino", "clerigo", "druida"}
        or (papel_classe_obj and papel_classe_obj.get("usar_escudo"))
        or modo_classe != "simples"
    ):
        if tem_druida:
            opcoes_esc = (
                ["escudo_pequeno_de_madeira"]
                if eh_criatura_pequena
                else ["escudo_pequeno_de_madeira", "escudo_medio_de_madeira"]
            )
        elif eh_criatura_pequena:
            opcoes_esc = ["escudo_pequeno_de_aco", "escudo_pequeno_de_madeira", "broquel"]
        elif tem_furtivo and (classe_id in {"trapaceiro", "assassino"} or not papel_classe_obj):
            opcoes_esc = ["broquel", "escudo_pequeno_de_aco", "escudo_pequeno_de_madeira"]
        elif papel_classe_obj and papel_classe_obj.get("escudos_preferidos"):
            opcoes_esc = list(papel_classe_obj["escudos_preferidos"])
        else:
            opcoes_esc = ["escudo_medio_de_aco", "escudo_medio_de_madeira", "escudo_pequeno_de_aco", "broquel"]

        opcoes_esc = [eid for eid in opcoes_esc if eid in prof_escudos]
        reserva_esc = max(500 if (tem_druida or eh_criatura_pequena) else 600, reserva_arma_prio)
        if opcoes_esc:
            escudo_id = _pegar_que_cabe(
                opcoes_esc,
                reserva_pc=reserva_esc,
                eq_atuais=itens_equipados_objs,
                outros_atuais=outros_objs,
            )
    if escudo_id:
        itens_equipados_objs.append(catalogo[escudo_id])
        restante -= _custo(escudo_id)

    # 4. Armas coerentes (proficiência estrita + adequação a criaturas pequenas + fallback leve)
    armas_por_classe: dict[str, tuple[list[str], list[str]]] = {
        "combatente": (["espada_longa", "machado_de_batalha", "espada_curta", "lanca", "adaga"], ["arco_longo", "arco_curto", "adaga"]),
        "barbaro": (["machado_de_batalha", "espada_bastarda", "espada_longa", "clava", "adaga"], ["arco_curto", "lanca", "adaga"]),
        "cavaleiro": (["espada_longa", "espada_bastarda", "lanca", "adaga"], ["adaga"]),
        "paladino": (["espada_longa", "espada_bastarda", "martelo_guerra", "maca_pesada", "adaga"], ["adaga"]),
        "lutador": (["cajado", "clava", "adaga"], ["funda"]),
        "explorador": (["espada_longa", "espada_curta", "machado_de_batalha", "adaga"], ["arco_longo", "arco_curto", "adaga"]),
        "clerigo": (["maca_pesada", "maca_leve", "martelo_guerra", "clava"], ["adaga", "clava"]),
        "druida": (["cajado", "espada_cimitarra", "clava", "lanca", "adaga"], ["funda", "adaga"]),
        "bardo": (["espada_curta", "espada_rapieira", "adaga"], ["arco_curto", "funda"]),
        "trapaceiro": (["espada_curta", "adaga"], ["arco_curto", "besta_leve", "funda"]),
        "assassino": (["espada_curta", "espada_longa", "adaga"], ["besta_leve", "arco_curto", "adaga"]),
        "mago": (["cajado", "adaga"], ["adaga", "clava"]),
        "ilusionista": (["cajado", "adaga"], ["adaga", "clava"]),
    }
    prim_opcoes, sec_opcoes = armas_por_classe.get(classe_id, (["espada_curta", "adaga"], ["adaga", "clava"]))
    if papel_classe_obj:
        if papel_classe_obj.get("armas_primarias"):
            prim_opcoes = list(papel_classe_obj["armas_primarias"])
        if papel_classe_obj.get("armas_secundarias"):
            sec_opcoes = list(papel_classe_obj["armas_secundarias"])

    foco_distancia = any(
        a in {"arco_longo", "arco_curto", "besta_leve", "besta_de_mao", "funda"}
        for a in prim_opcoes
    )

    prim_opcoes = [a for a in prim_opcoes if a in prof_armas]
    sec_opcoes = [a for a in sec_opcoes if a in prof_armas]

    if eh_criatura_pequena:
        prim_nao_grandes = [
            a for a in prim_opcoes if a in catalogo and not _eh_arma_grande_para_pequeno(catalogo[a])
        ]
        sec_nao_grandes = [
            a for a in sec_opcoes if a in catalogo and not _eh_arma_grande_para_pequeno(catalogo[a])
        ]
        compactas_prim = (
            ["arco_curto", "besta_leve", "besta_de_mao", "funda", "espada_curta", "adaga"]
            if foco_distancia
            else [
                "espada_curta",
                "espada_rapieira",
                "espada_cimitarra",
                "machado_mao_arremesso",
                "maca_leve",
                "martelo_leve",
                "lanca_leve",
                "adaga",
                "clava",
                "cajado",
            ]
        )
        compactas_sec = ["arco_curto", "funda", "besta_leve", "dardo", "adaga", "clava"]
        compactas_prim_prof = [
            a for a in compactas_prim if a in prof_armas and a in catalogo and not _eh_arma_grande_para_pequeno(catalogo[a])
        ]
        compactas_sec_prof = [
            a for a in compactas_sec if a in prof_armas and a in catalogo and not _eh_arma_grande_para_pequeno(catalogo[a])
        ]
        prim_comp_orig = [a for a in prim_nao_grandes if a in compactas_prim_prof]
        prim_restantes = [a for a in prim_nao_grandes if a not in compactas_prim_prof]
        prim_opcoes = list(dict.fromkeys([*prim_comp_orig, *compactas_prim_prof, *prim_restantes]))
        sec_comp_orig = [a for a in sec_nao_grandes if a in compactas_sec_prof]
        sec_restantes = [a for a in sec_nao_grandes if a not in compactas_sec_prof]
        sec_opcoes = list(dict.fromkeys([*sec_comp_orig, *compactas_sec_prof, *sec_restantes]))

    armas_ids: list[str] = []
    fallback_armas = [a for a in ("adaga", "clava", "cajado") if a in prof_armas]
    if arma_prio_valida:
        prim_opcoes = list(dict.fromkeys([arma_prio_valida, *prim_opcoes]))

    arma1: str | None = None
    if arma_prio_valida and _cabe_no_orcamento_e_carga(
        arma_prio_valida, 0, itens_equipados_objs, outros_objs
    ):
        arma1 = arma_prio_valida
    else:
        arma1 = (
            _pegar_que_cabe(prim_opcoes, reserva_pc=200, eq_atuais=itens_equipados_objs, outros_atuais=outros_objs)
            or _pegar_que_cabe(prim_opcoes, reserva_pc=0, eq_atuais=itens_equipados_objs, outros_atuais=outros_objs)
            or _pegar_que_cabe(fallback_armas, reserva_pc=0, eq_atuais=itens_equipados_objs, outros_atuais=outros_objs)
        )
    if arma1:
        armas_ids.append(arma1)
        itens_equipados_objs.append(catalogo[arma1])
        restante -= _custo(arma1)

    arma2 = _pegar_que_cabe(
        [a for a in sec_opcoes if a not in armas_ids],
        reserva_pc=200,
        eq_atuais=itens_equipados_objs,
        outros_atuais=outros_objs,
    )
    if arma2:
        armas_ids.append(arma2)
        itens_equipados_objs.append(catalogo[arma2])
        restante -= _custo(arma2)

    # 5. Itens de classe + kit de aventura básico (respeitando orçamento e carga)
    especiais_classe: dict[str, list[str]] = {
        "clerigo": ["simbolo_sagrado_madeira"],
        "paladino": ["simbolo_sagrado_madeira"],
        "mago": ["cinto_para_componentes"],
        "ilusionista": ["cinto_para_componentes"],
        "trapaceiro": ["ferramentas_de_chaveiro"],
        "bardo": ["flauta", "bandolim"],
    }
    esp_opcoes = list(especiais_classe.get(classe_id, []))
    if aleatorio and len(esp_opcoes) > 1:
        rng.shuffle(esp_opcoes)
    for eid in esp_opcoes:
        if _cabe_no_orcamento_e_carga(eid, 0, itens_equipados_objs, outros_objs, eh_outro=True):
            itens_ids.append(eid)
            outros_objs.append(catalogo[eid])
            restante -= _custo(eid)
            if classe_id == "bardo":
                break

    def _adicionar_unidades(
        iid: str,
        qtd_desejada: int,
        destino_lista: list[str],
        eh_outro: bool = True,
    ) -> int:
        nonlocal restante
        adicionados = 0
        for _ in range(max(0, qtd_desejada)):
            if not _cabe_no_orcamento_e_carga(
                iid, 0, itens_equipados_objs, outros_objs, eh_outro=eh_outro
            ):
                break
            destino_lista.append(iid)
            if eh_outro:
                outros_objs.append(catalogo[iid])
            else:
                itens_equipados_objs.append(catalogo[iid])
            restante -= _custo(iid)
            adicionados += 1
        return adicionados

    if ("arco_longo" in armas_ids or "arco_curto" in armas_ids) and "flecha" in prof_armas:
        qtd_flechas = rng.randint(12, 20) if aleatorio else 20
        _adicionar_unidades("flecha", qtd_flechas, armas_ids, eh_outro=False)
    elif "besta_leve" in armas_ids and "virote" in prof_armas:
        qtd_virotes = rng.randint(8, 12) if aleatorio else 12
        _adicionar_unidades("virote", qtd_virotes, armas_ids, eh_outro=False)

    basicos_qtd: list[tuple[str, int]] = [
        ("cantil", 1),
        ("racoes_1_dia", rng.randint(3, 6) if aleatorio else 4),
        ("pederneira_e_isqueiro", 1),
        ("corda_de_canhamo_15_metros", 1),
        ("tocha", rng.randint(2, 4) if aleatorio else 3),
    ]
    if "mochila" not in itens_ids:
        basicos_qtd.insert(0, ("mochila", 1))
    if aleatorio:
        rng.shuffle(basicos_qtd)
    for bid, qtd_alvo in basicos_qtd:
        if bid not in itens_ids:
            _adicionar_unidades(bid, qtd_alvo, itens_ids, eh_outro=True)

    return {
        "armadura_id": armadura_id,
        "escudo_id": escudo_id,
        "elmo_id": None,
        "armas_ids": armas_ids,
        "itens_ids": itens_ids,
    }


def _escolher_arma_especializacao_procedural(
    classe_id: str,
    modo_classe: str,
    classes_ids: list[str],
    papel_classe_obj: dict[str, Any] | None,
    raca_id: str | None,
    rng: random.Random,
) -> str | None:
    """Escolhe uma arma de Especialização condizente com o conceito, porte da raça e regras do modo de classe."""
    if "combatente" not in classes_ids:
        return None

    from motor.motor_cc.combate import obter_armas_elegiveis_especializacao

    elegiveis = obter_armas_elegiveis_especializacao(modo_classe, classes_ids)
    elegiveis_set = set(elegiveis)
    if not elegiveis:
        return None

    catalogo = mapa_todos_equipamentos()
    eh_criatura_pequena = raca_id in {"pequenino", "gnomo"}

    candidatas: list[str] = []
    if papel_classe_obj and papel_classe_obj.get("armas_primarias"):
        candidatas = list(papel_classe_obj["armas_primarias"])
    else:
        padrao_comb = ["espada_longa", "machado_de_batalha", "espada_curta", "lanca", "arco_longo", "adaga"]
        if len(classes_ids) >= 2 and classes_ids[1] == "combatente":
            p_princ = PAPEIS_POR_CLASSE.get(classe_id, [])
            armas_conceitos = [a for p in p_princ for a in p.get("armas_primarias", [])]
            candidatas = list(dict.fromkeys([*armas_conceitos, *padrao_comb]))
        else:
            candidatas = padrao_comb

    viaveis = [a for a in candidatas if a in elegiveis_set and a in catalogo]
    if eh_criatura_pequena:
        nao_grandes = [a for a in viaveis if not _eh_arma_grande_para_pequeno(catalogo[a])]
        if nao_grandes:
            viaveis = nao_grandes
        else:
            compactas = [
                a for a in ("espada_curta", "espada_rapieira", "arco_curto", "adaga", "clava")
                if a in elegiveis_set and a in catalogo and not _eh_arma_grande_para_pequeno(catalogo[a])
            ]
            if compactas:
                viaveis = compactas

    if not viaveis:
        viaveis = [a for a in elegiveis if a in catalogo]
    if not viaveis:
        return None
    return rng.choice(viaveis)


def _escolher_feiticos_procedurais(
    classe_id: str,
    nivel: int,
    valores_base: dict[str, int],
    raca_id: str,
    linhagem_meio_elfo: str | None,
    rng: random.Random,
    modo_feiticos: str = "procedural",
    excluir_por_circulo: dict[str, set[str]] | None = None,
) -> dict[str, list[str]]:
    classes_map = mapa_classes()
    cls = classes_map[classe_id]
    if not cls.get("conjurador"):
        return {}

    conj = cls.get("conjuracao", {})
    if int(nivel) <= 0:
        base_circ = {"0": 2}
    else:
        tabela = conj.get("feiticos_diarios", {})
        chave_nv = str(nivel)
        if chave_nv not in tabela and tabela:
            disps = sorted(int(k) for k in tabela if int(k) <= nivel)
            chave_nv = str(disps[-1]) if disps else str(min(int(k) for k in tabela))
        base_circ = tabela.get(chave_nv, {})

    attr_conj = conj.get("atributo_conjuracao", cls["atributo_principal"])

    raca = mapa_racas()[raca_id]
    ajuste = int(raca.get("modificadores_atributos", {}).get(attr_conj, 0))
    if raca_id == "meio_elfo" and linhagem_meio_elfo == "elfica":
        ajuste += int(raca.get("linhagens", {}).get("elfica", {}).get("modificadores_atributos", {}).get(attr_conj, 0))
    val_attr = max(1, int(valores_base[attr_conj]) + ajuste)

    listas = carregar_listas_magias().get(classe_id, {})
    favs_cls = _MAGIAS_FAVORITAS.get(classe_id, {})
    escolhidos: dict[str, list[str]] = {}
    aleatorio_puro = modo_feiticos.strip().lower() in _VALORES_ALEATORIO

    for circ_str, qtd_base in base_circ.items():
        if int(qtd_base) <= 0:
            continue
        bonus = 0
        if int(nivel) > 0:
            for reg in conj.get("feiticos_bonus_por_atributo", []):
                if str(reg["circulo"]) == circ_str and val_attr >= int(reg["min"]):
                    bonus += int(reg["quantidade"])
        total_esp = int(qtd_base) + bonus

        todos_disp = [f["id"] for f in listas.get(circ_str, [])]
        if not todos_disp:
            continue

        excluidos = (excluir_por_circulo or {}).get(circ_str, set())
        disponiveis = [fid for fid in todos_disp if fid not in excluidos]
        if len(disponiveis) < total_esp:
            disponiveis = todos_disp

        if aleatorio_puro:
            qtd = min(len(disponiveis), total_esp)
            escolhidos[circ_str] = rng.sample(disponiveis, qtd) if qtd > 0 else []
            continue

        sels: list[str] = []
        favs = [fid for fid in favs_cls.get(circ_str, []) if fid in disponiveis]
        rng.shuffle(favs)
        for fid in favs[: max(1, total_esp // 2)]:
            if fid not in sels:
                sels.append(fid)

        restantes = [fid for fid in disponiveis if fid not in sels]
        rng.shuffle(restantes)
        for fid in restantes:
            if len(sels) >= total_esp:
                break
            sels.append(fid)

        escolhidos[circ_str] = sels[:total_esp]

    return escolhidos


def _escolher_feiticos_combinados_procedurais(
    modo_classe: str,
    classes_objs: list[dict[str, Any]],
    nivel: int,
    valores_base: dict[str, int],
    raca_id: str,
    linhagem_meio_elfo: str | None,
    rng: random.Random,
    modo_feiticos: str = "procedural",
    nivel_entrada_apoio: int | None = None,
) -> dict[str, list[str]]:
    """Seleciona feitiços procedurais para todas as classes conjuradoras da combinação."""
    combinados: dict[str, list[str]] = {}
    usados: dict[str, set[str]] = {}
    for idx, cls in enumerate(classes_objs):
        if not cls.get("conjurador"):
            continue
        nv_ef = (
            calcular_nivel_apoio(nivel, modo_classe, nivel_entrada_apoio)
            if (eh_modo_classe_e_meia(modo_classe) and idx == 1)
            else int(nivel)
        )
        parc = _escolher_feiticos_procedurais(
            classe_id=cls["id"],
            nivel=nv_ef,
            valores_base=valores_base,
            raca_id=raca_id,
            linhagem_meio_elfo=linhagem_meio_elfo,
            rng=rng,
            modo_feiticos=modo_feiticos,
            excluir_por_circulo=usados,
        )
        for circ_str, fids in parc.items():
            combinados.setdefault(circ_str, []).extend(fids)
            usados.setdefault(circ_str, set()).update(fids)
    return combinados


def _escolher_classes_combinadas_procedural(
    modo_classe: str,
    classe_id: str,
    raca_id: str,
    linhagem_meio_elfo: str | None,
    valores_base: dict[str, int],
    rng: random.Random,
    classes_secundarias_in: list[str] | None = None,
    classe_apoio_in: str | None = None,
    nivel: int = 1,
    nivel_entrada_apoio: int | None = None,
) -> tuple[list[str], str | None, list[dict[str, Any]]]:
    """Seleciona e valida as classes combinadas para Multiclasse ou Classe-e-Meia (padrão ou tardia)."""
    classes_map = mapa_classes()
    if modo_classe == "simples":
        return [], None, [classes_map[classe_id]]

    if modo_classe == "multiclasse":
        secs_limpas = [
            str(cid).strip()
            for cid in (classes_secundarias_in or [])
            if str(cid).strip() and not eh_aleatorio(cid)
        ]
        if secs_limpas:
            combo = validar_combinacao_classes(
                modo_classe="multiclasse",
                classe_id=classe_id,
                raca_id=raca_id,
                classes_secundarias_ids=secs_limpas,
                linhagem_meio_elfo=linhagem_meio_elfo,
            )
            return secs_limpas, None, combo["classes_objs"]
    else:
        apoio_limpo = str(classe_apoio_in or "").strip()
        if apoio_limpo and not eh_aleatorio(apoio_limpo):
            combo = validar_combinacao_classes(
                modo_classe=modo_classe,
                classe_id=classe_id,
                raca_id=raca_id,
                classe_apoio_id=apoio_limpo,
                linhagem_meio_elfo=linhagem_meio_elfo,
                nivel=nivel,
                nivel_entrada_apoio=nivel_entrada_apoio,
            )
            return [], apoio_limpo, combo["classes_objs"]

    candidatas_sem_conflito: list[tuple[int, str, dict[str, Any]]] = []
    candidatas_todas: list[tuple[int, str, dict[str, Any]]] = []
    for cid, cls in classes_map.items():
        if cid == classe_id:
            continue
        kwargs_modo = (
            {"classes_secundarias_ids": [cid]}
            if modo_classe == "multiclasse"
            else {"classe_apoio_id": cid, "nivel": nivel, "nivel_entrada_apoio": nivel_entrada_apoio}
        )
        try:
            combo = validar_combinacao_classes(
                modo_classe=modo_classe,
                classe_id=classe_id,
                raca_id=raca_id,
                linhagem_meio_elfo=linhagem_meio_elfo,
                **kwargs_modo,
            )
        except ValueError:
            continue
        score = int(valores_base.get(cls["atributo_principal"], 10))
        item = (score, cid, combo)
        candidatas_todas.append(item)
        if not combo.get("avisos"):
            candidatas_sem_conflito.append(item)

    pool = candidatas_sem_conflito or candidatas_todas
    if not pool:
        raise ValueError(f"Nenhuma combinação {modo_classe!r} válida encontrada para {classe_id!r} ({raca_id!r}).")
    pool.sort(key=lambda x: (-x[0], x[1]))
    _, escolhida, combo_esc = rng.choice(pool[:3])
    if modo_classe == "multiclasse":
        return [escolhida], None, combo_esc["classes_objs"]
    return [], escolhida, combo_esc["classes_objs"]


def gerar_personagem_procedural_cc(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Gera uma ficha procedural completa de Castles & Crusades em qualquer um dos 4 estilos de atributos."""
    from motor.motor_cc.gerador import gerar_ficha_cc

    dados_in = payload or {}

    seed_raw = dados_in.get("seed")
    if seed_raw is not None and str(seed_raw).strip() != "":
        seed = int(seed_raw)
    else:
        seed = random.SystemRandom().randint(1, 2_147_483_647)

    rng = random.Random(seed)

    metodo_raw = str(dados_in.get("metodo_geracao") or "classico_3d6_livre").strip()
    if eh_aleatorio(metodo_raw):
        metodo = rng.choice(sorted(METODOS_GERACAO.keys()))
    elif metodo_raw in METODOS_GERACAO:
        metodo = metodo_raw
    else:
        raise ValueError(f"Método de geração inválido: {metodo_raw!r}. Use um de {list(METODOS_GERACAO)} ou 'aleatorio'")

    papel = str(dados_in.get("papel") or "qualquer").strip()
    papel_classe_raw = str(dados_in.get("papel_classe") or "").strip().lower() or None
    nivel_raw_in = dados_in.get("nivel") if dados_in.get("nivel") is not None else 1
    nivel = resolver_nivel_cc(nivel_raw_in, rng)

    classe_forcada = str(dados_in.get("classe_id") or "").strip() or None
    raca_forcada = str(dados_in.get("raca_id") or "").strip() or None
    disp_forcada = str(dados_in.get("disposicao_id") or "").strip() or None

    modo_classe_raw = str(dados_in.get("modo_classe") or "simples").strip().lower()
    if eh_aleatorio(modo_classe_raw):
        modos_pool = ["simples", "multiclasse", "classe_e_meia"] + (["classe_e_meia_tardia"] if nivel >= 2 else [])
        modo_classe = rng.choice(modos_pool)
    elif modo_classe_raw in MODOS_CLASSE:
        modo_classe = modo_classe_raw
    else:
        raise ValueError(f"Modo de classe inválido: {modo_classe_raw!r}. Use um de {list(MODOS_CLASSE)} ou 'aleatorio'")

    nivel_entrada_apoio: int | None = None
    if modo_classe == "classe_e_meia_tardia":
        if nivel < 2:
            nivel_str = str(nivel_raw_in or "").strip().lower()
            if nivel_str in _VALORES_ALEATORIO or nivel_str in {"aleatorio_24", "aleatorio_1_24"}:
                nivel = rng.randint(2, 24 if "24" in nivel_str else 12)
            else:
                raise ValueError(
                    "Classe-e-Meia Tardia exige personagem de nível 2 ou superior "
                    "(no nível 1 use Classe-e-Meia padrão ou Multiclasse)."
                )
        ent_raw = dados_in.get("nivel_entrada_apoio")
        if ent_raw is not None and str(ent_raw).strip() != "":
            nivel_entrada_apoio = int(ent_raw)
        else:
            nivel_entrada_apoio = rng.randint(2, nivel)

    regra_pv_raw = str(dados_in.get("regra_pv") or "padrao").strip()
    regra_pv = rng.choice(sorted(REGRAS_PV.keys())) if eh_aleatorio(regra_pv_raw) else regra_pv_raw

    modo_equipamentos = str(dados_in.get("modo_equipamentos") or "procedural").strip().lower()
    modo_feiticos = str(dados_in.get("modo_feiticos") or "procedural").strip().lower()

    raw_secs = dados_in.get("classes_secundarias_ids")
    if raw_secs is not None and not isinstance(raw_secs, list):
        raise ValueError("Campo 'classes_secundarias_ids' deve ser uma lista.")
    secs_limpas = [
        str(cid).strip()
        for cid in (raw_secs or [])
        if str(cid).strip() and not eh_aleatorio(cid)
    ]
    apoio_raw = str(dados_in.get("classe_apoio_id") or "").strip()
    apoio_limpo = apoio_raw if (apoio_raw and not eh_aleatorio(apoio_raw)) else None

    excluir_classes: set[str] = set()
    if not classe_forcada or eh_aleatorio(classe_forcada):
        classes_map = mapa_classes()
        raca_check = (
            raca_forcada
            if (raca_forcada and not eh_aleatorio(raca_forcada))
            else ("humano" if (modo_classe == "multiclasse" and len(secs_limpas) >= 2) else "elfo")
        )
        if modo_classe == "multiclasse" and secs_limpas:
            for cid in classes_map:
                if cid in secs_limpas or any(
                    verificar_incompatibilidade_par_classes(
                        cid,
                        sec,
                        raca_id=raca_check,
                        linhagem_meio_elfo="elfica",
                        modo_classe="multiclasse",
                    )
                    for sec in secs_limpas
                ):
                    excluir_classes.add(cid)
        elif eh_modo_classe_e_meia(modo_classe) and apoio_limpo:
            for cid in classes_map:
                if cid == apoio_limpo or verificar_incompatibilidade_par_classes(
                    cid,
                    apoio_limpo,
                    raca_id=raca_check,
                    linhagem_meio_elfo="elfica",
                    modo_classe=modo_classe,
                ):
                    excluir_classes.add(cid)

    # 1. Atributos e Classe (+ conceito específico da classe, quando escolhido)
    raw_attrs = (
        dados_in.get("atributos_base")
        if isinstance(dados_in.get("atributos_base"), dict)
        else (dados_in.get("valores_base") if isinstance(dados_in.get("valores_base"), dict) else None)
    )
    raw_rols = dados_in.get("rolagens") if isinstance(dados_in.get("rolagens"), list) else None

    classe_id, papel_classe_obj, valores_base, rolagens = _escolher_classe_e_atributos(
        metodo=metodo,
        papel=papel,
        classe_forcada=classe_forcada,
        rng=rng,
        seed_rolagem=seed ^ 0x5A5A5A,
        papel_classe_id=papel_classe_raw,
        excluir_classes=excluir_classes or None,
        valores_base_forcados=raw_attrs if metodo in {"old_school_3d6_ordem", "classico_3d6_livre", "heroico_4d6"} else None,
        rolagens_forcadas=raw_rols if metodo in {"old_school_3d6_ordem", "classico_3d6_livre", "heroico_4d6"} else None,
    )

    # 2. Raça, Linhagem, Classes Combinadas, Nome e Disposição
    cids_par = (
        [classe_id, *secs_limpas]
        if modo_classe == "multiclasse"
        else ([classe_id, apoio_limpo] if apoio_limpo else [classe_id])
    )
    precisa_elfo = bool({"cavaleiro", "paladino"} & set(cids_par)) and bool({"mago", "ilusionista", "druida"} & set(cids_par))

    if not raca_forcada or eh_aleatorio(raca_forcada):
        if modo_classe == "multiclasse" and len(secs_limpas) >= 2:
            raca_id = "humano"
        elif precisa_elfo:
            raca_id = rng.choice(["elfo", "meio_elfo"])
        else:
            raca_id = escolher_raca_cc(classe_id, raca_forcada, rng, uniforme=eh_aleatorio(raca_forcada))
    else:
        raca_id = escolher_raca_cc(classe_id, raca_forcada, rng, uniforme=eh_aleatorio(raca_forcada))

    linhagem_meio_elfo = None
    atributo_secundario_meio_elfo = None
    if raca_id == "meio_elfo":
        lin_raw = str(dados_in.get("linhagem_meio_elfo") or "").strip()
        if precisa_elfo and (not lin_raw or eh_aleatorio(lin_raw)):
            linhagem_meio_elfo = "elfica"
        else:
            linhagem_meio_elfo = rng.choice(["elfica", "humana"]) if (not lin_raw or eh_aleatorio(lin_raw)) else lin_raw

    classes_secundarias_ids, classe_apoio_id, classes_objs = _escolher_classes_combinadas_procedural(
        modo_classe=modo_classe,
        classe_id=classe_id,
        raca_id=raca_id,
        linhagem_meio_elfo=linhagem_meio_elfo,
        valores_base=valores_base,
        rng=rng,
        classes_secundarias_in=secs_limpas,
        classe_apoio_in=apoio_limpo,
        nivel=nivel,
        nivel_entrada_apoio=nivel_entrada_apoio,
    )
    classes_ids = [c["id"] for c in classes_objs]

    nome = str(dados_in.get("nome") or "").strip()
    if not nome or eh_aleatorio(nome):
        nome = sortear_nome_cc(classe_id, rng)

    alcunha = str(dados_in.get("alcunha") or "").strip()
    if eh_aleatorio(alcunha):
        alcunha = sortear_alcunha_cc(rng)

    titulos = str(dados_in.get("titulos") or "").strip()
    if not titulos or eh_aleatorio(titulos):
        titulos = sortear_titulo_cc(classe_id, rng)

    disposicao_id = escolher_disposicao_cc(classe_id, disp_forcada, rng, classes_ids=classes_ids)

    # 3. Primários livres coerentes com a prioridade da classe e obrigatórios do modo
    raca_obj = mapa_racas()[raca_id]
    cls_obj = classes_objs[0]
    qtd_livres = int(raca_obj.get("primarios_escolha_jogador", 1))
    total_primarios_raca = int(raca_obj.get("total_atributos_primarios", 1 + qtd_livres))

    primario_classe = cls_obj["atributo_principal"]
    primarios_obrig: list[str] = [primario_classe]
    if modo_classe == "multiclasse":
        for c in classes_objs[1:]:
            ap = c["atributo_principal"]
            if ap not in primarios_obrig:
                primarios_obrig.append(ap)

    vagas_livres = max(0, total_primarios_raca - len(primarios_obrig))
    prioridade = (
        tuple(papel_classe_obj["prioridade_atributos"])
        if papel_classe_obj and papel_classe_obj.get("prioridade_atributos")
        else PRIORIDADE_ATRIBUTOS_CLASSE[classe_id]
    )
    candidatos_prim = [a for a in prioridade if a not in primarios_obrig]
    primarios_escolhidos = candidatos_prim[:vagas_livres]
    prims_set = {*primarios_obrig, *primarios_escolhidos}

    if raca_id == "meio_elfo" and linhagem_meio_elfo == "humana":
        secs = [a for a in prioridade if a not in prims_set]
        atributo_secundario_meio_elfo = secs[0] if secs else None

    # 4. Ouro inicial rolado (combinado) e kit dentro do orçamento e da Categoria de Sobrecarga (CS)
    ajuste_for = int(raca_obj.get("modificadores_atributos", {}).get("forca", 0))
    for_final_est = max(1, int(valores_base["forca"]) + ajuste_for)
    cs_efetivo = calcular_categoria_sobrecarga(
        valor_forca=for_final_est,
        forca_primario=("forca" in prims_set),
        constituicao_primario=("constituicao" in prims_set),
    )
    ouro_rol = obter_ouro_inicial_combinado(
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        modo="rolar",
        seed=seed ^ 0x13579,
    )
    especializacao_arma_id = dados_in.get("especializacao_arma_id")
    if not especializacao_arma_id and "combatente" in classes_ids:
        especializacao_arma_id = _escolher_arma_especializacao_procedural(
            classe_id=classe_id,
            modo_classe=modo_classe,
            classes_ids=classes_ids,
            papel_classe_obj=papel_classe_obj,
            raca_id=raca_id,
            rng=rng,
        )

    kit = montar_kit_equipamentos(
        classe_id,
        ouro_rol["inicial_pc"],
        rng,
        modo=modo_equipamentos,
        cs_max=cs_efetivo,
        papel_classe_obj=papel_classe_obj,
        raca_id=raca_id,
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        arma_prioritaria_id=especializacao_arma_id,
    )

    if "combatente" in classes_ids:
        from motor.motor_cc.combate import obter_armas_elegiveis_especializacao

        elegiveis_esp = set(obter_armas_elegiveis_especializacao(modo_classe, classes_ids))
        armas_compradas_eleg = [aid for aid in kit["armas_ids"] if aid in elegiveis_esp]
        if armas_compradas_eleg and especializacao_arma_id not in armas_compradas_eleg:
            especializacao_arma_id = armas_compradas_eleg[0]

    como_apoio_comb = modo_classe in {"classe_e_meia", "classe_e_meia_tardia"} and len(classes_ids) >= 2 and classes_ids[1] == "combatente"
    especializacao_arma_avancada_id = dados_in.get("especializacao_arma_avancada_id")
    if not especializacao_arma_avancada_id and "combatente" in classes_ids and not como_apoio_comb and nivel >= 13:
        especializacao_arma_avancada_id = especializacao_arma_id

    como_apoio_lut = modo_classe in {"classe_e_meia", "classe_e_meia_tardia"} and len(classes_ids) >= 2 and classes_ids[1] == "lutador"
    maestria_arma_id = dados_in.get("maestria_arma_id")
    if not maestria_arma_id and "lutador" in classes_ids and not como_apoio_lut and nivel >= 20:
        from motor.motor_cc.proficiencias import obter_proficiencias_classe_cc

        armas_lut_set = {
            aid for aid in obter_proficiencias_classe_cc("lutador")["armas"] if aid not in {"flecha", "flecha_prata", "virote"}
        }
        compradas_lut = [aid for aid in kit["armas_ids"] if aid in armas_lut_set]
        if compradas_lut:
            maestria_arma_id = compradas_lut[0]

    treinamento_arma_elfo_id = dados_in.get("treinamento_arma_elfo_id")
    if raca_id == "elfo" and not treinamento_arma_elfo_id:
        from motor.motor_cc.combate import ARMAS_TREINAMENTO_ELFO

        eleg_elfo = set(ARMAS_TREINAMENTO_ELFO)
        treinamento_arma_elfo_id = next(
            (aid for aid in kit["armas_ids"] if aid in eleg_elfo),
            "espada_longa",
        )

    # 5. Feitiços (para todas as conjuradoras da combinação)
    feiticos_escolhidos = _escolher_feiticos_combinados_procedurais(
        modo_classe=modo_classe,
        classes_objs=classes_objs,
        nivel=nivel,
        valores_base=valores_base,
        raca_id=raca_id,
        linhagem_meio_elfo=linhagem_meio_elfo,
        rng=rng,
        modo_feiticos=modo_feiticos,
        nivel_entrada_apoio=nivel_entrada_apoio,
    )

    payload_geracao: dict[str, Any] = {
        "nome": nome,
        "alcunha": alcunha,
        "titulos": titulos,
        "jogador": str(dados_in.get("jogador") or "").strip(),
        "raca_id": raca_id,
        "linhagem_meio_elfo": linhagem_meio_elfo,
        "atributo_secundario_meio_elfo": atributo_secundario_meio_elfo,
        "classe_id": classe_id,
        "papel_classe": papel_classe_obj["id"] if papel_classe_obj else None,
        "modo_classe": modo_classe,
        "classes_secundarias_ids": classes_secundarias_ids,
        "classe_apoio_id": classe_apoio_id,
        "nivel_entrada_apoio": nivel_entrada_apoio,
        "nivel": nivel,
        "disposicao_id": disposicao_id,
        "metodo_geracao": metodo,
        "regra_pv": regra_pv,
        "atributos_base": valores_base,
        "primarios_escolhidos": primarios_escolhidos,
        "armadura_id": kit["armadura_id"],
        "escudo_id": kit["escudo_id"],
        "elmo_id": kit["elmo_id"],
        "armas_ids": kit["armas_ids"],
        "itens_ids": kit["itens_ids"],
        "especializacao_arma_id": especializacao_arma_id,
        "especializacao_arma_avancada_id": especializacao_arma_avancada_id,
        "maestria_arma_id": maestria_arma_id,
        "treinamento_arma_elfo_id": treinamento_arma_elfo_id if raca_id == "elfo" else None,
        "bonus_atributo_nv15": (classes_objs[0]["atributo_principal"] if nivel >= 15 else None),
        "modo_equipamentos": modo_equipamentos,
        "modo_feiticos": modo_feiticos,
        "modo_ouro": "manual",
        "ouro_manual_po": ouro_rol["inicial_po"],
        "auto_completar_feiticos": False,
        "feiticos_escolhidos": feiticos_escolhidos,
        "seed": seed ^ 0x24680,
    }

    ficha = gerar_ficha_cc(payload_geracao)
    ficha["meta_procedural"] = {
        "seed": seed,
        "papel": papel,
        "papel_classe": papel_classe_obj["id"] if papel_classe_obj else None,
        "papel_classe_nome": papel_classe_obj["nome"] if papel_classe_obj else None,
        "metodo_geracao": metodo,
        "rolagens": rolagens,
        "payload_gerado": payload_geracao,
    }
    return ficha
