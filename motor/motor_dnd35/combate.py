"""Cálculos de combate em D&D 3.5: CA (Normal/Toque/Surpreso), Iniciativa, Agarrar e Ataques."""

from __future__ import annotations

from typing import Any

from .bonus import AcumuladorBonus, Modificador, _converter_modificador
from .classes import obter_classe
from .equipamentos import (
    calcular_equipamento_e_carga,
    obter_arma,
    obter_armadura,
    obter_escudo,
)
from .racas import obter_raca
from .validacoes import (
    obter_arma_predileta_deus,
    verificar_proficiencia_arma,
    verificar_proficiencia_armadura,
    verificar_proficiencia_escudo,
)


def _extrair_mapa_atributos(atributos_finais: dict[str, Any]) -> dict[str, dict[str, Any]]:
    if not isinstance(atributos_finais, dict):
        raise TypeError("atributos_finais deve ser um dicionário.")
    mapa = atributos_finais.get("atributos") if "atributos" in atributos_finais else atributos_finais
    if not isinstance(mapa, dict):
        raise ValueError("Estrutura inválida de atributos_finais.")
    return mapa


def _menor_teto(*tetos: int | None) -> int | None:
    ativos = [int(t) for t in tetos if t is not None]
    return min(ativos) if ativos else None


def calcular_ca(
    atributos_finais: dict[str, Any],
    raca_id: str | None = None,
    classe_id: str | None = None,
    armadura_id: str | None = None,
    escudo_id: str | None = None,
    bonus_max_destreza_carga: int | None = None,
    categoria_carga: str = "leve",
    modificadores_extras: list[Modificador | dict[str, Any]] | None = None,
    nivel: int = 1,
) -> dict[str, Any]:
    """Calcula CA Normal, Toque e Surpreso via Resolvedor de Bônus Tipados."""
    mapa_atr = _extrair_mapa_atributos(atributos_finais)
    mod_des = int(mapa_atr["destreza"]["modificador"])
    mod_sab = int(mapa_atr["sabedoria"]["modificador"])

    armadura = obter_armadura(armadura_id) if armadura_id else None
    escudo = obter_escudo(escudo_id) if escudo_id else None
    raca = obter_raca(raca_id) if raca_id else None
    niv = max(1, int(nivel))

    teto_des = _menor_teto(
        armadura.get("bonus_max_destreza") if armadura else None,
        escudo.get("bonus_max_destreza") if escudo else None,
        bonus_max_destreza_carga,
    )
    des_efetiva = min(mod_des, teto_des) if (teto_des is not None and mod_des > 0) else mod_des

    mods_base: list[Modificador] = []
    if armadura and int(armadura.get("bonus_ca") or 0) != 0:
        mods_base.append(
            Modificador(int(armadura["bonus_ca"]), tipo="armadura", fonte=armadura["nome"])
        )
    if escudo and int(escudo.get("bonus_ca") or 0) != 0:
        mods_base.append(
            Modificador(int(escudo["bonus_ca"]), tipo="escudo", fonte=escudo["nome"])
        )

    mod_tam_ca = int((raca.get("modificadores_tamanho") or {}).get("ca") or 0) if raca else 0
    if mod_tam_ca != 0 and raca:
        mods_base.append(
            Modificador(mod_tam_ca, tipo="tamanho", fonte=f"Tamanho ({raca['tamanho']})")
        )

    if raca:
        for item in raca.get("bonus_ca_esquiva_especial") or ():
            alvo = str(item.get("alvo") or "alvo").replace("_", " ")
            mods_base.append(
                Modificador(
                    int(item["bonus"]),
                    tipo=str(item.get("tipo") or "esquiva"),
                    fonte=f"Raça: {raca['nome']}",
                    condicao=f"contra {alvo}s",
                )
            )

    cid = str(classe_id or "").strip().lower()
    cat_carga = str(categoria_carga or "leve").strip().lower()
    if cid == "monge" and armadura is None and escudo is None and cat_carga == "leve":
        if mod_sab > 0:
            mods_base.append(
                Modificador(mod_sab, tipo="sem_tipo", fonte="Monge (Sabedoria na CA)")
            )
        prog_monge = obter_classe("monge")["progressao"]
        idx_monge = min(niv, len(prog_monge)) - 1
        bonus_ca_monge = int(prog_monge[idx_monge].get("bonus_ca") or 0)
        if bonus_ca_monge > 0:
            mods_base.append(
                Modificador(bonus_ca_monge, tipo="sem_tipo", fonte=f"Monge (Bônus na CA Nível {niv})")
            )

    if cid in {"barbaro", "ladino"} and niv >= 3:
        bonus_armadilhas = niv // 3
        mods_base.append(
            Modificador(
                bonus_armadilhas,
                tipo="esquiva",
                fonte=f"Classe ({cid}): Sentir Armadilhas",
                condicao="contra armadilhas",
            )
        )

    extras_conv = [_converter_modificador(m) for m in (modificadores_extras or ())]

    # Normal: todos os bônus aplicáveis + Destreza limitada
    acum_normal = AcumuladorBonus(mods_base + extras_conv)
    if des_efetiva != 0:
        acum_normal.adicionar(des_efetiva, tipo="sem_tipo", fonte="Destreza")

    # Toque: ignora armadura, escudo e armadura natural
    tipos_bloqueados_toque = {"armadura", "escudo", "armadura_natural"}
    acum_toque = AcumuladorBonus(
        m for m in (mods_base + extras_conv) if m.tipo not in tipos_bloqueados_toque
    )
    if des_efetiva != 0:
        acum_toque.adicionar(des_efetiva, tipo="sem_tipo", fonte="Destreza")

    # Surpreso: perde bônus positivo de Destreza e bônus de esquiva (penalidade de Des permanece)
    acum_surpreso = AcumuladorBonus(
        m for m in (mods_base + extras_conv) if m.tipo != "esquiva"
    )
    if mod_des < 0:
        acum_surpreso.adicionar(mod_des, tipo="sem_tipo", fonte="Destreza (penalidade)")

    res_normal = acum_normal.resolver(base=10)
    res_toque = acum_toque.resolver(base=10)
    res_surpreso = acum_surpreso.resolver(base=10)

    return {
        "normal": res_normal["total"],
        "toque": res_toque["total"],
        "surpreso": res_surpreso["total"],
        "destreza_aplicada": des_efetiva,
        "bonus_max_destreza_efetivo": teto_des,
        "detalhes": {
            "normal": res_normal,
            "toque": res_toque,
            "surpreso": res_surpreso,
        },
    }


