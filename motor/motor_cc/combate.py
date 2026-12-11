"""Cálculos de combate, Pontos de Vida, Classe de Armadura, BpA, ataques e habilidades de C&C."""

from __future__ import annotations

import random
import re
from typing import Any

REGRAS_PV: dict[str, dict[str, str]] = {
    "padrao": {
        "id": "padrao",
        "nome": "Padrão (rolar DV desde o 1º nível)",
        "rotulo_ficha": "HP: Padrão (rolado)",
        "descricao": "Rola o Dado de Vida da classe + Modificador de Constituição em cada nível desde o 1º (mínimo 1 por nível).",
    },
    "maximo_cheio": {
        "id": "maximo_cheio",
        "nome": "Cheio no 1º nível (máximo no Nv. 1)",
        "rotulo_ficha": "HP: Cheio no 1º Nv.",
        "descricao": "Recebe o valor máximo do Dado de Vida no 1º nível + Mod CON; nos níveis 2–10 rola o DV normalmente.",
    },
    "rolar_2x_maior": {
        "id": "rolar_2x_maior",
        "nome": "Rolar 2x no 1º nível (pegar o maior)",
        "rotulo_ficha": "HP: Rolar 2x no 1º Nv.",
        "descricao": "Rola o Dado de Vida duas vezes no 1º nível e fica com o maior resultado + Mod CON; nos níveis 2–10 rola 1x normalmente.",
    },
}


def _faces_dado(dado_vida: str) -> int:
    m = re.search(r"d(\d+)", str(dado_vida), re.IGNORECASE)
    if not m:
        raise ValueError(f"Dado de vida inválido: {dado_vida!r}")
    return int(m.group(1))


def obter_linha_progressao(classe: dict[str, Any], nivel: int) -> dict[str, Any]:
    """Retorna a linha de progressão (bpa, ppe, pv, habilidades) para o nível (1–24)."""
    if nivel < 1 or nivel > 24:
        raise ValueError(f"Nível fora da faixa suportada (1–24): {nivel}")
    prog = classe.get("progressao", [])
    for linha in prog:
        if int(linha["nivel"]) == nivel:
            return linha
    raise ValueError(f"Nível {nivel} não encontrado na progressão de {classe['id']}")


def obter_proximo_ppe(classe: dict[str, Any], nivel: int) -> int | None:
    """Retorna o PPE necessário para atingir o próximo nível (ou None no nível 24)."""
    if nivel >= 24:
        return None
    prox = obter_linha_progressao(classe, nivel + 1)
    return int(prox["ppe"])


def calcular_pv(
    classe: dict[str, Any],
    nivel: int,
    mod_con: int,
    regra_pv: str = "padrao",
    pv_por_nivel_manual: list[int] | None = None,
    seed: int | None = None,
    dado_vida_override: str | None = None,
    pv_apos_nivel_10_override: int | None = None,
    dado_vida_apos_nivel: tuple[int, str, int] | None = None,
) -> dict[str, Any]:
    """Calcula PV total e por nível (1º ao 24º), seguindo dado_vida (N1–10) e pv_apos_nivel_10 (N11+)."""
    if regra_pv not in REGRAS_PV:
        raise ValueError(f"Regra de PV inválida: {regra_pv!r}. Use uma de {list(REGRAS_PV)}")

    dado_vida_efetivo = str(dado_vida_override or classe["dado_vida"])
    faces_base = _faces_dado(dado_vida_efetivo)
    pv_pos_10_base = int(
        pv_apos_nivel_10_override if pv_apos_nivel_10_override is not None else classe.get("pv_apos_nivel_10", 2)
    )
    nv_transicao = int(dado_vida_apos_nivel[0]) if dado_vida_apos_nivel is not None else None
    dv_evolucao = str(dado_vida_apos_nivel[1]) if dado_vida_apos_nivel is not None else dado_vida_efetivo
    faces_evolucao = _faces_dado(dv_evolucao) if dado_vida_apos_nivel is not None else faces_base
    pv_pos_10_evolucao = int(dado_vida_apos_nivel[2]) if dado_vida_apos_nivel is not None else pv_pos_10_base

    rng = random.Random(seed) if seed is not None else random.SystemRandom()

    por_nivel: list[dict[str, Any]] = []
    for nv in range(1, nivel + 1):
        usar_evolucao = nv_transicao is not None and nv > nv_transicao
        faces = faces_evolucao if usar_evolucao else faces_base
        pv_pos_10 = pv_pos_10_evolucao if usar_evolucao else pv_pos_10_base

        if pv_por_nivel_manual and nv <= len(pv_por_nivel_manual) and pv_por_nivel_manual[nv - 1] is not None:
            ganho = max(1, int(pv_por_nivel_manual[nv - 1]))
            por_nivel.append({"nivel": nv, "rolagem": None, "mod_con": mod_con, "pv": ganho, "origem": "manual"})
            continue

        if nv > 10:
            # Em C&C após o 10º nível ganha-se PV fixo por nível sem aplicar Mod CON
            por_nivel.append({"nivel": nv, "rolagem": pv_pos_10, "mod_con": 0, "pv": pv_pos_10, "origem": "fixo_pos_10"})
            continue

        rolagens_detalhe: list[int] | None = None
        if regra_pv == "maximo_cheio" and nv == 1:
            rol = faces
        elif regra_pv == "rolar_2x_maior" and nv == 1:
            r1 = rng.randint(1, faces)
            r2 = rng.randint(1, faces)
            rol = max(r1, r2)
            rolagens_detalhe = [r1, r2]
        else:
            rol = rng.randint(1, faces)

        ganho = max(1, rol + mod_con)
        entrada = {"nivel": nv, "rolagem": rol, "mod_con": mod_con, "pv": ganho, "origem": regra_pv}
        if rolagens_detalhe is not None:
            entrada["rolagens"] = rolagens_detalhe
        por_nivel.append(entrada)

    total = sum(x["pv"] for x in por_nivel)
    dado_vida_exibicao = (
        f"{dado_vida_efetivo}→{dv_evolucao}"
        if (dado_vida_apos_nivel is not None and dv_evolucao != dado_vida_efetivo)
        else dado_vida_efetivo
    )
    return {
        "dado_vida": dado_vida_exibicao,
        "dado_vida_evolucao": dv_evolucao,
        "pv_apos_nivel_10": pv_pos_10_evolucao if dado_vida_apos_nivel is not None else pv_pos_10_base,
        "regra_pv": regra_pv,
        "rotulo_pv": REGRAS_PV[regra_pv]["rotulo_ficha"],
        "total": total,
        "por_nivel": por_nivel,
    }


