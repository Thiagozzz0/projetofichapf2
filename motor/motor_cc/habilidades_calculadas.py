"""Bônus de atributo épicos (Nv. 15/19) e quadros calculados de habilidades-chave de C&C (Nv. 1–24)."""

from __future__ import annotations

from typing import Any

from motor.motor_cc.atributos import NOMES_ATRIBUTOS, calcular_modificador
from motor.motor_cc.dados import mapa_classes
from motor.motor_cc.multiclasse import calcular_nivel_apoio, eh_modo_classe_e_meia


def _escala(nv: int, faixas: tuple[tuple[int, Any], ...], padrao: Any = None) -> Any:
    res = padrao
    for nv_min, val in faixas:
        if nv >= nv_min:
            res = val
    return res


def _fmt_mod(n: int) -> str:
    return f"+{n}" if n > 0 else str(n)


def aplicar_bonus_atributos_epicos(
    attrs: dict[str, dict[str, Any]],
    modo_classe: str,
    classes_ids: list[str],
    nivel: int,
    bonus_atributo_nv19_combatente: str | None = "forca",
    bonus_atributo_nv15: str | None = None,
) -> list[dict[str, Any]]:
    """Aplica melhoria única do Nv. 15 (entre Primários; padrão classe principal) e +1 FOR/DES no Nv. 19 do Combatente."""
    nv = int(nivel)
    if nv < 15 or not classes_ids:
        return []

    classes_map = mapa_classes()
    modo = str(modo_classe or "simples").strip().lower()
    eh_meia = eh_modo_classe_e_meia(modo)

    attr_nv19_raw = str(bonus_atributo_nv19_combatente or "forca").strip().lower()
    if attr_nv19_raw not in {"forca", "destreza"}:
        raise ValueError(
            f"Atributo para Bônus de Atributo Nv. 19 do Combatente inválido: {bonus_atributo_nv19_combatente!r}. Use 'forca' ou 'destreza'."
        )

    aplicados: list[dict[str, Any]] = []

    def _aplicar_uma_vez(chave: str, cid: str, marco_nv: int, attr_id: str) -> None:
        bloco = attrs.get(attr_id)
        if not isinstance(bloco, dict):
            return
        chaves: list[str] = list(bloco.get("bonus_classe_chaves") or [])
        if chave in chaves:
            return

        val_ant = int(bloco["valor"])
        mod_ant = int(bloco["modificador"])
        val_novo = val_ant + 1
        mod_novo = calcular_modificador(val_novo)

        chaves.append(chave)
        bloco["valor"] = val_novo
        bloco["modificador"] = mod_novo
        bloco["bonus_classe_chaves"] = chaves
        bloco["bonus_classe_epico"] = int(bloco.get("bonus_classe_epico") or 0) + 1
        if marco_nv == 15 and cid == "lutador" and attr_id == "constituicao":
            bloco["ajuste_classe_lutador_nv15"] = 1

        aplicados.append(
            {
                "chave": chave,
                "classe_id": cid,
                "classe_nome": classes_map[cid]["nome"] if cid in classes_map else cid,
                "nivel": marco_nv,
                "atributo": attr_id,
                "atributo_nome": NOMES_ATRIBUTOS.get(attr_id, attr_id),
                "valor_anterior": val_ant,
                "valor_novo": val_novo,
                "mod_anterior": mod_ant,
                "mod_novo": mod_novo,
            }
        )

    ja_tem_nv15 = any(
        isinstance(bl, dict)
        and (
            any(str(c).endswith(":nv15") for c in (bl.get("bonus_classe_chaves") or []))
            or bool(bl.get("ajuste_classe_lutador_nv15"))
        )
        for bl in attrs.values()
    )

    if nv >= 15 and not ja_tem_nv15:
        cid_princ = classes_ids[0]
        cls_princ = classes_map.get(cid_princ)
        attr_padrao = str(cls_princ.get("atributo_principal") or "") if cls_princ else ""
        attr_nv15_raw = str(bonus_atributo_nv15 or "").strip().lower()
        if attr_nv15_raw:
            bloco_esc = attrs.get(attr_nv15_raw)
            if not isinstance(bloco_esc, dict):
                raise ValueError(f"Atributo para Melhoria Épica do Nv. 15 inválido: {bonus_atributo_nv15!r}.")
            if not bool(bloco_esc.get("primario")):
                raise ValueError("O bônus épico de atributo do Nv. 15 deve ser alocado em um Atributo Primário do personagem.")
            attr_alvo_nv15 = attr_nv15_raw
        else:
            attr_alvo_nv15 = attr_padrao

        if attr_alvo_nv15:
            _aplicar_uma_vez("epico:nv15", cid_princ, 15, attr_alvo_nv15)

    for idx, cid in enumerate(classes_ids):
        if eh_meia and idx == 1:
            continue
        if cid == "combatente" and nv >= 19:
            _aplicar_uma_vez("combatente:nv19", cid, 19, attr_nv19_raw)

    return aplicados


