"""Motor de progressão de nível (1º ao 24º) para fichas existentes de Castles & Crusades."""

from __future__ import annotations

import copy
import random
from typing import Any

from motor.motor_cc.combate import (
    _faces_dado,
    aplicar_especializacao_nas_habilidades,
    calcular_ataques,
    calcular_ca,
    montar_ataques_desarmados_lutador,
    obter_armas_elegiveis_especializacao,
    resolver_bonus_espaco_batalha_combatente,
    resolver_bonus_proeza_marcial_meio_orc,
    resolver_especializacao_armas_combatente,
    resolver_mecanicas_lutador,
    resolver_treinamento_armas_elfo,
)
from motor.motor_cc.dados import carregar_listas_magias, mapa_classes, mapa_racas
from motor.motor_cc.equipamentos import calcular_categoria_sobrecarga, classificar_sobrecarga
from motor.motor_cc.exportacao.comum import coletar_referencia_completa_cc
from motor.motor_cc.habilidades_calculadas import (
    aplicar_bonus_atributos_epicos,
    calcular_quadros_habilidades_classes,
)
from motor.motor_cc.magias import calcular_conjuracao_combinada, obter_feiticos_inatos_raciais
from motor.motor_cc.multiclasse import (
    MODOS_CLASSE,
    avaliar_avisos_disposicao_classes,
    avaliar_avisos_interacao_equipamentos_classes,
    calcular_bpa_e_ppe_combinados,
    calcular_nivel_apoio,
    coletar_habilidades_combinadas,
    eh_modo_classe_e_meia,
    formatar_nome_classe_combinada,
    resolver_dado_vida_combinado,
    validar_combinacao_classes,
)


def _extrair_feiticos_anteriores_por_classe(
    mag_ant: dict[str, Any],
    classes_objs: list[dict[str, Any]],
) -> tuple[dict[str, dict[str, list[str]]] | None, dict[str, list[str]]]:
    """Reconstrói os feitiços anteriores preservando a classe de origem quando disponível."""
    feiticos_planos: dict[str, list[str]] = {
        str(c): [str(f["id"]) for f in (lst or []) if isinstance(f, dict) and f.get("id")]
        for c, lst in (mag_ant.get("feiticos_por_circulo") or {}).items()
    }

    sub_conjs = mag_ant.get("conjuracoes_por_classe")
    if isinstance(sub_conjs, list) and sub_conjs:
        por_classe: dict[str, dict[str, list[str]]] = {}
        for gr in sub_conjs:
            cid = str(gr.get("classe_conjuradora_id") or "").strip()
            if not cid:
                continue
            por_classe[cid] = {
                str(c): [str(f["id"]) for f in (lst or []) if isinstance(f, dict) and f.get("id")]
                for c, lst in (gr.get("feiticos_por_circulo") or {}).items()
            }
        if por_classe:
            return por_classe, feiticos_planos

    por_origem: dict[str, dict[str, list[str]]] = {}
    tem_origem = False
    for circ, lst in (mag_ant.get("feiticos_por_circulo") or {}).items():
        circ_str = str(circ)
        for f in (lst or []):
            if not isinstance(f, dict) or not f.get("id"):
                continue
            orig_id = str(f.get("classe_origem_id") or "").strip()
            if orig_id:
                tem_origem = True
                por_origem.setdefault(orig_id, {}).setdefault(circ_str, []).append(str(f["id"]))
    if tem_origem:
        return por_origem, feiticos_planos

    conjuradoras = [c for c in classes_objs if c.get("conjurador")]
    if len(conjuradoras) == 1:
        cid_unica = str(mag_ant.get("classe_conjuradora_id") or conjuradoras[0]["id"])
        return {cid_unica: feiticos_planos}, feiticos_planos

    return None, feiticos_planos