def calcular_ca(
    mod_des: int,
    armadura: dict[str, Any] | None = None,
    escudo: dict[str, Any] | None = None,
    elmo: dict[str, Any] | None = None,
    bonus_magia: int = 0,
    bonus_var: int = 0,
    sobrecarregado: bool = False,
    bonus_lutador: int = 0,
    bonus_espaco_batalha: int = 0,
    bonus_proeza_marcial: int = 0,
) -> dict[str, Any]:
    """Calcula CA oficial de C&C: 10 + Armadura + Escudo + Mod DES + Magia + Var (+ bônus de classe/raça)."""
    bonus_arm = int(armadura.get("ca", 0)) if armadura else 0
    bonus_esc = int(escudo.get("ca", 0)) if escudo else 0
    mod_des_efetivo = 0 if (sobrecarregado and mod_des > 0) else mod_des
    b_lut = max(0, int(bonus_lutador or 0))
    b_esp = max(0, int(bonus_espaco_batalha or 0))
    b_pm = max(0, int(bonus_proeza_marcial or 0))
    var_total = int(bonus_var) + b_lut + b_esp + b_pm

    total = 10 + bonus_arm + bonus_esc + mod_des_efetivo + int(bonus_magia) + var_total
    return {
        "total": total,
        "base": 10,
        "armadura": bonus_arm,
        "escudo": bonus_esc,
        "mod_destreza": mod_des_efetivo,
        "magia": int(bonus_magia),
        "var": var_total,
        "bonus_lutador": b_lut,
        "bonus_espaco_batalha": b_esp,
        "bonus_proeza_marcial": b_pm,
        "ca_base_lutador": (10 + b_lut) if b_lut > 0 else None,
        "armadura_nome": armadura["nome"] if armadura else "Nenhuma",
        "escudo_nome": escudo["nome"] if escudo else "Nenhum",
        "elmo_nome": elmo["nome"] if elmo else "Nenhum",
        "perdeu_des_por_sobrecarga": bool(sobrecarregado and mod_des > 0),
    }


def resolver_bonus_proeza_marcial_meio_orc(
    raca_id: str,
    armadura: dict[str, Any] | None = None,
) -> int:
    """Retorna +1 CA de Proeza Marcial (Meio-Orc) sempre que não estiver usando armadura."""
    if str(raca_id or "").strip().lower() != "meio_orc":
        return 0
    return 1 if armadura is None else 0


ARMAS_TREINAMENTO_ELFO: tuple[str, ...] = (
    "arco_longo_composto",
    "arco_curto_composto",
    "arco_longo",
    "arco_curto",
    "espada_longa",
    "espada_curta",
)


