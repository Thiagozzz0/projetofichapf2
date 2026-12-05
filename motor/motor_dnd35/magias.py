"""Sistema de magia (nível 0 e 1), atributo mínimo, bônus por atributo, CD e falha arcana (D&D 3.5)."""

from __future__ import annotations

from typing import Any

from .atributos import calcular_modificador
from .classes import obter_classe
from .dados import carregar_magias, mapa_dominios
from .equipamentos import obter_armadura, obter_escudo


def chave_lista_magias(classe_id: str) -> str:
    """Mapeia o ID da classe para a chave de lista em ``magias.json``."""
    cid = str(classe_id or "").strip().lower()
    if cid in {"mago", "feiticeiro"}:
        return "feiticeiro_mago"
    return cid


def listar_magias_classe(classe_id: str, circulo: int | None = None) -> list[dict[str, Any]]:
    """Lista as magias disponíveis para a classe (opcionalmente filtradas por círculo)."""
    listas = carregar_magias().get("listas_por_classe") or {}
    chave = chave_lista_magias(classe_id)
    por_circulo = listas.get(chave) or {}
    if circulo is not None:
        return list(por_circulo.get(str(int(circulo))) or [])

    todas: list[dict[str, Any]] = []
    for circ_str, itens in sorted(por_circulo.items(), key=lambda kv: int(kv[0])):
        for item in itens:
            todas.append({"circulo": int(circ_str), **item})
    return todas


def pode_conjurar_circulo(valor_atributo: int, circulo: int) -> bool:
    """Regra oficial D&D 3.5: exige ``valor_atributo >= 10 + círculo`` para conjurar/conhecer."""
    return int(valor_atributo) >= 10 + int(circulo)


def magias_bonus_por_atributo(valor_atributo: int, circulo: int) -> int:
    """Calcula magias bônus por dia para um círculo (>= 1) conforme Tabela 1-1 do PHB."""
    circ = int(circulo)
    val = int(valor_atributo)
    if circ <= 0 or not pode_conjurar_circulo(val, circ):
        return 0
    mod = calcular_modificador(val)
    if mod < circ:
        return 0
    return 1 + (mod - circ) // 4


def calcular_cd_magia(circulo: int, mod_atributo: int, bonus_extra: int = 0) -> int:
    """Calcula a Classe de Dificuldade oficial: 10 + círculo + mod_atributo + extras."""
    return 10 + int(circulo) + int(mod_atributo) + int(bonus_extra)


def calcular_falha_magia_arcana(
    classe_id: str,
    armadura_id: str | None = None,
    escudo_id: str | None = None,
) -> int:
    """Calcula a % de falha de magia arcana (Bardo ignora armadura leve; divinos = 0%)."""
    classe = obter_classe(classe_id)
    conj = classe.get("conjuracao")
    if not isinstance(conj, dict) or str(conj.get("tipo") or "").lower() != "arcana":
        return 0

    cid = str(classe["id"])
    falha = 0
    if armadura_id:
        armadura = obter_armadura(armadura_id)
        if not (cid == "bardo" and str(armadura.get("categoria") or "").lower() == "leve"):
            falha += int(armadura.get("falha_magia_arcana_pct") or 0)
    if escudo_id:
        escudo = obter_escudo(escudo_id)
        falha += int(escudo.get("falha_magia_arcana_pct") or 0)
    return falha


def _extrair_mapa_atributos(atributos_finais: dict[str, Any]) -> dict[str, dict[str, Any]]:
    if not isinstance(atributos_finais, dict):
        raise TypeError("atributos_finais deve ser um dicionário.")
    mapa = atributos_finais.get("atributos") if "atributos" in atributos_finais else atributos_finais
    if not isinstance(mapa, dict):
        raise ValueError("Estrutura inválida de atributos_finais.")
    return mapa


