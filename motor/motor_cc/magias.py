"""Regras de conjuração, espaços diários, feitiços bônus por atributo e listas de magias de C&C."""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.dados import carregar_listas_magias, mapa_magias, normalizar_id_magia


def _calcular_espacos_classe(
    classe: dict[str, Any],
    nivel_efetivo: int,
    atributos_detalhes: dict[str, dict[str, Any]],
) -> dict[str, dict[str, int]]:
    """Calcula a capacidade diária por círculo para uma classe conjuradora e nível efetivo."""
    if int(nivel_efetivo) <= 0:
        return {"0": {"base": 2, "bonus_atributo": 0, "total": 2}}

    conj = classe.get("conjuracao", {})
    attr_conj = conj.get("atributo_conjuracao", classe["atributo_principal"])
    valor_attr = int(atributos_detalhes[attr_conj]["valor"])

    tabela_diarios: dict[str, dict[str, int]] = conj.get("feiticos_diarios", {})
    chave_nv = str(nivel_efetivo)
    if chave_nv not in tabela_diarios and tabela_diarios:
        # Usa o maior nível <= nivel_efetivo presente na tabela (para níveis 13-24 caso a tabela pare em 12 ou 20)
        niveis_disp = sorted(int(k) for k in tabela_diarios.keys() if int(k) <= nivel_efetivo)
        chave_nv = str(niveis_disp[-1]) if niveis_disp else str(min(int(k) for k in tabela_diarios.keys()))

    espacos_base: dict[str, int] = {
        str(circ): int(qtd) for circ, qtd in tabela_diarios.get(chave_nv, {}).items() if int(qtd) > 0
    }

    regras_bonus = conj.get("feiticos_bonus_por_atributo", [])
    cumulativo = bool(conj.get("feiticos_bonus_cumulativos", True))
    requer_acesso = bool(conj.get("feiticos_bonus_requer_acesso_circulo", True))

    bonus_por_circulo: dict[str, int] = {}
    for regra in regras_bonus:
        min_v = int(regra["min"])
        max_v = int(regra["max"])
        circ_str = str(regra["circulo"])
        qtd_b = int(regra["quantidade"])

        elegivel = (valor_attr >= min_v) if cumulativo else (min_v <= valor_attr <= max_v)
        if not elegivel:
            continue
        if requer_acesso and espacos_base.get(circ_str, 0) <= 0:
            continue
        bonus_por_circulo[circ_str] = bonus_por_circulo.get(circ_str, 0) + qtd_b

    espacos_totais: dict[str, dict[str, int]] = {}
    for circ in sorted(espacos_base.keys(), key=int):
        base_q = espacos_base[circ]
        bonus_q = bonus_por_circulo.get(circ, 0)
        espacos_totais[circ] = {
            "base": base_q,
            "bonus_atributo": bonus_q,
            "total": base_q + bonus_q,
        }
    return espacos_totais


