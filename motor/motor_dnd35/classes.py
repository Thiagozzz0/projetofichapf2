"""Regras de classe no 1º nível (PV, BBA, resistências, perícias, tendências e ouro) em D&D 3.5."""

from __future__ import annotations

import random
import re
from typing import Any

from .bonus import AcumuladorBonus, Modificador
from .dados import carregar_equipamentos, mapa_classes
from .racas import calcular_tracos_raciais, modificadores_resistencia_raciais, obter_raca

_RE_OURO_INICIAL = re.compile(r"^\s*(\d+)d(\d+)(?:\s*[x×]\s*(\d+))?\s*PO\s*$", re.IGNORECASE)

_MAPA_RESISTENCIAS_ATRIBUTO = (
    ("fortitude", "constituicao"),
    ("reflexos", "destreza"),
    ("vontade", "sabedoria"),
)


def obter_classe(classe_id: str) -> dict[str, Any]:
    """Retorna os dados brutos de uma classe ou lança ValueError se desconhecida."""
    chave = str(classe_id or "").strip().lower()
    classes = mapa_classes()
    if chave not in classes:
        raise ValueError(f"Classe desconhecida: {classe_id!r}")
    return classes[chave]


def calcular_nivel_conjurador(classe_id: str, nivel: int = 1) -> int:
    """Retorna o nível de conjurador oficial da classe no nível informado."""
    niv = int(nivel)
    if niv < 1:
        raise ValueError(f"Nível inválido: {nivel!r}. Deve ser >= 1.")
    classe = obter_classe(classe_id)
    conj = classe.get("conjuracao")
    if not conj:
        return 0
    niv_inicio = int(conj.get("nivel_inicio") or 1)
    if niv < niv_inicio:
        return 0
    formula = str(conj.get("nivel_conjurador_formula") or "").lower()
    if "metade" in formula:
        return niv // 2
    return niv


