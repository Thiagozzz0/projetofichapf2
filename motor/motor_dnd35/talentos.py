"""Validação de pré-requisitos, modificadores e sugestão procedural de talentos (D&D 3.5)."""

from __future__ import annotations

import unicodedata
from typing import Any

from .bonus import Modificador
from .classes import calcular_nivel_conjurador, obter_classe
from .dados import listar_talentos, mapa_pericias, mapa_talentos
from .equipamentos import mapa_armas
from .racas import obter_raca

_CONDICOES_BONUS_PERICIAS_TALENTO: dict[tuple[str, str], str] = {
    ("magias_em_combate", "concentracao"): "ao conjurar na defensiva ou agarrado",
}

_PRIORIDADES_TALENTOS_POR_CLASSE: dict[str, tuple[str, ...]] = {
    "barbaro": ("ataque_poderoso", "trespassar", "foco_em_arma", "vitalidade", "iniciativa_aprimorada", "fortitude_maior"),
    "bardo": ("iniciativa_aprimorada", "esquiva", "negociador", "persuasivo", "prontidao", "tiro_certeiro"),
    "clerigo": ("vitalidade", "magias_em_combate", "expulsao_adicional", "fortitude_maior", "iniciativa_aprimorada"),
    "druida": ("foco_em_magia", "magias_em_combate", "vitalidade", "fortitude_maior", "prontidao"),
    "feiticeiro": ("iniciativa_aprimorada", "magias_em_combate", "estender_magia", "vitalidade", "esquiva", "prontidao"),
    "guerreiro": (
        "ataque_poderoso",
        "foco_em_arma",
        "especializacao_em_arma",
        "trespassar",
        "iniciativa_aprimorada",
        "esquiva",
        "mobilidade",
        "tiro_certeiro",
        "vitalidade",
    ),
    "ladino": ("iniciativa_aprimorada", "esquiva", "acuidade_com_arma", "dedos_lepidos", "acrobatico", "sorrateiro", "tiro_certeiro"),
    "mago": (
        "iniciativa_aprimorada",
        "magias_em_combate",
        "foco_em_magia",
        "estender_magia",
        "potencializar_magia",
        "preparar_pocao",
        "criar_item_maravilhoso",
        "magia_silenciosa",
        "vitalidade",
        "prontidao",
    ),
    "monge": ("esquiva", "iniciativa_aprimorada", "reflexos_rapidos", "vitalidade", "prontidao"),
    "paladino": ("ataque_poderoso", "trespassar", "foco_em_arma", "vitalidade", "iniciativa_aprimorada", "fortitude_maior"),
    "ranger": ("tiro_certeiro", "tiro_preciso", "iniciativa_aprimorada", "esquiva", "prontidao", "vitalidade"),
}