def resolver_treinamento_armas_elfo(
    raca_id: str,
    arma_id: str | None = None,
    armas_equipadas_ids: list[str] | None = None,
) -> dict[str, Any] | None:
    """Resolve Treinamento com Armas do Elfo (+1 ataque com 1 arma elegível escolhida)."""
    if str(raca_id or "").strip().lower() != "elfo":
        return None

    from motor.motor_cc.dados import mapa_todos_equipamentos

    catalogo = mapa_todos_equipamentos()
    elegiveis = set(ARMAS_TREINAMENTO_ELFO)
    limpo = str(arma_id or "").strip()
    if limpo:
        if limpo not in elegiveis:
            raise ValueError(
                f"Arma inválida para Treinamento com Armas do Elfo: {limpo!r}. "
                f"Escolha uma de {list(ARMAS_TREINAMENTO_ELFO)}."
            )
        escolhida = limpo
    else:
        eq_ids = [str(x or "").strip() for x in (armas_equipadas_ids or [])]
        escolhida = next((x for x in eq_ids if x in elegiveis), "espada_longa")

    nome = catalogo[escolhida]["nome"] if escolhida in catalogo else escolhida
    return {
        "arma_id": escolhida,
        "arma_nome": nome,
        "bonus_ataque": 1,
        "resumo": f"{nome}: +1 nas jogadas de ataque (Treinamento com Armas Élfico).",
    }


IDS_MUNICAO: frozenset[str] = frozenset({"flecha", "flecha_prata", "virote"})
_IDS_MUNICAO_SEM_ESPECIALIZACAO: frozenset[str] = IDS_MUNICAO
IDS_PROJETEIS_SEM_FOR_DANO: frozenset[str] = frozenset(
    {
        "arco_longo",
        "arco_longo_composto",
        "arco_curto",
        "arco_curto_composto",
        "besta_leve",
        "besta_de_mao",
        "besta_pesada",
        "funda",
        "zarabatana",
    }
)


def calcular_ataques(
    armas: list[dict[str, Any]],
    bpa: int,
    mod_for: int,
    mod_des: int,
    bonus_magia: int = 0,
    bonus_var: int = 0,
    bonus_por_arma: dict[str, int] | None = None,
    bonus_ataque_por_arma: dict[str, int] | None = None,
) -> list[dict[str, Any]]:
    """Monta os blocos de ataque e dano para cada arma equipada, agrupando unidades repetidas."""
    grupos: dict[str, dict[str, Any]] = {}
    for arma in armas:
        aid = arma["id"]
        if aid in IDS_MUNICAO:
            continue
        if aid not in grupos:
            grupos[aid] = {"arma": arma, "qtd": 0}
        grupos[aid]["qtd"] += 1

    resultado: list[dict[str, Any]] = []
    for grp in grupos.values():
        arma = grp["arma"]
        qtd = grp["qtd"]
        cat = arma.get("categoria", "")
        is_projetil = cat == "armas_projeteis"
        mod_atq = mod_des if is_projetil else mod_for
        # Armas de arremesso / corpo a corpo somam FOR no dano; projéteis mecânicos/sopro não somam FOR
        mod_dano = 0 if arma["id"] in IDS_PROJETEIS_SEM_FOR_DANO else mod_for
        bonus_esp = int((bonus_por_arma or {}).get(arma["id"], 0))
        bonus_atq_extra = int((bonus_ataque_por_arma or {}).get(arma["id"], 0))
        var_atq_total = int(bonus_var) + bonus_esp + bonus_atq_extra
        var_dano_total = int(bonus_var) + bonus_esp
        total_atq = int(bpa) + mod_atq + var_atq_total + int(bonus_magia)

        dano_base = str(arma.get("dano", "1d4"))
        mod_dano_total = mod_dano + var_dano_total + int(bonus_magia)
        if mod_dano_total > 0:
            total_dano = f"{dano_base}+{mod_dano_total}"
        elif mod_dano_total < 0:
            total_dano = f"{dano_base}{mod_dano_total}"
        else:
            total_dano = dano_base

        nome_exibicao = f"{arma['nome']}: {qtd}" if qtd > 1 else arma["nome"]

        resultado.append(
            {
                "id": arma["id"],
                "nome": nome_exibicao,
                "quantidade": qtd,
                "tipo": "distancia" if is_projetil else "corpo_a_corpo",
                "bpa": int(bpa),
                "mod_ataque": mod_atq,
                "var_ataque": var_atq_total,
                "magia_ataque": int(bonus_magia),
                "total_ataque": total_atq,
                "dano_base": dano_base,
                "mod_dano": mod_dano,
                "var_dano": var_dano_total,
                "magia_dano": int(bonus_magia),
                "total_dano": total_dano,
                "especializacao_bonus": bonus_esp,
                "treinamento_elfo_bonus": bonus_atq_extra,
                "alcance": arma.get("distancia") or arma.get("alcance") or "Corpo a corpo",
            }
        )
    return resultado