def calcular_conjuracao(
    classe: dict[str, Any],
    nivel: int,
    atributos_detalhes: dict[str, dict[str, Any]],
    feiticos_escolhidos: dict[str, list[str]] | None = None,
    auto_completar: bool = False,
    modo_feiticos: str | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    """Calcula espaços diários (incluindo feitiços bônus por INT/SAB) e resolve os feitiços escolhidos."""
    if not classe.get("conjurador"):
        return {
            "conjurador": False,
            "tradicao": None,
            "atributo_conjuracao": None,
            "espacos_por_circulo": {},
            "feiticos_por_circulo": {},
        }

    conj = classe.get("conjuracao", {})
    tradicao = conj.get("tradicao")
    attr_conj = conj.get("atributo_conjuracao", classe["atributo_principal"])
    valor_attr = int(atributos_detalhes[attr_conj]["valor"])

    espacos_totais = _calcular_espacos_classe(classe, nivel, atributos_detalhes)

    # Resolver feitiços escolhidos na lista da classe
    listas = carregar_listas_magias()
    lista_classe = listas.get(classe["id"], {})
    descricoes_mapa = mapa_magias()

    escolhidos_in = feiticos_escolhidos or {}
    feiticos_resolvidos: dict[str, list[dict[str, Any]]] = {}
    avisos: list[str] = []
    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    modo_norm = (modo_feiticos or ("procedural" if auto_completar else "manual")).strip().lower()

    for circ, info_esp in espacos_totais.items():
        disponiveis = lista_classe.get(circ, [])
        por_id = {f["id"]: f for f in disponiveis}
        ids_sel = list(escolhidos_in.get(circ, []))

        if not ids_sel and (auto_completar or modo_norm in {"procedural", "aleatorio", "aleatoria"}):
            if modo_norm in {"aleatorio", "aleatoria"}:
                pool = [f["id"] for f in disponiveis]
                qtd = min(len(pool), info_esp["total"])
                ids_sel = rng.sample(pool, qtd) if qtd > 0 else []
            else:
                ids_sel = [f["id"] for f in disponiveis[: info_esp["total"]]]

        resolvidos_circ: list[dict[str, Any]] = []
        for fid in ids_sel:
            fid_norm = normalizar_id_magia(fid)
            ent = por_id.get(fid_norm)
            if not ent:
                avisos.append(f"Feitiço {fid!r} não encontrado na lista de {classe['nome']} (círculo {circ}).")
                continue
            desc_obj = descricoes_mapa.get(fid_norm)
            descricao_completa = ""
            if desc_obj and desc_obj.get("descricao"):
                descricao_completa = str(desc_obj["descricao"]).strip()
            else:
                descricao_completa = str(ent.get("resumo") or "").strip()

            resolvidos_circ.append(
                {
                    "id": ent["id"],
                    "nome": ent["nome"],
                    "reversivel": ent.get("reversivel", False),
                    "resumo": ent.get("resumo", ""),
                    "descricao": descricao_completa,
                    "reverso": desc_obj.get("reverso") if desc_obj else None,
                    "pagina_livro": ent.get("pagina_livro"),
                    "componentes": desc_obj.get("componentes", "") if desc_obj else "",
                }
            )

        if len(resolvidos_circ) > info_esp["total"]:
            avisos.append(
                f"Círculo {circ}: selecionados {len(resolvidos_circ)} feitiços, mas o limite diário é {info_esp['total']}."
            )

        feiticos_resolvidos[circ] = resolvidos_circ

    return {
        "conjurador": True,
        "tradicao": tradicao,
        "atributo_conjuracao": attr_conj,
        "valor_atributo_conjuracao": valor_attr,
        "preparacao": conj.get("preparacao"),
        "espacos_por_circulo": espacos_totais,
        "feiticos_por_circulo": feiticos_resolvidos,
        "avisos": avisos,
    }


def _calcular_conjuracao_apoio_nivel_0(
    classe: dict[str, Any],
    atributos_detalhes: dict[str, dict[str, Any]],
    feiticos_escolhidos: dict[str, list[str]] | None = None,
    auto_completar: bool = False,
    modo_feiticos: str | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    """Regra oficial de Classe-e-Meia (p. 84): conjurador de apoio no nível 0 conjura 2 feitiços de nível 0."""
    conj = classe.get("conjuracao", {})
    attr_conj = conj.get("atributo_conjuracao", classe["atributo_principal"])
    valor_attr = int(atributos_detalhes[attr_conj]["valor"])

    espacos_totais = {"0": {"base": 2, "bonus_atributo": 0, "total": 2}}
    lista_classe = carregar_listas_magias().get(classe["id"], {})
    disponiveis = lista_classe.get("0", [])
    por_id = {f["id"]: f for f in disponiveis}
    descricoes_mapa = mapa_magias()
    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    modo_norm = (modo_feiticos or ("procedural" if auto_completar else "manual")).strip().lower()

    ids_sel = list((feiticos_escolhidos or {}).get("0", []))
    if not ids_sel and (auto_completar or modo_norm in {"procedural", "aleatorio", "aleatoria"}):
        if modo_norm in {"aleatorio", "aleatoria"}:
            pool = [f["id"] for f in disponiveis]
            ids_sel = rng.sample(pool, min(len(pool), 2)) if pool else []
        else:
            ids_sel = [f["id"] for f in disponiveis[:2]]

    resolvidos: list[dict[str, Any]] = []
    avisos: list[str] = []
    for fid in ids_sel:
        fid_norm = normalizar_id_magia(fid)
        ent = por_id.get(fid_norm)
        if not ent:
            avisos.append(f"Feitiço {fid!r} não encontrado na lista de {classe['nome']} (círculo 0).")
            continue
        desc_obj = descricoes_mapa.get(fid_norm)
        descricao_completa = (
            str(desc_obj["descricao"]).strip()
            if desc_obj and desc_obj.get("descricao")
            else str(ent.get("resumo") or "").strip()
        )
        resolvidos.append(
            {
                "id": ent["id"],
                "nome": ent["nome"],
                "reversivel": ent.get("reversivel", False),
                "resumo": ent.get("resumo", ""),
                "descricao": descricao_completa,
                "reverso": desc_obj.get("reverso") if desc_obj else None,
                "pagina_livro": ent.get("pagina_livro"),
                "componentes": desc_obj.get("componentes", "") if desc_obj else "",
            }
        )

    if len(resolvidos) > 2:
        avisos.append(f"Círculo 0 (Apoio Nv. 0): selecionados {len(resolvidos)} feitiços, limite é 2.")

    return {
        "conjurador": True,
        "tradicao": conj.get("tradicao"),
        "atributo_conjuracao": attr_conj,
        "valor_atributo_conjuracao": valor_attr,
        "preparacao": conj.get("preparacao"),
        "espacos_por_circulo": espacos_totais,
        "feiticos_por_circulo": {"0": resolvidos},
        "avisos": avisos,
    }


def _distribuir_feiticos_planos_por_classe(
    conjuradoras: list[tuple[int, dict[str, Any], int]],
    atributos_detalhes: dict[str, dict[str, Any]],
    feiticos_escolhidos: dict[str, list[str]],
    listas: dict[str, Any],
) -> dict[str, dict[str, list[str]]]:
    """Distribui feitiços planos entre 2+ conjuradoras sem duplicar feitiços compartilhados."""
    cids_ordem = [cls["id"] for _, cls, _ in conjuradoras]
    capacidades: dict[str, dict[str, int]] = {
        cls["id"]: {
            c: int(esp.get("total", 0))
            for c, esp in _calcular_espacos_classe(cls, nv_ef, atributos_detalhes).items()
        }
        for _, cls, nv_ef in conjuradoras
    }
    ids_por_classe: dict[str, dict[str, set[str]]] = {
        cid: {
            str(circ): {str(f["id"]) for f in lst if f.get("id")}
            for circ, lst in (listas.get(cid) or {}).items()
        }
        for cid in cids_ordem
    }
    alocados: dict[str, dict[str, list[str]]] = {cid: {} for cid in cids_ordem}

    for circ, fids in feiticos_escolhidos.items():
        circ_str = str(circ)
        exclusivos: list[tuple[str, str]] = []
        compartilhados: list[tuple[str, list[str]]] = []
        desconhecidos: list[str] = []

        for fid in (fids or []):
            fid_str = normalizar_id_magia(fid)
            elegiveis = [cid for cid in cids_ordem if fid_str in ids_por_classe[cid].get(circ_str, set())]
            if len(elegiveis) == 1:
                exclusivos.append((fid_str, elegiveis[0]))
            elif len(elegiveis) > 1:
                compartilhados.append((fid_str, elegiveis))
            else:
                desconhecidos.append(fid_str)

        for fid_str, cid in exclusivos:
            alocados[cid].setdefault(circ_str, []).append(fid_str)

        for fid_str, elegiveis in compartilhados:
            escolhido: str | None = None
            for cid in elegiveis:
                atual = alocados[cid].get(circ_str, [])
                if len(atual) < capacidades[cid].get(circ_str, 0) and fid_str not in atual:
                    escolhido = cid
                    break
            if escolhido is None:
                for cid in elegiveis:
                    atual = alocados[cid].get(circ_str, [])
                    if len(atual) < capacidades[cid].get(circ_str, 0):
                        escolhido = cid
                        break
            if escolhido is None:
                escolhido = elegiveis[0]
            alocados[escolhido].setdefault(circ_str, []).append(fid_str)

        for fid_str in desconhecidos:
            alocados[cids_ordem[0]].setdefault(circ_str, []).append(fid_str)

    return alocados


def calcular_conjuracao_combinada(
    modo_classe: str,
    classes_objs: list[dict[str, Any]],
    nivel: int,
    atributos_detalhes: dict[str, dict[str, Any]],
    feiticos_escolhidos: dict[str, list[str]] | None = None,
    auto_completar: bool = False,
    modo_feiticos: str | None = None,
    seed: int | None = None,
    feiticos_por_classe: dict[str, dict[str, list[str]]] | None = None,
    nivel_entrada_apoio: int | None = None,
) -> dict[str, Any]:
    """Consolida conjuração para Classe Única, Multiclasse e Classe-e-Meia (padrão ou tardia)."""
    from motor.motor_cc.multiclasse import calcular_nivel_apoio, eh_modo_classe_e_meia

    conjuradoras: list[tuple[int, dict[str, Any], int]] = []
    for idx, cls in enumerate(classes_objs):
        if not cls.get("conjurador"):
            continue
        nv_ef = (
            calcular_nivel_apoio(nivel, modo_classe, nivel_entrada_apoio)
            if (eh_modo_classe_e_meia(modo_classe) and idx == 1)
            else int(nivel)
        )
        conjuradoras.append((idx, cls, nv_ef))

    if not conjuradoras:
        return {
            "conjurador": False,
            "tradicao": None,
            "atributo_conjuracao": None,
            "espacos_por_circulo": {},
            "feiticos_por_circulo": {},
            "avisos": [],
        }

    listas = carregar_listas_magias()
    distribuicao: dict[str, dict[str, list[str]]] | None = None
    if feiticos_por_classe is not None:
        distribuicao = feiticos_por_classe
    elif len(conjuradoras) > 1 and isinstance(feiticos_escolhidos, dict):
        distribuicao = _distribuir_feiticos_planos_por_classe(
            conjuradoras=conjuradoras,
            atributos_detalhes=atributos_detalhes,
            feiticos_escolhidos=feiticos_escolhidos,
            listas=listas,
        )

    resultados_parciais: list[dict[str, Any]] = []
    for pos, (_idx, cls, nv_ef) in enumerate(conjuradoras):
        feit_cls = distribuicao.get(cls["id"], {}) if distribuicao is not None else feiticos_escolhidos

        seed_cls = (seed + pos * 17) if seed is not None else None
        if nv_ef == 0:
            res = _calcular_conjuracao_apoio_nivel_0(
                classe=cls,
                atributos_detalhes=atributos_detalhes,
                feiticos_escolhidos=feit_cls,
                auto_completar=auto_completar,
                modo_feiticos=modo_feiticos,
                seed=seed_cls,
            )
        else:
            res = calcular_conjuracao(
                classe=cls,
                nivel=nv_ef,
                atributos_detalhes=atributos_detalhes,
                feiticos_escolhidos=feit_cls,
                auto_completar=auto_completar,
                modo_feiticos=modo_feiticos,
                seed=seed_cls,
            )

        res["classe_conjuradora_id"] = cls["id"]
        res["classe_conjuradora_nome"] = cls["nome"]
        res["nivel_conjuracao"] = nv_ef
        resultados_parciais.append(res)

    if len(resultados_parciais) == 1:
        return resultados_parciais[0]

    # Consolidação de 2+ classes conjuradoras (ex.: Clérigo / Mago)
    espacos_comb: dict[str, dict[str, int]] = {}
    feiticos_comb: dict[str, list[dict[str, Any]]] = {}
    avisos_comb: list[str] = []
    tradicoes: list[str] = []
    attrs_conj: list[str] = []
    valores_attr: list[str] = []

    for res in resultados_parciais:
        t = str(res.get("tradicao") or "").strip()
        if t and t not in tradicoes:
            tradicoes.append(t)
        a_c = str(res.get("atributo_conjuracao") or "").strip()
        if a_c and a_c not in attrs_conj:
            attrs_conj.append(a_c)
        valores_attr.append(f"{res['classe_conjuradora_nome']}: {res.get('valor_atributo_conjuracao', '')}")

        for circ, esp in res.get("espacos_por_circulo", {}).items():
            atual = espacos_comb.setdefault(circ, {"base": 0, "bonus_atributo": 0, "total": 0})
            atual["base"] += int(esp.get("base", 0))
            atual["bonus_atributo"] += int(esp.get("bonus_atributo", 0))
            atual["total"] += int(esp.get("total", 0))

        for circ, lista_f in res.get("feiticos_por_circulo", {}).items():
            destino = feiticos_comb.setdefault(circ, [])
            for f in lista_f:
                copia = dict(f)
                copia["classe_origem"] = res["classe_conjuradora_nome"]
                copia["classe_origem_id"] = res["classe_conjuradora_id"]
                destino.append(copia)

        avisos_comb.extend(res.get("avisos", []))

    espacos_ordenados = {c: espacos_comb[c] for c in sorted(espacos_comb.keys(), key=int)}
    feiticos_ordenados = {c: feiticos_comb.get(c, []) for c in espacos_ordenados.keys()}

    return {
        "conjurador": True,
        "tradicao": " / ".join(tradicoes),
        "atributo_conjuracao": " / ".join(attrs_conj),
        "valor_atributo_conjuracao": " / ".join(valores_attr),
        "preparacao": " / ".join(
            f"{r['classe_conjuradora_nome']}: {r.get('preparacao')}"
            for r in resultados_parciais
            if r.get("preparacao")
        )
        or None,
        "espacos_por_circulo": espacos_ordenados,
        "feiticos_por_circulo": feiticos_ordenados,
        "conjuracoes_por_classe": resultados_parciais,
        "avisos": avisos_comb,
    }


FEITICOS_INATOS_GNOMO_IDS: tuple[str, ...] = (
    "orbes_dancantes",
    "som_fantasma",
    "prestidigitacao",
)


def obter_feiticos_inatos_raciais(raca_id: str) -> list[dict[str, Any]]:
    """Retorna os feitiços raciais inatos do Gnomo (1x/dia cada, Nv. Conjurador 1), ou lista vazia."""
    if str(raca_id or "").strip().lower() != "gnomo":
        return []

    mapa = mapa_magias()
    inatos: list[dict[str, Any]] = []
    for mid in FEITICOS_INATOS_GNOMO_IDS:
        m = mapa.get(mid)
        if not m:
            continue
        inatos.append(
            {
                "id": mid,
                "nome": m.get("nome", mid),
                "circulo": 0,
                "usos": "1x/dia",
                "nivel_conjurador": 1,
                "origem_racial": "Gnomo",
                "componentes": m.get("componentes", ""),
                "resumo": m.get("resumo", ""),
                "descricao": m.get("descricao", ""),
                "pagina_livro": m.get("pagina_livro"),
                "reversivel": bool(m.get("reversivel")),
                "reverso": m.get("reverso"),
            }
        )
    return inatos