_ARMA_PADRAO_FOCO_POR_CLASSE: dict[str, str] = {
    "barbaro": "machado_grande",
    "bardo": "sabre",
    "clerigo": "maca_pesada",
    "druida": "cimitarra",
    "feiticeiro": "besta_leve",
    "guerreiro": "espada_longa",
    "ladino": "sabre",
    "mago": "besta_leve",
    "monge": "ataque_desarmado",
    "paladino": "espada_longa",
    "ranger": "arco_longo",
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


def slots_talentos(
    classe_id: str,
    raca_id: str | None = None,
    nivel: int = 1,
) -> dict[str, Any]:
    """Retorna os slots de talentos (gerais, raciais, automáticos e bônus de classe) até o nível."""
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
    automaticos: list[str] = []
    if cid == "mago":
        automaticos.append("escrever_pergaminho")
    elif cid == "ranger":
        automaticos.append("rastrear")
        if niv >= 3:
            automaticos.append("tolerancia")
    elif cid == "monge":
        automaticos.append("ataque_desarmado_aprimorado")

    bonus_classe: list[dict[str, Any]] = []
    if cid == "guerreiro":
        niveis_guerreiro = (1, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20)
        for n_slot in niveis_guerreiro:
            if niv >= n_slot:
                bonus_classe.append(
                    {
                        "origem": "guerreiro",
                        "nivel_obtencao": n_slot,
                        "titulo": f"Talento Adicional de Guerreiro (Nível {n_slot})",
                        "filtro": "talento_adicional_guerreiro",
                        "opcoes_permitidas": None,
                        "ignora_pre_requisitos": False,
                    }
                )
    elif cid == "monge":
        if niv >= 1:
            bonus_classe.append(
                {
                    "origem": "monge",
                    "nivel_obtencao": 1,
                    "titulo": "Talento Adicional de Monge (Nível 1)",
                    "filtro": None,
                    "opcoes_permitidas": ["agarrar_aprimorado", "ataque_atordoante"],
                    "ignora_pre_requisitos": True,
                }
            )
        if niv >= 2:
            bonus_classe.append(
                {
                    "origem": "monge",
                    "nivel_obtencao": 2,
                    "titulo": "Talento Adicional de Monge (Nível 2)",
                    "filtro": None,
                    "opcoes_permitidas": ["reflexos_de_combate", "desviar_objetos"],
                    "ignora_pre_requisitos": True,
                }
            )
    elif cid == "ranger" and niv >= 2:
        bonus_classe.append(
            {
                "origem": "ranger",
                "nivel_obtencao": 2,
                "titulo": "Estilo de Combate de Ranger (Nível 2)",
                "filtro": None,
                "opcoes_permitidas": ["combater_com_duas_armas", "tiro_rapido"],
                "ignora_pre_requisitos": True,
            }
        )
    elif cid == "mago" and niv >= 5:
        bonus_classe.append(
            {
                "origem": "mago",
                "nivel_obtencao": 5,
                "titulo": "Talento Adicional de Mago (Nível 5)",
                "filtro": "talento_adicional_mago",
                "opcoes_permitidas": None,
                "ignora_pre_requisitos": False,
            }
        )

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


def slots_talentos_nivel_1(
    classe_id: str,
    raca_id: str | None = None,
    nivel: int = 1,
) -> dict[str, Any]:
    """Compatibilidade retroativa para obtenção de slots de talentos."""
    return slots_talentos(classe_id, raca_id=raca_id, nivel=nivel)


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


def _norm_txt(texto: Any) -> str:
    bruto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode("ascii")
    return " ".join(bruto.strip().lower().split())


def _proficiencias_talentos_inferidos(classe_id: str | None) -> set[str]:
    """Infere talentos de proficiência equivalentes concedidos nativamente pela classe."""
    if not classe_id:
        return set()
    classe = obter_classe(classe_id)
    profs = classe.get("proficiencias") or {}
    inferidos: set[str] = set()

    for item in profs.get("armaduras") or ():
        txt = _norm_txt(item)
        if "leve" in txt:
            inferidos.add("usar_armadura_leve")
        if "media" in txt:
            inferidos.update({"usar_armadura_leve", "usar_armadura_media"})
        if "pesada" in txt:
            inferidos.add("usar_armadura_pesada")

    escudos = [_norm_txt(x) for x in (profs.get("escudos") or ()) if str(x).strip()]
    if escudos:
        inferidos.add("usar_escudo")
        if any("incluindo escudos de corpo" in x for x in escudos):
            inferidos.add("usar_escudo_de_corpo")

    for item in profs.get("armas") or ():
        txt = _norm_txt(item)
        if "todas as armas simples" in txt:
            inferidos.add("usar_armas_simples")
        if "todas as armas comuns" in txt:
            inferidos.add("usar_arma_comum")

    return inferidos


def _normalizar_especializacoes(
    talentos_especializacoes: dict[str, Any] | None,
) -> dict[str, list[str]]:
    if not talentos_especializacoes:
        return {}
    if not isinstance(talentos_especializacoes, dict):
        raise TypeError("talentos_especializacoes deve ser um dicionário.")
    out: dict[str, list[str]] = {}
    for k, v in talentos_especializacoes.items():
        tid = str(k or "").strip().lower()
        if not tid:
            continue
        if isinstance(v, (list, tuple, set)):
            itens = [str(x).strip().lower() for x in v if str(x or "").strip()]
        else:
            val = str(v or "").strip().lower()
            itens = [val] if val else []
        if itens:
            out[tid] = itens
    return out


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
        if cid == "paladino" and nivel_classe >= 4:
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
    nivel_conjurador: int | None = None,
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
    possuidos_prereq = possuidos | _proficiencias_talentos_inferidos(classe_id)
    grads = {str(k).strip().lower(): float(v or 0) for k, v in (graduacoes_pericias or {}).items()}
    habs = _habilidades_inferidas(classe_id, int(nivel_classe), habilidades_classe)
    cid = str(classe_id).strip().lower() if classe_id else None
    niv_conj = (
        int(nivel_conjurador)
        if nivel_conjurador is not None
        else (calcular_nivel_conjurador(cid, int(nivel_classe)) if cid else 0)
    )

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
    if niv_conj_min is not None and niv_conj < int(niv_conj_min):
        motivos.append(
            f"Requer nível de conjurador >= {int(niv_conj_min)} (atual {niv_conj})."
        )

    for pid, grad_min in (pr.get("pericias_req") or {}).items():
        grad_atual = grads.get(str(pid).strip().lower(), 0.0)
        if grad_atual < float(grad_min):
            motivos.append(f"Requer {pid} {int(grad_min)} graduações (atual {grad_atual:g}).")

    for tal_req in pr.get("talentos_req") or []:
        tid_req = str(tal_req).strip().lower()
        if tid_req not in possuidos_prereq:
            motivos.append(f"Requer talento prévio '{tid_req}'.")

    for outro in pr.get("outros_req") or []:
        texto = str(outro).strip()
        if texto == "Habilidade Forma Selvagem" and "forma_selvagem" not in habs:
            motivos.append("Requer habilidade de classe Forma Selvagem.")
        elif texto == "Habilidade de expulsar ou fascinar criaturas" and "expulsar" not in habs:
            motivos.append("Requer habilidade de expulsar ou fascinar mortos-vivos.")
        elif texto == "Foco em Magia (Conjuração)" and "foco_em_magia" not in possuidos_prereq:
            motivos.append("Requer Foco em Magia (Conjuração).")
        elif texto == "Foco em Magia na escola escolhida" and "foco_em_magia" not in possuidos_prereq:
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
    nivel_conjurador: int | None = None,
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


def modificadores_de_talentos(
    talentos_ids: list[str] | tuple[str, ...],
    talentos_especializacoes: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Extrai os modificadores tipados concedidos pelos talentos escolhidos."""
    pericias: dict[str, list[Modificador]] = {}
    resistencias: dict[str, list[Modificador]] = {"fortitude": [], "reflexos": [], "vontade": []}
    pv: list[Modificador] = []
    iniciativa: list[Modificador] = []
    ca: list[Modificador] = []
    agarrar: list[Modificador] = []
    ataque_armas: dict[str, list[Modificador]] = {}
    dano_armas: dict[str, list[Modificador]] = {}
    ataque_distancia: list[Modificador] = []
    dano_distancia: list[Modificador] = []

    esp = _normalizar_especializacoes(talentos_especializacoes)
    contagem_esp: dict[str, int] = {}

    for tid_raw in talentos_ids:
        talento = obter_talento(tid_raw)
        tid = str(talento["id"])
        nome = str(talento["nome"])
        fonte = f"Talento: {nome}"
        contagem_esp[tid] = contagem_esp.get(tid, 0) + 1

        for pid, val in (talento.get("bonus_pericias") or {}).items():
            pid_str = str(pid)
            cond = _CONDICOES_BONUS_PERICIAS_TALENTO.get((tid, pid_str))
            pericias.setdefault(pid_str, []).append(
                Modificador(valor=int(val), tipo="sem_tipo", fonte=fonte, condicao=cond)
            )

        if tid == "fortitude_maior":
            resistencias["fortitude"].append(Modificador(2, tipo="sem_tipo", fonte=fonte))
        elif tid == "reflexos_rapidos":
            resistencias["reflexos"].append(Modificador(2, tipo="sem_tipo", fonte=fonte))
        elif tid == "vontade_de_ferro":
            resistencias["vontade"].append(Modificador(2, tipo="sem_tipo", fonte=fonte))
        elif tid == "tolerancia":
            pericias.setdefault("natacao", []).append(
                Modificador(4, tipo="sem_tipo", fonte=fonte, condicao="para resistir à fadiga por natação")
            )
            resistencias["fortitude"].append(
                Modificador(4, tipo="sem_tipo", fonte=fonte, condicao="para resistir a frio/calor severos e asfixia")
            )
        elif tid == "iniciativa_aprimorada":
            iniciativa.append(Modificador(4, tipo="sem_tipo", fonte=fonte))
        elif tid == "vitalidade":
            fonte_vit = fonte if contagem_esp[tid] == 1 else f"{fonte} #{contagem_esp[tid]}"
            pv.append(Modificador(3, tipo="sem_tipo", fonte=fonte_vit))
        elif tid == "esquiva":
            ca.append(Modificador(1, tipo="esquiva", fonte=fonte, condicao="contra 1 alvo designado"))
        elif tid == "agarrar_aprimorado":
            agarrar.append(Modificador(4, tipo="sem_tipo", fonte=fonte))
        elif tid == "tiro_certeiro":
            ataque_distancia.append(
                Modificador(1, tipo="sem_tipo", fonte=fonte, condicao="alvos a até 9 m")
            )
            dano_distancia.append(
                Modificador(1, tipo="sem_tipo", fonte=fonte, condicao="alvos a até 9 m")
            )

    qtd_fp = contagem_esp.get("foco_em_pericia", 0)
    if qtd_fp > 0:
        alvos_fp = list(dict.fromkeys(esp.get("foco_em_pericia", [])))[:qtd_fp]
        for pid in alvos_fp:
            pericias.setdefault(pid, []).append(
                Modificador(3, tipo="sem_tipo", fonte=f"Talento: Foco em Perícia ({pid})")
            )

    qtd_fa = contagem_esp.get("foco_em_arma", 0)
    if qtd_fa > 0:
        alvos_fa = list(dict.fromkeys(esp.get("foco_em_arma", [])))[:qtd_fa]
        for aid in alvos_fa:
            ataque_armas.setdefault(aid, []).append(
                Modificador(1, tipo="sem_tipo", fonte=f"Talento: Foco em Arma ({aid})")
            )

    qtd_ea = contagem_esp.get("especializacao_em_arma", 0)
    if qtd_ea > 0:
        alvos_ea = list(dict.fromkeys(esp.get("especializacao_em_arma", [])))[:qtd_ea]
        for aid in alvos_ea:
            dano_armas.setdefault(aid, []).append(
                Modificador(2, tipo="sem_tipo", fonte=f"Talento: Especialização em Arma ({aid})")
            )

    return {
        "pericias": pericias,
        "resistencias": resistencias,
        "pv": pv,
        "iniciativa": iniciativa,
        "ca": ca,
        "agarrar": agarrar,
        "ataque_armas": ataque_armas,
        "dano_armas": dano_armas,
        "ataque_distancia": ataque_distancia,
        "dano_distancia": dano_distancia,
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
    nivel_conjurador: int | None = None,
    graduacoes_pericias: dict[str, int | float] | None = None,
    talento_bonus_classe: str | None = None,
    talentos_bonus_classe: list[str] | tuple[str, ...] | None = None,
    talentos_especializacoes: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Valida todos os slots e pré-requisitos de talentos para o personagem."""
    slots = slots_talentos(classe_id, raca_id=raca_id, nivel=nivel)
    niv_conj = (
        int(nivel_conjurador)
        if nivel_conjurador is not None
        else calcular_nivel_conjurador(slots["classe_id"], nivel)
    )
    erros: list[str] = []
    possuidos = list(slots["automaticos_classe"])

    bonus_slots = slots["bonus_classe"]
    pendentes: list[tuple[str, bool]] = []
    vistos_nao_repetiveis = set(possuidos)

    if talentos_bonus_classe is not None:
        bonus_entradas = [str(x or "").strip() for x in talentos_bonus_classe]
    elif talento_bonus_classe:
        bonus_entradas = [str(talento_bonus_classe).strip()]
    else:
        bonus_entradas = []

    bonus_validos: list[str] = []
    if bonus_slots:
        if len(bonus_entradas) != len(bonus_slots):
            if len(bonus_slots) == 1 and not bonus_entradas:
                erros.append(f"Classe '{slots['classe_id']}' exige seleção do talento bônus de classe.")
            else:
                erros.append(
                    f"Classe '{slots['classe_id']}' (nível {slots['nivel']}) exige {len(bonus_slots)} "
                    f"talento(s) bônus de classe (recebido {len(bonus_entradas)})."
                )
        for idx, (regra_bonus, raw_bonus) in enumerate(zip(bonus_slots, bonus_entradas), start=1):
            if not raw_bonus:
                erros.append(f"Talento bônus de classe #{idx} não selecionado.")
                continue
            try:
                tal_bonus = obter_talento(raw_bonus)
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
                elif tid_b in vistos_nao_repetiveis and not tal_bonus.get("multiplas_escolhas"):
                    erros.append(f"Talento '{tid_b}' não pode ser escolhido mais de uma vez.")
                else:
                    if not tal_bonus.get("multiplas_escolhas"):
                        vistos_nao_repetiveis.add(tid_b)
                    bonus_validos.append(tid_b)
                    pendentes.append((tid_b, bool(regra_bonus.get("ignora_pre_requisitos"))))
            except ValueError as exc:
                erros.append(str(exc))
    elif any(bonus_entradas):
        erros.append(f"Classe '{slots['classe_id']}' não possui talento bônus de classe para seleção.")

    escolhidos_lista = list(talentos_escolhidos)
    esperado = int(slots["total_gerais_escolhiveis"])
    if len(escolhidos_lista) != esperado:
        erros.append(
            f"Quantidade inválida de talentos gerais escolhidos: {len(escolhidos_lista)} (esperado {esperado})."
        )

    for tid_raw in escolhidos_lista:
        try:
            talento_obj = obter_talento(tid_raw)
        except ValueError as exc:
            erros.append(str(exc))
            continue
        tid = str(talento_obj["id"])
        if tid in vistos_nao_repetiveis and not talento_obj.get("multiplas_escolhas"):
            erros.append(f"Talento '{tid}' não pode ser escolhido mais de uma vez.")
            continue
        if not talento_obj.get("multiplas_escolhas"):
            vistos_nao_repetiveis.add(tid)
        pendentes.append((tid, False))

    while pendentes:
        restantes: list[tuple[str, bool]] = []
        progresso = False
        for tid, ignora_pr in pendentes:
            checagem = verificar_pre_requisitos_talento(
                tid,
                atributos_finais=atributos_finais,
                bba=bba,
                nivel_personagem=nivel,
                classe_id=slots["classe_id"],
                nivel_classe=nivel,
                nivel_conjurador=niv_conj,
                graduacoes_pericias=graduacoes_pericias,
                talentos_possuidos=possuidos,
                ignora_pre_requisitos=ignora_pr,
            )
            if checagem["elegivel"]:
                possuidos.append(tid)
                progresso = True
            else:
                restantes.append((tid, ignora_pr))
        pendentes = restantes
        if not progresso:
            break

    for tid, ignora_pr in pendentes:
        checagem = verificar_pre_requisitos_talento(
            tid,
            atributos_finais=atributos_finais,
            bba=bba,
            nivel_personagem=nivel,
            classe_id=slots["classe_id"],
            nivel_classe=nivel,
            nivel_conjurador=niv_conj,
            graduacoes_pericias=graduacoes_pericias,
            talentos_possuidos=possuidos,
            ignora_pre_requisitos=ignora_pr,
        )
        erros.append(f"Pré-requisitos não atendidos para '{tid}': {'; '.join(checagem['motivos'])}")

    esp = _normalizar_especializacoes(talentos_especializacoes)
    if esp.get("foco_em_pericia"):
        per_map = mapa_pericias()
        for pid in esp["foco_em_pericia"]:
            if pid not in per_map:
                erros.append(f"Perícia inválida para Foco em Perícia: {pid!r}.")
    arm_map = mapa_armas() if (esp.get("foco_em_arma") or esp.get("especializacao_em_arma")) else {}
    if esp.get("foco_em_arma"):
        for aid in esp["foco_em_arma"]:
            if aid not in arm_map and aid != "ataque_desarmado":
                erros.append(f"Arma inválida para Foco em Arma: {aid!r}.")
    if esp.get("especializacao_em_arma"):
        focos_armas = set(esp.get("foco_em_arma", []))
        for aid in esp["especializacao_em_arma"]:
            if aid not in arm_map and aid != "ataque_desarmado":
                erros.append(f"Arma inválida para Especialização em Arma: {aid!r}.")
            elif focos_armas and aid not in focos_armas:
                erros.append(f"Especialização em Arma ({aid}) requer Foco em Arma ({aid}).")

    mods = (
        modificadores_de_talentos(possuidos, talentos_especializacoes=esp)
        if not erros
        else modificadores_de_talentos([])
    )
    return {
        "valido": len(erros) == 0,
        "erros": erros,
        "slots": slots,
        "talentos_finais": possuidos,
        "talentos_bonus_classe": bonus_validos,
        "talentos_especializacoes": esp,
        "modificadores": mods,
    }


def sugerir_talentos(
    classe_id: str,
    atributos_finais: dict[str, Any],
    bba: int,
    raca_id: str | None = None,
    nivel: int = 1,
    nivel_conjurador: int | None = None,
    graduacoes_pericias: dict[str, int | float] | None = None,
) -> dict[str, Any]:
    """Sugere uma combinação válida de talentos para o nível informado coerente com a classe."""
    niv = int(nivel)
    slots = slots_talentos(classe_id, raca_id=raca_id, nivel=niv)
    cid = slots["classe_id"]
    niv_conj = (
        int(nivel_conjurador)
        if nivel_conjurador is not None
        else calcular_nivel_conjurador(cid, niv)
    )
    possuidos = list(slots["automaticos_classe"])
    prioridades = list(_PRIORIDADES_TALENTOS_POR_CLASSE.get(cid, ())) + list(_FALLBACK_GERAL_NV1)

    talentos_bonus: list[str] = []
    for regra_bonus in slots["bonus_classe"]:
        elegiveis_bonus = listar_talentos_elegiveis(
            atributos_finais=atributos_finais,
            bba=bba,
            nivel_personagem=niv,
            classe_id=cid,
            nivel_classe=niv,
            nivel_conjurador=niv_conj,
            graduacoes_pericias=graduacoes_pericias,
            talentos_possuidos=possuidos,
            apenas_guerreiro=(regra_bonus.get("filtro") == "talento_adicional_guerreiro"),
            apenas_mago=(regra_bonus.get("filtro") == "talento_adicional_mago"),
            opcoes_permitidas=regra_bonus.get("opcoes_permitidas"),
            ignora_pre_requisitos=bool(regra_bonus.get("ignora_pre_requisitos")),
        )
        elegiveis_ids = {str(t["id"]) for t in elegiveis_bonus}
        escolhido_b: str | None = None
        for cand in prioridades:
            if cand in elegiveis_ids:
                escolhido_b = cand
                break
        if escolhido_b is None and elegiveis_bonus:
            escolhido_b = str(elegiveis_bonus[0]["id"])
        if escolhido_b is not None:
            talentos_bonus.append(escolhido_b)
            possuidos.append(escolhido_b)

    escolhidos: list[str] = []
    qtd_necessaria = int(slots["total_gerais_escolhiveis"])
    for _ in range(qtd_necessaria):
        elegiveis = listar_talentos_elegiveis(
            atributos_finais=atributos_finais,
            bba=bba,
            nivel_personagem=niv,
            classe_id=cid,
            nivel_classe=niv,
            nivel_conjurador=niv_conj,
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

    esp_sugeridas: dict[str, list[str]] = {}
    arma_padrao = _ARMA_PADRAO_FOCO_POR_CLASSE.get(cid, "espada_longa")
    if "foco_em_arma" in possuidos:
        esp_sugeridas["foco_em_arma"] = [arma_padrao]
    if "especializacao_em_arma" in possuidos:
        alvos_fa = esp_sugeridas.get("foco_em_arma") or [arma_padrao]
        esp_sugeridas["especializacao_em_arma"] = [alvos_fa[0]]
    if "foco_em_pericia" in possuidos:
        pericia_padrao = next(iter((graduacoes_pericias or {}).keys()), "concentracao")
        esp_sugeridas["foco_em_pericia"] = [str(pericia_padrao)]

    validacao = validar_selecao_talentos(
        classe_id=cid,
        atributos_finais=atributos_finais,
        bba=bba,
        talentos_escolhidos=escolhidos,
        raca_id=raca_id,
        nivel=niv,
        nivel_conjurador=niv_conj,
        graduacoes_pericias=graduacoes_pericias,
        talentos_bonus_classe=talentos_bonus,
        talentos_especializacoes=esp_sugeridas or None,
    )
    return {
        "talento_bonus_classe": talentos_bonus[0] if talentos_bonus else None,
        "talentos_bonus_classe": talentos_bonus,
        "talentos_escolhidos": escolhidos,
        **validacao,
    }


def sugerir_talentos_nivel_1(
    classe_id: str,
    atributos_finais: dict[str, Any],
    bba: int,
    raca_id: str | None = None,
    nivel_conjurador: int | None = None,
    graduacoes_pericias: dict[str, int | float] | None = None,
) -> dict[str, Any]:
    """Sugere uma combinação válida de talentos para o 1º nível coerente com a classe."""
    return sugerir_talentos(
        classe_id=classe_id,
        atributos_finais=atributos_finais,
        bba=bba,
        raca_id=raca_id,
        nivel=1,
        nivel_conjurador=nivel_conjurador,
        graduacoes_pericias=graduacoes_pericias,
    )