def _extrair_mapa_atributos(atributos_finais: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Aceita retorno completo de calcular_atributos_finais ou o dict interno de atributos."""
    if not isinstance(atributos_finais, dict):
        raise TypeError("atributos_finais deve ser um dicionário.")
    mapa = atributos_finais.get("atributos") if "atributos" in atributos_finais else atributos_finais
    if not isinstance(mapa, dict):
        raise ValueError("Estrutura inválida de atributos_finais.")
    return mapa


def _obter_mod_atributo(mapa_atributos: dict[str, dict[str, Any]], chave: str) -> int:
    """Extrai o modificador numérico de um atributo em ``mapa_atributos``."""
    entrada = mapa_atributos.get(chave)
    if not isinstance(entrada, dict) or "modificador" not in entrada:
        raise ValueError(f"Atributo '{chave}' com 'modificador' ausente em atributos_finais.")
    return int(entrada["modificador"])


def validar_tendencia_classe(classe_id: str, tendencia: str) -> dict[str, Any]:
    """Valida se a sigla de tendência (ex.: LB, NB, N, CM) é permitida pela classe."""
    classe = obter_classe(classe_id)
    tend_cfg = classe.get("tendencia") or {}
    permitidas = [str(sigla).strip().upper() for sigla in (tend_cfg.get("permitidas") or [])]
    sigla_norm = str(tendencia or "").strip().upper()
    return {
        "valido": sigla_norm in permitidas,
        "tendencia": sigla_norm,
        "permitidas": permitidas,
        "regra": str(tend_cfg.get("regra") or ""),
    }


def calcular_pv_nivel_1(
    classe_id: str,
    mod_constituicao: int,
    modificadores_extras: list[Modificador | dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Calcula os Pontos de Vida iniciais (max(1, DV cheio + mod CON) + extras)."""
    classe = obter_classe(classe_id)
    lados = int(classe["dado_vida_lados"])
    mod_con = int(mod_constituicao)

    total_base_con = lados + mod_con
    base_pv = max(1, total_base_con)
    piso_aplicado = total_base_con < 1

    acum = AcumuladorBonus()
    if modificadores_extras:
        for item in modificadores_extras:
            acum.adicionar_modificador(item)

    res = acum.resolver(base=base_pv)
    total = max(1, res["total"])
    return {
        "dado_vida": classe["dado_vida"],
        "dado_vida_lados": lados,
        "mod_constituicao": mod_con,
        "total": total,
        "piso_minimo_aplicado": piso_aplicado,
        "calculo": res,
    }


def calcular_pontos_pericia_nivel_1(
    classe_id: str,
    mod_inteligencia: int,
    raca_id: str | None = None,
) -> dict[str, Any]:
    """Calcula pontos de perícia no 1º nível: max(1, base + mod INT) * 4 + extras raciais."""
    classe = obter_classe(classe_id)
    base_classe = int(classe["pericias_por_nivel"])
    mult = int(classe.get("pericias_multiplicador_nivel_1") or 4)
    mod_int = int(mod_inteligencia)

    por_nivel_efetivo = max(1, base_classe + mod_int)
    pontos_classe = por_nivel_efetivo * mult

    pontos_raca = 0
    if raca_id:
        raca = obter_raca(raca_id)
        pontos_raca = int(raca.get("pontos_pericia_extras_nivel_1") or 0)

    return {
        "total": pontos_classe + pontos_raca,
        "pontos_classe": pontos_classe,
        "pontos_raca": pontos_raca,
        "base_classe": base_classe,
        "mod_inteligencia": mod_int,
        "por_nivel_efetivo": por_nivel_efetivo,
        "multiplicador": mult,
    }


def calcular_resistencias_base(
    classe_id: str,
    atributos_finais: dict[str, Any],
    raca_id: str | None = None,
    nivel: int = 1,
    modificadores_extras: dict[str, list[Modificador | dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Calcula Fortitude, Reflexos e Vontade combinando classe, atributo, raça e extras tipados."""
    niv = int(nivel)
    if niv < 1:
        raise ValueError(f"Nível inválido: {nivel!r}. Deve ser >= 1.")

    classe = obter_classe(classe_id)
    progressao = classe.get("progressao") or []
    if niv > len(progressao):
        raise ValueError(f"Nível {niv} fora da progressão disponível para {classe_id!r}.")

    linha = progressao[niv - 1]
    mapa_atr = _extrair_mapa_atributos(atributos_finais)
    mods_raciais = (
        modificadores_resistencia_raciais(raca_id)
        if raca_id
        else {"fortitude": [], "reflexos": [], "vontade": []}
    )
    extras = modificadores_extras or {}

    resultado: dict[str, Any] = {}
    for res_nome, atr_chave in _MAPA_RESISTENCIAS_ATRIBUTO:
        base_classe = int(linha[res_nome])
        mod_atr = _obter_mod_atributo(mapa_atr, atr_chave)

        acum = AcumuladorBonus()
        if mod_atr != 0:
            acum.adicionar(mod_atr, tipo="sem_tipo", fonte=f"Atributo ({atr_chave})")
        for mod in mods_raciais.get(res_nome, ()):
            acum.adicionar_modificador(mod)
        for mod in extras.get(res_nome, ()):
            acum.adicionar_modificador(mod)

        calculo = acum.resolver(base=base_classe)
        resultado[res_nome] = {
            "base_classe": base_classe,
            "atributo": atr_chave,
            "mod_atributo": mod_atr,
            "total": calculo["total"],
            "calculo": calculo,
        }
    return resultado


def rolar_ouro_inicial(
    classe_id: str,
    modo: str = "rolar",
    seed: int | str | None = None,
) -> dict[str, Any]:
    """Calcula ou rola os recursos iniciais (PO) da classe conforme Tabela 7-1."""
    classe = obter_classe(classe_id)
    recursos = carregar_equipamentos()["regras_gerais"]["recursos_iniciais_por_classe"]
    registro = next((r for r in recursos if r["classe_id"] == classe["id"]), None)
    if registro is None:
        raise ValueError(f"Recursos iniciais não encontrados para classe {classe_id!r}.")

    formula = str(registro["rolagem"])
    match = _RE_OURO_INICIAL.match(formula)
    if not match:
        raise ValueError(f"Fórmula de ouro inicial não suportada: {formula!r}")

    qtd = int(match.group(1))
    faces = int(match.group(2))
    mult = int(match.group(3)) if match.group(3) else 1
    media_po = float(registro["media_po"])
    modo_norm = str(modo or "rolar").strip().lower()

    if modo_norm == "media":
        return {
            "classe_id": classe["id"],
            "modo": "media",
            "formula": formula,
            "dados": [],
            "multiplicador": mult,
            "total_po": media_po,
            "descricao": registro.get("media_texto") or f"{media_po:g} PO",
        }

    if modo_norm == "maximo":
        dados = [faces] * qtd
        total = float(sum(dados) * mult)
        return {
            "classe_id": classe["id"],
            "modo": "maximo",
            "formula": formula,
            "dados": dados,
            "multiplicador": mult,
            "total_po": total,
            "descricao": f"{int(total)} PO",
        }

    if modo_norm == "rolar":
        rng = random.Random(seed)
        dados = [rng.randint(1, faces) for _ in range(qtd)]
        total = float(sum(dados) * mult)
        return {
            "classe_id": classe["id"],
            "modo": "rolar",
            "formula": formula,
            "dados": dados,
            "multiplicador": mult,
            "total_po": total,
            "descricao": f"{int(total)} PO",
        }

    raise ValueError(f"Modo de ouro inicial inválido: {modo!r}. Use 'rolar', 'media' ou 'maximo'.")


def calcular_classe_nivel_1(
    classe_id: str,
    atributos_finais: dict[str, Any],
    raca_id: str | None = None,
    tendencia: str | None = None,
    modo_ouro: str = "media",
    seed_ouro: int | str | None = None,
    modificadores_pv: list[Modificador | dict[str, Any]] | None = None,
    modificadores_resistencias: dict[str, list[Modificador | dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Consolida toda a base de 1º nível de uma classe combinada com atributos e raça."""
    classe = obter_classe(classe_id)
    mapa_atr = _extrair_mapa_atributos(atributos_finais)
    mod_con = _obter_mod_atributo(mapa_atr, "constituicao")
    mod_int = _obter_mod_atributo(mapa_atr, "inteligencia")

    linha_1 = classe["progressao"][0]
    pv = calcular_pv_nivel_1(classe["id"], mod_con, modificadores_extras=modificadores_pv)
    resistencias = calcular_resistencias_base(
        classe["id"],
        atributos_finais,
        raca_id=raca_id,
        nivel=1,
        modificadores_extras=modificadores_resistencias,
    )
    pontos_pericia = calcular_pontos_pericia_nivel_1(
        classe["id"], mod_inteligencia=mod_int, raca_id=raca_id
    )
    ouro = rolar_ouro_inicial(classe["id"], modo=modo_ouro, seed=seed_ouro)

    habilidades_nv1 = [
        {
            "id": h.get("id"),
            "nome": h.get("nome"),
            "tipo": h.get("tipo"),
            "descricao": h.get("descricao"),
        }
        for h in (classe.get("habilidades") or [])
        if int(h.get("nivel_aquisicao") or 1) == 1
    ]

    conjuracao = classe.get("conjuracao")
    conjuracao_nv1: dict[str, Any] | None = None
    if isinstance(conjuracao, dict):
        niv_inicio = int(conjuracao.get("nivel_inicio") or 1)
        mpd_1 = (conjuracao.get("magias_por_dia") or {}).get("1") or {}
        mc_1 = (conjuracao.get("magias_conhecidas") or {}).get("1")
        conjuracao_nv1 = {
            "conjura": 1 >= niv_inicio and bool(mpd_1),
            "tipo": conjuracao.get("tipo"),
            "estilo": conjuracao.get("estilo"),
            "atributo_chave": conjuracao.get("atributo"),
            "nivel_inicio": niv_inicio,
            "espaco_dominio_extra": bool(conjuracao.get("espaco_dominio_extra")),
            "magias_por_dia_nivel_1": mpd_1,
            "magias_conhecidas_nivel_1": mc_1,
        }

    tendencia_validacao = (
        validar_tendencia_classe(classe["id"], tendencia) if tendencia is not None else None
    )
    tracos_raciais = (
        calcular_tracos_raciais(raca_id, mod_inteligencia=mod_int, nivel=1)
        if raca_id
        else None
    )
    if tracos_raciais is not None:
        basicos = list(tracos_raciais.get("idiomas_basicos") or [])
        for idioma in classe.get("idiomas_gratuitos") or ():
            if idioma and idioma not in basicos:
                basicos.append(idioma)
        tracos_raciais["idiomas_basicos"] = basicos

        permitidos = list(tracos_raciais.get("idiomas_adicionais_permitidos") or [])
        for idioma in classe.get("idiomas_adicionais") or ():
            if idioma and idioma not in permitidos:
                permitidos.append(idioma)
        tracos_raciais["idiomas_adicionais_permitidos"] = permitidos

    return {
        "classe_id": classe["id"],
        "classe_nome": classe["nome"],
        "abreviacao": classe.get("abreviacao"),
        "nivel": 1,
        "bba": int(linha_1["bba"]),
        "ataques_iterativos": list(linha_1.get("ataques_iterativos") or [int(linha_1["bba"])]),
        "pv": pv,
        "resistencias": resistencias,
        "pontos_pericia": pontos_pericia,
        "pericias_de_classe_ids": list(classe.get("pericias_de_classe_ids") or []),
        "proficiencias": dict(classe.get("proficiencias") or {}),
        "especiais_nivel_1": list(linha_1.get("especiais") or []),
        "habilidades_nivel_1": habilidades_nv1,
        "extras_progressao_nivel_1": {
            k: v
            for k, v in linha_1.items()
            if k
            not in {
                "nivel",
                "bba",
                "ataques_iterativos",
                "fortitude",
                "reflexos",
                "vontade",
                "especiais",
                "magias_por_dia",
                "magias_conhecidas",
            }
        },
        "conjuracao": conjuracao_nv1,
        "ouro_inicial": ouro,
        "tendencia_validacao": tendencia_validacao,
        "tracos_raciais": tracos_raciais,
    }