def obter_armas_elegiveis_especializacao(
    modo_classe: str,
    classes_ids: list[str],
) -> list[str]:
    """Retorna os IDs de armas elegíveis para Especialização em Armas conforme o modo de classe."""
    from motor.motor_cc.multiclasse import eh_modo_classe_e_meia
    from motor.motor_cc.proficiencias import (
        obter_proficiencias_classe_cc,
        obter_proficiencias_combinadas_cc,
    )

    modo = str(modo_classe or "simples").strip().lower()
    if eh_modo_classe_e_meia(modo) and len(classes_ids) >= 2 and classes_ids[1] == "combatente":
        armas_raw = obter_proficiencias_classe_cc(classes_ids[0])["armas"]
    else:
        armas_raw = obter_proficiencias_combinadas_cc(modo, classes_ids)["armas"]
    return [aid for aid in armas_raw if aid not in _IDS_MUNICAO_SEM_ESPECIALIZACAO]


def resolver_especializacao_armas_combatente(
    modo_classe: str,
    classes_ids: list[str],
    nivel: int,
    especializacao_arma_id: str | None = None,
    especializacao_arma_avancada_id: str | None = None,
    nivel_entrada_apoio: int | None = None,
    armas_equipadas_ids: list[str] | None = None,
) -> dict[str, Any] | None:
    """Resolve Especialização em Armas (Nv. 1/7/19) e Avançada (Nv. 13/19) do Combatente."""
    if "combatente" not in classes_ids:
        return None

    from motor.motor_cc.dados import mapa_todos_equipamentos
    from motor.motor_cc.multiclasse import calcular_nivel_apoio, eh_modo_classe_e_meia

    modo = str(modo_classe or "simples").strip().lower()
    como_apoio = eh_modo_classe_e_meia(modo) and len(classes_ids) >= 2 and classes_ids[1] == "combatente"
    nivel_combatente = (
        calcular_nivel_apoio(nivel, modo, nivel_entrada_apoio)
        if como_apoio
        else int(nivel)
    )

    elegiveis = obter_armas_elegiveis_especializacao(modo, classes_ids)
    elegiveis_set = set(elegiveis)
    catalogo = mapa_todos_equipamentos()

    def _validar_arma(arma_in: str | None, rotulo: str) -> str | None:
        limpo = str(arma_in or "").strip()
        if not limpo:
            return None
        if limpo not in catalogo or catalogo[limpo].get("categoria") not in {"armas_corpo_a_corpo", "armas_projeteis"}:
            raise ValueError(f"Arma de {rotulo} desconhecida: {limpo!r}.")
        if limpo not in elegiveis_set:
            raise ValueError(
                f"A arma {catalogo[limpo]['nome']!r} não é permitida para Especialização em Armas nesta combinação de classes."
            )
        return limpo

    arma_id = _validar_arma(especializacao_arma_id, "Especialização em Armas")
    arma_avancada_id = _validar_arma(especializacao_arma_avancada_id, "Especialização Avançada em Armas")

    if nivel_combatente <= 0:
        bonus_primario = 0
    elif nivel_combatente <= 6:
        bonus_primario = 1
    elif nivel_combatente <= 18:
        bonus_primario = 2
    else:
        bonus_primario = 3

    tem_avancada = (not como_apoio) and (nivel_combatente >= 13)
    if tem_avancada:
        if arma_avancada_id is None and arma_id is not None:
            arma_avancada_id = arma_id
        bonus_avancado = 2 if nivel_combatente >= 19 else 1
    else:
        bonus_avancado = 0
        if not como_apoio and nivel_combatente < 13:
            # Mantém eventual arma avançada salva somente após o Nv. 13; abaixo disso não concede bônus
            arma_avancada_id = arma_avancada_id

    bonus_por_arma: dict[str, int] = {}
    if arma_id and bonus_primario > 0:
        bonus_por_arma[arma_id] = bonus_por_arma.get(arma_id, 0) + bonus_primario
    if tem_avancada and arma_avancada_id and bonus_avancado > 0:
        bonus_por_arma[arma_avancada_id] = bonus_por_arma.get(arma_avancada_id, 0) + bonus_avancado

    arma_nome = catalogo[arma_id]["nome"] if arma_id and arma_id in catalogo else None
    arma_avancada_nome = (
        catalogo[arma_avancada_id]["nome"] if (tem_avancada and arma_avancada_id and arma_avancada_id in catalogo) else None
    )
    acumulada_na_primeira = bool(tem_avancada and arma_id and arma_avancada_id == arma_id)

    if nivel_combatente <= 0:
        resumo = (
            f"Apoio Nv. 0: Especialização em Armas ainda inativa ({arma_nome or 'sem arma escolhida'}; ativa +1/+1 ao atingir Apoio Nv. 1)."
        )
    elif not arma_id:
        resumo = f"Nenhuma arma selecionada para Especialização em Armas (+{bonus_primario}/+{bonus_primario} no nível {nivel_combatente})."
    elif acumulada_na_primeira:
        total_acum = bonus_primario + bonus_avancado
        resumo = (
            f"{arma_nome}: +{total_acum} ataque / +{total_acum} dano "
            f"(+{bonus_primario} Especialização + +{bonus_avancado} Avançada acumulada)"
        )
    elif tem_avancada and arma_avancada_nome:
        resumo = (
            f"1ª: {arma_nome} (+{bonus_primario}/+{bonus_primario}) | "
            f"2ª (Avançada): {arma_avancada_nome} (+{bonus_avancado}/+{bonus_avancado})"
        )
    else:
        resumo = f"{arma_nome}: +{bonus_primario} ataque / +{bonus_primario} dano"

    return {
        "ativa": bool(arma_id and bonus_primario > 0),
        "nivel_combatente": nivel_combatente,
        "como_apoio": como_apoio,
        "arma_id": arma_id,
        "arma_nome": arma_nome,
        "bonus_primario": bonus_primario,
        "tem_avancada": tem_avancada,
        "arma_avancada_id": arma_avancada_id if tem_avancada else None,
        "arma_avancada_nome": arma_avancada_nome,
        "acumulada_na_primeira": acumulada_na_primeira,
        "bonus_avancado": bonus_avancado,
        "bonus_por_arma": bonus_por_arma,
        "resumo": resumo,
    }