def calcular_iniciativa(
    atributos_finais: dict[str, Any],
    modificadores_extras: list[Modificador | dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Calcula o bônus de Iniciativa (Destreza + talentos/efeitos extras)."""
    mapa_atr = _extrair_mapa_atributos(atributos_finais)
    mod_des = int(mapa_atr["destreza"]["modificador"])

    acum = AcumuladorBonus(modificadores_extras)
    if mod_des != 0:
        acum.adicionar(mod_des, tipo="sem_tipo", fonte="Destreza")
    res = acum.resolver(base=0)
    return {
        "total": res["total"],
        "calculo": res,
    }


def calcular_agarrar(
    bba: int,
    atributos_finais: dict[str, Any],
    raca_id: str | None = None,
    modificadores_extras: list[Modificador | dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Calcula o bônus de Agarrar (BBA + Força + modificador especial de Tamanho)."""
    mapa_atr = _extrair_mapa_atributos(atributos_finais)
    mod_for = int(mapa_atr["forca"]["modificador"])
    raca = obter_raca(raca_id) if raca_id else None
    mod_tam = int((raca.get("modificadores_tamanho") or {}).get("agarrar") or 0) if raca else 0

    acum = AcumuladorBonus(modificadores_extras)
    if mod_for != 0:
        acum.adicionar(mod_for, tipo="sem_tipo", fonte="Força")
    if mod_tam != 0 and raca:
        acum.adicionar(mod_tam, tipo="tamanho", fonte=f"Tamanho ({raca['tamanho']})")

    res = acum.resolver(base=int(bba))
    return {
        "total": res["total"],
        "calculo": res,
    }


def calcular_ataque_arma(
    arma_id: str,
    bba: int,
    atributos_finais: dict[str, Any],
    raca_id: str | None = None,
    classe_id: str | None = None,
    talentos_possuidos: list[str] | tuple[str, ...] | set[str] | None = None,
    duas_maos: bool = False,
    escudo_id: str | None = None,
    modificadores_ataque: list[Modificador | dict[str, Any]] | None = None,
    modificadores_dano: list[Modificador | dict[str, Any]] | None = None,
    penalidade_armadura_nao_proficiente: int = 0,
    dominios_ids: list[str] | tuple[str, ...] | set[str] | None = None,
    deus: str | None = None,
    talentos_especializacoes: dict[str, Any] | None = None,
    nivel: int = 1,
) -> dict[str, Any]:
    """Calcula bônus de ataque e fórmula de dano para uma arma de ``equipamentos.json``."""
    arma = obter_arma(arma_id)
    mapa_atr = _extrair_mapa_atributos(atributos_finais)
    mod_for = int(mapa_atr["forca"]["modificador"])
    mod_des = int(mapa_atr["destreza"]["modificador"])

    raca = obter_raca(raca_id) if raca_id else None
    tamanho = str(raca.get("tamanho") or "Medio") if raca else "Medio"
    mod_tam_atq = int((raca.get("modificadores_tamanho") or {}).get("ataque") or 0) if raca else 0
    usa_pequeno = tamanho.strip().lower() == "pequeno"
    eh_monge_desarmado = (
        arma["id"] == "ataque_desarmado" and str(classe_id or "").strip().lower() == "monge"
    )
    sem_dano = (
        arma.get("dano_p") is None
        and arma.get("dano_m") is None
        and not eh_monge_desarmado
    )
    if eh_monge_desarmado:
        prog_monge = obter_classe("monge")["progressao"]
        idx_monge = min(max(1, int(nivel)), len(prog_monge)) - 1
        dado_monge_m = str(prog_monge[idx_monge].get("dano_desarmado") or "1d6")
        if usa_pequeno:
            dano_dado = {
                "1d6": "1d4",
                "1d8": "1d6",
                "1d10": "1d8",
                "2d6": "1d10",
                "2d8": "2d6",
                "2d10": "2d8",
            }.get(dado_monge_m, "1d4")
        else:
            dano_dado = dado_monge_m
    elif sem_dano:
        dano_dado = "—"
    else:
        dano_dado = str(arma.get("dano_p") or arma.get("dano_m") or "1d3") if usa_pequeno else str(arma.get("dano_m") or "1d4")

    props = set(arma.get("propriedades") or [])
    cat_uso = str(arma.get("categoria_uso") or "")
    talentos_set = {str(t).strip().lower() for t in (talentos_possuidos or ())}
    eh_distancia = cat_uso == "ataque_a_distancia"

    acum_atq = AcumuladorBonus(modificadores_ataque)
    acum_dano = AcumuladorBonus(modificadores_dano)

    fontes_atq_existentes = [
        _converter_modificador(m).fonte.lower() for m in (modificadores_ataque or ())
    ]
    fontes_dano_existentes = [
        _converter_modificador(m).fonte.lower() for m in (modificadores_dano or ())
    ]

    dominios_set = {str(d).strip().lower() for d in (dominios_ids or ())}
    if (
        str(classe_id or "").strip().lower() == "clerigo"
        and "da_guerra" in dominios_set
        and deus
        and obter_arma_predileta_deus(deus) == arma["id"]
        and not any("foco em arma" in f for f in fontes_atq_existentes)
    ):
        acum_atq.adicionar(1, tipo="sem_tipo", fonte="Domínio da Guerra (Foco em Arma)")

    if "tiro_certeiro" in talentos_set and (eh_distancia or "arremesso" in props):
        if not any("tiro certeiro" in f for f in fontes_atq_existentes):
            acum_atq.adicionar(
                1,
                tipo="sem_tipo",
                fonte="Talento: Tiro Certeiro",
                condicao="alvos a até 9 m",
            )
        if not any("tiro certeiro" in f for f in fontes_dano_existentes):
            acum_dano.adicionar(
                1,
                tipo="sem_tipo",
                fonte="Talento: Tiro Certeiro",
                condicao="alvos a até 9 m",
            )

    if mod_tam_atq != 0 and raca:
        acum_atq.adicionar(mod_tam_atq, tipo="tamanho", fonte=f"Tamanho ({tamanho})")

    if raca:
        for item in raca.get("bonus_ataque_especial") or ():
            alvo = str(item.get("alvo") or "")
            bonus_val = int(item.get("bonus") or 0)
            tipo_b = str(item.get("tipo") or "racial")
            fonte_b = f"Raça: {raca['nome']}"
            if alvo == "armas_arremesso_e_fundas":
                eh_funda = "funda" in str(arma["id"])
                if eh_distancia and ("arremesso" in props or eh_funda):
                    acum_atq.adicionar(bonus_val, tipo=tipo_b, fonte=f"{fonte_b} (Arremesso/Funda)")
                elif not eh_distancia and "arremesso" in props:
                    acum_atq.adicionar(
                        bonus_val,
                        tipo=tipo_b,
                        fonte=f"{fonte_b} (Arremesso)",
                        condicao="quando arremessada",
                    )
            else:
                alvo_txt = alvo.replace("_", " ").replace("e goblinoide", "e goblinoides")
                acum_atq.adicionar(
                    bonus_val,
                    tipo=tipo_b,
                    fonte=fonte_b,
                    condicao=f"contra {alvo_txt}",
                )

    esc_str = str(escudo_id or "").strip().lower()
    if esc_str == "escudo_de_corpo":
        acum_atq.adicionar(-2, tipo="sem_tipo", fonte="Escudo de corpo")
    elif esc_str == "broquel":
        usa_duas_maos_ou_dist = eh_distancia or (
            (duas_maos or cat_uso == "duas_maos_corpo_a_corpo")
            and cat_uso != "leve_corpo_a_corpo"
            and "sempre_arma_leve" not in props
        )
        if usa_duas_maos_ou_dist:
            acum_atq.adicionar(-1, tipo="sem_tipo", fonte="Broquel (arma 2M / distância)")

    prof_arma = verificar_proficiencia_arma(
        arma["id"],
        classe_id=classe_id,
        raca_id=raca_id,
        talentos_possuidos=talentos_possuidos,
        dominios_ids=dominios_ids,
        deus=deus,
        duas_maos=duas_maos,
        talentos_especializacoes=talentos_especializacoes,
    )
    if not prof_arma["proficiente"]:
        acum_atq.adicionar(
            int(prof_arma["penalidade_ataque"]),
            tipo="sem_tipo",
            fonte="Sem proficiência com arma",
        )

    pen_arm_np = int(penalidade_armadura_nao_proficiente or 0)
    if pen_arm_np < 0:
        acum_atq.adicionar(pen_arm_np, tipo="sem_tipo", fonte="Armadura/Escudo sem proficiência")

    bonus_ataque_arremesso: int | None = None
    if not eh_distancia and "arremesso" in props:
        mods_arr = [
            Modificador(
                valor=m.valor,
                tipo=m.tipo,
                fonte=m.fonte,
                condicao=None if m.condicao == "quando arremessada" else m.condicao,
            )
            for m in acum_atq._modificadores
        ]
        acum_arr = AcumuladorBonus(mods_arr)
        if esc_str == "broquel" and not any("broquel" in m.fonte.lower() for m in mods_arr):
            acum_arr.adicionar(-1, tipo="sem_tipo", fonte="Broquel (arma 2M / distância)")
        if mod_des != 0:
            acum_arr.adicionar(mod_des, tipo="sem_tipo", fonte="Destreza")
        bonus_ataque_arremesso = int(acum_arr.resolver(base=int(bba))["total"])

    if eh_distancia:
        if mod_des != 0:
            acum_atq.adicionar(mod_des, tipo="sem_tipo", fonte="Destreza")
        if not sem_dano:
            if ("arremesso" in props or "usa_forca_no_dano" in props) and mod_for != 0:
                acum_dano.adicionar(mod_for, tipo="sem_tipo", fonte="Força")
            elif "penalidade_forca_aplica" in props and mod_for < 0:
                acum_dano.adicionar(mod_for, tipo="sem_tipo", fonte="Força (penalidade)")
    else:
        pode_acuidade = (
            "acuidade_com_arma" in talentos_set
            and (cat_uso == "leve_corpo_a_corpo" or "acuidade_permitida" in props or "sempre_arma_leve" in props)
            and mod_des > mod_for
        )
        if pode_acuidade:
            acum_atq.adicionar(mod_des, tipo="sem_tipo", fonte="Destreza (Acuidade com Arma)")
            if escudo_id:
                esc_obj = obter_escudo(escudo_id)
                pen_esc = int(esc_obj.get("penalidade_armadura") or 0)
                if pen_esc < 0 and verificar_proficiencia_escudo(
                    escudo_id, classe_id=classe_id, talentos_possuidos=talentos_possuidos
                )["proficiente"]:
                    acum_atq.adicionar(pen_esc, tipo="sem_tipo", fonte="Escudo (Acuidade com Arma)")
        elif mod_for != 0:
            acum_atq.adicionar(mod_for, tipo="sem_tipo", fonte="Força")

        if not sem_dano:
            empunha_duas_maos = (duas_maos or cat_uso == "duas_maos_corpo_a_corpo") and (
                cat_uso != "leve_corpo_a_corpo" and "sempre_arma_leve" not in props
            )
            if empunha_duas_maos and mod_for > 0 and "sem_1_5x_forca_duas_maos" not in props:
                bonus_for_dano = int(mod_for * 1.5)
                fonte_dano = "Força (1,5x duas mãos)"
            else:
                bonus_for_dano = mod_for
                fonte_dano = "Força"

            if bonus_for_dano != 0:
                acum_dano.adicionar(bonus_for_dano, tipo="sem_tipo", fonte=fonte_dano)

    res_atq = acum_atq.resolver(base=int(bba))
    res_dano = acum_dano.resolver(base=0)
    bonus_dano = 0 if sem_dano else res_dano["total"]

    if sem_dano:
        dano_texto = "—"
    elif bonus_dano > 0:
        dano_texto = f"{dano_dado}+{bonus_dano}"
    elif bonus_dano < 0:
        dano_texto = f"{dano_dado}{bonus_dano}"
    else:
        dano_texto = dano_dado

    return {
        "arma_id": arma["id"],
        "nome": arma["nome"],
        "categoria_uso": cat_uso,
        "proficiente": bool(prof_arma["proficiente"]),
        "bonus_ataque": res_atq["total"],
        "bonus_ataque_arremesso": bonus_ataque_arremesso,
        "dano_dado": dano_dado,
        "bonus_dano": bonus_dano,
        "dano_texto": dano_texto,
        "decisivo": arma.get("decisivo"),
        "incremento_distancia_m": arma.get("incremento_distancia_m"),
        "tipos_dano": list(arma.get("tipos_dano") or []),
        "calculo_ataque": res_atq,
        "calculo_dano": res_dano,
    }


def calcular_combate(
    atributos_finais: dict[str, Any],
    bba: int,
    raca_id: str = "humano",
    classe_id: str | None = None,
    armadura_id: str | None = None,
    escudo_id: str | None = None,
    armas_ids: list[str] | tuple[str, ...] | None = None,
    peso_extra_kg: float = 0.0,
    talentos_possuidos: list[str] | tuple[str, ...] | set[str] | None = None,
    modificadores_ca: list[Modificador | dict[str, Any]] | None = None,
    modificadores_iniciativa: list[Modificador | dict[str, Any]] | None = None,
    modificadores_agarrar: list[Modificador | dict[str, Any]] | None = None,
    dominios_ids: list[str] | tuple[str, ...] | set[str] | None = None,
    deus: str | None = None,
    modificadores_ataque_armas: dict[str, list[Modificador | dict[str, Any]]] | None = None,
    modificadores_dano_armas: dict[str, list[Modificador | dict[str, Any]]] | None = None,
    modificadores_ataque_distancia: list[Modificador | dict[str, Any]] | None = None,
    modificadores_dano_distancia: list[Modificador | dict[str, Any]] | None = None,
    talentos_especializacoes: dict[str, Any] | None = None,
    equip_carga_precalculado: dict[str, Any] | None = None,
    nivel: int = 1,
) -> dict[str, Any]:
    """Consolida equipamentos, carga, deslocamento, CA, iniciativa, agarrar e ataques até o nível."""
    niv = max(1, int(nivel))
    mapa_atr = _extrair_mapa_atributos(atributos_finais)
    forca_total = int(mapa_atr["forca"]["total"])

    equip_carga = (
        dict(equip_carga_precalculado)
        if equip_carga_precalculado is not None
        else calcular_equipamento_e_carga(
            forca=forca_total,
            raca_id=raca_id,
            classe_id=classe_id,
            armadura_id=armadura_id,
            escudo_id=escudo_id,
            armas_ids=armas_ids,
            peso_extra_kg=peso_extra_kg,
            nivel=niv,
        )
    )

    ca = calcular_ca(
        atributos_finais=atributos_finais,
        raca_id=raca_id,
        classe_id=classe_id,
        armadura_id=armadura_id,
        escudo_id=escudo_id,
        bonus_max_destreza_carga=equip_carga["carga"]["bonus_max_destreza"],
        categoria_carga=equip_carga["carga"]["categoria"],
        modificadores_extras=modificadores_ca,
        nivel=niv,
    )
    prof_armadura = verificar_proficiencia_armadura(
        armadura_id, classe_id=classe_id, talentos_possuidos=talentos_possuidos
    )
    prof_escudo = verificar_proficiencia_escudo(
        escudo_id, classe_id=classe_id, talentos_possuidos=talentos_possuidos
    )
    pen_arm_np = int(prof_armadura["penalidade_ataque"]) + int(prof_escudo["penalidade_ataque"])
    mods_ini = list(modificadores_iniciativa or ())
    if pen_arm_np < 0:
        mods_ini.append(
            Modificador(pen_arm_np, tipo="sem_tipo", fonte="Armadura/Escudo sem proficiência")
        )

    iniciativa = calcular_iniciativa(
        atributos_finais=atributos_finais,
        modificadores_extras=mods_ini,
    )
    agarrar = calcular_agarrar(
        bba=bba,
        atributos_finais=atributos_finais,
        raca_id=raca_id,
        modificadores_extras=modificadores_agarrar,
    )
    equip_carga["proficiencias"] = {
        "armadura": prof_armadura,
        "escudo": prof_escudo,
    }

    ataques = []
    for aid in (armas_ids or ()):
        arma_obj = obter_arma(aid)
        cat_uso = str(arma_obj.get("categoria_uso") or "")
        props_arma = set(arma_obj.get("propriedades") or [])
        aceita_distancia = (cat_uso == "ataque_a_distancia") or ("arremesso" in props_arma)
        mods_atq_arma = list((modificadores_ataque_armas or {}).get(arma_obj["id"], ()))
        mods_dano_arma = list((modificadores_dano_armas or {}).get(arma_obj["id"], ()))
        if aceita_distancia:
            if modificadores_ataque_distancia:
                mods_atq_arma.extend(modificadores_ataque_distancia)
            if modificadores_dano_distancia:
                mods_dano_arma.extend(modificadores_dano_distancia)

        ataques.append(
            calcular_ataque_arma(
                arma_id=aid,
                bba=bba,
                atributos_finais=atributos_finais,
                raca_id=raca_id,
                classe_id=classe_id,
                talentos_possuidos=talentos_possuidos,
                escudo_id=escudo_id,
                modificadores_ataque=mods_atq_arma or None,
                modificadores_dano=mods_dano_arma or None,
                penalidade_armadura_nao_proficiente=pen_arm_np,
                dominios_ids=dominios_ids,
                deus=deus,
                talentos_especializacoes=talentos_especializacoes,
                nivel=niv,
            )
        )

    return {
        "ca": ca,
        "iniciativa": iniciativa,
        "agarrar": agarrar,
        "ataques": ataques,
        "equipamento_carga": equip_carga,
    }


def calcular_combate_nivel_1(
    atributos_finais: dict[str, Any],
    bba: int,
    raca_id: str = "humano",
    classe_id: str | None = None,
    armadura_id: str | None = None,
    escudo_id: str | None = None,
    armas_ids: list[str] | tuple[str, ...] | None = None,
    peso_extra_kg: float = 0.0,
    talentos_possuidos: list[str] | tuple[str, ...] | set[str] | None = None,
    modificadores_ca: list[Modificador | dict[str, Any]] | None = None,
    modificadores_iniciativa: list[Modificador | dict[str, Any]] | None = None,
    modificadores_agarrar: list[Modificador | dict[str, Any]] | None = None,
    dominios_ids: list[str] | tuple[str, ...] | set[str] | None = None,
    deus: str | None = None,
    modificadores_ataque_armas: dict[str, list[Modificador | dict[str, Any]]] | None = None,
    modificadores_ataque_distancia: list[Modificador | dict[str, Any]] | None = None,
    modificadores_dano_distancia: list[Modificador | dict[str, Any]] | None = None,
    talentos_especializacoes: dict[str, Any] | None = None,
    equip_carga_precalculado: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compatibilidade retroativa para cálculo de combate no 1º nível."""
    return calcular_combate(
        atributos_finais=atributos_finais,
        bba=bba,
        raca_id=raca_id,
        classe_id=classe_id,
        armadura_id=armadura_id,
        escudo_id=escudo_id,
        armas_ids=armas_ids,
        peso_extra_kg=peso_extra_kg,
        talentos_possuidos=talentos_possuidos,
        modificadores_ca=modificadores_ca,
        modificadores_iniciativa=modificadores_iniciativa,
        modificadores_agarrar=modificadores_agarrar,
        dominios_ids=dominios_ids,
        deus=deus,
        modificadores_ataque_armas=modificadores_ataque_armas,
        modificadores_ataque_distancia=modificadores_ataque_distancia,
        modificadores_dano_distancia=modificadores_dano_distancia,
        talentos_especializacoes=talentos_especializacoes,
        equip_carga_precalculado=equip_carga_precalculado,
        nivel=1,
    )
