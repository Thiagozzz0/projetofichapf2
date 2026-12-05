"""Validações e avisos oficiais de regras em D&D 3.5: proficiências, juramento druídico e divindades."""

from __future__ import annotations

import unicodedata
from typing import Any

from .classes import obter_classe
from .dados import carregar_descricao, mapa_dominios
from .equipamentos import mapa_armas, obter_arma, obter_armadura, obter_escudo
from .racas import obter_raca

_ALIASES_ARMAS_PROFICIENCIA: dict[str, tuple[str, ...]] = {
    "bastao": ("porrete",),
    "foice": ("foice_curta",),
    "arco longo (inclusive composto)": ("arco_longo", "arco_longo_composto"),
    "arco curto (inclusive composto)": ("arco_curto", "arco_curto_composto"),
}

_GRID_TENDENCIAS: dict[str, tuple[int, int]] = {
    "LB": (0, 0),
    "NB": (1, 0),
    "CB": (2, 0),
    "LN": (0, 1),
    "N": (1, 1),
    "CN": (2, 1),
    "LM": (0, 2),
    "NM": (1, 2),
    "CM": (2, 2),
}


def _norm(texto: Any) -> str:
    bruto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode("ascii")
    return " ".join(bruto.strip().lower().split())


def _ids_armas_por_nome_normalizado() -> dict[str, str]:
    return {_norm(a["nome"]): str(a["id"]) for a in mapa_armas().values()}


def _ids_armas_lista_texto(itens: list[str]) -> set[str]:
    mapa_nomes = _ids_armas_por_nome_normalizado()
    ids: set[str] = set()
    for item in itens:
        n = _norm(item)
        if n in _ALIASES_ARMAS_PROFICIENCIA:
            ids.update(_ALIASES_ARMAS_PROFICIENCIA[n])
        elif n in mapa_nomes:
            ids.add(mapa_nomes[n])
    return ids


def _armas_especializadas_talento(
    talentos_especializacoes: dict[str, Any] | None,
    talento_id: str,
) -> set[str] | None:
    if not isinstance(talentos_especializacoes, dict):
        return None
    bruto = talentos_especializacoes.get(talento_id)
    if not bruto:
        return None
    if isinstance(bruto, (list, tuple, set)):
        itens = {str(x).strip().lower() for x in bruto if str(x or "").strip()}
    else:
        val = str(bruto or "").strip().lower()
        itens = {val} if val else set()
    return itens or None


