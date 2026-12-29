"""Orquestrador principal de geração de fichas de Castles & Crusades (1ª Ed. Brasileira)."""

from __future__ import annotations

from typing import Any

from motor.motor_cc.atributos import (
    METODOS_GERACAO,
    ORDEM_ATRIBUTOS,
    resolver_atributos_personagem,
    rolar_atributos,
)
from motor.motor_cc.combate import (
    REGRAS_PV,
    aplicar_especializacao_nas_habilidades,
    calcular_ataques,
    calcular_ca,
    calcular_pv,
    montar_ataques_desarmados_lutador,
    obter_armas_elegiveis_especializacao,
    resolver_bonus_espaco_batalha_combatente,
    resolver_bonus_proeza_marcial_meio_orc,
    resolver_especializacao_armas_combatente,
    resolver_mecanicas_lutador,
    resolver_treinamento_armas_elfo,
)
from motor.motor_cc.dados import (
    CATEGORIAS_EQUIPAMENTOS,
    carregar_equipamentos,
    carregar_listas_magias,
    carregar_multiclasse,
    carregar_nomes_titulos,
    listar_classes,
    listar_disposicoes,
    listar_racas,
    mapa_classes,
    mapa_disposicoes,
    mapa_racas,
    pool_alcunhas_cc,
    pool_nomes_cc,
)
from motor.motor_cc.conceitos import (
    CONCEITOS_CLASSE_MEIA,
    CONCEITOS_MULTICLASSE,
    NOMES_POR_RACA,
    PAPEIS_POR_CLASSE,
    PAPEIS_PROCEDURAIS,
    formatar_resumo_conceito_cc,
    obter_papel_classe,
    sortear_alcunha_cc,
    sortear_nome_cc,
    sortear_titulo_cc,
)
from motor.motor_cc.equipamentos import (
    IDS_CORPO_CINTO,
    IDS_PRIORIDADE_MOCHILA,
    IDS_RECIPIENTES_LIQUIDO,
    calcular_categoria_sobrecarga,
    processar_equipamentos,
)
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
    obter_ouro_inicial_combinado,
    resolver_dado_vida_combinado,
    validar_combinacao_classes,
)
from motor.motor_cc.proficiencias import obter_proficiencias_classe_cc


def obter_opcoes_criacao() -> dict[str, Any]:
    """Retorna todas as opções estruturadas para popular o formulário /cc."""
    eq = carregar_equipamentos()
    equipamentos_por_categoria = {cat: eq.get(cat, []) for cat in CATEGORIAS_EQUIPAMENTOS}
    primeiros_nomes, sobrenomes_nomes = pool_nomes_cc()

    return {
        "sistema": "Castles & Crusades (1ª Edição Brasileira)",
        "metodos_atributos": list(METODOS_GERACAO.values()),
        "modos_classe": list(MODOS_CLASSE.values()),
        "multiclasse_regras": carregar_multiclasse(),
        "conceitos_multiclasse": list(CONCEITOS_MULTICLASSE),
        "conceitos_classe_meia": list(CONCEITOS_CLASSE_MEIA),
        "recipientes_regras": {
            "ids_corpo_cinto": sorted(IDS_CORPO_CINTO),
            "ids_prioridade_mochila": sorted(IDS_PRIORIDADE_MOCHILA),
            "ids_recipientes_liquido": sorted(IDS_RECIPIENTES_LIQUIDO),
        },
        "papeis_procedurais": [
            {"id": p["id"], "nome": p["nome"]} for p in PAPEIS_PROCEDURAIS.values()
        ],
        "papeis_por_classe": {
            cid: [
                resumo
                for p in lista
                if (resumo := formatar_resumo_conceito_cc(cid, p)) is not None
            ]
            for cid, lista in PAPEIS_POR_CLASSE.items()
        },
        "regras_pv": list(REGRAS_PV.values()),
        "ordem_atributos": list(ORDEM_ATRIBUTOS),
        "racas": [
            {
                "id": r["id"],
                "nome": r["nome"],
                "tamanho": r["tamanho"],
                "movimento_m": r["movimento_m"],
                "total_atributos_primarios": r["total_atributos_primarios"],
                "primarios_escolha_jogador": r["primarios_escolha_jogador"],
                "modificadores_atributos": r.get("modificadores_atributos", {}),
                "idiomas": r.get("idiomas", []),
                "linhagens": r.get("linhagens"),
                "tracos": r.get("tracos", []),
            }
            for r in listar_racas()
        ],
        "classes": [
            {
                "id": c["id"],
                "nome": c["nome"],
                "atributo_principal": c["atributo_principal"],
                "dado_vida": c["dado_vida"],
                "pv_apos_nivel_10": c.get("pv_apos_nivel_10"),
                "disposicao": c.get("disposicao"),
                "armas": c.get("armas"),
                "armaduras": c.get("armaduras"),
                "conjurador": bool(c.get("conjurador", False)),
                "tradicao": c.get("conjuracao", {}).get("tradicao") if c.get("conjurador") else None,
                "atributo_conjuracao": c.get("conjuracao", {}).get("atributo_conjuracao") if c.get("conjurador") else None,
                "conjuracao": c.get("conjuracao") if c.get("conjurador") else None,
                "ouro_inicial": eq.get("moedas", {}).get("ouro_inicial_por_classe", {}).get(c["id"]),
                "proficiencias_ids": obter_proficiencias_classe_cc(c["id"]),
            }
            for c in listar_classes()
        ],
        "disposicoes": list(listar_disposicoes()),
        "equipamentos": equipamentos_por_categoria,
        "listas_magias": carregar_listas_magias(),
        "nomes_titulos": carregar_nomes_titulos(),
        "banco_nomes": {
            "primeiros": list(primeiros_nomes),
            "sobrenomes": list(sobrenomes_nomes),
            "alcunhas": list(pool_alcunhas_cc()),
        },
    }


