"""Validação de pré-requisitos, modificadores e sugestão procedural de talentos (D&D 3.5)."""

from __future__ import annotations

from typing import Any

from .bonus import Modificador
from .classes import obter_classe
from .dados import listar_talentos, mapa_talentos
from .racas import obter_raca

_PRIORIDADES_TALENTOS_POR_CLASSE: dict[str, tuple[str, ...]] = {
    "barbaro": ("ataque_poderoso", "trespassar", "vitalidade", "iniciativa_aprimorada", "fortitude_maior"),
    "bardo": ("iniciativa_aprimorada", "esquiva", "negociador", "persuasivo", "prontidao", "tiro_certeiro"),
    "clerigo": ("vitalidade", "magia_em_combate", "expulsao_adicional", "fortitude_maior", "iniciativa_aprimorada"),
    "druida": ("foco_em_magia", "magia_em_combate", "vitalidade", "fortitude_maior", "prontidao"),
    "feiticeiro": ("iniciativa_aprimorada", "magia_em_combate", "vitalidade", "esquiva", "prontidao"),
    "guerreiro": (
        "ataque_poderoso",
        "trespassar",
        "iniciativa_aprimorada",
        "esquiva",
        "mobilidade",
        "tiro_certeiro",
        "vitalidade",
    ),
    "ladino": ("iniciativa_aprimorada", "esquiva", "dedos_lepidos", "acrobatico", "furtivo", "tiro_certeiro"),
    "mago": ("iniciativa_aprimorada", "magia_em_combate", "foco_em_magia", "vitalidade", "prontidao"),
    "monge": ("esquiva", "iniciativa_aprimorada", "reflexos_rapidos", "vitalidade", "prontidao"),
    "paladino": ("ataque_poderoso", "trespassar", "vitalidade", "iniciativa_aprimorada", "fortitude_maior"),
    "ranger": ("tiro_certeiro", "tiro_preciso", "iniciativa_aprimorada", "esquiva", "prontidao", "vitalidade"),
}

_FALLBACK_GERAL_NV1 = (
    "iniciativa_aprimorada",
    "vitalidade",
    "prontidao",
    "fortitude_maior",
    "reflexos_rapidos",
    "vontade_de_ferro",
    "esquiva",
    "atletico",
    "acrobatico",
    "agil",
)


def obter_talento(talento_id: str) -> dict[str, Any]:
    """Retorna os dados brutos de um talento ou lança ValueError se desconhecido."""
    chave = str(talento_id or "").strip().lower()
    talentos = mapa_talentos()
    if chave not in talentos:
        raise ValueError(f"Talento desconhecido: {talento_id!r}")
    return talentos[chave]