def aplicar_especializacao_nas_habilidades(
    habilidades: dict[str, list[dict[str, Any]]],
    bloco_esp: dict[str, Any] | None,
) -> None:
    """Enriquece as habilidades de Especialização do Combatente com a arma escolhida e bônus ativos."""
    if not bloco_esp or not isinstance(habilidades, dict):
        return
    arma_nome = bloco_esp.get("arma_nome")
    arma_av_nome = bloco_esp.get("arma_avancada_nome")
    bonus_p = int(bloco_esp.get("bonus_primario") or 0)
    bonus_av = int(bloco_esp.get("bonus_avancado") or 0)
    acum = bool(bloco_esp.get("acumulada_na_primeira"))

    for h in habilidades.get("classe", []):
        nome_low = str(h.get("nome") or "").strip().lower()
        if nome_low == "especialização em armas":
            if arma_nome:
                if bonus_p <= 0:
                    h["resumo"] = f"Arma escolhida: {arma_nome} (Apoio Nv. 0: +0; ativa +1/+1 no Apoio Nv. 1)."
                else:
                    h["resumo"] = f"{arma_nome}: +{bonus_p} em ataque e +{bonus_p} em dano."
        elif nome_low == "especialização avançada em armas" and bloco_esp.get("tem_avancada"):
            if arma_av_nome:
                if acum:
                    total_acum = bonus_p + bonus_av
                    h["resumo"] = (
                        f"Acumulada em {arma_av_nome}: +{bonus_av}/+{bonus_av} adicional "
                        f"(total +{total_acum}/+{total_acum} em ataque e dano)."
                    )
                else:
                    h["resumo"] = f"2ª arma ({arma_av_nome}): +{bonus_av} em ataque e +{bonus_av} em dano."


def resolver_bonus_espaco_batalha_combatente(
    modo_classe: str,
    classes_ids: list[str],
    nivel: int,
    armas: list[dict[str, Any]] | None = None,
) -> int:
    """Retorna +1 CA de Espaço de Batalha (Combatente Nv. 13+ fora de Classe-e-Meia apoio) se não usar arma de 2 mãos."""
    if "combatente" not in classes_ids or int(nivel) < 13:
        return 0
    from motor.motor_cc.multiclasse import eh_modo_classe_e_meia

    modo = str(modo_classe or "simples").strip().lower()
    if eh_modo_classe_e_meia(modo) and len(classes_ids) >= 2 and classes_ids[1] == "combatente":
        return 0
    armas_lista = list(armas or [])
    armas_cac = [
        a for a in armas_lista
        if isinstance(a, dict) and (a.get("categoria") == "armas_corpo_a_corpo" or "duas_maos" in a)
    ]
    if armas_cac and bool(armas_cac[0].get("duas_maos")):
        return 0
    return 1