def _completar_novos_espacos_feiticos(
    bloco_mag: dict[str, Any],
    feiticos_atuais_por_classe: dict[str, dict[str, list[str]]],
    fallback_classe_id: str,
    seed: int | None = None,
) -> dict[str, dict[str, list[str]]]:
    """Adiciona feitiços apenas nos novos espaços desbloqueados por classe, preservando os existentes."""
    listas = carregar_listas_magias()
    resultado: dict[str, dict[str, list[str]]] = {
        str(cid): {str(c): list(ids) for c, ids in (circs or {}).items()}
        for cid, circs in feiticos_atuais_por_classe.items()
    }
    if seed is not None:
        rng_mestre = random.Random(seed)
        rng = random.Random(rng_mestre.randrange(1, 2_147_483_647))
        seed_magias: int | None = rng_mestre.randrange(1, 2_147_483_647)
    else:
        rng = random.SystemRandom()
        seed_magias = None

    sub_conjs = bloco_mag.get("conjuracoes_por_classe")
    if isinstance(sub_conjs, list) and sub_conjs:
        grupos = sub_conjs
    else:
        grupos = [
            {
                "classe_conjuradora_id": bloco_mag.get("classe_conjuradora_id") or fallback_classe_id,
                "espacos_por_circulo": bloco_mag.get("espacos_por_circulo", {}),
                "feiticos_por_circulo": bloco_mag.get("feiticos_por_circulo", {}),
            }
        ]

    for gr in grupos:
        cid = str(gr.get("classe_conjuradora_id") or fallback_classe_id)
        lista_cls = listas.get(cid, {})
        res_cls = resultado.setdefault(cid, {})
        for circ, info in (gr.get("espacos_por_circulo") or {}).items():
            circ_str = str(circ)
            existentes_cls = res_cls.setdefault(circ_str, [])
            faltantes = int(info.get("total", 0)) - len(gr.get("feiticos_por_circulo", {}).get(circ_str, []))
            if faltantes <= 0:
                continue
            ja_na_classe = set(existentes_cls)
            ja_em_outras = {
                fid
                for ocid, ocircs in resultado.items()
                if ocid != cid
                for fid in ocircs.get(circ_str, [])
            }
            candidatos_unicos = [
                f["id"]
                for f in lista_cls.get(circ_str, [])
                if f["id"] not in ja_na_classe and f["id"] not in ja_em_outras
            ]
            candidatos_fallback = [
                f["id"]
                for f in lista_cls.get(circ_str, [])
                if f["id"] not in ja_na_classe and f["id"] in ja_em_outras
            ]
            if len(candidatos_unicos) >= faltantes:
                novos = rng.sample(candidatos_unicos, faltantes)
            else:
                novos = list(candidatos_unicos)
                restante = faltantes - len(novos)
                if restante > 0 and candidatos_fallback:
                    if len(candidatos_fallback) > restante:
                        novos.extend(rng.sample(candidatos_fallback, restante))
                    else:
                        novos.extend(candidatos_fallback[:restante])
            existentes_cls.extend(novos)

    return resultado