def slots_talentos_nivel_1(
    classe_id: str,
    raca_id: str | None = None,
    nivel: int = 1,
) -> dict[str, Any]:
    """Retorna os slots de talentos (gerais, raciais, automáticos e bônus de classe)."""
    niv = int(nivel)
    if niv < 1:
        raise ValueError(f"Nível inválido: {nivel!r}. Deve ser >= 1.")

    classe = obter_classe(classe_id)
    cid = str(classe["id"])

    raciais = 0
    if raca_id:
        raca = obter_raca(raca_id)
        raciais = int(raca.get("talento_adicional_nivel_1") or 0)

    gerais = 1 + (niv // 3)
    automaticos_por_classe = {
        "mago": ["escrever_pergaminho"],
        "ranger": ["rastrear"],
        "monge": ["ataque_desarmado_aprimorado"],
    }
    bonus_por_classe: dict[str, list[dict[str, Any]]] = {
        "guerreiro": [
            {
                "origem": "guerreiro",
                "filtro": "talento_adicional_guerreiro",
                "opcoes_permitidas": None,
                "ignora_pre_requisitos": False,
            }
        ],
        "monge": [
            {
                "origem": "monge",
                "filtro": None,
                "opcoes_permitidas": ["agarrar_aprimorado", "ataque_atordoante"],
                "ignora_pre_requisitos": True,
            }
        ],
    }

    automaticos = list(automaticos_por_classe.get(cid, []))
    bonus_classe = [dict(b) for b in bonus_por_classe.get(cid, [])]
    return {
        "classe_id": cid,
        "raca_id": raca_id,
        "nivel": niv,
        "gerais": gerais,
        "raciais": raciais,
        "total_gerais_escolhiveis": gerais + raciais,
        "automaticos_classe": automaticos,
        "bonus_classe": bonus_classe,
    }


def _extrair_valores_atributos(atributos_finais: dict[str, Any]) -> dict[str, int]:
    """Extrai ``{atributo: valor_total}`` a partir do retorno de atributos."""
    if not isinstance(atributos_finais, dict):
        raise TypeError("atributos_finais deve ser um dicionário.")
    mapa = atributos_finais.get("atributos") if "atributos" in atributos_finais else atributos_finais
    if not isinstance(mapa, dict):
        raise ValueError("Estrutura inválida de atributos_finais.")

    valores: dict[str, int] = {}
    for atr, entrada in mapa.items():
        if isinstance(entrada, dict) and "total" in entrada:
            valores[str(atr)] = int(entrada["total"])
        else:
            valores[str(atr)] = int(entrada)
    return valores


def _habilidades_inferidas(
    classe_id: str | None,
    nivel_classe: int,
    habilidades_classe: list[str] | tuple[str, ...] | set[str] | None,
) -> set[str]:
    habs = {str(h).strip().lower() for h in (habilidades_classe or ()) if str(h).strip()}
    if classe_id:
        cid = str(classe_id).strip().lower()
        if cid == "clerigo":
            habs.add("expulsar")
        if cid == "druida" and nivel_classe >= 5:
            habs.add("forma_selvagem")
    return habs


def verificar_pre_requisitos_talento(
    talento_id: str,
    atributos_finais: dict[str, Any],
    bba: int = 0,
    nivel_personagem: int = 1,
    classe_id: str | None = None,
    nivel_classe: int = 1,
    nivel_conjurador: int = 0,
    graduacoes_pericias: dict[str, int | float] | None = None,
    talentos_possuidos: list[str] | tuple[str, ...] | set[str] | None = None,
    habilidades_classe: list[str] | tuple[str, ...] | set[str] | None = None,
    ignora_pre_requisitos: bool = False,
) -> dict[str, Any]:
    """Verifica todos os pré-requisitos declarativos do talento em ``talentos.json``."""
    talento = obter_talento(talento_id)
    if ignora_pre_requisitos:
        return {
            "talento_id": talento["id"],
            "nome": talento["nome"],
            "elegivel": True,
            "motivos": [],
        }

    valores_atr = _extrair_valores_atributos(atributos_finais)
    possuidos = {str(t).strip().lower() for t in (talentos_possuidos or ()) if str(t).strip()}
    grads = {str(k).strip().lower(): float(v or 0) for k, v in (graduacoes_pericias or {}).items()}
    habs = _habilidades_inferidas(classe_id, int(nivel_classe), habilidades_classe)
    cid = str(classe_id).strip().lower() if classe_id else None

    pr = talento.get("pre_requisitos") or {}
    motivos: list[str] = []

    for atr, minimo in (pr.get("atributos_min") or {}).items():
        val = valores_atr.get(str(atr), 0)
        if val < int(minimo):
            motivos.append(f"Requer {atr} >= {int(minimo)} (atual {val}).")

    bba_min = pr.get("bba_min")
    if bba_min is not None and int(bba) < int(bba_min):
        motivos.append(f"Requer BBA >= +{int(bba_min)} (atual +{int(bba)}).")

    niv_pj_min = pr.get("nivel_personagem_min")
    if niv_pj_min is not None and int(nivel_personagem) < int(niv_pj_min):
        motivos.append(f"Requer nível de personagem >= {int(niv_pj_min)} (atual {int(nivel_personagem)}).")

    for cls_req, niv_min in (pr.get("nivel_classe_min") or {}).items():
        niv_atual = int(nivel_classe) if cid == str(cls_req).strip().lower() else 0
        if niv_atual < int(niv_min):
            motivos.append(f"Requer {cls_req} nível >= {int(niv_min)} (atual {niv_atual}).")

    niv_conj_min = pr.get("nivel_conjurador_min")
    if niv_conj_min is not None and int(nivel_conjurador) < int(niv_conj_min):
        motivos.append(
            f"Requer nível de conjurador >= {int(niv_conj_min)} (atual {int(nivel_conjurador)})."
        )

    for pid, grad_min in (pr.get("pericias_req") or {}).items():
        grad_atual = grads.get(str(pid).strip().lower(), 0.0)
        if grad_atual < float(grad_min):
            motivos.append(f"Requer {pid} {int(grad_min)} graduações (atual {grad_atual:g}).")

    for tal_req in pr.get("talentos_req") or []:
        tid_req = str(tal_req).strip().lower()
        if tid_req not in possuidos:
            motivos.append(f"Requer talento prévio '{tid_req}'.")

    for outro in pr.get("outros_req") or []:
        texto = str(outro).strip()
        if texto == "Habilidade Forma Selvagem" and "forma_selvagem" not in habs:
            motivos.append("Requer habilidade de classe Forma Selvagem.")
        elif texto == "Habilidade de expulsar ou fascinar criaturas" and "expulsar" not in habs:
            motivos.append("Requer habilidade de expulsar ou fascinar mortos-vivos.")
        elif texto == "Foco em Magia (Conjuração)" and "foco_em_magia" not in possuidos:
            motivos.append("Requer Foco em Magia (Conjuração).")
        elif texto == "Foco em Magia na escola escolhida" and "foco_em_magia" not in possuidos:
            motivos.append("Requer Foco em Magia na escola escolhida.")

    return {
        "talento_id": talento["id"],
        "nome": talento["nome"],
        "elegivel": len(motivos) == 0,
        "motivos": motivos,
    }


def listar_talentos_elegiveis(
    atributos_finais: dict[str, Any],
    bba: int = 0,
    nivel_personagem: int = 1,
    classe_id: str | None = None,
    nivel_classe: int = 1,
    nivel_conjurador: int = 0,
    graduacoes_pericias: dict[str, int | float] | None = None,
    talentos_possuidos: list[str] | tuple[str, ...] | set[str] | None = None,
    habilidades_classe: list[str] | tuple[str, ...] | set[str] | None = None,
    apenas_guerreiro: bool = False,
    apenas_mago: bool = False,
    opcoes_permitidas: list[str] | tuple[str, ...] | set[str] | None = None,
    ignora_pre_requisitos: bool = False,
) -> list[dict[str, Any]]:
    """Lista os talentos do catálogo elegíveis para os critérios informados."""
    possuidos = {str(t).strip().lower() for t in (talentos_possuidos or ()) if str(t).strip()}
    permitidas = (
        {str(op).strip().lower() for op in opcoes_permitidas}
        if opcoes_permitidas is not None
        else None
    )

    elegiveis: list[dict[str, Any]] = []
    for talento in listar_talentos():
        tid = str(talento["id"])
        if apenas_guerreiro and not talento.get("talento_adicional_guerreiro"):
            continue
        if apenas_mago and not talento.get("talento_adicional_mago"):
            continue
        if permitidas is not None and tid not in permitidas:
            continue
        if tid in possuidos and not talento.get("multiplas_escolhas"):
            continue

        checagem = verificar_pre_requisitos_talento(
            tid,
            atributos_finais=atributos_finais,
            bba=bba,
            nivel_personagem=nivel_personagem,
            classe_id=classe_id,
            nivel_classe=nivel_classe,
            nivel_conjurador=nivel_conjurador,
            graduacoes_pericias=graduacoes_pericias,
            talentos_possuidos=possuidos,
            habilidades_classe=habilidades_classe,
            ignora_pre_requisitos=ignora_pre_requisitos,
        )
        if checagem["elegivel"]:
            elegiveis.append(talento)
    return elegiveis


def modificadores_de_talentos(talentos_ids: list[str] | tuple[str, ...]) -> dict[str, Any]:
    """Extrai os modificadores tipados concedidos pelos talentos escolhidos."""
    pericias: dict[str, list[Modificador]] = {}
    resistencias: dict[str, list[Modificador]] = {"fortitude": [], "reflexos": [], "vontade": []}
    pv: list[Modificador] = []
    iniciativa: list[Modificador] = []
    ca: list[Modificador] = []
    agarrar: list[Modificador] = []

    for tid_raw in talentos_ids:
        talento = obter_talento(tid_raw)
        tid = str(talento["id"])
        nome = str(talento["nome"])
        fonte = f"Talento: {nome}"

        for pid, val in (talento.get("bonus_pericias") or {}).items():
            pericias.setdefault(str(pid), []).append(
                Modificador(valor=int(val), tipo="sem_tipo", fonte=fonte)
            )

        if tid == "fortitude_maior":
            resistencias["fortitude"].append(Modificador(2, tipo="sem_tipo", fonte=fonte))
        elif tid == "reflexos_rapidos":
            resistencias["reflexos"].append(Modificador(2, tipo="sem_tipo", fonte=fonte))
        elif tid == "vontade_de_ferro":
            resistencias["vontade"].append(Modificador(2, tipo="sem_tipo", fonte=fonte))
        elif tid == "iniciativa_aprimorada":
            iniciativa.append(Modificador(4, tipo="sem_tipo", fonte=fonte))
        elif tid == "vitalidade":
            pv.append(Modificador(3, tipo="sem_tipo", fonte=fonte))
        elif tid == "esquiva":
            ca.append(Modificador(1, tipo="esquiva", fonte=fonte, condicao="contra 1 alvo designado"))
        elif tid == "agarrar_aprimorado":
            agarrar.append(Modificador(4, tipo="sem_tipo", fonte=fonte))

    return {
        "pericias": pericias,
        "resistencias": resistencias,
        "pv": pv,
        "iniciativa": iniciativa,
        "ca": ca,
        "agarrar": agarrar,
    }


def _validar_um_talento(
    talento_id: str,
    possuidos: list[str],
    erros: list[str],
    atributos_finais: dict[str, Any],
    bba: int,
    nivel: int,
    classe_id: str,
    nivel_conjurador: int,
    graduacoes_pericias: dict[str, int | float] | None,
    ignora_pre_requisitos: bool = False,
) -> bool:
    try:
        talento = obter_talento(talento_id)
    except ValueError as exc:
        erros.append(str(exc))
        return False

    tid = str(talento["id"])
    if tid in possuidos and not talento.get("multiplas_escolhas"):
        erros.append(f"Talento '{tid}' não pode ser escolhido mais de uma vez.")
        return False

    checagem = verificar_pre_requisitos_talento(
        tid,
        atributos_finais=atributos_finais,
        bba=bba,
        nivel_personagem=nivel,
        classe_id=classe_id,
        nivel_classe=nivel,
        nivel_conjurador=nivel_conjurador,
        graduacoes_pericias=graduacoes_pericias,
        talentos_possuidos=possuidos,
        ignora_pre_requisitos=ignora_pre_requisitos,
    )
    if not checagem["elegivel"]:
        erros.append(f"Pré-requisitos não atendidos para '{tid}': {'; '.join(checagem['motivos'])}")
        return False

    possuidos.append(tid)
    return True


def validar_selecao_talentos(
    classe_id: str,
    atributos_finais: dict[str, Any],
    bba: int,
    talentos_escolhidos: list[str] | tuple[str, ...],
    raca_id: str | None = None,
    nivel: int = 1,
    nivel_conjurador: int = 0,
    graduacoes_pericias: dict[str, int | float] | None = None,
    talento_bonus_classe: str | None = None,
) -> dict[str, Any]:
    """Valida todos os slots e pré-requisitos de talentos para o personagem."""
    slots = slots_talentos_nivel_1(classe_id, raca_id=raca_id, nivel=nivel)
    erros: list[str] = []
    possuidos = list(slots["automaticos_classe"])

    bonus_slots = slots["bonus_classe"]
    if bonus_slots:
        regra_bonus = bonus_slots[0]
        if not talento_bonus_classe:
            erros.append(f"Classe '{slots['classe_id']}' exige seleção do talento bônus de classe.")
        else:
            try:
                tal_bonus = obter_talento(talento_bonus_classe)
                tid_b = str(tal_bonus["id"])
                opcoes = regra_bonus.get("opcoes_permitidas")
                filtro = regra_bonus.get("filtro")
                if opcoes is not None and tid_b not in opcoes:
                    erros.append(
                        f"Talento bônus '{tid_b}' inválido para {slots['classe_id']}; opções: {opcoes}."
                    )
                elif filtro and not tal_bonus.get(filtro):
                    erros.append(
                        f"Talento '{tid_b}' não pertence à lista de talentos adicionais de {slots['classe_id']}."
                    )
                else:
                    _validar_um_talento(
                        tid_b,
                        possuidos=possuidos,
                        erros=erros,
                        atributos_finais=atributos_finais,
                        bba=bba,
                        nivel=nivel,
                        classe_id=slots["classe_id"],
                        nivel_conjurador=nivel_conjurador,
                        graduacoes_pericias=graduacoes_pericias,
                        ignora_pre_requisitos=bool(regra_bonus.get("ignora_pre_requisitos")),
                    )
            except ValueError as exc:
                erros.append(str(exc))
    elif talento_bonus_classe:
        erros.append(f"Classe '{slots['classe_id']}' não possui talento bônus de classe para seleção.")

    escolhidos_lista = list(talentos_escolhidos)
    esperado = int(slots["total_gerais_escolhiveis"])
    if len(escolhidos_lista) != esperado:
        erros.append(
            f"Quantidade inválida de talentos gerais escolhidos: {len(escolhidos_lista)} (esperado {esperado})."
        )

    for tid_raw in escolhidos_lista:
        _validar_um_talento(
            tid_raw,
            possuidos=possuidos,
            erros=erros,
            atributos_finais=atributos_finais,
            bba=bba,
            nivel=nivel,
            classe_id=slots["classe_id"],
            nivel_conjurador=nivel_conjurador,
            graduacoes_pericias=graduacoes_pericias,
            ignora_pre_requisitos=False,
        )

    mods = modificadores_de_talentos(possuidos) if not erros else modificadores_de_talentos([])
    return {
        "valido": len(erros) == 0,
        "erros": erros,
        "slots": slots,
        "talentos_finais": possuidos,
        "modificadores": mods,
    }


def sugerir_talentos_nivel_1(
    classe_id: str,
    atributos_finais: dict[str, Any],
    bba: int,
    raca_id: str | None = None,
    nivel_conjurador: int = 0,
    graduacoes_pericias: dict[str, int | float] | None = None,
) -> dict[str, Any]:
    """Sugere uma combinação válida de talentos para o 1º nível coerente com a classe."""
    slots = slots_talentos_nivel_1(classe_id, raca_id=raca_id, nivel=1)
    cid = slots["classe_id"]
    possuidos = list(slots["automaticos_classe"])
    prioridades = list(_PRIORIDADES_TALENTOS_POR_CLASSE.get(cid, ())) + list(_FALLBACK_GERAL_NV1)

    talento_bonus: str | None = None
    if slots["bonus_classe"]:
        regra_bonus = slots["bonus_classe"][0]
        elegiveis_bonus = listar_talentos_elegiveis(
            atributos_finais=atributos_finais,
            bba=bba,
            nivel_personagem=1,
            classe_id=cid,
            nivel_classe=1,
            nivel_conjurador=nivel_conjurador,
            graduacoes_pericias=graduacoes_pericias,
            talentos_possuidos=possuidos,
            apenas_guerreiro=(regra_bonus.get("filtro") == "talento_adicional_guerreiro"),
            opcoes_permitidas=regra_bonus.get("opcoes_permitidas"),
            ignora_pre_requisitos=bool(regra_bonus.get("ignora_pre_requisitos")),
        )
        elegiveis_ids = {str(t["id"]) for t in elegiveis_bonus}
        for cand in prioridades:
            if cand in elegiveis_ids:
                talento_bonus = cand
                break
        if talento_bonus is None and elegiveis_bonus:
            talento_bonus = str(elegiveis_bonus[0]["id"])
        if talento_bonus is not None:
            possuidos.append(talento_bonus)

    escolhidos: list[str] = []
    qtd_necessaria = int(slots["total_gerais_escolhiveis"])
    for _ in range(qtd_necessaria):
        elegiveis = listar_talentos_elegiveis(
            atributos_finais=atributos_finais,
            bba=bba,
            nivel_personagem=1,
            classe_id=cid,
            nivel_classe=1,
            nivel_conjurador=nivel_conjurador,
            graduacoes_pericias=graduacoes_pericias,
            talentos_possuidos=possuidos,
        )
        elegiveis_ids = {str(t["id"]) for t in elegiveis}
        escolhido: str | None = None
        for cand in prioridades:
            if cand in elegiveis_ids:
                escolhido = cand
                break
        if escolhido is None and elegiveis:
            escolhido = str(elegiveis[0]["id"])
        if escolhido is not None:
            escolhidos.append(escolhido)
            possuidos.append(escolhido)

    validacao = validar_selecao_talentos(
        classe_id=cid,
        atributos_finais=atributos_finais,
        bba=bba,
        talentos_escolhidos=escolhidos,
        raca_id=raca_id,
        nivel=1,
        nivel_conjurador=nivel_conjurador,
        graduacoes_pericias=graduacoes_pericias,
        talento_bonus_classe=talento_bonus,
    )
    return {
        "talento_bonus_classe": talento_bonus,
        "talentos_escolhidos": escolhidos,
        **validacao,
    }
