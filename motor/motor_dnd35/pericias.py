"""Validação, sugestão procedural, sinergias (5+ grad.) e cálculo de perícias de D&D 3.5."""

from __future__ import annotations

from typing import Any

from .bonus import AcumuladorBonus, Modificador
from .classes import calcular_pontos_pericia, obter_classe
from .dados import carregar_pericias, listar_pericias, mapa_pericias
from .racas import obter_raca

_MAPA_BONUS_PERICIA_RACIAL = {
    "esconder_se_tamanho": ("esconder_se", "tamanho", None),
    "procurar_alvenaria": ("procurar", "racial", "trabalhos em pedra/alvenaria incomuns"),
    "avaliacao_metal_pedra": ("avaliacao", "racial", "itens de pedra ou metal"),
    "oficios_metal_pedra": ("oficios", "racial", "itens de pedra ou metal"),
    "oficios_alquimia": ("oficios", "racial", "alquimia"),
}


def obter_pericia(pericia_id: str) -> dict[str, Any]:
    """Retorna os dados brutos de uma perícia ou lança ValueError se desconhecida."""
    chave = str(pericia_id or "").strip().lower()
    pericias = mapa_pericias()
    if chave not in pericias:
        raise ValueError(f"Perícia desconhecida: {pericia_id!r}")
    return pericias[chave]


def pericias_de_classe(classe_id: str) -> frozenset[str]:
    """Retorna o conjunto de IDs das perícias de classe, expandindo ``conhecimento_todos``."""
    classe = obter_classe(classe_id)
    catalogo = mapa_pericias()
    expandidos: set[str] = set()
    for raw in classe.get("pericias_de_classe_ids") or []:
        pid = str(raw).strip().lower()
        if pid == "conhecimento_todos":
            expandidos.update(k for k in catalogo if k.startswith("conhecimento_"))
        elif pid in catalogo:
            expandidos.add(pid)
    return frozenset(expandidos)


def limites_graduacao(nivel: int = 1) -> dict[str, float]:
    """Retorna os tetos de graduação para perícias de classe (nível + 3) e cruzadas."""
    niv = int(nivel)
    if niv < 1:
        raise ValueError(f"Nível inválido: {nivel!r}. Deve ser >= 1.")
    teto_classe = float(niv + 3)
    return {
        "classe": teto_classe,
        "cruzada": teto_classe / 2.0,
    }


def modificadores_pericia_raciais(raca_id: str) -> dict[str, list[Modificador]]:
    """Converte ``bonus_pericias`` da raça em modificadores tipados por perícia."""
    raca = obter_raca(raca_id)
    nome = str(raca.get("nome") or raca_id)
    tamanho = str(raca.get("tamanho") or "Médio")
    resultado: dict[str, list[Modificador]] = {}

    for chave, valor in (raca.get("bonus_pericias") or {}).items():
        val_int = int(valor)
        if val_int == 0:
            continue
        regra = _MAPA_BONUS_PERICIA_RACIAL.get(str(chave))
        if regra is not None:
            pericia_alvo, tipo, condicao = regra
            fonte = f"Tamanho ({tamanho})" if tipo == "tamanho" else f"Raça: {nome}"
        else:
            pericia_alvo = str(chave)
            tipo = "racial"
            condicao = None
            fonte = f"Raça: {nome}"

        resultado.setdefault(pericia_alvo, []).append(
            Modificador(valor=val_int, tipo=tipo, fonte=fonte, condicao=condicao)
        )
    return resultado


