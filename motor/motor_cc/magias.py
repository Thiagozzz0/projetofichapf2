"""Regras de conjuração, espaços diários, feitiços bônus por atributo e listas de magias de C&C."""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.dados import carregar_listas_magias, mapa_magias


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

    # Tabela de espaços base por nível da classe
    tabela_diarios: dict[str, dict[str, int]] = conj.get("feiticos_diarios", {})
    chave_nv = str(nivel)
    if chave_nv not in tabela_diarios and tabela_diarios:
        # Usa o maior nível <= nivel presente na tabela (para níveis 13-24 caso a tabela pare em 12 ou 20)
        niveis_disp = sorted(int(k) for k in tabela_diarios.keys() if int(k) <= nivel)
        chave_nv = str(niveis_disp[-1]) if niveis_disp else str(min(int(k) for k in tabela_diarios.keys()))

    espacos_base: dict[str, int] = {
        str(circ): int(qtd) for circ, qtd in tabela_diarios.get(chave_nv, {}).items() if int(qtd) > 0
    }

    # Feitiços bônus cumulativos por atributo (13-15: +1 de 1º; 16-17: +1 de 2º; 18-19: +1 de 3º)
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

    # Resolver feitiços escolhidos na lista da classe
    listas = carregar_listas_magias()
    lista_classe = listas.get(classe["id"], {})
    descricoes_mapa = mapa_magias()

    escolhidos_in = feiticos_escolhidos or {}
    feiticos_resolvidos: dict[str, list[dict[str, Any]]] = {}
    avisos: list[str] = []
    rng = random.Random(seed)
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
            ent = por_id.get(fid)
            if not ent:
                avisos.append(f"Feitiço {fid!r} não encontrado na lista de {classe['nome']} (círculo {circ}).")
                continue
            desc_obj = descricoes_mapa.get(fid)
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
    rng = random.Random(seed)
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
        ent = por_id.get(fid)
        if not ent:
            avisos.append(f"Feitiço {fid!r} não encontrado na lista de {classe['nome']} (círculo 0).")
            continue
        desc_obj = descricoes_mapa.get(fid)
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


def calcular_conjuracao_combinada(
    modo_classe: str,
    classes_objs: list[dict[str, Any]],
    nivel: int,
    atributos_detalhes: dict[str, dict[str, Any]],
    feiticos_escolhidos: dict[str, list[str]] | None = None,
    auto_completar: bool = False,
    modo_feiticos: str | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    """Consolida conjuração para Classe Única, Multiclasse e Classe-e-Meia."""
    conjuradoras: list[tuple[int, dict[str, Any], int]] = []
    for idx, cls in enumerate(classes_objs):
        if not cls.get("conjurador"):
            continue
        nv_ef = (int(nivel) // 2) if (modo_classe == "classe_e_meia" and idx == 1) else int(nivel)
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
    resultados_parciais: list[dict[str, Any]] = []
    for pos, (_idx, cls, nv_ef) in enumerate(conjuradoras):
        # Se houver 2+ conjuradoras, repassa a cada classe apenas os feitiços que pertencem à sua lista
        feit_cls = feiticos_escolhidos
        if len(conjuradoras) > 1 and isinstance(feiticos_escolhidos, dict):
            lista_cls = listas.get(cls["id"], {})
            outras_listas = [listas.get(oc["id"], {}) for _, oc, _ in conjuradoras if oc["id"] != cls["id"]]
            feit_cls = {}
            for circ, fids in feiticos_escolhidos.items():
                ids_desta = {f["id"] for f in lista_cls.get(str(circ), [])}
                ids_outras = {f["id"] for ol in outras_listas for f in ol.get(str(circ), [])}
                filtrados = [
                    fid for fid in (fids or [])
                    if fid in ids_desta or (pos == 0 and fid not in ids_outras)
                ]
                if filtrados:
                    feit_cls[str(circ)] = filtrados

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
