"""Regras oficiais de Multiclasse e Classe-e-Meia de Castles & Crusades (pp. 83–85)."""

from __future__ import annotations

import re
from typing import Any

from motor.motor_cc.combate import (
    coletar_habilidades,
    obter_linha_progressao,
    obter_proximo_ppe,
)
from motor.motor_cc.dados import (
    carregar_multiclasse,
    listar_disposicoes,
    mapa_classes,
    mapa_disposicoes,
    mapa_racas,
)
from motor.motor_cc.equipamentos import converter_pc_em_moedas, obter_ouro_inicial, rolar_ouro_detalhado

MODOS_CLASSE: dict[str, dict[str, Any]] = {
    "simples": {
        "id": "simples",
        "nome": "Classe Única (Padrão)",
        "rotulo_ficha": "Classe Única",
        "descricao": "Personagem tradicional de uma única classe (níveis 1–24).",
    },
    "multiclasse": {
        "id": "multiclasse",
        "nome": "Multiclasse (2 ou 3 classes)",
        "rotulo_ficha": "Multiclasse",
        "descricao": (
            "Combina 2 classes (ou até 3 para Humanos). Exige os atributos principais de todas "
            "as classes combinadas como Primários e usa tabela oficial de DV e XP adicional (pp. 83–84)."
        ),
    },
    "classe_e_meia": {
        "id": "classe_e_meia",
        "nome": "Classe-e-Meia (Principal + Apoio)",
        "rotulo_ficha": "Classe-e-Meia",
        "descricao": (
            "Combina uma Classe Principal com uma Classe de Apoio que evolui à metade do nível. "
            "Exige apenas o atributo principal da classe principal (pp. 84–85)."
        ),
    },
    "classe_e_meia_tardia": {
        "id": "classe_e_meia_tardia",
        "nome": "Classe-e-Meia Tardia (Apoio pós-Nv. 1)",
        "rotulo_ficha": "Classe-e-Meia Tardia",
        "descricao": (
            "Adiciona uma Classe de Apoio após o 1º nível (nível >= 2). O apoio inicia no Nv. 0 ao entrar "
            "e sobe +1 a cada 2 níveis posteriores, preservando o DV/PV anterior e somando +50% do XP da apoio apenas nos níveis pós-entrada."
        ),
    },
}


def eh_modo_classe_e_meia(modo_classe: str) -> bool:
    """Indica se o modo é Classe-e-Meia (padrão ou tardia)."""
    return str(modo_classe or "").strip().lower() in {"classe_e_meia", "classe_e_meia_tardia"}