def _itens_barbaro(nv: int, como_apoio: bool, attrs: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    itens: list[dict[str, str]] = [
        {"nome": "Senso de Combate", "valor": "+2 testes de surpresa; reduz pela metade bônus de ataque pelas costas"},
        {"nome": "Instinto Primitivo", "valor": "+4 em qualquer teste físico (ação imediata)"},
    ]
    if como_apoio:
        return itens
    op_intim = _escala(nv, ((1, 1), (3, 2), (6, 4), (10, 8), (15, 16)), 1)
    itens.append({"nome": "Intimidação", "valor": f"-2 em combate/testes/JP para até {op_intim} oponente(s)"})
    if nv >= 4:
        turb = _escala(nv, ((4, 2), (6, 3), (10, 4)), 2)
        itens.append({"nome": "Turbilhão", "valor": f"Até {turb} alvos de nível ≤ {nv // 2}"})
    if nv >= 6:
        itens.append({"nome": "Vontade Primitiva", "valor": "+12 PV temporários ao ser ferido"})
    if nv >= 13:
        mod_con = max(0, int(attrs["constituicao"]["modificador"]))
        itens.append({"nome": "Tendões de Ferro", "valor": f"Atinge como arma mágica até +{mod_con} (Mod CON)"})
    if nv >= 16:
        rm = _escala(nv, ((16, 2), (19, 3), (22, 4)), 2)
        itens.append({"nome": "Força da Natureza", "valor": f"RM {rm}"})
    return itens


def _itens_bardo(nv: int, como_apoio: bool, attrs: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    ex_b = _escala(nv, ((1, 2), (6, 3), (12, 4), (18, 5)), 2)
    itens: list[dict[str, str]] = [
        {"nome": "Exaltar", "valor": f"+{ex_b} em testes/JP/habilidade ({nv}x/dia, até 18 m)"},
    ]
    if nv >= 13:
        plat = _escala(nv, ((13, 20), (16, 40), (19, 80), (22, 160)), 20)
        itens.append({"nome": "Influenciar Multidão", "valor": f"Plateia até {plat} níveis"})
    if como_apoio:
        return itens
    if nv >= 4:
        fasc = _escala(nv, ((4, 2), (6, 4), (12, 10)), 2)
        itens.append({"nome": "Fascinar", "valor": f"Até {fasc} criaturas (3x/dia, JP CAR)"})
    if nv >= 9:
        insp_al = _escala(nv, ((9, 1), (11, 2), (13, 3), (15, 4), (17, 5), (19, 6), (21, 7), (23, 8)), 1)
        itens.append({"nome": "Inspirar Grandeza", "valor": f"{insp_al} aliado(s): +2 ataque e +2 níveis temp."})
    return itens


def _itens_cavaleiro(nv: int, como_apoio: bool, attrs: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    if como_apoio:
        return []
    mod_car = int(attrs["carisma"]["modificador"])
    aliados = _escala(nv, ((1, 12), (3, 25), (5, 50), (7, 250), (9, 1000), (12, 5000), (16, 20000)), 12)
    itens: list[dict[str, str]] = [
        {"nome": "Inspirar", "valor": f"{_fmt_mod(mod_car)} no ataque para até {aliados:,} aliados".replace(",", ".")},
    ]
    if nv >= 3:
        itens.append({"nome": "Encorajar", "valor": "+1 JP físicas/INT e +2 JP SAB/CAR (9 m)"})
    if nv >= 5:
        desm = _escala(nv, ((5, 25), (7, 100), (9, 250), (12, 1000), (16, 5000)), 25)
        itens.append({"nome": "Desmoralizar", "valor": f"Até {desm:,} oponentes (-4 CAR/JP medo)".replace(",", ".")})
    if nv >= 13:
        man = 2 if nv >= 17 else 1
        itens.append({"nome": "Especialista em Armas", "valor": f"±{man} em manobras para aliados (12 m)"})
    if nv >= 20:
        if nv >= 24:
            itens.append({"nome": "Senhor da Batalha", "valor": f"{_fmt_mod(mod_car * 2)} ataque/dano/moral e +2 CA/+2 moral (massa)"})
        else:
            itens.append({"nome": "Senhor da Batalha", "valor": f"{_fmt_mod(mod_car)} ataque/dano/moral e +1 CA (massa)"})
    return itens


def _itens_clerigo(nv: int, como_apoio: bool, attrs: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    mod_car = int(attrs["carisma"]["modificador"])
    bonus_monolito = 3 if (not como_apoio and nv >= 22) else 0
    destroi_ate = max(0, nv - 5)
    mod_total = mod_car + bonus_monolito
    itens: list[dict[str, str]] = [
        {
            "nome": "Afastar Mortos-Vivos",
            "valor": f"Nv. efetivo {nv} • Afasta 1d12{_fmt_mod(mod_total) if mod_total else ''} • Destrói autom. ≤ {destroi_ate} DV",
        }
    ]
    if not como_apoio and nv >= 22:
        itens.append({"nome": "Monólito Divino", "valor": "Imune a morte; +3 afastar; +2 em testes e JP"})
    return itens


def _itens_combatente(nv: int, como_apoio: bool, attrs: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    if como_apoio:
        return []
    itens: list[dict[str, str]] = []
    if nv >= 4:
        atq_n1 = _escala(nv, ((4, 1), (8, 2), (12, 3), (16, 4), (20, 5), (24, 6)), 1)
        partes_dom = [f"+{atq_n1} vs ≤ N1"]
        if nv >= 24:
            partes_dom.append("+3 vs N2, +2 vs N3, +1 vs N4")
        elif nv >= 20:
            partes_dom.append("+2 vs N2, +1 vs N3")
        elif nv >= 16:
            partes_dom.append("+1 vs N2")
        itens.append({"nome": "Domínio de Combate", "valor": f"Ataques extras: {', '.join(partes_dom)}"})
    if nv >= 10:
        itens.append({"nome": "Ataque Extra", "valor": "+1 ataque adicional/rodada com qualquer arma"})
    if nv >= 13:
        man_txt = ""
        if nv >= 22:
            man_txt = " | Manobras: esquiva +4, desengajar 0, evasão +6, flanquear +3, costas +4"
        elif nv >= 17:
            man_txt = " | Manobras: esquiva +3, desengajar -1, evasão +5, flanquear +2, costas +3"
        itens.append({"nome": "Espaço de Batalha", "valor": f"+1 CA sem arma de 2 mãos{man_txt}"})
    if nv >= 14:
        itens.append({"nome": "Golpe de Escudo", "valor": "Escudo de metal médio (1d4) ou grande (1d6) extra"})
    return itens


def _itens_druida(
    nv: int,
    como_apoio: bool,
    attrs: dict[str, dict[str, Any]],
    classe_principal_id: str,
) -> list[dict[str, str]]:
    itens: list[dict[str, str]] = []
    if nv >= 2:
        res_el = _escala(nv, ((2, 2), (13, 3), (18, 4), (22, 5)), 2)
        itens.append({"nome": "Resistência Elemental", "valor": f"+{res_el} em JP contra elementos"})
    permite_totem = (not como_apoio) or (classe_principal_id in {"explorador", "barbaro"})
    if permite_totem and nv >= 6:
        formas = _escala(nv, ((6, 1), (7, 2), (8, 3)), 1)
        usos = _escala(nv, ((6, 1), (15, 2), (18, 3)), 1)
        grande = " (inclui Grande, cura 5d8)" if nv >= 12 else " (cura 1d4)"
        itens.append({"nome": "Forma do Totem", "valor": f"{formas} forma(s), {usos}x/dia{grande}"})
    return itens


def _itens_explorador(nv: int, como_apoio: bool, attrs: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    itens: list[dict[str, str]] = []
    if not como_apoio:
        itens.append({"nome": "Combate Devastador", "valor": f"+{nv} de dano vs humanoides e gigantes"})
        if nv >= 6:
            bon_in = 3 if nv >= 13 else 2
            extra_20 = "; intimida até 15 (-2)" if nv >= 20 else ""
            itens.append({"nome": "Inimigo Predileto", "valor": f"+{bon_in} CA, ataque e rastrear{extra_20}"})
    proc_arm = _escala(nv, ((1, 2), (13, 3), (18, 4), (24, 6)), 2)
    dano_arm = _escala(nv, ((13, "2d4"), (18, "3d4"), (24, "4d4")), None)
    dano_txt = f"; armadilhas causam {dano_arm}" if dano_arm else ""
    itens.append({"nome": "Armadilhas", "valor": f"+{proc_arm} procurando{dano_txt}"})
    if nv >= 15:
        inst = _escala(nv, ((15, 2), (17, 3), (19, 4), (21, 5), (23, 6)), 2)
        itens.append({"nome": "Instintos de Sobrevivência", "valor": f"+{inst} em testes de SAB contra surpresa"})
    return itens


def _itens_ilusionista(nv: int, como_apoio: bool, attrs: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    sent = _escala(nv, ((1, 1), (4, 2), (7, 3), (10, 4), (13, 5), (16, 6)), 1)
    itens: list[dict[str, str]] = [
        {"nome": "Sentidos Aguçados", "valor": f"+{sent} em JP contra ilusões"},
    ]
    if nv >= 24:
        itens.append({"nome": "Magnum Opus", "valor": f"{nv}% de chance de tornar real (1x/mês)"})
    return itens


def _itens_mago(nv: int, como_apoio: bool, attrs: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    itens: list[dict[str, str]] = []
    if nv >= 17:
        itens.append({"nome": "Contrafeitiço", "valor": "Identifica e tenta neutralizar feitiço lançado contra si"})
    if nv >= 20:
        rec = "nível 0 e 1º círculo" if nv >= 24 else "nível 0"
        itens.append({"nome": "Recordação Perfeita", "valor": f"Recobra 1x/dia feitiço de {rec}"})
    return itens


def _itens_paladino(nv: int, como_apoio: bool, attrs: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    mod_car = int(attrs["carisma"]["modificador"])
    curar_d = _escala(nv, ((1, 1), (6, 2), (12, 3)), 1)
    itens: list[dict[str, str]] = [
        {"nome": "Aura Divina", "valor": "+2 CA e +2 JP contra o Mal"},
        {"nome": "Imposição de Mãos", "valor": f"Cura {nv * 2} PV (1x/dia)"},
        {"nome": "Curar Doenças", "valor": f"{curar_d}x/semana"},
    ]
    if nv >= 3:
        nv_cl = nv - 2
        destroi_ate = max(0, nv_cl - 5)
        itens.append(
            {
                "nome": "Afastar Mortos-Vivos",
                "valor": f"Como Clérigo Nv. {nv_cl} • Afasta 1d12{_fmt_mod(mod_car) if mod_car else ''} • Destrói ≤ {destroi_ate} DV",
            }
        )
    if nv >= 6:
        raio = _escala(nv, ((6, 3), (15, 9), (20, 15)), 3)
        itens.append({"nome": "Aura de Coragem", "valor": f"Imune a medo; aliados em {raio} m ganham +4 JP medo"})
    if nv >= 9:
        usos_dm = _escala(nv, ((9, 1), (15, 2), (20, 3)), 1)
        itens.append({"nome": "Destruir o Mal", "valor": f"{usos_dm}x/dia: {_fmt_mod(mod_car)} ataque e +{nv} dano"})
    if nv >= 13:
        usos_id = _escala(nv, ((13, 1), (17, 2), (22, 3)), 1)
        itens.append({"nome": "Intervenção Divina", "valor": f"{usos_id}x/semana"})
    return itens


def _itens_trapaceiro(nv: int, como_apoio: bool, attrs: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    atq_c, mult_c = _escala(nv, ((1, (4, 2)), (5, (4, 3)), (9, (4, 4)), (14, (6, 5)), (20, (7, 6))), (4, 2))
    itens: list[dict[str, str]] = [
        {"nome": "Ataque pelas Costas", "valor": f"+{atq_c} ataque e dano ×{mult_c}"},
    ]
    if nv >= 4:
        atq_f, dano_f = _escala(nv, ((4, (2, 4)), (13, (3, 6)), (18, (4, 7)), (23, (5, 9))), (2, 4))
        itens.append({"nome": "Ataque Furtivo", "valor": f"+{atq_f} ataque e +{dano_f} dano (≤ 9 m)"})
    if nv >= 14:
        sex = _escala(nv, ((14, 1), (18, 2), (22, 3)), 1)
        itens.append({"nome": "Sexto Sentido", "valor": f"+{sex} SAB contra surpresa"})
    if nv >= 18:
        ini = 2 if nv >= 24 else 1
        extra = " (+ação extra 11+)" if nv >= 24 else ""
        itens.append({"nome": "Reação Rápida", "valor": f"+{ini} iniciativa{extra}"})
    if nv >= 20:
        itens.append({"nome": "Manobra Evasiva", "valor": "+4 CA em combate corpo a corpo"})
    return itens


def _itens_assassino(nv: int, como_apoio: bool, attrs: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    atq_f, dano_f = _escala(nv, ((1, (2, 4)), (13, (3, 6)), (19, (4, 7)), (23, (5, 9))), (2, 4))
    nd_mortal = "+2 ND (Marca do Carrasco)" if nv >= 15 else "JP CON"
    itens: list[dict[str, str]] = [
        {"nome": "Ataque Furtivo", "valor": f"+{atq_f} ataque e +{dano_f} dano (≤ 9 m)"},
        {"nome": "Ataque Mortal", "valor": f"Estuda 3 rodadas; morte instantânea ({nd_mortal})"},
    ]
    if nv >= 3:
        itens.append({"nome": "Venenos", "valor": "+1 JP contra venenos"})
    if nv >= 13:
        surp = _escala(nv, ((13, 1), (18, 2), (23, 3)), 1)
        itens.append({"nome": "Surpresa", "valor": f"Oponentes sofrem -{surp} em SAB contra surpresa"})
    if nv >= 18:
        ini = 2 if nv >= 24 else 1
        extra = " (+ação extra 11+)" if nv >= 24 else ""
        itens.append({"nome": "Reação Rápida", "valor": f"+{ini} iniciativa{extra}"})
    if nv >= 20:
        morte_lenta = "1d6/rod. (até 4x) + cura reduzida à metade" if nv >= 24 else "1d6/rod. (até 4 golpes)"
        itens.append({"nome": "Morte Lenta", "valor": morte_lenta})
    return itens


_CALCULADORES_CLASSE = {
    "barbaro": _itens_barbaro,
    "bardo": _itens_bardo,
    "cavaleiro": _itens_cavaleiro,
    "clerigo": _itens_clerigo,
    "combatente": _itens_combatente,
    "explorador": _itens_explorador,
    "ilusionista": _itens_ilusionista,
    "mago": _itens_mago,
    "paladino": _itens_paladino,
    "trapaceiro": _itens_trapaceiro,
    "assassino": _itens_assassino,
}


def calcular_quadros_habilidades_classes(
    modo_classe: str,
    classes_ids: list[str],
    nivel: int,
    attrs: dict[str, dict[str, Any]],
    nivel_entrada_apoio: int | None = None,
) -> list[dict[str, Any]]:
    """Gera os quadros numéricos prontos para o nível atual de cada classe da ficha (exceto Lutador, já detalhado em combate.lutador)."""
    if not classes_ids:
        return []

    classes_map = mapa_classes()
    modo = str(modo_classe or "simples").strip().lower()
    eh_meia = eh_modo_classe_e_meia(modo)
    principal_id = classes_ids[0]
    quadros: list[dict[str, Any]] = []

    for idx, cid in enumerate(classes_ids):
        if cid == "lutador" or cid not in classes_map:
            continue
        como_apoio = eh_meia and idx == 1
        nv_ef = calcular_nivel_apoio(nivel, modo, nivel_entrada_apoio) if como_apoio else int(nivel)
        if nv_ef <= 0:
            continue

        if cid == "druida":
            itens = _itens_druida(nv_ef, como_apoio, attrs, principal_id)
        else:
            fn = _CALCULADORES_CLASSE.get(cid)
            itens = fn(nv_ef, como_apoio, attrs) if fn else []

        if not itens:
            continue

        cls_nome = classes_map[cid]["nome"]
        rotulo = f"{cls_nome} (Apoio Nv. {nv_ef})" if como_apoio else f"{cls_nome} (Nv. {nv_ef})"
        resumo = " | ".join(f"{it['nome']}: {it['valor']}" for it in itens)
        quadros.append(
            {
                "classe_id": cid,
                "classe_nome": cls_nome,
                "rotulo": rotulo,
                "nivel_efetivo": nv_ef,
                "como_apoio": como_apoio,
                "itens": itens,
                "resumo": resumo,
            }
        )

    return quadros