def calcular_sinergias_pericias(
    graduacoes: dict[str, Any] | None,
) -> tuple[dict[str, list[Modificador]], list[dict[str, Any]]]:
    """Calcula bônus de sinergia (+2 com 5+ graduações efetivas) para perícias e habilidades de classe."""
    grads = {str(k).strip().lower(): float(v or 0) for k, v in (graduacoes or {}).items()}
    catalogo = mapa_pericias()
    regras_sin = (carregar_pericias().get("regras_gerais") or {}).get("sinergias") or []

    mods_pericias: dict[str, list[Modificador]] = {}
    sinergias_habilidades: list[dict[str, Any]] = []

    for regra in regras_sin:
        origem = str(regra.get("pericia_origem") or "").strip().lower()
        destino = str(regra.get("pericia_destino") or "").strip().lower()
        tipo_dest = str(regra.get("tipo_destino") or "pericia").strip().lower()
        min_grad = int(regra.get("graduacoes_minimas") or 5)
        bonus = int(regra.get("bonus") or 2)
        condicao = regra.get("condicao")

        if int(grads.get(origem, 0)) < min_grad:
            continue

        nome_orig = (catalogo.get(origem) or {}).get("nome") or origem
        fonte = f"Sinergia: {nome_orig} ({min_grad}+ grad.)"
        if tipo_dest == "pericia" and destino in catalogo:
            mods_pericias.setdefault(destino, []).append(
                Modificador(valor=bonus, tipo="sinergia", fonte=fonte, condicao=condicao)
            )
        elif tipo_dest == "habilidade_classe":
            sinergias_habilidades.append(
                {
                    "origem": origem,
                    "origem_nome": nome_orig,
                    "destino": destino,
                    "bonus": bonus,
                    "condicao": condicao,
                    "fonte": fonte,
                }
            )

    return mods_pericias, sinergias_habilidades


def modificadores_pericia_classe(
    classe_id: str,
    nivel: int = 1,
) -> dict[str, list[Modificador]]:
    """Retorna bônus fixos de perícias concedidos pela classe (ex.: Senso da Natureza do Druida)."""
    cid = str(classe_id or "").strip().lower()
    mods: dict[str, list[Modificador]] = {}
    if cid == "druida" and int(nivel) >= 1:
        for pid in ("conhecimento_natureza", "sobrevivencia"):
            mods.setdefault(pid, []).append(
                Modificador(valor=2, tipo="sem_tipo", fonte="Classe: Senso da Natureza")
            )
    return mods


def validar_distribuicao_pericias(
    classe_id: str,
    graduacoes: dict[str, int | float],
    pontos_disponiveis: int,
    nivel: int = 1,
) -> dict[str, Any]:
    """Valida custos, tetos e múltiplos de graduação (classe vs. cruzada) de uma ficha."""
    if not isinstance(graduacoes, dict):
        raise TypeError("O parâmetro 'graduacoes' deve ser um dicionário {pericia_id: valor}.")

    de_classe = pericias_de_classe(classe_id)
    tetos = limites_graduacao(nivel)
    orcamento = int(pontos_disponiveis)
    catalogo = mapa_pericias()

    erros: list[str] = []
    detalhes_gastos: dict[str, dict[str, Any]] = {}
    pontos_gastos = 0

    for pid_raw, grad_raw in graduacoes.items():
        pid = str(pid_raw).strip().lower()
        if pid not in catalogo:
            erros.append(f"Perícia desconhecida: {pid_raw!r}.")
            continue

        if isinstance(grad_raw, bool):
            erros.append(f"Graduação inválida para {pid}: {grad_raw!r}.")
            continue

        try:
            grad = float(grad_raw)
        except (TypeError, ValueError):
            erros.append(f"Graduação inválida para {pid}: {grad_raw!r}.")
            continue

        if grad < 0:
            erros.append(f"Graduação negativa não permitida em {pid}: {grad}.")
            continue
        if grad == 0:
            continue

        eh_classe = pid in de_classe
        if pid == "falar_idioma":
            if grad != int(grad):
                erros.append(f"Perícia falar_idioma exige quantidade inteira (recebido {grad}).")
                continue
            custo = int(grad) if eh_classe else int(grad) * 2
        elif eh_classe:
            if grad != int(grad):
                erros.append(f"Perícia de classe {pid} exige graduação inteira (recebido {grad}).")
                continue
            if grad > tetos["classe"]:
                erros.append(
                    f"Perícia de classe {pid} ({grad:g}) excede o teto de {tetos['classe']:g}."
                )
                continue
            custo = int(grad)
        else:
            dobro = grad * 2.0
            if dobro != int(dobro):
                erros.append(
                    f"Perícia cruzada {pid} só aceita incrementos de 0.5 (recebido {grad})."
                )
                continue
            if grad > tetos["cruzada"]:
                erros.append(
                    f"Perícia cruzada {pid} ({grad:g}) excede o teto de {tetos['cruzada']:g}."
                )
                continue
            custo = int(dobro)

        pontos_gastos += custo
        detalhes_gastos[pid] = {
            "graduacao": grad,
            "de_classe": eh_classe,
            "custo_pontos": custo,
        }

    pontos_restantes = orcamento - pontos_gastos
    if pontos_restantes < 0:
        erros.append(
            f"Pontos de perícia excedidos: {pontos_gastos} gastos de {orcamento} disponíveis."
        )

    return {
        "valido": len(erros) == 0,
        "erros": erros,
        "pontos_disponiveis": orcamento,
        "pontos_gastos": pontos_gastos,
        "pontos_restantes": pontos_restantes,
        "detalhes_gastos": detalhes_gastos,
    }