def _valor_escala_lutador(nivel: int, faixas: tuple[tuple[int, Any], ...], padrao: Any = 0) -> Any:
    res = padrao
    for nv_min, val in faixas:
        if nivel >= nv_min:
            res = val
    return res


def resolver_mecanicas_lutador(
    modo_classe: str,
    classes_ids: list[str],
    nivel: int,
    armadura: dict[str, Any] | None = None,
    escudo: dict[str, Any] | None = None,
    movimento_base_raca_m: float = 9.0,
    categoria_sobrecarga_id: str = "descarregado",
    nivel_entrada_apoio: int | None = None,
    maestria_arma_id: str | None = None,
) -> dict[str, Any] | None:
    """Resolve todas as mecânicas numéricas do Lutador (Nv. 1–24) pela tabela oficial (pp. 58–62)."""
    if "lutador" not in classes_ids:
        return None

    from motor.motor_cc.dados import mapa_classes, mapa_todos_equipamentos
    from motor.motor_cc.multiclasse import calcular_nivel_apoio, eh_modo_classe_e_meia
    from motor.motor_cc.proficiencias import obter_proficiencias_classe_cc

    modo = str(modo_classe or "simples").strip().lower()
    como_apoio = eh_modo_classe_e_meia(modo) and len(classes_ids) >= 2 and classes_ids[1] == "lutador"
    nivel_lutador = (
        calcular_nivel_apoio(nivel, modo, nivel_entrada_apoio)
        if como_apoio
        else int(nivel)
    )

    cls_lut = mapa_classes()["lutador"]
    tabela = cls_lut.get("tabela_habilidades_especiais", [])
    linha_esp: dict[str, Any] | None = None
    if nivel_lutador >= 1:
        for ent in tabela:
            if int(ent.get("nivel", 0)) == nivel_lutador:
                linha_esp = ent
                break

    usando_armadura_ou_escudo = bool(armadura or escudo)
    artes_ativas = bool(linha_esp is not None and not usando_armadura_ou_escudo)

    if artes_ativas and linha_esp is not None:
        ca_base = int(linha_esp["ca_base"])
        bonus_ca = max(0, ca_base - 10)
        ataque_primario = linha_esp.get("ataque_primario")
        ataque_secundario = linha_esp.get("ataque_secundario")
        ataque_terciario = None if como_apoio else linha_esp.get("ataque_terciario")
        agarrar_subjugar_bonus = 2
    else:
        ca_base = 10
        bonus_ca = 0
        ataque_primario = None
        ataque_secundario = None
        ataque_terciario = None
        agarrar_subjugar_bonus = 0

    movimento_rapido_ativo = bool(not como_apoio and artes_ativas and linha_esp is not None)
    movimento_base_lutador_m: float | None = None
    movimento_m: float | None = None
    if movimento_rapido_ativo and linha_esp is not None:
        movimento_base_lutador_m = float(linha_esp["movimento_m"])
        cat_sb = str(categoria_sobrecarga_id or "descarregado").strip().lower()
        if cat_sb == "sobrecarregado":
            movimento_m = 1.5
        elif cat_sb == "carregado":
            movimento_m = 9.0 if float(movimento_base_raca_m) >= 9.0 else max(1.5, float(movimento_base_raca_m) - 3.0)
        else:
            movimento_m = movimento_base_lutador_m

    punhos_de_ferro = (
        int(_valor_escala_lutador(nivel_lutador, ((3, 1), (5, 2), (8, 3), (12, 4), (17, 5)), 0))
        if nivel_lutador >= 1
        else 0
    )
    ataque_atordoante_usos_dia = max(0, nivel_lutador)
    corpo_de_ferro_bonus = (
        int(_valor_escala_lutador(nivel_lutador, ((1, 1), (3, 2), (6, 3), (10, 4), (15, 5)), 0))
        if (not como_apoio and nivel_lutador >= 1)
        else 0
    )
    mente_de_ferro_bonus = (
        int(_valor_escala_lutador(nivel_lutador, ((9, 3), (11, 4), (14, 5)), 0))
        if (not como_apoio and nivel_lutador >= 1)
        else 0
    )
    desviar_projeteis_por_rodada = (
        int(_valor_escala_lutador(nivel_lutador, ((2, 1), (6, 2), (11, 3), (16, 4), (20, 5)), 0))
        if (not como_apoio and nivel_lutador >= 1)
        else 0
    )
    queda_lenta_m = (
        float(_valor_escala_lutador(nivel_lutador, ((4, 6.0), (6, 7.5), (9, 9.0), (13, 10.5), (18, 12.0)), 0.0))
        if (not como_apoio and nivel_lutador >= 1)
        else 0.0
    )
    reacao_rapida_iniciativa = (
        int(_valor_escala_lutador(nivel_lutador, ((18, 1), (24, 2)), 0))
        if (not como_apoio and nivel_lutador >= 1)
        else 0
    )
    bonus_constituicao_nv15 = 1 if (not como_apoio and nivel_lutador >= 15) else 0
    tem_maestria_armas = bool(not como_apoio and nivel_lutador >= 20)

    maestria_limpa = str(maestria_arma_id or "").strip() or None
    maestria_nome: str | None = None
    bonus_por_arma: dict[str, int] = {}
    if maestria_limpa:
        catalogo = mapa_todos_equipamentos()
        armas_lut_set = {
            aid for aid in obter_proficiencias_classe_cc("lutador")["armas"] if aid not in _IDS_MUNICAO_SEM_ESPECIALIZACAO
        }
        if maestria_limpa not in catalogo or catalogo[maestria_limpa].get("categoria") not in {"armas_corpo_a_corpo", "armas_projeteis"}:
            raise ValueError(f"Arma de Maestria em Armas desconhecida: {maestria_limpa!r}.")
        if maestria_limpa not in armas_lut_set:
            raise ValueError(
                f"A arma {catalogo[maestria_limpa]['nome']!r} não pertence às armas do Lutador para Maestria em Armas."
            )
        if tem_maestria_armas:
            maestria_nome = catalogo[maestria_limpa]["nome"]
            bonus_por_arma[maestria_limpa] = 1

    partes_resumo: list[str] = []
    if nivel_lutador <= 0:
        partes_resumo.append("Apoio Nv. 0: Combate Corpo a Corpo e Punhos de Ferro inativos até o Apoio Nv. 1.")
    elif usando_armadura_ou_escudo:
        partes_resumo.append("Equipado com armadura/escudo: CA corporal, Movimento Rápido e Combate Corpo a Corpo suprimidos.")
    else:
        dados_des = "/".join(x for x in (ataque_primario, ataque_secundario, ataque_terciario) if x)
        partes_resumo.append(f"CA base {ca_base} (+{bonus_ca})")
        if dados_des:
            partes_resumo.append(f"Desarmado {dados_des}")
        if movimento_m is not None:
            mov_fmt = str(int(movimento_m)) if movimento_m == int(movimento_m) else str(movimento_m).replace(".", ",")
            partes_resumo.append(f"Mov. {mov_fmt} m")
    if punhos_de_ferro > 0:
        partes_resumo.append(f"Punhos Mágicos +{punhos_de_ferro}")
    if corpo_de_ferro_bonus > 0:
        partes_resumo.append(f"Corpo de Ferro +{corpo_de_ferro_bonus} JP")
    if mente_de_ferro_bonus > 0:
        partes_resumo.append(f"Mente de Ferro +{mente_de_ferro_bonus} JP")
    if desviar_projeteis_por_rodada > 0:
        partes_resumo.append(f"Desviar Projéteis {desviar_projeteis_por_rodada}x/rod.")
    if queda_lenta_m > 0:
        ql_fmt = str(int(queda_lenta_m)) if queda_lenta_m == int(queda_lenta_m) else str(queda_lenta_m).replace(".", ",")
        partes_resumo.append(f"Queda Lenta {ql_fmt} m")
    if reacao_rapida_iniciativa > 0:
        acao_extra = " (+ação extra 11+)" if nivel_lutador >= 24 else ""
        partes_resumo.append(f"Iniciativa +{reacao_rapida_iniciativa}{acao_extra}")
    if maestria_nome:
        partes_resumo.append(f"Maestria: {maestria_nome} (+1/+1)")

    return {
        "ativa": artes_ativas,
        "nivel_lutador": nivel_lutador,
        "como_apoio": como_apoio,
        "usando_armadura_ou_escudo": usando_armadura_ou_escudo,
        "ca_base": ca_base,
        "bonus_ca": bonus_ca,
        "movimento_rapido_ativo": movimento_rapido_ativo,
        "movimento_base_lutador_m": movimento_base_lutador_m,
        "movimento_m": movimento_m,
        "ataque_primario": ataque_primario,
        "ataque_secundario": ataque_secundario,
        "ataque_terciario": ataque_terciario,
        "punhos_de_ferro": punhos_de_ferro,
        "agarrar_subjugar_bonus": agarrar_subjugar_bonus,
        "ataque_atordoante_usos_dia": ataque_atordoante_usos_dia,
        "corpo_de_ferro_bonus": corpo_de_ferro_bonus,
        "mente_de_ferro_bonus": mente_de_ferro_bonus,
        "desviar_projeteis_por_rodada": desviar_projeteis_por_rodada,
        "queda_lenta_m": queda_lenta_m,
        "reacao_rapida_iniciativa": reacao_rapida_iniciativa,
        "bonus_constituicao_nv15": bonus_constituicao_nv15,
        "tem_maestria_armas": tem_maestria_armas,
        "maestria_arma_id": maestria_limpa if tem_maestria_armas else None,
        "maestria_arma_nome": maestria_nome,
        "bonus_por_arma": bonus_por_arma,
        "resumo": " | ".join(partes_resumo),
    }