def _resolver_dominios_clerigo(dominios_ids: list[str] | tuple[str, ...] | None) -> list[dict[str, Any]]:
    if not dominios_ids:
        return []
    catalogo = mapa_dominios()
    vistos: list[str] = []
    resultado: list[dict[str, Any]] = []
    for raw in dominios_ids:
        did = str(raw).strip().lower()
        if did not in catalogo:
            raise ValueError(f"Domínio desconhecido: {raw!r}")
        if did in vistos:
            raise ValueError(f"Domínio duplicado não permitido: {did!r}")
        vistos.append(did)
        dom = catalogo[did]
        mag_nv1 = next((m for m in (dom.get("magias") or []) if int(m.get("circulo") or 0) == 1), None)
        resultado.append(
            {
                "id": dom["id"],
                "nome": dom["nome"],
                "poder_concedido": dom.get("poder_concedido"),
                "magia_nivel_1": mag_nv1,
            }
        )
    if len(resultado) != 2:
        raise ValueError(f"Clérigo deve escolher exatamente 2 domínios (recebidos {len(resultado)}).")
    return resultado


def calcular_conjuracao_nivel_1(
    classe_id: str,
    atributos_finais: dict[str, Any],
    armadura_id: str | None = None,
    escudo_id: str | None = None,
    dominios_ids: list[str] | tuple[str, ...] | None = None,
    nivel: int = 1,
) -> dict[str, Any]:
    """Calcula espaços/dia, bônus por atributo, CD, limite conhecido e falha arcana."""
    niv = int(nivel)
    if niv < 1:
        raise ValueError(f"Nível inválido: {nivel!r}. Deve ser >= 1.")

    classe = obter_classe(classe_id)
    cid = str(classe["id"])
    conj = classe.get("conjuracao")

    if not isinstance(conj, dict):
        return {
            "conjura": False,
            "classe_id": cid,
            "nivel": niv,
            "motivo": f"A classe {classe['nome']} não possui conjuração de magias.",
        }

    niv_inicio = int(conj.get("nivel_inicio") or 1)
    if niv < niv_inicio:
        return {
            "conjura": False,
            "classe_id": cid,
            "nivel": niv,
            "tipo": conj.get("tipo"),
            "atributo_chave": conj.get("atributo"),
            "nivel_inicio": niv_inicio,
            "motivo": f"{classe['nome']} só adquire conjuração a partir do {niv_inicio}º nível.",
        }

    atr_chave = str(conj["atributo"])
    mapa_atr = _extrair_mapa_atributos(atributos_finais)
    entrada_atr = mapa_atr[atr_chave]
    valor_atr = int(entrada_atr["total"])
    mod_atr = int(entrada_atr["modificador"])
    circ_max_atr = max(-1, valor_atr - 10)

    tabela_mpd = (conj.get("magias_por_dia") or {}).get(str(niv)) or {}
    espaco_dom = bool(conj.get("espaco_dominio_extra"))
    espacos_por_circulo: dict[str, dict[str, Any]] = {}

    for circ_str, base_qtd in sorted(tabela_mpd.items(), key=lambda kv: int(kv[0])):
        circ = int(circ_str)
        base = int(base_qtd)
        pode = pode_conjurar_circulo(valor_atr, circ)
        if not pode:
            espacos_por_circulo[str(circ)] = {
                "espacos_base": base,
                "espacos_bonus": 0,
                "espacos_dominio": 0,
                "espacos_total": 0,
                "cd": None,
                "bloqueado_por_atributo": True,
                "atributo_minimo": 10 + circ,
            }
            continue

        bonus = magias_bonus_por_atributo(valor_atr, circ)
        dom_extra = 1 if (espaco_dom and circ >= 1) else 0
        espacos_por_circulo[str(circ)] = {
            "espacos_base": base,
            "espacos_bonus": bonus,
            "espacos_dominio": dom_extra,
            "espacos_total": base + bonus + dom_extra,
            "cd": calcular_cd_magia(circ, mod_atr),
            "bloqueado_por_atributo": False,
            "atributo_minimo": 10 + circ,
        }

    estilo = str(conj.get("estilo") or "")
    mc_tabela = conj.get("magias_conhecidas")
    magias_conhecidas_max: dict[str, int] | None = None

    if isinstance(mc_tabela, dict):
        mc_niv = mc_tabela.get(str(niv)) or {}
        magias_conhecidas_max = {}
        for circ_str, qtd in sorted(mc_niv.items(), key=lambda kv: int(kv[0])):
            circ = int(circ_str)
            magias_conhecidas_max[str(circ)] = (
                int(qtd) if pode_conjurar_circulo(valor_atr, circ) else 0
            )
    elif estilo == "preparada_grimorio":
        qtd_nv0 = len(listar_magias_classe(cid, circulo=0)) if pode_conjurar_circulo(valor_atr, 0) else 0
        qtd_nv1 = max(0, 3 + max(0, mod_atr)) if pode_conjurar_circulo(valor_atr, 1) else 0
        magias_conhecidas_max = {"0": qtd_nv0, "1": qtd_nv1}

    dominios = _resolver_dominios_clerigo(dominios_ids) if cid == "clerigo" else []
    falha_arcana = calcular_falha_magia_arcana(cid, armadura_id=armadura_id, escudo_id=escudo_id)
    esp_circ_1 = espacos_por_circulo.get("1") or {}
    magia_dom_prep = (
        dominios[0].get("magia_nivel_1")
        if cid == "clerigo" and dominios and not esp_circ_1.get("bloqueado_por_atributo", True)
        else None
    )

    return {
        "conjura": True,
        "classe_id": cid,
        "nivel": niv,
        "tipo": conj.get("tipo"),
        "estilo": estilo,
        "atributo_chave": atr_chave,
        "valor_atributo": valor_atr,
        "mod_atributo": mod_atr,
        "circulo_maximo_por_atributo": circ_max_atr,
        "espacos_por_circulo": espacos_por_circulo,
        "magias_conhecidas_max": magias_conhecidas_max,
        "falha_magia_arcana_pct": falha_arcana,
        "dominios": dominios,
        "magia_dominio_preparada": magia_dom_prep,
        "observacoes": conj.get("observacoes"),
    }