def _resolver_idiomas(
    raca: dict[str, Any],
    classes_ids: list[str],
    modo_classe: str,
    classe_apoio_id: str | None,
    idiomas_extras: list[str] | None,
) -> list[str]:
    idiomas: list[str] = []
    # Idiomas raciais iniciais (Comum + idioma próprio da raça)
    raca_idiomas = list(raca.get("idiomas", []))
    if raca_idiomas:
        for idi in raca_idiomas[:2]:
            if idi not in idiomas:
                idiomas.append(idi)
    else:
        idiomas.append("Comum")

    # Druídico para druidas (exceto como classe de apoio em Classe-e-Meia, p. 85)
    eh_druida_valido = "druida" in classes_ids and not (
        eh_modo_classe_e_meia(modo_classe) and classe_apoio_id == "druida"
    )
    if eh_druida_valido and "Druídico" not in idiomas:
        idiomas.append("Druídico")

    # Idiomas extras escolhidos pelo jogador (ou por bônus de INT positivo)
    for extra in (idiomas_extras or []):
        limpo = str(extra).strip()
        if limpo and limpo not in idiomas:
            idiomas.append(limpo)

    return idiomas


def gerar_ficha_cc(payload: dict[str, Any]) -> dict[str, Any]:
    """Gera a ficha completa e validada de um personagem de Castles & Crusades."""
    import random

    from motor.motor_cc.procedural import (
        eh_aleatorio,
        escolher_disposicao_cc,
        escolher_raca_cc,
        montar_kit_equipamentos,
        resolver_nivel_cc,
    )

    seed_raw = payload.get("seed")
    seed_efetiva = int(seed_raw) if (seed_raw is not None and str(seed_raw).strip() != "") else random.SystemRandom().randint(1, 2_147_483_647)
    rng = random.Random(seed_efetiva)
    seed_atributos = rng.randrange(1, 2_147_483_647)
    seed_ouro = rng.randrange(1, 2_147_483_647)
    seed_pv = rng.randrange(1, 2_147_483_647)
    seed_magias = rng.randrange(1, 2_147_483_647)

    racas = mapa_racas()
    classes = mapa_classes()
    disposicoes = mapa_disposicoes()

    metodo_raw = str(payload.get("metodo_geracao", "classico_3d6_livre")).strip()
    metodo_geracao = rng.choice(sorted(METODOS_GERACAO.keys())) if eh_aleatorio(metodo_raw) else metodo_raw

    raca_raw = str(payload.get("raca_id", "")).strip()
    classe_raw = str(payload.get("classe_id", "")).strip()
    modo_classe_raw = str(payload.get("modo_classe") or "simples").strip().lower()

    if not classe_raw:
        raise ValueError("Classe inválida ou não informada: ''")
    if eh_aleatorio(classe_raw):
        classe_id = rng.choice(sorted(classes.keys()))
        if modo_classe_raw != "simples" and not payload.get("classes_secundarias_ids") and not payload.get("classe_apoio_id"):
            modo_classe_raw = "simples"
    else:
        classe_id = classe_raw

    if classe_id not in classes:
        raise ValueError(f"Classe inválida ou não informada: {classe_id!r}")

    if not raca_raw:
        raise ValueError("Raça inválida ou não informada: ''")
    if eh_aleatorio(raca_raw):
        raca_id = escolher_raca_cc(classe_id, "aleatorio", rng, uniforme=True)
    else:
        raca_id = raca_raw

    if raca_id not in racas:
        raise ValueError(f"Raça inválida ou não informada: {raca_id!r}")

    nivel = resolver_nivel_cc(payload.get("nivel", 1), rng)
    raca = racas[raca_id]

    regra_pv_raw = str(payload.get("regra_pv", "padrao")).strip()
    regra_pv = rng.choice(sorted(REGRAS_PV.keys())) if eh_aleatorio(regra_pv_raw) else regra_pv_raw

    linhagem_raw = payload.get("linhagem_meio_elfo")
    linhagem_meio_elfo = rng.choice(["elfica", "humana"]) if (raca_id == "meio_elfo" and eh_aleatorio(linhagem_raw)) else linhagem_raw

    # Validação e normalização de Classe Única / Multiclasse / Classe-e-Meia (padrão ou tardia)
    combo = validar_combinacao_classes(
        modo_classe=modo_classe_raw,
        classe_id=classe_id,
        raca_id=raca_id,
        classes_secundarias_ids=payload.get("classes_secundarias_ids"),
        classe_apoio_id=payload.get("classe_apoio_id"),
        linhagem_meio_elfo=linhagem_meio_elfo,
        nivel=nivel,
        nivel_entrada_apoio=payload.get("nivel_entrada_apoio"),
    )
    modo_classe = combo["modo_classe"]
    classes_ids = combo["classes_ids"]
    classes_objs = combo["classes_objs"]
    classe = classes_objs[0]
    classe_apoio_id = combo["classe_apoio_id"]
    nivel_entrada_apoio = combo.get("nivel_entrada_apoio")
    classe_nome_composto = formatar_nome_classe_combinada(modo_classe, classes_objs)
    nivel_apoio = (
        calcular_nivel_apoio(nivel, modo_classe, nivel_entrada_apoio)
        if eh_modo_classe_e_meia(modo_classe)
        else None
    )

    # Primários obrigatórios adicionais (apenas em Multiclasse, todas as classes exigem seu primário)
    primarios_extras = [c["atributo_principal"] for c in classes_objs[1:]] if modo_classe == "multiclasse" else None

    papel_classe_raw = payload.get("papel_classe")
    papel_classe_obj = obter_papel_classe(classe_id, str(papel_classe_raw), rng) if papel_classe_raw else None
    conceito_resumo = formatar_resumo_conceito_cc(classe_id, papel_classe_obj)

    # 1. Atributos, modificadores C&C e Sistema SIEGE
    valores_base = payload.get("atributos_base")
    if not valores_base:
        rol = rolar_atributos(metodo=metodo_geracao, seed=seed_atributos)
        valores_base = rol["valores"]

    primarios_in = payload.get("primarios_escolhidos")
    if not primarios_in and papel_classe_obj:
        obrig_set = {classe["atributo_principal"], *(primarios_extras or [])}
        primarios_in = [
            a for a in papel_classe_obj.get("prioridade_atributos", ()) if a not in obrig_set
        ]

    bloco_attr = resolver_atributos_personagem(
        valores_base=valores_base,
        raca_id=raca_id,
        classe_id=classe_id,
        primarios_escolhidos=primarios_in,
        metodo_geracao=metodo_geracao,
        linhagem_meio_elfo=linhagem_meio_elfo,
        atributo_secundario_meio_elfo=payload.get("atributo_secundario_meio_elfo"),
        primarios_obrigatorios_extras=primarios_extras,
    )
    attrs = bloco_attr["atributos"]

    bonus_attr_nv15_in = payload.get("bonus_atributo_nv15")
    bonus_attr_nv19_comb = payload.get("bonus_atributo_nv19_combatente") or "forca"
    bonus_epicos = aplicar_bonus_atributos_epicos(
        attrs=attrs,
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        nivel=nivel,
        bonus_atributo_nv19_combatente=str(bonus_attr_nv19_comb),
        bonus_atributo_nv15=str(bonus_attr_nv15_in) if bonus_attr_nv15_in else None,
    )
    bonus_attr_nv15_efetivo = next(
        (ev["atributo"] for ev in bonus_epicos if ev.get("nivel") == 15),
        (str(bonus_attr_nv15_in).strip().lower() if bonus_attr_nv15_in and nivel >= 15 else None),
    )

    # 2. Progressão da(s) classe(s) (BpA, PPE, Próximo PPE) e Dado de Vida combinado
    bpa, ppe_base, prox_ppe = calcular_bpa_e_ppe_combinados(
        modo_classe,
        classes_objs,
        nivel,
        nivel_entrada_apoio=nivel_entrada_apoio,
    )
    ppe_atual = int(payload.get("exp") if payload.get("exp") is not None else ppe_base)
    dv_combinado, pv_pos_10_combinado = resolver_dado_vida_combinado(modo_classe, classes_objs)

    # 3. Equipamentos, Moedas e Sobrecarga (SB)
    modo_equip = str(payload.get("modo_equipamentos") or "manual").strip().lower()
    armadura_in = payload.get("armadura_id")
    escudo_in = payload.get("escudo_id")
    elmo_in = payload.get("elmo_id")
    armas_in = payload.get("armas_ids") or []
    itens_in = payload.get("itens_ids") or []
    modo_ouro_in = str(payload.get("modo_ouro", "media"))
    ouro_manual_in = payload.get("ouro_manual_po")

    ouro_calc = obter_ouro_inicial_combinado(
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        modo=modo_ouro_in,
        ouro_manual_po=ouro_manual_in,
        seed=seed_ouro,
    )

    tem_equip_manual = bool(armadura_in or escudo_in or elmo_in or armas_in or itens_in)
    esp_arma_in = payload.get("especializacao_arma_id")
    esp_avancada_in = payload.get("especializacao_arma_avancada_id")
    maestria_arma_in = payload.get("maestria_arma_id")
    como_apoio_lut = eh_modo_classe_e_meia(modo_classe) and len(classes_ids) >= 2 and classes_ids[1] == "lutador"

    if modo_equip in {"procedural", "aleatorio", "aleatoria"} and not tem_equip_manual:
        cs_est = calcular_categoria_sobrecarga(
            valor_forca=attrs["forca"]["valor"],
            forca_primario=attrs["forca"]["primario"],
            constituicao_primario=attrs["constituicao"]["primario"],
        )
        ouro_tmp = obter_ouro_inicial_combinado(
            modo_classe=modo_classe,
            classes_ids=classes_ids,
            modo=modo_ouro_in if modo_ouro_in != "manual" else "rolar",
            ouro_manual_po=ouro_manual_in,
            seed=seed_ouro,
        )
        if "combatente" in classes_ids and not esp_arma_in:
            from motor.motor_cc.procedural import _escolher_arma_especializacao_procedural

            esp_arma_in = _escolher_arma_especializacao_procedural(
                classe_id=classe_id,
                modo_classe=modo_classe,
                classes_ids=classes_ids,
                papel_classe_obj=papel_classe_obj,
                raca_id=raca_id,
                rng=rng,
            )

        kit_auto = montar_kit_equipamentos(
            classe_id,
            ouro_tmp["inicial_pc"],
            rng,
            modo=modo_equip,
            cs_max=cs_est,
            papel_classe_obj=papel_classe_obj,
            raca_id=raca_id,
            modo_classe=modo_classe,
            classes_ids=classes_ids,
            arma_prioritaria_id=esp_arma_in or maestria_arma_in,
        )
        armadura_in = kit_auto["armadura_id"]
        escudo_in = kit_auto["escudo_id"]
        elmo_in = kit_auto["elmo_id"]
        armas_in = kit_auto["armas_ids"]
        itens_in = kit_auto["itens_ids"]

        if "combatente" in classes_ids:
            elegiveis_esp = set(obter_armas_elegiveis_especializacao(modo_classe, classes_ids))
            armas_eleg_kit = [aid for aid in armas_in if aid in elegiveis_esp]
            if armas_eleg_kit and esp_arma_in not in armas_eleg_kit:
                esp_arma_in = armas_eleg_kit[0]

        if "lutador" in classes_ids and not como_apoio_lut and nivel >= 20 and not maestria_arma_in:
            armas_lut_set = {
                aid for aid in obter_proficiencias_classe_cc("lutador")["armas"]
                if aid not in {"flecha", "flecha_prata", "virote"}
            }
            compradas_lut = [aid for aid in armas_in if aid in armas_lut_set]
            maestria_arma_in = compradas_lut[0] if compradas_lut else (sorted(armas_lut_set)[0] if armas_lut_set else None)

    bloco_eq = processar_equipamentos(
        classe_id=classe_id,
        valor_forca=attrs["forca"]["valor"],
        forca_primario=attrs["forca"]["primario"],
        constituicao_primario=attrs["constituicao"]["primario"],
        movimento_base_m=float(raca["movimento_m"]),
        armadura_id=armadura_in,
        escudo_id=escudo_in,
        elmo_id=elmo_in,
        armas_ids=armas_in,
        itens_ids=itens_in,
        modo_ouro=modo_ouro_in,
        ouro_manual_po=ouro_manual_in,
        seed=seed_ouro,
        ouro_info_override=ouro_calc,
    )

    # 4. PV, CA e Ataques
    if modo_classe == "classe_e_meia_tardia" and nivel_entrada_apoio is not None:
        bloco_pv = calcular_pv(
            classe=classe,
            nivel=nivel,
            mod_con=attrs["constituicao"]["modificador"],
            regra_pv=regra_pv,
            pv_por_nivel_manual=payload.get("pv_por_nivel_manual"),
            seed=seed_pv,
            dado_vida_apos_nivel=(nivel_entrada_apoio, dv_combinado, pv_pos_10_combinado),
        )
    else:
        bloco_pv = calcular_pv(
            classe=classe,
            nivel=nivel,
            mod_con=attrs["constituicao"]["modificador"],
            regra_pv=regra_pv,
            pv_por_nivel_manual=payload.get("pv_por_nivel_manual"),
            seed=seed_pv,
            dado_vida_override=dv_combinado,
            pv_apos_nivel_10_override=pv_pos_10_combinado,
        )

    bloco_lutador = resolver_mecanicas_lutador(
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        nivel=nivel,
        armadura=bloco_eq["armadura"],
        escudo=bloco_eq["escudo"],
        movimento_base_raca_m=float(raca["movimento_m"]),
        categoria_sobrecarga_id=bloco_eq["sobrecarga"]["categoria_id"],
        nivel_entrada_apoio=nivel_entrada_apoio,
        maestria_arma_id=maestria_arma_in,
    )

    if bloco_lutador and bloco_lutador.get("movimento_rapido_ativo") and bloco_lutador.get("movimento_m") is not None:
        bloco_eq["sobrecarga"]["movimento_ajustado_m"] = float(bloco_lutador["movimento_m"])

    bonus_espaco_batalha = resolver_bonus_espaco_batalha_combatente(
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        nivel=nivel,
        armas=bloco_eq["armas"],
    )
    bonus_proeza_marcial = resolver_bonus_proeza_marcial_meio_orc(
        raca_id=raca_id,
        armadura=bloco_eq["armadura"],
    )
    bloco_ca = calcular_ca(
        mod_des=attrs["destreza"]["modificador"],
        armadura=bloco_eq["armadura"],
        escudo=bloco_eq["escudo"],
        elmo=bloco_eq["elmo"],
        bonus_magia=int(payload.get("ca_bonus_magia", 0)),
        bonus_var=int(payload.get("ca_bonus_var", 0)),
        sobrecarregado=bloco_eq["sobrecarga"]["perde_bonus_des_ca"],
        bonus_lutador=(bloco_lutador["bonus_ca"] if bloco_lutador else 0),
        bonus_espaco_batalha=bonus_espaco_batalha,
        bonus_proeza_marcial=bonus_proeza_marcial,
    )

    bloco_esp = resolver_especializacao_armas_combatente(
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        nivel=nivel,
        especializacao_arma_id=esp_arma_in,
        especializacao_arma_avancada_id=esp_avancada_in,
        nivel_entrada_apoio=nivel_entrada_apoio,
        armas_equipadas_ids=[a["id"] for a in bloco_eq["armas"]],
    )
    bloco_elfo = resolver_treinamento_armas_elfo(
        raca_id=raca_id,
        arma_id=payload.get("treinamento_arma_elfo_id"),
        armas_equipadas_ids=[a["id"] for a in bloco_eq["armas"]],
    )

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
        bpa=bpa,
        mod_for=attrs["forca"]["modificador"],
    )
    ataques = ataques_desarmados + calcular_ataques(
        armas=bloco_eq["armas"],
        bpa=bpa,
        mod_for=attrs["forca"]["modificador"],
        mod_des=attrs["destreza"]["modificador"],
        bonus_por_arma=bonus_por_arma_total or None,
        bonus_ataque_por_arma=bonus_atq_elfo,
    )

    # 5. Habilidades (Raça e Classes)
    habilidades = coletar_habilidades_combinadas(
        raca=raca,
        modo_classe=modo_classe,
        classes_objs=classes_objs,
        nivel=nivel,
        linhagem_meio_elfo=bloco_attr["linhagem_meio_elfo"],
        nivel_entrada_apoio=nivel_entrada_apoio,
    )
    aplicar_especializacao_nas_habilidades(habilidades, bloco_esp)
    if bloco_elfo:
        for h in habilidades.get("raca", []):
            if str(h.get("nome") or "").strip().lower() == "treinamento com armas":
                desc_ant = str(h.get("descricao") or "").strip()
                h["descricao"] = f"{bloco_elfo['resumo']} ({desc_ant})" if desc_ant else bloco_elfo["resumo"]

    # 6. Conjuração / Magias
    modo_feiticos = payload.get("modo_feiticos")
    bloco_magias = calcular_conjuracao_combinada(
        modo_classe=modo_classe,
        classes_objs=classes_objs,
        nivel=nivel,
        atributos_detalhes=attrs,
        feiticos_escolhidos=payload.get("feiticos_escolhidos"),
        auto_completar=bool(payload.get("auto_completar_feiticos", False)),
        modo_feiticos=str(modo_feiticos) if modo_feiticos else None,
        seed=seed_magias,
        feiticos_por_classe=payload.get("feiticos_por_classe"),
        nivel_entrada_apoio=nivel_entrada_apoio,
    )
    bloco_magias["feiticos_inatos_raciais"] = obter_feiticos_inatos_raciais(raca_id)

    # 7. Disposição, Nome e Idiomas
    disp_raw = str(payload.get("disposicao_id", "neutro")).strip()
    disp_id = escolher_disposicao_cc(classe_id, "aleatorio", rng, classes_ids=classes_ids) if eh_aleatorio(disp_raw) else disp_raw
    disp_obj = disposicoes.get(disp_id)
    disp_nome = disp_obj["nome"] if disp_obj else disp_id

    nome_raw = str(payload.get("nome") or "").strip()
    if not nome_raw or eh_aleatorio(nome_raw):
        nome_final = sortear_nome_cc(classe_id, rng)
    else:
        nome_final = nome_raw

    alcunha_raw = str(payload.get("alcunha") or "").strip()
    alcunha_final = sortear_alcunha_cc(rng) if eh_aleatorio(alcunha_raw) else alcunha_raw
    if alcunha_final and not nome_final.casefold().endswith(alcunha_final.casefold()):
        nome_exibicao = f"{nome_final} {alcunha_final}"
    else:
        nome_exibicao = nome_final

    titulos_raw = str(payload.get("titulos") or "").strip()
    titulos_final = sortear_titulo_cc(classe_id, rng) if eh_aleatorio(titulos_raw) else titulos_raw

    idiomas = _resolver_idiomas(
        raca=raca,
        classes_ids=classes_ids,
        modo_classe=modo_classe,
        classe_apoio_id=classe_apoio_id,
        idiomas_extras=payload.get("idiomas_extras"),
    )

    avisos = list(combo.get("avisos", [])) + list(bloco_eq.get("avisos", [])) + list(bloco_magias.get("avisos", []))
    avisos.extend(
        avaliar_avisos_interacao_equipamentos_classes(
            modo_classe=modo_classe,
            classes_objs=classes_objs,
            armadura=bloco_eq.get("armadura"),
            escudo=bloco_eq.get("escudo"),
            nivel=nivel,
            nivel_entrada_apoio=nivel_entrada_apoio,
        )
    )
    avisos.extend(avaliar_avisos_disposicao_classes(disp_id, classes_objs))

    habilidades_calculadas = calcular_quadros_habilidades_classes(
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        nivel=nivel,
        attrs=attrs,
        nivel_entrada_apoio=nivel_entrada_apoio,
    )

    ficha_montada: dict[str, Any] = {
        "sistema": "Castles & Crusades (1ª Edição Brasileira)",
        "cabecalho": {
            "nome": nome_exibicao,
            "alcunha": alcunha_final,
            "titulos": titulos_final,
            "jogador": str(payload.get("jogador") or "").strip(),
            "raca_id": raca_id,
            "raca_nome": raca["nome"],
            "linhagem_meio_elfo": bloco_attr["linhagem_meio_elfo"],
            "classe_id": classe_id,
            "classe_nome": classe_nome_composto,
            "papel_classe": conceito_resumo["id"] if conceito_resumo else None,
            "conceito": conceito_resumo,
            "modo_classe": modo_classe,
            "rotulo_modo_classe": MODOS_CLASSE[modo_classe]["rotulo_ficha"],
            "classes_ids": classes_ids,
            "classe_apoio_id": classe_apoio_id,
            "nivel_apoio": nivel_apoio,
            "nivel_entrada_apoio": nivel_entrada_apoio,
            "especializacao_arma_id": bloco_esp["arma_id"] if bloco_esp else None,
            "especializacao_arma_avancada_id": bloco_esp["arma_avancada_id"] if bloco_esp else None,
            "maestria_arma_id": bloco_lutador["maestria_arma_id"] if bloco_lutador else None,
            "treinamento_arma_elfo_id": bloco_elfo["arma_id"] if bloco_elfo else None,
            "bonus_atributo_nv15": bonus_attr_nv15_efetivo,
            "bonus_atributo_nv19_combatente": (
                str(bonus_attr_nv19_comb).strip().lower()
                if ("combatente" in classes_ids and not (eh_modo_classe_e_meia(modo_classe) and len(classes_ids) >= 2 and classes_ids[1] == "combatente") and nivel >= 19)
                else None
            ),
            "nivel": nivel,
            "disposicao_id": disp_id,
            "disposicao_nome": disp_nome,
            "idiomas": idiomas,
            "movimento_base_m": float(raca["movimento_m"]),
            "movimento_m": bloco_eq["sobrecarga"]["movimento_ajustado_m"],
            "exp": ppe_atual,
            "prox_exp": prox_ppe,
            "metodo_geracao": bloco_attr["metodo_geracao"],
            "rotulo_metodo": bloco_attr["rotulo_metodo"],
            "regra_pv": bloco_pv["regra_pv"],
            "rotulo_pv": bloco_pv["rotulo_pv"],
        },
        "atributos": bloco_attr,
        "combate": {
            "bpa": bpa,
            "pv": bloco_pv,
            "ca": bloco_ca,
            "ataques": ataques,
            "especializacao_armas": bloco_esp,
            "treinamento_armas_elfo": bloco_elfo,
            "lutador": bloco_lutador,
            "habilidades_calculadas": habilidades_calculadas,
            "ferimentos_e_condicoes": str(payload.get("ferimentos_e_condicoes") or "").strip(),
        },
        "habilidades": habilidades,
        "equipamentos": bloco_eq,
        "magias": bloco_magias,
        "notas": {
            "itens_magicos": list(payload.get("itens_magicos") or []),
            "pocoes": list(payload.get("pocoes") or []),
            "anotacoes": str(payload.get("anotacoes") or "").strip(),
        },
        "avisos": avisos,
    }
    ficha_montada["referencia_completa"] = coletar_referencia_completa_cc(ficha_montada)
    return ficha_montada