def montar_ataques_desarmados_lutador(
    bloco_lutador: dict[str, Any] | None,
    bpa: int,
    mod_for: int,
) -> list[dict[str, Any]]:
    """Monta os ataques desarmados (Primário, Secundário N6+, Terciário N16+) do Lutador."""
    if not bloco_lutador or not bloco_lutador.get("ativa"):
        return []

    punhos = int(bloco_lutador.get("punhos_de_ferro") or 0)
    sufixo_mag = f" [Mágico +{punhos}]" if punhos > 0 else ""
    total_atq = int(bpa) + int(mod_for)

    def _dano_total(dano_base: str) -> str:
        if mod_for > 0:
            return f"{dano_base}+{mod_for}"
        if mod_for < 0:
            return f"{dano_base}{mod_for}"
        return dano_base

    slots = (
        ("desarmado_primario", "Golpe Desarmado (Primário)", bloco_lutador.get("ataque_primario")),
        ("desarmado_secundario", "Golpe Desarmado (Secundário)", bloco_lutador.get("ataque_secundario")),
        ("desarmado_terciario", "Golpe Desarmado (Terciário)", bloco_lutador.get("ataque_terciario")),
    )
    resultado: list[dict[str, Any]] = []
    for aid, rotulo, dado in slots:
        if not dado:
            continue
        resultado.append(
            {
                "id": aid,
                "nome": f"{rotulo}{sufixo_mag}",
                "quantidade": 1,
                "tipo": "corpo_a_corpo",
                "desarmado": True,
                "bpa": int(bpa),
                "mod_ataque": int(mod_for),
                "var_ataque": 0,
                "magia_ataque": 0,
                "total_ataque": total_atq,
                "dano_base": str(dado),
                "mod_dano": int(mod_for),
                "var_dano": 0,
                "magia_dano": 0,
                "total_dano": _dano_total(str(dado)),
                "especializacao_bonus": 0,
                "alcance": "Desarmado",
            }
        )
    return resultado


