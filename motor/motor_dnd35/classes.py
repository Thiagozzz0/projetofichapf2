"""Regras de classe no 1º nível (PV, BBA, resistências, perícias, tendências e ouro) em D&D 3.5."""

from __future__ import annotations

import random
import re
from typing import Any

from .bonus import AcumuladorBonus, Modificador
from .dados import carregar_equipamentos, mapa_classes
from .racas import calcular_tracos_raciais, modificadores_resistencia_raciais, obter_raca

_RE_OURO_INICIAL = re.compile(r"^\s*(\d+)d(\d+)(?:\s*[x×]\s*(\d+))?\s*PO\s*$", re.IGNORECASE)

REGRAS_PV_DND35: dict[str, dict[str, str]] = {
    "dado_cheio": {
        "id": "dado_cheio",
        "nome": "Dado Cheio (1º Nv. máximo; 2+ rola 1x)",
        "rotulo_ficha": "PV: Dado Cheio (1º Nv.)",
        "descricao": "No 1º nível usa o valor máximo do Dado de Vida + Mod CON; a partir do 2º nível rola 1x o Dado de Vida + Mod CON por nível (mínimo 1/nível).",
    },
    "rolar": {
        "id": "rolar",
        "nome": "Rolar 1x (1º Nv. e 2+ rolam 1x)",
        "rotulo_ficha": "PV: Rolar 1x",
        "descricao": "Rola aleatoriamente 1x o Dado de Vida + Mod CON no 1º nível e nos níveis seguintes (mínimo 1/nível).",
    },
    "rolar_2x_maior": {
        "id": "rolar_2x_maior",
        "nome": "Rolar 2x (1º Nv. 2x maior; 2+ rola 1x)",
        "rotulo_ficha": "PV: Rolar 2x (1º Nv.)",
        "descricao": "No 1º nível rola 2x o Dado de Vida e fica com o maior + Mod CON; a partir do 2º nível rola 1x o Dado de Vida + Mod CON por nível (mínimo 1/nível).",
    },
}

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