def calcular_nivel_apoio(
    nivel: int,
    modo_classe: str = "classe_e_meia",
    nivel_entrada_apoio: int | None = None,
) -> int:
    """Retorna o nível da classe de apoio (padrão: ⌊nivel/2⌋; tardia: 0 na entrada e +1 a cada 2 níveis após)."""
    nv = int(nivel)
    if str(modo_classe or "").strip().lower() == "classe_e_meia_tardia":
        entrada = int(nivel_entrada_apoio) if nivel_entrada_apoio is not None else nv
        if nv <= entrada:
            return 0
        return max(0, (nv - entrada + 1) // 2)
    return max(0, nv // 2)


def _eh_disposicao_neutra(disp: str) -> bool:
    return "neutr" in disp.lower()


_DISPOSICOES_PALADINO: frozenset[str] = frozenset({"lei_bem"})
_DISPOSICOES_DRUIDA: frozenset[str] = frozenset(
    {"neutro", "lei_neutro", "neutro_bem", "neutro_mal", "caos_neutro"}
)
_DISPOSICOES_ASSASSINO: frozenset[str] = frozenset(
    {"lei_neutro", "lei_mal", "neutro", "neutro_mal", "caos_neutro", "caos_mal"}
)

_REGRAS_DISPOSICAO_CLASSE: dict[str, tuple[frozenset[str], str]] = {
    "paladino": (_DISPOSICOES_PALADINO, "Lei/Bem"),
    "druida": (_DISPOSICOES_DRUIDA, "disposição Neutra (em pelo menos um eixo)"),
    "assassino": (_DISPOSICOES_ASSASSINO, "disposição não-Boa"),
}


def obter_disposicoes_permitidas_classes(classes_ids: list[str]) -> list[str]:
    """Retorna os IDs de disposição que atendem à interseção de todas as classes combinadas."""
    ordenadas = [d["id"] for d in listar_disposicoes()]
    permitidas = set(ordenadas)
    for cid in classes_ids:
        regra = _REGRAS_DISPOSICAO_CLASSE.get(str(cid or "").strip())
        if regra:
            permitidas &= regra[0]
    return [did for did in ordenadas if did in permitidas]


def avaliar_avisos_disposicao_classes(
    disposicao_id: str,
    classes_objs: list[dict[str, Any]],
) -> list[str]:
    """Gera avisos quando a disposição escolhida viola restrições de alguma classe da combinação."""
    disp_id = str(disposicao_id or "").strip()
    if not disp_id:
        return []
    disposicoes = mapa_disposicoes()
    disp_nome = disposicoes[disp_id]["nome"] if disp_id in disposicoes else disp_id

    avisos: list[str] = []
    for cls in classes_objs:
        cid = str(cls.get("id") or "").strip()
        regra = _REGRAS_DISPOSICAO_CLASSE.get(cid)
        if not regra:
            continue
        permitidas, exigencia = regra
        if disp_id not in permitidas:
            msg = (
                f"Disposição incompatível com {cls['nome']}: a disposição escolhida ({disp_nome}) "
                f"viola a exigência de {exigencia} (sujeito à liberação do GC)."
            )
            if msg not in avisos:
                avisos.append(msg)
    return avisos


def _checar_conflito_disposicoes(classes_objs: list[dict[str, Any]]) -> list[str]:
    """Detecta conflitos formais de disposição entre classes combinadas (aviso não bloqueante, pois o GC pode liberar)."""
    ids = {c["id"] for c in classes_objs}
    avisos: list[str] = []
    # Paladino exige Lei/Bem; Assassino exige qualquer não-Boa; Druida exige Neutra.
    if "paladino" in ids and "assassino" in ids:
        avisos.append(
            "Disposição potencialmente conflitante: Paladino exige Lei/Bem e Assassino exige disposição não-Boa (sujeito à liberação do GC)."
        )
    if "paladino" in ids and "druida" in ids:
        avisos.append(
            "Disposição potencialmente conflitante: Paladino exige Lei/Bem e Druida exige neutralidade (sujeito à liberação do GC)."
        )
    if "druida" in ids:
        outras_restritas = [c["nome"] for c in classes_objs if c["id"] != "druida" and c.get("disposicao") and "qualquer" not in str(c["disposicao"]).lower() and not _eh_disposicao_neutra(str(c["disposicao"]))]
        if outras_restritas and "paladino" not in ids:
            avisos.append(
                f"Verifique a compatibilidade de disposição entre Druida e {', '.join(outras_restritas)} junto ao Guardião do Castelo."
            )
    return avisos


def verificar_incompatibilidade_par_classes(
    cls_a: str,
    cls_b: str,
    raca_id: str | None = None,
    linhagem_meio_elfo: str | None = None,
    modo_classe: str = "multiclasse",
) -> str | None:
    """Retorna mensagem de erro se o par de classes for incompatível pelas regras oficiais de C&C, ou None se válido."""
    a = str(cls_a or "").strip()
    b = str(cls_b or "").strip()
    if a == b:
        return "Não é permitido repetir a mesma classe."

    par = {a, b}
    if par == {"paladino", "trapaceiro"}:
        return "Paladino e Trapaceiro são classes incompatíveis."
    if par == {"paladino", "assassino"}:
        return "Paladino e Assassino são classes incompatíveis (disposição conflitante)."
    if par == {"paladino", "druida"}:
        return "Paladino e Druida são classes incompatíveis (disposição conflitante)."
    if par == {"cavaleiro", "trapaceiro"}:
        return "Cavaleiro e Trapaceiro são classes incompatíveis."
    if par == {"cavaleiro", "assassino"}:
        return "Cavaleiro e Assassino são classes incompatíveis."
    if par == {"barbaro", "cavaleiro"}:
        return "Bárbaro e Cavaleiro são classes incompatíveis."
    if "barbaro" in par and ({"mago", "ilusionista"} & par):
        return "Bárbaro não pode ser combinado com Mago ou Ilusionista."

    if ({"cavaleiro", "paladino"} & par) and ({"mago", "ilusionista", "druida"} & par):
        lin_ef = (linhagem_meio_elfo or "elfica").strip().lower()
        linhagem_elfica_valida = raca_id == "elfo" or (raca_id == "meio_elfo" and lin_ef == "elfica")
        if not linhagem_elfica_valida:
            classes = mapa_classes()
            n_a = classes.get(a, {}).get("nome", a)
            n_b = classes.get(b, {}).get("nome", b)
            return f"{n_a} e {n_b} só podem se combinar se o personagem for Elfo ou Meio-Elfo de linhagem élfica."

    if eh_modo_classe_e_meia(modo_classe) and b == "paladino":
        return "Paladino só pode ser escolhido como Classe Principal em Classe-e-Meia (nunca como Classe de Apoio)."

    return None


def validar_combinacao_classes(
    modo_classe: str,
    classe_id: str,
    raca_id: str,
    classes_secundarias_ids: list[str] | None = None,
    classe_apoio_id: str | None = None,
    linhagem_meio_elfo: str | None = None,
    nivel: int | None = None,
    nivel_entrada_apoio: int | None = None,
) -> dict[str, Any]:
    """Valida e normaliza a combinação de classes conforme as regras oficiais de C&C (pp. 83–85) e Classe-e-Meia Tardia."""
    modo = str(modo_classe or "simples").strip().lower()
    if modo not in MODOS_CLASSE:
        raise ValueError(f"Modo de classe inválido: {modo!r}. Use um de {list(MODOS_CLASSE)}.")

    classes = mapa_classes()
    racas = mapa_racas()
    if raca_id not in racas:
        raise ValueError(f"Raça desconhecida: {raca_id!r}")
    if classe_id not in classes:
        raise ValueError(f"Classe desconhecida: {classe_id!r}")

    raca = racas[raca_id]
    regras = carregar_multiclasse()
    avisos: list[str] = []

    if modo == "simples":
        return {
            "modo_classe": "simples",
            "classes_ids": [classe_id],
            "classe_principal_id": classe_id,
            "classe_apoio_id": None,
            "nivel_entrada_apoio": None,
            "classes_objs": [classes[classe_id]],
            "avisos": avisos,
        }

    if modo == "multiclasse":
        sec_limpas = [str(cid).strip() for cid in (classes_secundarias_ids or []) if str(cid).strip()]
        classes_ids = [classe_id] + sec_limpas

        if len(classes_ids) < 2:
            raise ValueError("O modo Multiclasse exige pelo menos 2 classes combinadas.")
        if len(set(classes_ids)) != len(classes_ids):
            raise ValueError("Não é permitido repetir a mesma classe em Multiclasse.")

        for cid in classes_ids:
            if cid not in classes:
                raise ValueError(f"Classe secundária desconhecida em Multiclasse: {cid!r}")

        limites = regras.get("multiclasse", {}).get("limites_classes", {})
        limite_raca = int(limites.get("humano", 3)) if raca_id == "humano" else int(limites.get("nao_humano", 2))
        if len(classes_ids) > limite_raca:
            raise ValueError(
                f"A raça {raca['nome']} pode combinar no máximo {limite_raca} classes em Multiclasse "
                f"(foram selecionadas {len(classes_ids)})."
            )

        objs = [classes[cid] for cid in classes_ids]
        primarios_distintos: list[str] = []
        for c in objs:
            ap = c["atributo_principal"]
            if ap not in primarios_distintos:
                primarios_distintos.append(ap)
        max_prims = int(raca.get("total_atributos_primarios", 2))
        if len(primarios_distintos) > max_prims:
            raise ValueError(
                f"A combinação exige {len(primarios_distintos)} atributos primários distintos, "
                f"mas {raca['nome']} possui apenas {max_prims}."
            )

        for i in range(len(classes_ids)):
            for j in range(i + 1, len(classes_ids)):
                erro_par = verificar_incompatibilidade_par_classes(
                    classes_ids[i],
                    classes_ids[j],
                    raca_id=raca_id,
                    linhagem_meio_elfo=linhagem_meio_elfo,
                    modo_classe="multiclasse",
                )
                if erro_par:
                    raise ValueError(erro_par)

        avisos.extend(_checar_conflito_disposicoes(objs))
        return {
            "modo_classe": "multiclasse",
            "classes_ids": classes_ids,
            "classe_principal_id": classe_id,
            "classe_apoio_id": None,
            "nivel_entrada_apoio": None,
            "classes_objs": objs,
            "avisos": avisos,
        }

    # modo in {"classe_e_meia", "classe_e_meia_tardia"}
    entrada_resolvida: int | None = None
    if modo == "classe_e_meia_tardia":
        if nivel is not None and int(nivel) < 2:
            raise ValueError(
                "Classe-e-Meia Tardia exige personagem de nível 2 ou superior "
                "(no nível 1 use Classe-e-Meia padrão ou Multiclasse)."
            )
        entrada_resolvida = (
            int(nivel_entrada_apoio)
            if (nivel_entrada_apoio is not None and str(nivel_entrada_apoio).strip() != "")
            else (int(nivel) if nivel is not None else 2)
        )
        if entrada_resolvida < 2:
            raise ValueError(
                f"O nível de entrada da Classe-e-Meia Tardia deve ser >= 2 (recebido: {entrada_resolvida})."
            )
        if nivel is not None and entrada_resolvida > int(nivel):
            raise ValueError(
                f"O nível de entrada da Classe de Apoio ({entrada_resolvida}) não pode ser maior que o nível atual ({nivel})."
            )

    apoio_limpo = str(classe_apoio_id or "").strip()
    if not apoio_limpo:
        raise ValueError(f"O modo {MODOS_CLASSE[modo]['rotulo_ficha']} exige uma Classe de Apoio selecionada.")
    if apoio_limpo not in classes:
        raise ValueError(f"Classe de apoio desconhecida em {MODOS_CLASSE[modo]['rotulo_ficha']}: {apoio_limpo!r}")
    if apoio_limpo == classe_id:
        raise ValueError(f"A Classe de Apoio deve ser diferente da Classe Principal em {MODOS_CLASSE[modo]['rotulo_ficha']}.")

    erro_par = verificar_incompatibilidade_par_classes(
        classe_id,
        apoio_limpo,
        raca_id=raca_id,
        linhagem_meio_elfo=linhagem_meio_elfo,
        modo_classe=modo,
    )
    if erro_par:
        raise ValueError(erro_par)

    objs = [classes[classe_id], classes[apoio_limpo]]
    avisos.extend(_checar_conflito_disposicoes(objs))
    return {
        "modo_classe": modo,
        "classes_ids": [classe_id, apoio_limpo],
        "classe_principal_id": classe_id,
        "classe_apoio_id": apoio_limpo,
        "nivel_entrada_apoio": entrada_resolvida,
        "classes_objs": objs,
        "avisos": avisos,
    }


def _chave_dv(classe: dict[str, Any]) -> str:
    return f"{classe['dado_vida']}/{int(classe.get('pv_apos_nivel_10', 2))}"


def _faces_de_chave_dv(chave: str) -> int:
    m = re.match(r"^d(\d+)/(\d+)$", str(chave).strip(), re.IGNORECASE)
    if not m:
        raise ValueError(f"Chave de Dado de Vida inválida: {chave!r}")
    return int(m.group(1))


def _parse_chave_dv(chave: str) -> tuple[str, int]:
    m = re.match(r"^(d\d+)/(\d+)$", str(chave).strip(), re.IGNORECASE)
    if not m:
        raise ValueError(f"Chave de Dado de Vida combinada inválida: {chave!r}")
    return m.group(1).lower(), int(m.group(2))


def resolver_dado_vida_combinado(modo_classe: str, classes_objs: list[dict[str, Any]]) -> tuple[str, int]:
    """Resolve o Dado de Vida e o PV pós-nível 10 pelas tabelas oficiais de C&C."""
    if not classes_objs:
        raise ValueError("Lista de classes vazia para resolver Dado de Vida.")

    if modo_classe == "simples" or len(classes_objs) == 1:
        c0 = classes_objs[0]
        return str(c0["dado_vida"]).lower(), int(c0.get("pv_apos_nivel_10", 2))

    regras = carregar_multiclasse()
    if eh_modo_classe_e_meia(modo_classe):
        tab = regras["classe_e_meia"]["tabela_dado_vida_principal_apoio"]
        k_princ = _chave_dv(classes_objs[0])
        k_apoio = _chave_dv(classes_objs[1])
        return _parse_chave_dv(tab[k_princ][k_apoio])

    tab = regras["multiclasse"]["tabela_dado_vida"]
    chaves = sorted((_chave_dv(c) for c in classes_objs), key=_faces_de_chave_dv, reverse=True)
    acumulado = tab[chaves[0]][chaves[1]]
    for extra in chaves[2:]:
        acumulado = tab[acumulado][extra]
    return _parse_chave_dv(acumulado)


def _xp_adicional_multiclasse(nivel: int, qtd_classes: int) -> int:
    if nivel <= 1:
        return 0
    tabela = carregar_multiclasse().get("multiclasse", {}).get("xp_adicional_por_nivel", [])
    campo = "tres_classes" if qtd_classes >= 3 else "duas_classes"
    alvo = "13+" if nivel >= 13 else str(nivel)
    for linha in tabela:
        if str(linha.get("nivel")) == alvo:
            return int(linha.get(campo, 0))
    return 0


def _calcular_ppe_no_nivel(
    modo_classe: str,
    classes_objs: list[dict[str, Any]],
    nv: int,
    nivel_entrada_apoio: int | None = None,
) -> int:
    if nv <= 1:
        return 0
    if modo_classe == "simples" or len(classes_objs) == 1:
        return int(obter_linha_progressao(classes_objs[0], nv)["ppe"])
    if modo_classe == "classe_e_meia":
        ppe_p = int(obter_linha_progressao(classes_objs[0], nv)["ppe"])
        ppe_a = int(obter_linha_progressao(classes_objs[1], nv)["ppe"])
        return ppe_p + (ppe_a // 2)
    if modo_classe == "classe_e_meia_tardia":
        entrada = int(nivel_entrada_apoio) if nivel_entrada_apoio is not None else nv
        ppe_p = int(obter_linha_progressao(classes_objs[0], nv)["ppe"])
        if nv <= entrada:
            return ppe_p
        ppe_a = int(obter_linha_progressao(classes_objs[1], nv)["ppe"])
        ppe_a_ent = int(obter_linha_progressao(classes_objs[1], entrada)["ppe"])
        return ppe_p + (max(0, ppe_a - ppe_a_ent) // 2)
    soma = sum(int(obter_linha_progressao(c, nv)["ppe"]) for c in classes_objs)
    return soma + _xp_adicional_multiclasse(nv, len(classes_objs))


def calcular_bpa_e_ppe_combinados(
    modo_classe: str,
    classes_objs: list[dict[str, Any]],
    nivel: int,
    nivel_entrada_apoio: int | None = None,
) -> tuple[int, int, int | None]:
    """Calcula BpA, PPE base do nível atual e PPE do próximo nível para a combinação de classes."""
    if modo_classe == "simples" or len(classes_objs) == 1:
        linha = obter_linha_progressao(classes_objs[0], nivel)
        return int(linha["bpa"]), int(linha["ppe"]), obter_proximo_ppe(classes_objs[0], nivel)

    if eh_modo_classe_e_meia(modo_classe):
        bpa_p = int(obter_linha_progressao(classes_objs[0], nivel)["bpa"])
        nv_apoio = calcular_nivel_apoio(nivel, modo_classe, nivel_entrada_apoio)
        bpa_a = int(obter_linha_progressao(classes_objs[1], nv_apoio)["bpa"]) if nv_apoio >= 1 else 0
        bpa = max(bpa_p, bpa_a)
    else:
        bpa = max(int(obter_linha_progressao(c, nivel)["bpa"]) for c in classes_objs)

    ppe = _calcular_ppe_no_nivel(modo_classe, classes_objs, nivel, nivel_entrada_apoio=nivel_entrada_apoio)
    prox_ppe = (
        None
        if nivel >= 24
        else _calcular_ppe_no_nivel(modo_classe, classes_objs, nivel + 1, nivel_entrada_apoio=nivel_entrada_apoio)
    )
    return bpa, ppe, prox_ppe


def obter_ouro_inicial_combinado(
    modo_classe: str,
    classes_ids: list[str],
    modo: str = "media",
    ouro_manual_po: float | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    """Calcula ouro inicial (em Multiclasse: rola para cada classe, soma e divide por 2 ou 3)."""
    if modo_classe != "multiclasse" or len(classes_ids) <= 1 or ouro_manual_po is not None:
        return obter_ouro_inicial(classes_ids[0], modo=modo, ouro_manual_po=ouro_manual_po, seed=seed)

    individuais = [
        obter_ouro_inicial(
            cid,
            modo=modo,
            ouro_manual_po=None,
            seed=(seed + idx) if seed is not None else None,
        )
        for idx, cid in enumerate(classes_ids)
    ]
    n = len(classes_ids)
    soma_po = sum(float(x["inicial_po"]) for x in individuais)
    media_po = round(soma_po / n, 2)
    exprs = " + ".join(str(x["rolagem_oficial"]) for x in individuais)
    mins = [x["min_po"] for x in individuais if x.get("min_po") is not None]
    maxs = [x["max_po"] for x in individuais if x.get("max_po") is not None]

    return {
        "rolagem_oficial": f"({exprs}) / {n}",
        "min_po": round(sum(mins) / n, 2) if mins else None,
        "max_po": round(sum(maxs) / n, 2) if maxs else None,
        "inicial_po": media_po,
        "inicial_pc": int(round(media_po * 100)),
        "origem": modo,
    }


def rolar_ouro_inicial_combinado(
    modo_classe: str,
    classes_ids: list[str],
    modo: str = "rolar",
    seed: int | None = None,
) -> dict[str, Any]:
    """Rola o ouro inicial com detalhamento de dados para Classe Única, Multiclasse ou Classe-e-Meia."""
    if not classes_ids:
        raise ValueError("Nenhuma classe informada para rolar ouro inicial.")

    classes_map = mapa_classes()
    modo_c = str(modo_classe or "simples").strip().lower()
    if modo_c != "multiclasse" or len(classes_ids) <= 1:
        cid = classes_ids[0]
        res = rolar_ouro_detalhado(cid, modo=modo, seed=seed)
        res["classe_nome"] = classes_map[cid]["nome"] if cid in classes_map else cid
        res["modo_classe"] = modo_c
        res["detalhes_classes"] = [dict(res)]
        return res

    individuais: list[dict[str, Any]] = []
    for idx, cid in enumerate(classes_ids):
        det = rolar_ouro_detalhado(
            cid,
            modo=modo,
            seed=(seed + idx) if seed is not None else None,
        )
        det["classe_nome"] = classes_map[cid]["nome"] if cid in classes_map else cid
        individuais.append(det)

    n = len(individuais)
    soma_po = sum(float(x["inicial_po"]) for x in individuais)
    media_po = round(soma_po / n, 2)
    inicial_pc = int(round(media_po * 100))
    exprs = " + ".join(str(x["rolagem_oficial"]) for x in individuais)
    mins = [x["min_po"] for x in individuais if x.get("min_po") is not None]
    maxs = [x["max_po"] for x in individuais if x.get("max_po") is not None]

    return {
        "classe_id": classes_ids[0],
        "classe_nome": " / ".join(x["classe_nome"] for x in individuais),
        "modo_classe": "multiclasse",
        "rolagem_oficial": f"({exprs}) / {n}",
        "dados": [d for x in individuais for d in x.get("dados", [])],
        "multiplicador": None,
        "min_po": round(sum(mins) / n, 2) if mins else None,
        "max_po": round(sum(maxs) / n, 2) if maxs else None,
        "inicial_po": media_po,
        "inicial_pc": inicial_pc,
        "moedas": converter_pc_em_moedas(inicial_pc),
        "origem": str(modo).strip().lower(),
        "detalhes_classes": individuais,
    }


def filtrar_habilidades_apoio(
    classe_apoio_id: str,
    classe_principal_id: str,
    nivel_apoio: int,
    habilidades_raw: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Filtra as habilidades da classe de apoio conforme tabela oficial de Classe-e-Meia (p. 85)."""
    permitidas: list[dict[str, Any]] = []
    for h in habilidades_raw:
        nome_low = str(h.get("nome") or "").strip().lower()

        if classe_apoio_id == "combatente":
            if "especialização em arma" not in nome_low:
                continue
        elif classe_apoio_id == "explorador":
            if "combate devastador" in nome_low or "inimigo predileto" in nome_low:
                continue
        elif classe_apoio_id == "barbaro":
            if nome_low not in {"senso de combate", "caçador de cervos", "instinto primitivo"}:
                continue
        elif classe_apoio_id == "lutador":
            if nome_low not in {"combate corpo a corpo", "ataque atordoante", "punhos de ferro"}:
                continue
        elif classe_apoio_id == "druida":
            if "forma do totem" in nome_low and classe_principal_id not in {"explorador", "barbaro"}:
                continue
            if "idioma adicional" in nome_low or "druídico" in nome_low:
                continue
        elif classe_apoio_id == "cavaleiro":
            if nome_low != "equitação":
                continue
        elif classe_apoio_id == "bardo":
            if nome_low in {"fascinar", "inspirar grandeza"}:
                continue

        if nivel_apoio <= 0:
            # No nível 0 de apoio, apenas habilidades com teste de atributo são utilizáveis (bônus de nível +0).
            if not h.get("teste"):
                continue
            copia = dict(h)
            copia["nivel"] = 0
            resumo_ant = str(copia.get("resumo") or "").strip()
            nota_nv0 = "(Apoio Nv. 0: bônus de nível +0)"
            copia["resumo"] = f"{resumo_ant} {nota_nv0}".strip() if resumo_ant else nota_nv0
            permitidas.append(copia)
        else:
            permitidas.append(dict(h))

    return permitidas


def coletar_habilidades_combinadas(
    raca: dict[str, Any],
    modo_classe: str,
    classes_objs: list[dict[str, Any]],
    nivel: int,
    linhagem_meio_elfo: str | None = None,
    nivel_entrada_apoio: int | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Coleta habilidades raciais e habilidades de classe combinadas (Simples, Multiclasse ou Classe-e-Meia)."""
    base_raca = coletar_habilidades(
        raca=raca,
        classe=classes_objs[0],
        nivel=nivel,
        linhagem_meio_elfo=linhagem_meio_elfo,
    )
    if modo_classe == "simples" or len(classes_objs) == 1:
        return base_raca

    hab_classe: list[dict[str, Any]] = []
    if modo_classe == "multiclasse":
        for cls in classes_objs:
            parc = coletar_habilidades(
                raca=raca,
                classe=cls,
                nivel=nivel,
                linhagem_meio_elfo=linhagem_meio_elfo,
            )["classe"]
            for h in parc:
                item = dict(h)
                item["classe_origem"] = cls["nome"]
                item["classe_origem_id"] = cls["id"]
                hab_classe.append(item)
        return {"raca": base_raca["raca"], "classe": hab_classe}

    # Classe-e-Meia (padrão ou tardia)
    principal, apoio = classes_objs[0], classes_objs[1]
    parc_princ = coletar_habilidades(
        raca=raca,
        classe=principal,
        nivel=nivel,
        linhagem_meio_elfo=linhagem_meio_elfo,
    )["classe"]
    for h in parc_princ:
        item = dict(h)
        item["classe_origem"] = principal["nome"]
        item["classe_origem_id"] = principal["id"]
        hab_classe.append(item)

    nv_apoio = calcular_nivel_apoio(nivel, modo_classe, nivel_entrada_apoio)
    nv_coleta_apoio = max(1, nv_apoio)
    parc_apoio_bruta = coletar_habilidades(
        raca=raca,
        classe=apoio,
        nivel=nv_coleta_apoio,
        linhagem_meio_elfo=linhagem_meio_elfo,
    )["classe"]
    parc_apoio_filtrada = filtrar_habilidades_apoio(
        classe_apoio_id=apoio["id"],
        classe_principal_id=principal["id"],
        nivel_apoio=nv_apoio,
        habilidades_raw=parc_apoio_bruta,
    )
    for h in parc_apoio_filtrada:
        item = dict(h)
        item["classe_origem"] = f"{apoio['nome']} (Apoio)"
        item["classe_origem_id"] = apoio["id"]
        hab_classe.append(item)

    return {"raca": base_raca["raca"], "classe": hab_classe}


def formatar_nome_classe_combinada(modo_classe: str, classes_objs: list[dict[str, Any]]) -> str:
    """Formata o nome exibido da classe no cabeçalho da ficha."""
    if not classes_objs:
        return ""
    if modo_classe == "simples" or len(classes_objs) == 1:
        return str(classes_objs[0]["nome"])
    if eh_modo_classe_e_meia(modo_classe):
        return f"{classes_objs[0]['nome']} / ½ {classes_objs[1]['nome']}"
    return " / ".join(str(c["nome"]) for c in classes_objs)


def avaliar_avisos_interacao_equipamentos_classes(
    modo_classe: str,
    classes_objs: list[dict[str, Any]],
    armadura: dict[str, Any] | None = None,
    escudo: dict[str, Any] | None = None,
    nivel: int = 1,
    nivel_entrada_apoio: int | None = None,
) -> list[str]:
    """Avalia conflitos e penalidades cruzadas de armadura/escudo com as classes da ficha."""
    from motor.motor_cc.proficiencias import obter_proficiencias_classe_cc

    if not classes_objs:
        return []

    modo = str(modo_classe or "simples").strip().lower()
    classes_ids = [str(c.get("id") or "") for c in classes_objs]
    avisos: list[str] = []

    arm_id = str(armadura.get("id") or "") if isinstance(armadura, dict) else ""
    arm_nome = str(armadura.get("nome") or arm_id) if isinstance(armadura, dict) else ""
    arm_ca = int(armadura.get("ca") or 0) if isinstance(armadura, dict) else 0
    esc_id = str(escudo.get("id") or "") if isinstance(escudo, dict) else ""
    esc_nome = str(escudo.get("nome") or esc_id) if isinstance(escudo, dict) else ""

    # 1. Lutador com armadura ou escudo
    if "lutador" in classes_ids and (armadura or escudo):
        como_apoio_lut = eh_modo_classe_e_meia(modo) and len(classes_ids) >= 2 and classes_ids[1] == "lutador"
        nv_lut = calcular_nivel_apoio(nivel, modo, nivel_entrada_apoio) if como_apoio_lut else int(nivel)
        if nv_lut >= 1:
            avisos.append(
                "Lutador usando armadura ou escudo: perde a CA corporal progressiva, Movimento Rápido e ataques desarmados de Combate Corpo a Corpo."
            )

    # 2. Mago / Ilusionista com armadura ou escudo
    if any(cid in {"mago", "ilusionista"} for cid in classes_ids):
        if armadura and arm_ca > 0:
            if modo == "simples":
                avisos.append(
                    f"Mago/Ilusionista usando armadura ({arm_nome}): qualquer armadura impede o conjurador arcano de lançar feitiços."
                )
            else:
                avisos.append(
                    f"Mago/Ilusionista usando armadura ({arm_nome}): pode conjurar, "
                    f"mas os alvos ganham +{arm_ca} na Jogada de Proteção (bônus de CA base da armadura)."
                )
        if escudo:
            avisos.append(
                f"Mago/Ilusionista usando escudo ({esc_nome}): o uso de escudo impede a conjuração de feitiços arcanos (Mago/Ilusionista)."
            )

    # 3. Classe-e-Meia: escudo deve respeitar a Classe Principal (p. 85)
    if eh_modo_classe_e_meia(modo) and escudo:
        principal = classes_objs[0]
        escudos_princ = set(obter_proficiencias_classe_cc(principal["id"])["escudos"])
        if esc_id not in escudos_princ:
            avisos.append(
                f"Atenção (Classe-e-Meia): a Classe Principal ({principal['nome']}) não permite o uso de {esc_nome}."
            )

    # 4. Druida com armadura ou escudo metálico / não natural
    if "druida" in classes_ids and (armadura or escudo):
        prof_druida = obter_proficiencias_classe_cc("druida")
        arm_invalida = bool(armadura and arm_id not in set(prof_druida["armaduras"]))
        esc_invalido = bool(escudo and esc_id not in set(prof_druida["escudos"]))
        if arm_invalida or esc_invalido:
            partes_dr: list[str] = []
            if arm_invalida:
                partes_dr.append(f"armadura ({arm_nome})")
            if esc_invalido:
                partes_dr.append(f"escudo ({esc_nome})")
            avisos.append(
                f"Druida usando {' e '.join(partes_dr)} metálico/não natural: habilidades e conjuração druídica ficam suspensas enquanto equipado."
            )

    # 5. Trapaceiro / Assassino com armadura ou escudo acima do limite furtivo
    furtivas_presentes = [c for c in classes_objs if c.get("id") in {"trapaceiro", "assassino"}]
    if furtivas_presentes and (armadura or escudo):
        nomes_furt = "/".join(c["nome"] for c in furtivas_presentes)
        prof_furt = obter_proficiencias_classe_cc(furtivas_presentes[0]["id"])
        arm_pesada = bool(armadura and arm_id not in set(prof_furt["armaduras"]))
        esc_pesado = bool(escudo and esc_id not in set(prof_furt["escudos"]))
        if arm_pesada or esc_pesado:
            avisos.append(
                f"{nomes_furt} usando armadura/escudo fora do permitido para furtividade: sofre penalidade de -1 por ponto de CA acima de 12 nas habilidades furtivas (Esconder-se, Mover-se em Silêncio, Escalar, Surrupiar)."
            )

    # 6. Explorador com armadura pesada fora da lista permitida
    if "explorador" in classes_ids and armadura:
        prof_exp = obter_proficiencias_classe_cc("explorador")
        if arm_id not in set(prof_exp["armaduras"]):
            avisos.append(
                f"Explorador usando armadura não permitida ({arm_nome}): perde Combate Devastador e sofre penalidades em Camuflagem e Mover-se em Silêncio."
            )

    return avisos