def coletar_habilidades(
    raca: dict[str, Any],
    classe: dict[str, Any],
    nivel: int,
    linhagem_meio_elfo: str | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Coleta todas as habilidades raciais e todas as habilidades de classe até o nível atual."""
    hab_raca: list[dict[str, Any]] = []
    for traco in raca.get("tracos", []):
        hab_raca.append(
            {
                "nome": traco["nome"],
                "atributo_teste": traco.get("atributo_teste"),
                "descricao": traco.get("descricao", ""),
                "origem": raca["nome"],
            }
        )

    if raca["id"] == "meio_elfo":
        lin_id = linhagem_meio_elfo or "elfica"
        lin = raca.get("linhagens", {}).get(lin_id)
        if lin:
            for traco in lin.get("tracos", []):
                hab_raca.append(
                    {
                        "nome": traco["nome"],
                        "atributo_teste": traco.get("atributo_teste"),
                        "descricao": traco.get("descricao", ""),
                        "origem": f"{raca['nome']} ({lin['nome']})",
                    }
                )

    # Habilidades de classe desbloqueadas na progressão (níveis 1..nivel)
    hab_classe: list[dict[str, Any]] = []
    vistas: set[str] = set()
    mapa_desc_detalhada = {
        h["nome"].lower(): h.get("descricao", "") for h in classe.get("habilidades", [])
    }

    for linha in classe.get("progressao", []):
        nv = int(linha["nivel"])
        if nv > nivel:
            break
        for h in linha.get("habilidades", []):
            chave = h["nome"].lower()
            if chave in vistas:
                # Atualiza entrada existente se habilidade escalar em nível superior
                hab_classe.append(
                    {
                        "nivel": nv,
                        "nome": h["nome"],
                        "teste": h.get("teste"),
                        "resumo": h.get("resumo", ""),
                        "descricao": mapa_desc_detalhada.get(chave, h.get("resumo", "")),
                    }
                )
            else:
                vistas.add(chave)
                hab_classe.append(
                    {
                        "nivel": nv,
                        "nome": h["nome"],
                        "teste": h.get("teste"),
                        "resumo": h.get("resumo", ""),
                        "descricao": mapa_desc_detalhada.get(chave, h.get("resumo", "")),
                    }
                )

    return {
        "raca": hab_raca,
        "classe": hab_classe,
    }