def calcular_pv_por_nivel(
    classe_id: str,
    mod_constituicao: int,
    nivel: int = 1,
    regra_pv: str = "dado_cheio",
    seed: int | str | None = None,
    pv_por_nivel_manual: list[int | None] | tuple[int | None, ...] | None = None,
    modificadores_extras: list[Modificador | dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Calcula os Pontos de Vida do 1º ao N-ésimo nível segundo a regra escolhida."""
    classe = obter_classe(classe_id)
    niv = int(nivel)
    progressao = classe.get("progressao") or []
    if niv < 1 or niv > len(progressao):
        raise ValueError(f"Nível {nivel!r} fora da faixa suportada (1–{len(progressao)}).")

    regra_norm = str(regra_pv or "dado_cheio").strip().lower()
    if regra_norm not in REGRAS_PV_DND35:
        raise ValueError(
            f"Regra de PV inválida: {regra_pv!r}. Use uma de {list(REGRAS_PV_DND35)}."
        )

    lados = int(classe["dado_vida_lados"])
    mod_con = int(mod_constituicao)
    rng = random.Random(seed)

    por_nivel: list[dict[str, Any]] = []
    piso_aplicado = False
    for nv in range(1, niv + 1):
        if pv_por_nivel_manual and nv <= len(pv_por_nivel_manual) and pv_por_nivel_manual[nv - 1] is not None:
            ganho = max(1, int(pv_por_nivel_manual[nv - 1]))
            por_nivel.append(
                {"nivel": nv, "rolagem": None, "mod_con": mod_con, "pv": ganho, "origem": "manual"}
            )
            continue

        rolagens_detalhe: list[int] | None = None
        if nv == 1:
            if regra_norm == "dado_cheio":
                rol = lados
            elif regra_norm == "rolar_2x_maior":
                r1 = rng.randint(1, lados)
                r2 = rng.randint(1, lados)
                rol = max(r1, r2)
                rolagens_detalhe = [r1, r2]
            else:
                rol = rng.randint(1, lados)
        else:
            rol = rng.randint(1, lados)

        bruto_nv = rol + mod_con
        if bruto_nv < 1:
            piso_aplicado = True
        ganho = max(1, bruto_nv)
        entrada: dict[str, Any] = {
            "nivel": nv,
            "rolagem": rol,
            "mod_con": mod_con,
            "pv": ganho,
            "origem": regra_norm if nv == 1 else "rolar",
        }
        if rolagens_detalhe is not None:
            entrada["rolagens"] = rolagens_detalhe
        por_nivel.append(entrada)

    base_pv = sum(x["pv"] for x in por_nivel)
    acum = AcumuladorBonus()
    if modificadores_extras:
        for item in modificadores_extras:
            acum.adicionar_modificador(item)

    res = acum.resolver(base=base_pv)
    total = max(1, res["total"])
    rotulo_pv = (
        REGRAS_PV_DND35[regra_norm]["rotulo_ficha"]
        if regra_norm in REGRAS_PV_DND35
        else "PV: Média fixa"
    )
    return {
        "dado_vida": classe["dado_vida"],
        "dado_vida_lados": lados,
        "mod_constituicao": mod_con,
        "regra_pv": regra_norm,
        "rotulo_pv": rotulo_pv,
        "por_nivel": por_nivel,
        "total": total,
        "piso_minimo_aplicado": piso_aplicado,
        "calculo": res,
    }


def calcular_pv_nivel_1(
    classe_id: str,
    mod_constituicao: int,
    modificadores_extras: list[Modificador | dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Calcula os Pontos de Vida iniciais (max(1, DV cheio + mod CON) + extras)."""
    return calcular_pv_por_nivel(
        classe_id=classe_id,
        mod_constituicao=mod_constituicao,
        nivel=1,
        regra_pv="dado_cheio",
        modificadores_extras=modificadores_extras,
    )


def calcular_pontos_pericia(
    classe_id: str,
    mod_inteligencia: int,
    raca_id: str | None = None,
    nivel: int = 1,
) -> dict[str, Any]:
    """Calcula pontos de perícia totais do 1º ao N-ésimo nível: max(1, base + mod INT) * (nivel + 3) + extras raciais."""
    niv = int(nivel)
    if niv < 1:
        raise ValueError(f"Nível inválido: {nivel!r}. Deve ser >= 1.")

    classe = obter_classe(classe_id)
    base_classe = int(classe["pericias_por_nivel"])
    mult = int(classe.get("pericias_multiplicador_nivel_1") or 4)
    mod_int = int(mod_inteligencia)

    por_nivel_efetivo = max(1, base_classe + mod_int)
    pontos_classe = por_nivel_efetivo * (mult + (niv - 1))

    pontos_raca = 0
    if raca_id:
        raca = obter_raca(raca_id)
        extras_nv1 = int(raca.get("pontos_pericia_extras_nivel_1") or 0)
        extras_por_nv = int(raca.get("pontos_pericia_extras_por_nivel") or 0)
        pontos_raca = extras_nv1 + extras_por_nv * (niv - 1)

    return {
        "nivel": niv,
        "total": pontos_classe + pontos_raca,
        "pontos_classe": pontos_classe,
        "pontos_raca": pontos_raca,
        "base_classe": base_classe,
        "mod_inteligencia": mod_int,
        "por_nivel_efetivo": por_nivel_efetivo,
        "multiplicador": mult,
    }


def calcular_pontos_pericia_nivel_1(
    classe_id: str,
    mod_inteligencia: int,
    raca_id: str | None = None,
) -> dict[str, Any]:
    """Calcula pontos de perícia no 1º nível: max(1, base + mod INT) * 4 + extras raciais."""
    return calcular_pontos_pericia(
        classe_id=classe_id,
        mod_inteligencia=mod_inteligencia,
        raca_id=raca_id,
        nivel=1,
    )


def modificadores_resistencia_classe(
    classe_id: str,
    nivel: int,
    mapa_atributos: dict[str, dict[str, Any]],
) -> dict[str, list[Modificador]]:
    """Retorna modificadores de classe nos testes de resistência (Níveis 1–5)."""
    cid = str(classe_id or "").strip().lower()
    niv = int(nivel)
    mods: dict[str, list[Modificador]] = {"fortitude": [], "reflexos": [], "vontade": []}

    if cid == "paladino" and niv >= 2:
        mod_car = _obter_mod_atributo(mapa_atributos, "carisma")
        if mod_car > 0:
            for res_nome in ("fortitude", "reflexos", "vontade"):
                mods[res_nome].append(
                    Modificador(mod_car, tipo="sem_tipo", fonte="Classe: Graça Divina")
                )

    if cid in {"barbaro", "ladino"} and niv >= 3:
        bonus_arm = niv // 3
        if bonus_arm > 0:
            mods["reflexos"].append(
                Modificador(
                    bonus_arm,
                    tipo="sem_tipo",
                    fonte="Classe: Sentir Armadilhas",
                    condicao="contra armadilhas",
                )
            )

    if cid == "monge" and niv >= 3:
        mods["vontade"].append(
            Modificador(
                2,
                tipo="sem_tipo",
                fonte="Classe: Mente Tranquila",
                condicao="contra encantamentos",
            )
        )

    if cid == "druida" and niv >= 4:
        for res_nome in ("fortitude", "reflexos", "vontade"):
            mods[res_nome].append(
                Modificador(
                    4,
                    tipo="sem_tipo",
                    fonte="Classe: Resistir à Tentação da Natureza",
                    condicao="contra habilidades similares a magia de fadas",
                )
            )

    return mods


def calcular_resistencias_base(
    classe_id: str,
    atributos_finais: dict[str, Any],
    raca_id: str | None = None,
    nivel: int = 1,
    modificadores_extras: dict[str, list[Modificador | dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Calcula Fortitude, Reflexos e Vontade combinando classe, atributo, raça, habilidades de classe e extras."""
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
    mods_classe = modificadores_resistencia_classe(classe["id"], niv, mapa_atr)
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
        for mod in mods_classe.get(res_nome, ()):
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


def calcular_classe(
    classe_id: str,
    atributos_finais: dict[str, Any],
    raca_id: str | None = None,
    nivel: int = 1,
    tendencia: str | None = None,
    modo_ouro: str = "media",
    seed_ouro: int | str | None = None,
    regra_pv: str = "dado_cheio",
    seed_pv: int | str | None = None,
    pv_por_nivel_manual: list[int | None] | tuple[int | None, ...] | None = None,
    modificadores_pv: list[Modificador | dict[str, Any]] | None = None,
    modificadores_resistencias: dict[str, list[Modificador | dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Consolida toda a base da classe no nível informado (1–5+) combinada com atributos e raça."""
    classe = obter_classe(classe_id)
    niv = int(nivel)
    progressao = classe.get("progressao") or []
    if niv < 1 or niv > len(progressao):
        raise ValueError(f"Nível {nivel!r} fora da faixa suportada (1–{len(progressao)}).")

    mapa_atr = _extrair_mapa_atributos(atributos_finais)
    mod_con = _obter_mod_atributo(mapa_atr, "constituicao")
    mod_int = _obter_mod_atributo(mapa_atr, "inteligencia")

    linha = progressao[niv - 1]
    pv = calcular_pv_por_nivel(
        classe["id"],
        mod_con,
        nivel=niv,
        regra_pv=regra_pv,
        seed=seed_pv,
        pv_por_nivel_manual=pv_por_nivel_manual,
        modificadores_extras=modificadores_pv,
    )
    resistencias = calcular_resistencias_base(
        classe["id"],
        atributos_finais,
        raca_id=raca_id,
        nivel=niv,
        modificadores_extras=modificadores_resistencias,
    )
    pontos_pericia = calcular_pontos_pericia(
        classe["id"], mod_inteligencia=mod_int, raca_id=raca_id, nivel=niv
    )
    ouro = rolar_ouro_inicial(classe["id"], modo=modo_ouro, seed=seed_ouro)

    habilidades_classe = [
        {
            "id": h.get("id"),
            "nome": h.get("nome"),
            "tipo": h.get("tipo"),
            "nivel_aquisicao": int(h.get("nivel_aquisicao") or 1),
            "descricao": h.get("descricao"),
        }
        for h in (classe.get("habilidades") or [])
        if int(h.get("nivel_aquisicao") or 1) <= niv
    ]
    habilidades_nv1 = [h for h in habilidades_classe if h["nivel_aquisicao"] == 1]

    especiais_acumulados: list[str] = []
    for idx_l in range(niv):
        for item_esp in progressao[idx_l].get("especiais") or ():
            if item_esp not in especiais_acumulados:
                especiais_acumulados.append(item_esp)

    conjuracao = classe.get("conjuracao")
    conjuracao_info: dict[str, Any] | None = None
    if isinstance(conjuracao, dict):
        niv_inicio = int(conjuracao.get("nivel_inicio") or 1)
        mpd_nv = (conjuracao.get("magias_por_dia") or {}).get(str(niv)) or {}
        mc_nv = (conjuracao.get("magias_conhecidas") or {}).get(str(niv))
        conjuracao_info = {
            "conjura": niv >= niv_inicio and bool(mpd_nv),
            "tipo": conjuracao.get("tipo"),
            "estilo": conjuracao.get("estilo"),
            "atributo_chave": conjuracao.get("atributo"),
            "nivel_inicio": niv_inicio,
            "nivel_conjurador": calcular_nivel_conjurador(classe["id"], nivel=niv),
            "espaco_dominio_extra": bool(conjuracao.get("espaco_dominio_extra")),
            "magias_por_dia_nivel": mpd_nv,
            "magias_conhecidas_nivel": mc_nv,
            "magias_por_dia_nivel_1": (conjuracao.get("magias_por_dia") or {}).get("1") or {},
            "magias_conhecidas_nivel_1": (conjuracao.get("magias_conhecidas") or {}).get("1"),
        }

    tendencia_validacao = (
        validar_tendencia_classe(classe["id"], tendencia) if tendencia is not None else None
    )
    tracos_raciais = (
        calcular_tracos_raciais(raca_id, mod_inteligencia=mod_int, nivel=niv)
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

    chaves_padrao_prog = {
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
    extras_prog = {k: v for k, v in linha.items() if k not in chaves_padrao_prog}

    return {
        "classe_id": classe["id"],
        "classe_nome": classe["nome"],
        "abreviacao": classe.get("abreviacao"),
        "nivel": niv,
        "bba": int(linha["bba"]),
        "ataques_iterativos": list(linha.get("ataques_iterativos") or [int(linha["bba"])]),
        "pv": pv,
        "resistencias": resistencias,
        "pontos_pericia": pontos_pericia,
        "pericias_de_classe_ids": list(classe.get("pericias_de_classe_ids") or []),
        "proficiencias": dict(classe.get("proficiencias") or {}),
        "especiais_nivel": list(linha.get("especiais") or []),
        "especiais_acumulados": especiais_acumulados,
        "especiais_nivel_1": list(progressao[0].get("especiais") or []),
        "habilidades_classe": habilidades_classe,
        "habilidades_nivel_1": habilidades_nv1,
        "extras_progressao": extras_prog,
        "extras_progressao_nivel_1": extras_prog if niv == 1 else {
            k: v for k, v in progressao[0].items() if k not in chaves_padrao_prog
        },
        "conjuracao": conjuracao_info,
        "ouro_inicial": ouro,
        "tendencia_validacao": tendencia_validacao,
        "tracos_raciais": tracos_raciais,
    }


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
    return calcular_classe(
        classe_id=classe_id,
        atributos_finais=atributos_finais,
        raca_id=raca_id,
        nivel=1,
        tendencia=tendencia,
        modo_ouro=modo_ouro,
        seed_ouro=seed_ouro,
        regra_pv="dado_cheio",
        modificadores_pv=modificadores_pv,
        modificadores_resistencias=modificadores_resistencias,
    )