def verificar_proficiencia_arma(
    arma_id: str,
    classe_id: str | None = None,
    raca_id: str | None = None,
    talentos_possuidos: list[str] | tuple[str, ...] | set[str] | None = None,
    dominios_ids: list[str] | tuple[str, ...] | set[str] | None = None,
    deus: str | None = None,
    duas_maos: bool = False,
    talentos_especializacoes: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Verifica se o personagem possui proficiência com a arma (senão aplica -4 no ataque)."""
    arma = obter_arma(arma_id)
    aid = str(arma["id"])

    if not classe_id or aid == "ataque_desarmado":
        return {"proficiente": True, "penalidade_ataque": 0, "motivo": ""}

    classe = obter_classe(classe_id)
    cid = str(classe["id"])
    raca = obter_raca(raca_id) if raca_id else None
    talentos = {str(t).strip().lower() for t in (talentos_possuidos or ())}
    dominios = {str(d).strip().lower() for d in (dominios_ids or ())}

    cat_prof = str(arma.get("proficiencia") or "simples").strip().lower()
    props_arma = set(arma.get("propriedades") or ())
    if raca and cat_prof == "exotica":
        fam_ids = _ids_armas_lista_texto(list(raca.get("familiaridade_armas") or []))
        if aid in fam_ids:
            cat_prof = "comum"
    if duas_maos and cat_prof == "exotica" and "duas_maos_comum" in props_arma:
        cat_prof = "comum"

    prof_armas = [str(x) for x in (classe.get("proficiencias", {}).get("armas") or [])]
    prof_norm = {_norm(x) for x in prof_armas}

    esp_comum = _armas_especializadas_talento(talentos_especializacoes, "usar_arma_comum")
    esp_exotica = _armas_especializadas_talento(talentos_especializacoes, "usar_armas_exoticas")

    proficiente = False
    if cat_prof == "simples" and (
        "todas as armas simples" in prof_norm or "usar_armas_simples" in talentos
    ):
        proficiente = True
    elif cat_prof == "comum" and (
        "todas as armas comuns" in prof_norm
        or ("usar_arma_comum" in talentos and (esp_comum is None or aid in esp_comum))
    ):
        proficiente = True
    elif cat_prof == "exotica" and (
        "usar_armas_exoticas" in talentos and (esp_exotica is None or aid in esp_exotica)
    ):
        proficiente = True

    if not proficiente and aid in _ids_armas_lista_texto(prof_armas):
        proficiente = True

    if not proficiente and raca:
        prof_raciais = _ids_armas_lista_texto(list(raca.get("proficiencias_armas_raciais") or []))
        if aid in prof_raciais:
            proficiente = True

    if not proficiente and cid == "clerigo" and "da_guerra" in dominios and deus:
        info_deus = _obter_deus(deus)
        if info_deus and str(info_deus.get("arma_predileta_id") or "") == aid:
            proficiente = True

    if proficiente:
        return {"proficiente": True, "penalidade_ataque": 0, "motivo": ""}

    return {
        "proficiente": False,
        "penalidade_ataque": -4,
        "motivo": f"{classe['nome']} não possui proficiência com {arma['nome']} (-4 nas jogadas de ataque).",
    }


def verificar_proficiencia_armadura(
    armadura_id: str | None,
    classe_id: str | None = None,
    talentos_possuidos: list[str] | tuple[str, ...] | set[str] | None = None,
) -> dict[str, Any]:
    """Verifica proficiência com a armadura e restrição metálica do Druida."""
    if not armadura_id or not classe_id:
        return {
            "proficiente": True,
            "penalidade_ataque": 0,
            "violacao_juramento_druida": False,
            "motivo": "",
        }

    armadura = obter_armadura(armadura_id)
    classe = obter_classe(classe_id)
    cid = str(classe["id"])
    talentos = {str(t).strip().lower() for t in (talentos_possuidos or ())}
    cat = str(armadura.get("categoria") or "leve").strip().lower()

    if cid == "druida" and bool(armadura.get("metalica")):
        return {
            "proficiente": False,
            "penalidade_ataque": int(armadura.get("penalidade_armadura") or 0),
            "violacao_juramento_druida": True,
            "motivo": (
                f"Violação do juramento druídico: Druida não pode vestir armadura metálica ({armadura['nome']}); "
                "perde magias e habilidades sobrenaturais por 24 horas."
            ),
        }

    prof_armaduras = {_norm(x) for x in (classe.get("proficiencias", {}).get("armaduras") or [])}
    proficiente = False
    if cat == "leve":
        proficiente = any("leves" in x for x in prof_armaduras) or ("usar_armadura_leve" in talentos)
    elif cat == "media":
        proficiente = any("medias" in x for x in prof_armaduras) or ("usar_armadura_media" in talentos)
    elif cat == "pesada":
        proficiente = any("pesadas" in x for x in prof_armaduras) or ("usar_armadura_pesada" in talentos)

    if proficiente:
        return {
            "proficiente": True,
            "penalidade_ataque": 0,
            "violacao_juramento_druida": False,
            "motivo": "",
        }

    pen = int(armadura.get("penalidade_armadura") or 0)
    return {
        "proficiente": False,
        "penalidade_ataque": pen,
        "violacao_juramento_druida": False,
        "motivo": (
            f"{classe['nome']} não possui proficiência com armadura {cat} ({armadura['nome']}); "
            f"penalidade de armadura ({pen}) aplica-se às jogadas de ataque."
        ),
    }


def verificar_proficiencia_escudo(
    escudo_id: str | None,
    classe_id: str | None = None,
    talentos_possuidos: list[str] | tuple[str, ...] | set[str] | None = None,
) -> dict[str, Any]:
    """Verifica proficiência com o escudo e restrição metálica do Druida."""
    if not escudo_id or not classe_id:
        return {
            "proficiente": True,
            "penalidade_ataque": 0,
            "violacao_juramento_druida": False,
            "motivo": "",
        }

    escudo = obter_escudo(escudo_id)
    eid = str(escudo["id"])
    classe = obter_classe(classe_id)
    cid = str(classe["id"])
    talentos = {str(t).strip().lower() for t in (talentos_possuidos or ())}
    material = str(escudo.get("material") or "").strip().lower()

    if cid == "druida" and material == "metal":
        return {
            "proficiente": False,
            "penalidade_ataque": int(escudo.get("penalidade_armadura") or 0),
            "violacao_juramento_druida": True,
            "motivo": (
                f"Violação do juramento druídico: Druida não pode usar escudo metálico ({escudo['nome']}); "
                "perde magias e habilidades sobrenaturais por 24 horas."
            ),
        }

    prof_escudos = [_norm(x) for x in (classe.get("proficiencias", {}).get("escudos") or [])]
    if eid == "escudo_de_corpo":
        proficiente = (
            any("incluindo escudos de corpo" in x for x in prof_escudos)
            or ("usar_escudo_de_corpo" in talentos)
        )
    else:
        proficiente = bool(prof_escudos) or ("usar_escudo" in talentos)

    if proficiente:
        return {
            "proficiente": True,
            "penalidade_ataque": 0,
            "violacao_juramento_druida": False,
            "motivo": "",
        }

    pen = int(escudo.get("penalidade_armadura") or 0)
    return {
        "proficiente": False,
        "penalidade_ataque": pen,
        "violacao_juramento_druida": False,
        "motivo": (
            f"{classe['nome']} não possui proficiência com {escudo['nome']}; "
            f"penalidade do escudo ({pen}) aplica-se às jogadas de ataque."
        ),
    }


def _obter_deus(deus_nome_ou_id: str | None) -> dict[str, Any] | None:
    chave = _norm(deus_nome_ou_id)
    if not chave:
        return None
    for deus in carregar_descricao().get("religiao", {}).get("deuses", []):
        if _norm(deus.get("id")) == chave or _norm(deus.get("nome")) == chave:
            return deus
    return None


def obter_arma_predileta_deus(deus_nome_ou_id: str | None) -> str | None:
    """Retorna o ID da arma predileta da divindade oficial, ou None."""
    info = _obter_deus(deus_nome_ou_id)
    if not info:
        return None
    aid = str(info.get("arma_predileta_id") or "").strip().lower()
    return aid or None


def _nome_dominio_canonico(texto: str) -> str:
    n = _norm(texto)
    for pref in ("dos ", "das ", "do ", "da "):
        if n.startswith(pref):
            n = n[len(pref) :]
            break
    return n


_DOMINIOS_TENDENCIA_REGRAS: dict[str, tuple[str, str]] = {
    "do_bem": ("B", "Bom"),
    "do_mal": ("M", "Mau"),
    "da_ordem": ("L", "Leal"),
    "do_caos": ("C", "Caótico"),
}


def validar_clerigo_divindade(
    deus_nome_ou_id: str | None,
    tendencia: str,
    dominios_ids: list[str] | tuple[str, ...] | None = None,
    raca_id: str | None = None,
) -> list[dict[str, str]]:
    """Valida tendência (1 passo), domínios de tendência, raça patrona e domínios do Clérigo."""
    avisos: list[dict[str, str]] = []
    tend_pj = str(tendencia or "").strip().upper()
    cat_dom = mapa_dominios()

    for did in dominios_ids or ():
        chave_dom = str(did).strip().lower()
        regra_tend = _DOMINIOS_TENDENCIA_REGRAS.get(chave_dom)
        if regra_tend and tend_pj in _GRID_TENDENCIAS:
            letra_req, rotulo = regra_tend
            if letra_req not in tend_pj:
                dom_nome = (cat_dom.get(chave_dom) or {}).get("nome") or chave_dom
                avisos.append(
                    {
                        "tipo": "clerigo_dominio_tendencia",
                        "nivel": "aviso",
                        "mensagem": (
                            f"Domínio '{dom_nome}' incompatível com tendência {tend_pj}: "
                            f"Clérigo precisa ter componente {rotulo} para escolhê-lo."
                        ),
                    }
                )

    deus = _obter_deus(deus_nome_ou_id)
    if not deus:
        return avisos

    raca_patrona = str(deus.get("raca_patrona_id") or "").strip().lower()
    if raca_patrona and raca_id and str(raca_id).strip().lower() != raca_patrona:
        avisos.append(
            {
                "tipo": "clerigo_divindade",
                "nivel": "aviso",
                "mensagem": (
                    f"{deus['nome']} é uma divindade racial ({raca_patrona}); "
                    f"raça atual do personagem é '{str(raca_id).strip().lower()}'."
                ),
            }
        )

    tend_deus = str(deus.get("tendencia_sigla") or "").strip().upper()

    if tend_pj in _GRID_TENDENCIAS and tend_deus in _GRID_TENDENCIAS:
        if deus.get("id") == "st_cuthbert":
            if tend_pj not in {"LB", "LN"}:
                avisos.append(
                    {
                        "tipo": "clerigo_divindade",
                        "nivel": "aviso",
                        "mensagem": (
                            f"Clérigos de {deus['nome']} ({tend_deus}) devem ter tendência LB ou LN (atual: {tend_pj})."
                        ),
                    }
                )
        else:
            x1, y1 = _GRID_TENDENCIAS[tend_pj]
            x2, y2 = _GRID_TENDENCIAS[tend_deus]
            dist = abs(x1 - x2) + abs(y1 - y2)
            if dist > 1 or (tend_pj == "N" and tend_deus != "N"):
                avisos.append(
                    {
                        "tipo": "clerigo_divindade",
                        "nivel": "aviso",
                        "mensagem": (
                            f"Tendência {tend_pj} incompatível com {deus['nome']} ({tend_deus}); "
                            "deve estar a até 1 passo e não pode ser N se a divindade não for N."
                        ),
                    }
                )

    doms_deus = {_nome_dominio_canonico(d) for d in (deus.get("dominios") or [])}
    for did in dominios_ids or ():
        dom_obj = cat_dom.get(str(did).strip().lower())
        if not dom_obj:
            continue
        if _nome_dominio_canonico(dom_obj["nome"]) not in doms_deus:
            avisos.append(
                {
                    "tipo": "clerigo_divindade",
                    "nivel": "aviso",
                    "mensagem": (
                        f"Domínio '{dom_obj['nome']}' não faz parte dos domínios oficiais de {deus['nome']} "
                        f"({', '.join(deus.get('dominios') or [])})."
                    ),
                }
            )

    return avisos


def coletar_avisos_regras_nivel_1(
    classe_id: str,
    raca_id: str,
    tendencia: str,
    deus: str | None = None,
    armadura_id: str | None = None,
    escudo_id: str | None = None,
    armas_ids: list[str] | tuple[str, ...] | None = None,
    talentos_possuidos: list[str] | tuple[str, ...] | set[str] | None = None,
    dominios_ids: list[str] | tuple[str, ...] | None = None,
    talentos_especializacoes: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """Consolida avisos de proficiência, juramento druídico e divindade de Clérigo."""
    avisos: list[dict[str, str]] = []

    arm_chk = verificar_proficiencia_armadura(armadura_id, classe_id, talentos_possuidos=talentos_possuidos)
    if not arm_chk["proficiente"] and arm_chk["motivo"]:
        avisos.append(
            {
                "tipo": "druida" if arm_chk["violacao_juramento_druida"] else "proficiencia_armadura",
                "nivel": "critico" if arm_chk["violacao_juramento_druida"] else "aviso",
                "mensagem": arm_chk["motivo"],
            }
        )

    esc_chk = verificar_proficiencia_escudo(escudo_id, classe_id, talentos_possuidos=talentos_possuidos)
    if not esc_chk["proficiente"] and esc_chk["motivo"]:
        avisos.append(
            {
                "tipo": "druida" if esc_chk["violacao_juramento_druida"] else "proficiencia_escudo",
                "nivel": "critico" if esc_chk["violacao_juramento_druida"] else "aviso",
                "mensagem": esc_chk["motivo"],
            }
        )

    vistos_armas: set[str] = set()
    for aid in armas_ids or ():
        if aid in vistos_armas:
            continue
        vistos_armas.add(aid)
        chk_arma = verificar_proficiencia_arma(
            aid,
            classe_id=classe_id,
            raca_id=raca_id,
            talentos_possuidos=talentos_possuidos,
            dominios_ids=dominios_ids,
            deus=deus,
            talentos_especializacoes=talentos_especializacoes,
        )
        if not chk_arma["proficiente"] and chk_arma["motivo"]:
            avisos.append(
                {
                    "tipo": "proficiencia_arma",
                    "nivel": "aviso",
                    "mensagem": chk_arma["motivo"],
                }
            )

    if str(classe_id).strip().lower() == "clerigo":
        avisos.extend(
            validar_clerigo_divindade(
                deus, tendencia, dominios_ids=dominios_ids, raca_id=raca_id
            )
        )

    return avisos
