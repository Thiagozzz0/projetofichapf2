"""Motor de progressão de nível (1º ao 24º) para fichas existentes de Castles & Crusades."""

from __future__ import annotations

import copy
import random
from typing import Any

from motor.motor_cc.combate import _faces_dado, calcular_ataques
from motor.motor_cc.dados import carregar_listas_magias, mapa_classes, mapa_racas
from motor.motor_cc.exportacao.comum import coletar_referencia_completa_cc
from motor.motor_cc.magias import calcular_conjuracao_combinada
from motor.motor_cc.multiclasse import (
    MODOS_CLASSE,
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

        arm_eq = eq.get("armadura")
        if any(cid in {"mago", "ilusionista"} for cid in classes_ids) and isinstance(arm_eq, dict) and int(arm_eq.get("ca") or 0) > 0:
            ca_arm = int(arm_eq["ca"])
            avisos_adocao.append(
                f"Mago/Ilusionista usando armadura ({arm_eq['nome']}): pode conjurar, "
                f"mas os alvos ganham +{ca_arm} na Jogada de Proteção (bônus de CA base da armadura)."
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

    comb["bpa"] = bpa_novo
    comb["ataques"] = calcular_ataques(
        armas=list(eq.get("armas") or []),
        bpa=bpa_novo,
        mod_for=int(attrs["forca"]["modificador"]),
        mod_des=int(attrs["destreza"]["modificador"]),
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
    }
    return nova