def sugerir_magias_nivel_1(
    classe_id: str,
    atributos_finais: dict[str, Any],
    dominios_ids: list[str] | tuple[str, ...] | None = None,
    armadura_id: str | None = None,
    escudo_id: str | None = None,
) -> dict[str, Any]:
    """Sugere domínios (Clérigo) e seleção válida de magias de nível 0 e 1."""
    classe = obter_classe(classe_id)
    cid = str(classe["id"])

    doms_uso = list(dominios_ids) if dominios_ids else ([] if cid != "clerigo" else ["da_cura", "do_bem"])
    info = calcular_conjuracao_nivel_1(
        classe_id=cid,
        atributos_finais=atributos_finais,
        dominios_ids=doms_uso if cid == "clerigo" else None,
        armadura_id=armadura_id,
        escudo_id=escudo_id,
        nivel=1,
    )
    if not info.get("conjura"):
        return {
            **info,
            "conhecidas_sugeridas": {},
            "preparadas_sugeridas": {},
        }

    conhecidas_max = info.get("magias_conhecidas_max")
    espacos = info["espacos_por_circulo"]
    conhecidas_sugeridas: dict[str, list[dict[str, Any]]] = {}
    preparadas_sugeridas: dict[str, list[dict[str, Any]]] = {}

    for circ_str, dados_esp in espacos.items():
        circ = int(circ_str)
        if dados_esp["bloqueado_por_atributo"]:
            conhecidas_sugeridas[circ_str] = []
            preparadas_sugeridas[circ_str] = []
            continue

        lista = listar_magias_classe(cid, circulo=circ)
        if isinstance(conhecidas_max, dict):
            limite_conh = int(conhecidas_max.get(circ_str) or 0)
            selecionadas_conh = lista[:limite_conh]
            conhecidas_sugeridas[circ_str] = selecionadas_conh
        else:
            selecionadas_conh = lista

        if info["estilo"].startswith("preparada"):
            qtd_prep = int(dados_esp["espacos_base"]) + int(dados_esp["espacos_bonus"])
            base_lista = selecionadas_conh or lista
            preparadas_sugeridas[circ_str] = base_lista[:qtd_prep]

    return {
        **info,
        "conhecidas_sugeridas": conhecidas_sugeridas,
        "preparadas_sugeridas": preparadas_sugeridas,
    }