def subir_nivel_ficha_cc(
    ficha: dict[str, Any],
    novo_nivel: int | None = None,
    seed: int | None = None,
    auto_completar_novos_feiticos: bool = True,
    adotar_classe_apoio_id: str | None = None,
    especializacao_arma_id: str | None = None,
    especializacao_arma_avancada_id: str | None = None,
    maestria_arma_id: str | None = None,
    bonus_atributo_nv19_combatente: str | None = None,
    bonus_atributo_nv15: str | None = None,
) -> dict[str, Any]:
    """Evolui uma ficha C&C existente do nível atual até `novo_nivel` (ou nível + 1), até o 24º nível.

    Preserva rolagens anteriores de PV, atributos, equipamentos, moedas, notas e feitiços já preparados.
    """
    if not isinstance(ficha, dict):
        raise ValueError("Ficha inválida para evolução de nível.")

    cab_orig = ficha.get("cabecalho")
    attr_orig = ficha.get("atributos")
    comb_orig = ficha.get("combate")
    if not isinstance(cab_orig, dict) or not isinstance(attr_orig, dict) or not isinstance(comb_orig, dict):
        raise ValueError("A ficha precisa conter cabecalho, atributos e combate válidos.")

    nivel_atual = int(cab_orig.get("nivel") or 1)
    if nivel_atual >= 24:
        raise ValueError("Personagem já atingiu o nível máximo (24º nível).")

    alvo = (nivel_atual + 1) if novo_nivel is None else int(novo_nivel)
    if alvo <= nivel_atual:
        raise ValueError(f"O novo nível ({alvo}) deve ser maior que o nível atual ({nivel_atual}).")
    if alvo > 24:
        raise ValueError(f"Nível máximo suportado em Castles & Crusades é 24 (informado: {alvo}).")

    nova = copy.deepcopy(ficha)
    cab = nova["cabecalho"]
    attrs = nova["atributos"]["atributos"]
    comb = nova["combate"]
    eq = nova.get("equipamentos", {})
    habs_ant = nova.get("habilidades", {})
    mag_ant = nova.get("magias", {})

    raca_id = str(cab.get("raca_id") or "")
    racas = mapa_racas()
    if raca_id not in racas:
        raise ValueError(f"Raça desconhecida na ficha: {raca_id!r}")
    raca = racas[raca_id]

    classes_ids = list(cab.get("classes_ids") or ([cab.get("classe_id")] if cab.get("classe_id") else []))
    todas_classes = mapa_classes()
    if not classes_ids or any(cid not in todas_classes for cid in classes_ids):
        raise ValueError(f"Classe(s) inválida(s) na ficha: {classes_ids!r}")
    classes_objs = [todas_classes[cid] for cid in classes_ids]

    modo_classe = str(cab.get("modo_classe") or "simples").strip().lower()
    linhagem_meio_elfo = cab.get("linhagem_meio_elfo")
    nivel_entrada_apoio = cab.get("nivel_entrada_apoio")

    apoio_adotar_limpo = str(adotar_classe_apoio_id or "").strip()
    adotou_classe_apoio_nome: str | None = None
    avisos_adocao: list[str] = []
    dv_principal_antes = str(classes_objs[0]["dado_vida"]).lower()
    if apoio_adotar_limpo:
        if modo_classe != "simples":
            raise ValueError(
                f"A adoção de Classe-e-Meia Tardia só está disponível para fichas em Classe Única (atual: {modo_classe!r})."
            )
        combo_tardia = validar_combinacao_classes(
            modo_classe="classe_e_meia_tardia",
            classe_id=classes_ids[0],
            raca_id=raca_id,
            classe_apoio_id=apoio_adotar_limpo,
            linhagem_meio_elfo=linhagem_meio_elfo,
            nivel=alvo,
            nivel_entrada_apoio=alvo,
        )
        modo_classe = "classe_e_meia_tardia"
        classes_ids = combo_tardia["classes_ids"]
        classes_objs = combo_tardia["classes_objs"]
        nivel_entrada_apoio = combo_tardia["nivel_entrada_apoio"]
        adotou_classe_apoio_nome = classes_objs[1]["nome"]
        avisos_adocao.extend(combo_tardia.get("avisos", []))

        cab["modo_classe"] = modo_classe
        cab["rotulo_modo_classe"] = MODOS_CLASSE[modo_classe]["rotulo_ficha"]
        cab["classes_ids"] = classes_ids
        cab["classe_apoio_id"] = combo_tardia["classe_apoio_id"]
        cab["classe_nome"] = formatar_nome_classe_combinada(modo_classe, classes_objs)
        cab["nivel_entrada_apoio"] = nivel_entrada_apoio
        cab["nivel_apoio"] = calcular_nivel_apoio(alvo, modo_classe, nivel_entrada_apoio)

        avisos_adocao.extend(
            avaliar_avisos_interacao_equipamentos_classes(
                modo_classe=modo_classe,
                classes_objs=classes_objs,
                armadura=eq.get("armadura"),
                escudo=eq.get("escudo"),
                nivel=alvo,
                nivel_entrada_apoio=nivel_entrada_apoio,
            )
        )
        avisos_adocao.extend(
            avaliar_avisos_disposicao_classes(
                str(cab.get("disposicao_id") or ""),
                classes_objs,
            )
        )

    # 1. Progressão de Pontos de Vida preservando todo o histórico de 1..nivel_atual
    pv_bloco = comb["pv"]
    dado_vida = str(pv_bloco.get("dado_vida_evolucao") or pv_bloco.get("dado_vida") or classes_objs[0]["dado_vida"])
    faces = _faces_dado(dado_vida)
    pv_pos_10 = int(pv_bloco.get("pv_apos_nivel_10", classes_objs[0].get("pv_apos_nivel_10", 2)))
    mod_con = int(attrs["constituicao"]["modificador"])
    if seed is not None:
        rng_mestre = random.Random(seed)
        rng = random.Random(rng_mestre.randrange(1, 2_147_483_647))
        seed_magias: int | None = rng_mestre.randrange(1, 2_147_483_647)
    else:
        rng = random.SystemRandom()
        seed_magias = None

    por_nivel = list(pv_bloco.get("por_nivel") or [])
    pv_antes = sum(int(x.get("pv") or 0) for x in por_nivel) if por_nivel else int(pv_bloco.get("total") or 0)
    entradas_pv_novas: list[dict[str, Any]] = []

    for nv in range(nivel_atual + 1, alvo + 1):
        if nv > 10:
            ent = {
                "nivel": nv,
                "rolagem": pv_pos_10,
                "mod_con": 0,
                "pv": pv_pos_10,
                "origem": "fixo_pos_10",
            }
        else:
            rol = rng.randint(1, faces)
            ganho = max(1, rol + mod_con)
            ent = {
                "nivel": nv,
                "rolagem": rol,
                "mod_con": mod_con,
                "pv": ganho,
                "origem": "padrao",
            }
        por_nivel.append(ent)
        entradas_pv_novas.append(dict(ent))

    pv_bloco["por_nivel"] = por_nivel
    pv_novo_total = sum(int(x.get("pv") or 0) for x in por_nivel)
    pv_bloco["total"] = pv_novo_total
    pv_ganho = pv_novo_total - pv_antes
    if adotou_classe_apoio_nome is not None:
        dv_comb, pv_pos_10_comb = resolver_dado_vida_combinado(modo_classe, classes_objs)
        pv_bloco["dado_vida"] = f"{dv_principal_antes}→{dv_comb}" if dv_comb != dv_principal_antes else dv_principal_antes
        pv_bloco["dado_vida_evolucao"] = dv_comb
        pv_bloco["pv_apos_nivel_10"] = pv_pos_10_comb

    # 2. BpA, Ataques, PPE, Próximo PPE e Nível de Apoio
    bpa_anterior = int(comb.get("bpa") or 0)
    bpa_novo, ppe_base, prox_ppe = calcular_bpa_e_ppe_combinados(
        modo_classe,
        classes_objs,
        alvo,
        nivel_entrada_apoio=nivel_entrada_apoio,
    )

    nivel_apoio_anterior = cab.get("nivel_apoio")
    nivel_apoio_novo = (
        calcular_nivel_apoio(alvo, modo_classe, nivel_entrada_apoio)
        if eh_modo_classe_e_meia(modo_classe)
        else None
    )

    cab["nivel"] = alvo
    cab["exp"] = max(int(cab.get("exp") or 0), ppe_base)
    cab["prox_exp"] = prox_ppe
    if eh_modo_classe_e_meia(modo_classe):
        cab["nivel_apoio"] = nivel_apoio_novo

    esp_ant = comb.get("especializacao_armas") or {}
    arma_esp_1 = (
        str(especializacao_arma_id).strip()
        if especializacao_arma_id and str(especializacao_arma_id).strip()
        else (cab.get("especializacao_arma_id") or esp_ant.get("arma_id"))
    )
    if adotou_classe_apoio_nome is not None and apoio_adotar_limpo == "combatente" and not arma_esp_1:
        eleg_ad = obter_armas_elegiveis_especializacao(modo_classe, classes_ids)
        eleg_ad_set = set(eleg_ad)
        armas_eq_ids = [str(a.get("id") or "") for a in (eq.get("armas") or []) if isinstance(a, dict)]
        arma_esp_1 = next((aid for aid in armas_eq_ids if aid in eleg_ad_set), None) or (eleg_ad[0] if eleg_ad else None)

    arma_esp_2 = (
        str(especializacao_arma_avancada_id).strip()
        if especializacao_arma_avancada_id and str(especializacao_arma_avancada_id).strip()
        else (cab.get("especializacao_arma_avancada_id") or esp_ant.get("arma_avancada_id"))
    )

    bloco_esp = resolver_especializacao_armas_combatente(
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        nivel=alvo,
        especializacao_arma_id=arma_esp_1,
        especializacao_arma_avancada_id=arma_esp_2,
        nivel_entrada_apoio=nivel_entrada_apoio,
        armas_equipadas_ids=[str(a.get("id") or "") for a in (eq.get("armas") or []) if isinstance(a, dict)],
    )
    cab["especializacao_arma_id"] = bloco_esp["arma_id"] if bloco_esp else None
    cab["especializacao_arma_avancada_id"] = bloco_esp["arma_avancada_id"] if bloco_esp else None

    comb["bpa"] = bpa_novo
    comb["especializacao_armas"] = bloco_esp

    bonus_attr_nv15 = (
        str(bonus_atributo_nv15).strip().lower()
        if bonus_atributo_nv15 and str(bonus_atributo_nv15).strip()
        else cab.get("bonus_atributo_nv15")
    )
    bonus_attr_nv19 = (
        str(bonus_atributo_nv19_combatente).strip().lower()
        if bonus_atributo_nv19_combatente and str(bonus_atributo_nv19_combatente).strip()
        else (cab.get("bonus_atributo_nv19_combatente") or "forca")
    )
    bonus_epicos_novos = aplicar_bonus_atributos_epicos(
        attrs=attrs,
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        nivel=alvo,
        bonus_atributo_nv19_combatente=bonus_attr_nv19,
        bonus_atributo_nv15=str(bonus_attr_nv15) if bonus_attr_nv15 else None,
    )
    ev_nv15 = next((ev for ev in bonus_epicos_novos if ev.get("nivel") == 15), None)
    if ev_nv15:
        cab["bonus_atributo_nv15"] = ev_nv15["atributo"]
    elif alvo >= 15 and not cab.get("bonus_atributo_nv15"):
        attr_exist = next(
            (
                aid
                for aid, bl in attrs.items()
                if isinstance(bl, dict)
                and (
                    any(str(c).endswith(":nv15") for c in (bl.get("bonus_classe_chaves") or []))
                    or bool(bl.get("ajuste_classe_lutador_nv15"))
                )
            ),
            None,
        )
        if attr_exist:
            cab["bonus_atributo_nv15"] = attr_exist
    if "combatente" in classes_ids and not (eh_modo_classe_e_meia(modo_classe) and len(classes_ids) >= 2 and classes_ids[1] == "combatente") and alvo >= 19:
        cab["bonus_atributo_nv19_combatente"] = bonus_attr_nv19

    sobrecarga_alterada = False
    sb_ant = eq.get("sobrecarga")
    if isinstance(sb_ant, dict):
        mov_base_raca = float(cab.get("movimento_base_m") or raca["movimento_m"])
        cs_novo = calcular_categoria_sobrecarga(
            valor_forca=int(attrs["forca"]["valor"]),
            forca_primario=bool(attrs["forca"].get("primario")),
            constituicao_primario=bool(attrs["constituicao"].get("primario")),
        )
        if cs_novo != sb_ant.get("categoria_sobrecarga_cs"):
            sb_total_atual = float(sb_ant.get("sb_total") or 0.0)
            sb_recalc = classificar_sobrecarga(sb_total_atual, cs_novo, mov_base_raca)
            for chave_extra in ("sb_bruta", "sb_mitigada", "itens_em_recipientes", "gestao_recipientes"):
                if chave_extra in sb_ant:
                    sb_recalc[chave_extra] = sb_ant[chave_extra]
            eq["sobrecarga"] = sb_recalc
            cab["movimento_m"] = float(sb_recalc["movimento_ajustado_m"])
            sobrecarga_alterada = True

    lut_ant = comb.get("lutador") or {}
    maestria_in = (
        str(maestria_arma_id).strip()
        if maestria_arma_id and str(maestria_arma_id).strip()
        else (cab.get("maestria_arma_id") or lut_ant.get("maestria_arma_id"))
    )
    como_apoio_lut = eh_modo_classe_e_meia(modo_classe) and len(classes_ids) >= 2 and classes_ids[1] == "lutador"
    if not maestria_in and "lutador" in classes_ids and not como_apoio_lut and alvo >= 20:
        from motor.motor_cc.proficiencias import obter_proficiencias_classe_cc

        armas_lut_set = {
            aid for aid in obter_proficiencias_classe_cc("lutador")["armas"]
            if aid not in {"flecha", "flecha_prata", "virote"}
        }
        armas_eq_ids = [str(a.get("id") or "") for a in (eq.get("armas") or []) if isinstance(a, dict)]
        maestria_in = next((aid for aid in armas_eq_ids if aid in armas_lut_set), None)
    bloco_lutador = resolver_mecanicas_lutador(
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        nivel=alvo,
        armadura=eq.get("armadura"),
        escudo=eq.get("escudo"),
        movimento_base_raca_m=float(cab.get("movimento_base_m") or raca["movimento_m"]),
        categoria_sobrecarga_id=str((eq.get("sobrecarga") or {}).get("categoria_id") or "descarregado"),
        nivel_entrada_apoio=nivel_entrada_apoio,
        maestria_arma_id=maestria_in,
    )
    comb["lutador"] = bloco_lutador
    cab["maestria_arma_id"] = bloco_lutador["maestria_arma_id"] if bloco_lutador else None

    des_alterada = any(ev.get("atributo") == "destreza" for ev in bonus_epicos_novos)
    if bloco_lutador is not None:
        if bloco_lutador.get("movimento_rapido_ativo") and bloco_lutador.get("movimento_m") is not None:
            mov_novo = float(bloco_lutador["movimento_m"])
            cab["movimento_m"] = mov_novo
            if isinstance(eq.get("sobrecarga"), dict):
                eq["sobrecarga"]["movimento_ajustado_m"] = mov_novo

    bonus_espaco_batalha = resolver_bonus_espaco_batalha_combatente(
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        nivel=alvo,
        armas=list(eq.get("armas") or []),
    )
    bonus_proeza_marcial = resolver_bonus_proeza_marcial_meio_orc(
        raca_id=raca_id,
        armadura=eq.get("armadura"),
    )
    ca_ant = comb.get("ca") or {}
    esp_batalha_alterado = bonus_espaco_batalha != int(ca_ant.get("bonus_espaco_batalha") or 0)
    proeza_alterada = bonus_proeza_marcial != int(ca_ant.get("bonus_proeza_marcial") or 0)

    if bloco_lutador is not None or des_alterada or sobrecarga_alterada or esp_batalha_alterado or proeza_alterada:
        var_base = (
            int(ca_ant.get("var") or 0)
            - int(ca_ant.get("bonus_lutador") or 0)
            - int(ca_ant.get("bonus_espaco_batalha") or 0)
            - int(ca_ant.get("bonus_proeza_marcial") or 0)
        )
        comb["ca"] = calcular_ca(
            mod_des=int(attrs["destreza"]["modificador"]),
            armadura=eq.get("armadura"),
            escudo=eq.get("escudo"),
            elmo=eq.get("elmo"),
            bonus_magia=int(ca_ant.get("magia") or 0),
            bonus_var=var_base,
            sobrecarregado=bool((eq.get("sobrecarga") or {}).get("perde_bonus_des_ca")),
            bonus_lutador=int(bloco_lutador["bonus_ca"]) if bloco_lutador is not None else 0,
            bonus_espaco_batalha=bonus_espaco_batalha,
            bonus_proeza_marcial=bonus_proeza_marcial,
        )

    comb["habilidades_calculadas"] = calcular_quadros_habilidades_classes(
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        nivel=alvo,
        attrs=attrs,
        nivel_entrada_apoio=nivel_entrada_apoio,
    )

    armas_eq_objs = list(eq.get("armas") or [])
    armas_eq_ids_prog = [str(a.get("id") or "") for a in armas_eq_objs if isinstance(a, dict)]
    elfo_ant = comb.get("treinamento_armas_elfo") or {}
    treinamento_elfo_in = cab.get("treinamento_arma_elfo_id") or elfo_ant.get("arma_id")
    bloco_elfo = resolver_treinamento_armas_elfo(
        raca_id=raca_id,
        arma_id=treinamento_elfo_in,
        armas_equipadas_ids=armas_eq_ids_prog,
    )
    comb["treinamento_armas_elfo"] = bloco_elfo
    cab["treinamento_arma_elfo_id"] = bloco_elfo["arma_id"] if bloco_elfo else None

    bonus_por_arma_total: dict[str, int] = {}
    if bloco_esp:
        for aid, bv in bloco_esp.get("bonus_por_arma", {}).items():
            bonus_por_arma_total[aid] = bonus_por_arma_total.get(aid, 0) + int(bv)
    if bloco_lutador:
        for aid, bv in bloco_lutador.get("bonus_por_arma", {}).items():
            bonus_por_arma_total[aid] = bonus_por_arma_total.get(aid, 0) + int(bv)
    bonus_atq_elfo = {bloco_elfo["arma_id"]: int(bloco_elfo["bonus_ataque"])} if bloco_elfo else None

    ataques_desarmados = montar_ataques_desarmados_lutador(
        bloco_lutador=bloco_lutador,
        bpa=bpa_novo,
        mod_for=int(attrs["forca"]["modificador"]),
    )
    comb["ataques"] = ataques_desarmados + calcular_ataques(
        armas=armas_eq_objs,
        bpa=bpa_novo,
        mod_for=int(attrs["forca"]["modificador"]),
        mod_des=int(attrs["destreza"]["modificador"]),
        bonus_por_arma=bonus_por_arma_total or None,
        bonus_ataque_por_arma=bonus_atq_elfo,
    )

    # 3. Habilidades da Raça e da(s) Classe(s)
    habs_novas = coletar_habilidades_combinadas(
        raca=raca,
        modo_classe=modo_classe,
        classes_objs=classes_objs,
        nivel=alvo,
        linhagem_meio_elfo=linhagem_meio_elfo,
        nivel_entrada_apoio=nivel_entrada_apoio,
    )
    aplicar_especializacao_nas_habilidades(habs_novas, bloco_esp)
    if bloco_elfo:
        for h in habs_novas.get("raca", []):
            if str(h.get("nome") or "").strip().lower() == "treinamento com armas":
                desc_ant = str(h.get("descricao") or "").strip()
                h["descricao"] = f"{bloco_elfo['resumo']} ({desc_ant})" if desc_ant else bloco_elfo["resumo"]
    chaves_habs_ant = {
        (h.get("classe_origem_id") or classes_ids[0], str(h.get("nome") or "").lower(), int(h.get("nivel") or 1))
        for h in habs_ant.get("classe", [])
    }
    habilidades_novas_lista: list[str] = []
    for h in habs_novas.get("classe", []):
        chave = (h.get("classe_origem_id") or classes_ids[0], str(h.get("nome") or "").lower(), int(h.get("nivel") or 1))
        if chave not in chaves_habs_ant:
            orig_tag = f" [{h['classe_origem']}]" if h.get("classe_origem") else ""
            habilidades_novas_lista.append(f"{h['nome']} (Nv. {h['nivel']}){orig_tag}")
    nova["habilidades"] = habs_novas

    # 4. Conjuração / Magias (preserva existentes por classe e completa novos espaços se solicitado)
    espacos_ant = mag_ant.get("espacos_por_circulo") or {}
    feiticos_por_classe_ant, feiticos_planos_ant = _extrair_feiticos_anteriores_por_classe(mag_ant, classes_objs)
    bloco_mag = calcular_conjuracao_combinada(
        modo_classe=modo_classe,
        classes_objs=classes_objs,
        nivel=alvo,
        atributos_detalhes=attrs,
        feiticos_escolhidos=None if feiticos_por_classe_ant is not None else feiticos_planos_ant,
        feiticos_por_classe=feiticos_por_classe_ant,
        auto_completar=False,
        modo_feiticos="manual",
        seed=seed_magias,
        nivel_entrada_apoio=nivel_entrada_apoio,
    )
    if auto_completar_novos_feiticos and bloco_mag.get("conjurador"):
        feiticos_atuais_por_classe, _ = _extrair_feiticos_anteriores_por_classe(bloco_mag, classes_objs)
        if feiticos_atuais_por_classe is None:
            feiticos_atuais_por_classe = {}
        feiticos_completados = _completar_novos_espacos_feiticos(
            bloco_mag=bloco_mag,
            feiticos_atuais_por_classe=feiticos_atuais_por_classe,
            fallback_classe_id=classes_ids[0],
            seed=seed_magias,
        )
        if feiticos_completados != feiticos_atuais_por_classe:
            bloco_mag = calcular_conjuracao_combinada(
                modo_classe=modo_classe,
                classes_objs=classes_objs,
                nivel=alvo,
                atributos_detalhes=attrs,
                feiticos_por_classe=feiticos_completados,
                auto_completar=False,
                modo_feiticos="manual",
                seed=seed_magias,
                nivel_entrada_apoio=nivel_entrada_apoio,
            )
    bloco_mag["feiticos_inatos_raciais"] = obter_feiticos_inatos_raciais(raca_id)
    nova["magias"] = bloco_mag

    espacos_novos = bloco_mag.get("espacos_por_circulo") or {}
    novos_espacos_magia: dict[str, int] = {}
    for circ, info in espacos_novos.items():
        ant_t = int((espacos_ant.get(circ) or {}).get("total", 0))
        nov_t = int(info.get("total", 0))
        if nov_t > ant_t:
            novos_espacos_magia[str(circ)] = nov_t - ant_t

    # Atualiza avisos preservando avisos de equipamento/multiclasse e substituindo eventuais avisos de magia
    avisos_base = [a for a in (nova.get("avisos") or []) if a not in (mag_ant.get("avisos") or [])]
    for av_ad in avisos_adocao:
        if av_ad not in avisos_base:
            avisos_base.append(av_ad)
    for av_m in (bloco_mag.get("avisos") or []):
        if av_m not in avisos_base:
            avisos_base.append(av_m)
    nova["avisos"] = avisos_base

    # 5. Referência Completa e Resumo do Avanço
    nova["referencia_completa"] = coletar_referencia_completa_cc(nova)
    nova["ultimo_avanco_nivel"] = {
        "nivel_anterior": nivel_atual,
        "nivel_novo": alvo,
        "pv_ganho": pv_ganho,
        "entradas_pv_novas": entradas_pv_novas,
        "bpa_anterior": bpa_anterior,
        "bpa_novo": bpa_novo,
        "nivel_apoio_anterior": nivel_apoio_anterior,
        "nivel_apoio_novo": nivel_apoio_novo,
        "adotou_classe_apoio": adotou_classe_apoio_nome,
        "nivel_entrada_apoio": nivel_entrada_apoio if adotou_classe_apoio_nome else None,
        "habilidades_novas": habilidades_novas_lista,
        "novos_espacos_magia": novos_espacos_magia,
        "bonus_atributos_epicos": bonus_epicos_novos,
    }
    return nova