def _extrair_mapa_atributos(atributos_finais: dict[str, Any]) -> dict[str, dict[str, Any]]:
    if not isinstance(atributos_finais, dict):
        raise TypeError("atributos_finais deve ser um dicionário.")
    mapa = atributos_finais.get("atributos") if "atributos" in atributos_finais else atributos_finais
    if not isinstance(mapa, dict):
        raise ValueError("Estrutura inválida de atributos_finais.")
    return mapa


def calcular_pericias_personagem(
    classe_id: str,
    atributos_finais: dict[str, Any],
    graduacoes: dict[str, int | float] | None = None,
    raca_id: str | None = None,
    nivel: int = 1,
    penalidade_armadura: int = 0,
    modificadores_extras: dict[str, list[Modificador | dict[str, Any]]] | None = None,
    pontos_disponiveis: int | None = None,
    deslocamento_efetivo_m: float | None = None,
) -> dict[str, Any]:
    """Calcula todas as 45 perícias do personagem no nível informado (sem sinergias)."""
    niv = int(nivel)
    if niv < 1:
        raise ValueError(f"Nível inválido: {nivel!r}. Deve ser >= 1.")

    mapa_atr = _extrair_mapa_atributos(atributos_finais)
    mod_int = int(mapa_atr["inteligencia"]["modificador"])

    if pontos_disponiveis is None:
        orcamento = calcular_pontos_pericia(
            classe_id, mod_inteligencia=mod_int, raca_id=raca_id, nivel=niv
        )["total"]
    else:
        orcamento = int(pontos_disponiveis)

    grads_norm = {
        str(k).strip().lower(): v for k, v in (graduacoes or {}).items()
    }
    validacao = validar_distribuicao_pericias(
        classe_id=classe_id,
        graduacoes=grads_norm,
        pontos_disponiveis=orcamento,
        nivel=niv,
    )

    pen_armadura = -abs(int(penalidade_armadura))
    de_classe = pericias_de_classe(classe_id)
    mods_raciais = modificadores_pericia_raciais(raca_id) if raca_id else {}
    mods_classe = modificadores_pericia_classe(classe_id, nivel=niv)
    mods_sinergias, sinergias_habilidades = calcular_sinergias_pericias(grads_norm)
    extras = modificadores_extras or {}

    pericias_calculadas: dict[str, dict[str, Any]] = {}
    for pericia in listar_pericias():
        pid = str(pericia["id"])
        grad_bruta = float(grads_norm.get(pid, 0) or 0)
        grad_efetiva = int(grad_bruta)
        eh_classe = pid in de_classe
        atr_chave = pericia.get("atributo_chave")

        if pid == "falar_idioma" or atr_chave is None:
            pericias_calculadas[pid] = {
                "id": pid,
                "nome": pericia["nome"],
                "de_classe": eh_classe,
                "atributo_chave": None,
                "somente_treinado": bool(pericia.get("somente_treinado")),
                "pode_testar": False,
                "graduacao": grad_bruta,
                "graduacao_efetiva": grad_efetiva,
                "idiomas_comprados": grad_efetiva,
                "total": None,
                "calculo": None,
            }
            continue

        somente_treinado = bool(pericia.get("somente_treinado"))
        pode_testar = (not somente_treinado) or (grad_efetiva > 0)
        mod_atr = int(mapa_atr[str(atr_chave)]["modificador"])

        acum = AcumuladorBonus()
        if mod_atr != 0:
            acum.adicionar(mod_atr, tipo="sem_tipo", fonte=f"Atributo ({atr_chave})")

        for mod in mods_raciais.get(pid, ()):
            acum.adicionar_modificador(mod)

        for mod in mods_classe.get(pid, ()):
            acum.adicionar_modificador(mod)

        for mod in mods_sinergias.get(pid, ()):
            acum.adicionar_modificador(mod)

        tipo_pen = str(pericia.get("penalidade_armadura") or "nenhuma").strip().lower()
        if pen_armadura < 0:
            if tipo_pen == "normal":
                acum.adicionar(
                    pen_armadura,
                    tipo="penalidade_armadura",
                    fonte="Armadura/Escudo/Carga",
                )
            elif tipo_pen == "dobro":
                acum.adicionar(
                    pen_armadura * 2,
                    tipo="penalidade_armadura",
                    fonte="Armadura/Escudo/Carga (x2)",
                )

        for mod in extras.get(pid, ()):
            acum.adicionar_modificador(mod)

        if pid == "saltar" and deslocamento_efetivo_m is not None:
            desl = float(deslocamento_efetivo_m)
            if desl > 9.0:
                mod_vel = int((desl - 9.0) // 3.0) * 4
            elif desl < 9.0:
                mod_vel = -int((9.0 - desl) // 3.0) * 6
            else:
                mod_vel = 0
            if mod_vel != 0:
                acum.adicionar(mod_vel, tipo="sem_tipo", fonte=f"Deslocamento ({desl:g} m)")

        calculo = acum.resolver(base=grad_efetiva)
        pericias_calculadas[pid] = {
            "id": pid,
            "nome": pericia["nome"],
            "de_classe": eh_classe,
            "atributo_chave": atr_chave,
            "somente_treinado": somente_treinado,
            "pode_testar": pode_testar,
            "graduacao": grad_bruta,
            "graduacao_efetiva": grad_efetiva,
            "penalidade_armadura_tipo": tipo_pen,
            "total": calculo["total"] if pode_testar else None,
            "calculo": calculo,
        }

    return {
        "classe_id": classe_id,
        "raca_id": raca_id,
        "nivel": niv,
        "penalidade_armadura_aplicada": pen_armadura,
        "validacao": validacao,
        "pericias": pericias_calculadas,
        "sinergias_habilidades_classe": sinergias_habilidades,
    }


def sugerir_distribuicao_pericias(
    classe_id: str,
    pontos_disponiveis: int,
    prioridades: list[str] | tuple[str, ...] | None = None,
    nivel: int = 1,
) -> dict[str, Any]:
    """Distribui automaticamente pontos nas perícias de classe prioritárias."""
    orcamento = int(pontos_disponiveis)
    if orcamento < 0:
        raise ValueError(f"Pontos disponíveis inválidos: {pontos_disponiveis!r}")

    tetos = limites_graduacao(nivel)
    teto_classe = int(tetos["classe"])
    lista_classe = sorted(pericias_de_classe(classe_id))

    ordem: list[str] = []
    if prioridades:
        for item in prioridades:
            pid = str(item).strip().lower()
            if pid in lista_classe and pid not in ordem:
                ordem.append(pid)

    for pid in lista_classe:
        if pid != "falar_idioma" and pid not in ordem:
            ordem.append(pid)

    graduacoes: dict[str, int] = {}
    restante = orcamento
    for pid in ordem:
        if restante <= 0:
            break
        alocar = min(teto_classe, restante)
        if alocar > 0:
            graduacoes[pid] = alocar
            restante -= alocar

    validacao = validar_distribuicao_pericias(
        classe_id=classe_id,
        graduacoes=graduacoes,
        pontos_disponiveis=orcamento,
        nivel=nivel,
    )
    return {
        "graduacoes": graduacoes,
        "validacao": validacao,
    }
