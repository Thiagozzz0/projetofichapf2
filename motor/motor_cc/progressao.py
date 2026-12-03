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
    calcular_bpa_e_ppe_combinados,
    calcular_nivel_apoio,
    coletar_habilidades_combinadas,
)


def _completar_novos_espacos_feiticos(
    bloco_mag: dict[str, Any],
    feiticos_atuais: dict[str, list[str]],
    fallback_classe_id: str,
    seed: int | None = None,
) -> dict[str, list[str]]:
    """Adiciona feitiços apenas nos novos espaços desbloqueados, preservando os já existentes."""
    listas = carregar_listas_magias()
    resultado = {str(c): list(ids) for c, ids in feiticos_atuais.items()}
    rng = random.Random(seed) if seed is not None else random.SystemRandom()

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
        for circ, info in (gr.get("espacos_por_circulo") or {}).items():
            circ_str = str(circ)
            faltantes = int(info.get("total", 0)) - len(gr.get("feiticos_por_circulo", {}).get(circ_str, []))
            if faltantes <= 0:
                continue
            ja_escolhidos = set(resultado.get(circ_str, []))
            candidatos = [f["id"] for f in lista_cls.get(circ_str, []) if f["id"] not in ja_escolhidos]
            if not candidatos:
                continue
            if len(candidatos) > faltantes:
                novos = rng.sample(candidatos, faltantes)
            else:
                novos = candidatos[:faltantes]
            resultado.setdefault(circ_str, []).extend(novos)

    return resultado


def subir_nivel_ficha_cc(
    ficha: dict[str, Any],
    novo_nivel: int | None = None,
    seed: int | None = None,
    auto_completar_novos_feiticos: bool = True,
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

    # 1. Progressão de Pontos de Vida preservando todo o histórico de 1..nivel_atual
    pv_bloco = comb["pv"]
    dado_vida = str(pv_bloco.get("dado_vida") or classes_objs[0]["dado_vida"])
    faces = _faces_dado(dado_vida)
    pv_pos_10 = int(pv_bloco.get("pv_apos_nivel_10", classes_objs[0].get("pv_apos_nivel_10", 2)))
    mod_con = int(attrs["constituicao"]["modificador"])
    rng = random.Random(seed) if seed is not None else random.SystemRandom()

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

    # 2. BpA, Ataques, PPE, Próximo PPE e Nível de Apoio
    bpa_anterior = int(comb.get("bpa") or 0)
    bpa_novo, ppe_base, prox_ppe = calcular_bpa_e_ppe_combinados(modo_classe, classes_objs, alvo)

    nivel_apoio_anterior = cab.get("nivel_apoio")
    nivel_apoio_novo = calcular_nivel_apoio(alvo) if modo_classe == "classe_e_meia" else None

    cab["nivel"] = alvo
    cab["exp"] = max(int(cab.get("exp") or 0), ppe_base)
    cab["prox_exp"] = prox_ppe
    if modo_classe == "classe_e_meia":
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

    # 4. Conjuração / Magias (preserva existentes e completa novos espaços se solicitado)
    espacos_ant = mag_ant.get("espacos_por_circulo") or {}
    feiticos_anteriores: dict[str, list[str]] = {
        str(c): [str(f["id"]) for f in lst if f.get("id")]
        for c, lst in (mag_ant.get("feiticos_por_circulo") or {}).items()
    }
    bloco_mag = calcular_conjuracao_combinada(
        modo_classe=modo_classe,
        classes_objs=classes_objs,
        nivel=alvo,
        atributos_detalhes=attrs,
        feiticos_escolhidos=feiticos_anteriores,
        auto_completar=False,
        modo_feiticos="manual",
        seed=seed,
    )
    if auto_completar_novos_feiticos and bloco_mag.get("conjurador"):
        feiticos_completados = _completar_novos_espacos_feiticos(
            bloco_mag=bloco_mag,
            feiticos_atuais=feiticos_anteriores,
            fallback_classe_id=classes_ids[0],
            seed=seed,
        )
        if feiticos_completados != feiticos_anteriores:
            bloco_mag = calcular_conjuracao_combinada(
                modo_classe=modo_classe,
                classes_objs=classes_objs,
                nivel=alvo,
                atributos_detalhes=attrs,
                feiticos_escolhidos=feiticos_completados,
                auto_completar=False,
                modo_feiticos="manual",
                seed=seed,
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
        "habilidades_novas": habilidades_novas_lista,
        "novos_espacos_magia": novos_espacos_magia,
    }
    return nova
