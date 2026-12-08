"""Regras de equipamentos, ouro inicial, conversão de moedas e Sobrecarga (SB) de C&C."""

from __future__ import annotations

import random
import re
from typing import Any

from motor.motor_cc.dados import carregar_equipamentos, mapa_todos_equipamentos


_ALIASES_PACOTES_LEGADOS: dict[str, tuple[str, int]] = {
    "racoes_1_semana": ("racoes_1_dia", 7),
    "vela_5_unidades": ("vela", 5),
    "papel_10_folhas": ("papel_folha", 10),
    "pergaminho_10_folhas": ("pergaminho_folha", 10),
    "velino_10_folhas": ("velino_folha", 10),
    "bandagens_2_ferimentos": ("bandagem", 2),
    "flechas_20": ("flecha", 20),
    "flechas_12": ("flecha", 12),
    "flechas_prata_2": ("flecha_prata", 2),
    "virotes_12": ("virote", 12),
}


def _expandir_entradas_itens(entradas: list[Any] | None) -> list[str]:
    """Normaliza listas de IDs (strings ou `{id, quantidade}`) e expande pacotes legados em unidades."""
    resultado: list[str] = []
    for ent in (entradas or []):
        if isinstance(ent, dict):
            iid = str(ent.get("id") or "").strip()
            qtd = max(1, int(ent.get("quantidade") or 1))
        else:
            iid = str(ent or "").strip()
            qtd = 1
        if not iid:
            continue
        if iid in _ALIASES_PACOTES_LEGADOS:
            alvo_id, mult = _ALIASES_PACOTES_LEGADOS[iid]
            resultado.extend([alvo_id] * (qtd * mult))
        else:
            resultado.extend([iid] * qtd)
    return resultado


def formatar_custo_pc(total_pc: int) -> str:
    """Formata um valor em peças de cobre (pc) no padrão legível 'X po Y pp Z pc'."""
    val = max(0, int(total_pc))
    if val == 0:
        return "0 pc"
    moedas = converter_pc_em_moedas(val)
    partes: list[str] = []
    if moedas["ouro"] > 0:
        partes.append(f"{moedas['ouro']} po")
    if moedas["prata"] > 0:
        partes.append(f"{moedas['prata']} pp")
    if moedas["cobre"] > 0:
        partes.append(f"{moedas['cobre']} pc")
    return " ".join(partes) if partes else "0 pc"


def _rolar_expressao_ouro(expr: str, modo: str = "media", seed: int | None = None) -> int:
    """Avalia expressões como '3d8x10' nos modos 'rolar', 'media' ou 'maximo'."""
    m = re.match(r"^(\d+)d(\d+)(?:x(\d+))?$", expr.strip(), re.IGNORECASE)
    if not m:
        raise ValueError(f"Expressão de ouro inicial inválida: {expr!r}")
    qtd = int(m.group(1))
    faces = int(m.group(2))
    mult = int(m.group(3) or 1)

    if modo == "maximo":
        return qtd * faces * mult
    if modo == "media":
        return int(round(qtd * ((faces + 1) / 2.0) * mult))
    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    return sum(rng.randint(1, faces) for _ in range(qtd)) * mult


def obter_ouro_inicial(
    classe_id: str,
    modo: str = "media",
    ouro_manual_po: float | None = None,
    seed: int | None = None,
) -> dict[str, Any]:
    """Determina o ouro inicial em peças de ouro (po) conforme a tabela da classe."""
    eq = carregar_equipamentos()
    tabela = eq.get("moedas", {}).get("ouro_inicial_por_classe", {})
    regra = tabela.get(classe_id, {"rolagem": "3d6x10", "min_po": 30, "max_po": 180})

    if ouro_manual_po is not None:
        valor_po = max(0.0, float(ouro_manual_po))
        origem = "manual"
    else:
        valor_po = float(_rolar_expressao_ouro(regra["rolagem"], modo=modo, seed=seed))
        origem = modo

    return {
        "rolagem_oficial": regra["rolagem"],
        "min_po": regra.get("min_po"),
        "max_po": regra.get("max_po"),
        "inicial_po": round(valor_po, 2),
        "inicial_pc": int(round(valor_po * 100)),
        "origem": origem,
    }


def converter_pc_em_moedas(total_pc: int) -> dict[str, int]:
    """Converte peças de cobre (pc) em Ouro (100 pc), Prata (10 pc) e Cobre (1 pc)."""
    negativo = total_pc < 0
    restante = abs(int(total_pc))
    ouro = restante // 100
    restante %= 100
    prata = restante // 10
    cobre = restante % 10
    if negativo:
        if ouro > 0:
            ouro = -ouro
        elif prata > 0:
            prata = -prata
        elif cobre > 0:
            cobre = -cobre
    return {"ouro": ouro, "prata": prata, "cobre": cobre, "total_pc": int(total_pc)}


def rolar_ouro_detalhado(
    classe_id: str,
    modo: str = "rolar",
    seed: int | None = None,
) -> dict[str, Any]:
    """Rola ou calcula o ouro inicial da classe retornando os dados individuais, faixa e moedas."""
    modo_norm = str(modo or "rolar").strip().lower()
    if modo_norm not in {"rolar", "media", "maximo"}:
        raise ValueError(f"Modo de ouro inválido: {modo!r}. Use 'rolar', 'media' ou 'maximo'.")

    eq = carregar_equipamentos()
    tabela = eq.get("moedas", {}).get("ouro_inicial_por_classe", {})
    if classe_id not in tabela:
        raise ValueError(f"Classe desconhecida para rolagem de ouro: {classe_id!r}")

    regra = tabela[classe_id]
    expr = str(regra["rolagem"]).strip()
    m = re.match(r"^(\d+)d(\d+)(?:x(\d+))?$", expr, re.IGNORECASE)
    if not m:
        raise ValueError(f"Expressão de ouro inicial inválida: {expr!r}")
    qtd = int(m.group(1))
    faces = int(m.group(2))
    mult = int(m.group(3) or 1)

    if modo_norm == "maximo":
        dados: list[int] = []
        valor_po = float(qtd * faces * mult)
    elif modo_norm == "media":
        dados = []
        valor_po = float(int(round(qtd * ((faces + 1) / 2.0) * mult)))
    else:
        rng = random.Random(seed) if seed is not None else random.SystemRandom()
        dados = [rng.randint(1, faces) for _ in range(qtd)]
        valor_po = float(sum(dados) * mult)

    inicial_pc = int(round(valor_po * 100))
    return {
        "classe_id": classe_id,
        "rolagem_oficial": expr,
        "dados": dados,
        "multiplicador": mult,
        "min_po": regra.get("min_po"),
        "max_po": regra.get("max_po"),
        "inicial_po": round(valor_po, 2),
        "inicial_pc": inicial_pc,
        "moedas": converter_pc_em_moedas(inicial_pc),
        "origem": modo_norm,
    }


def calcular_categoria_sobrecarga(
    valor_forca: int,
    forca_primario: bool,
    constituicao_primario: bool,
) -> int:
    """Calcula a Categoria de Sobrecarga (CS): FOR + 6 (ambos primários) / +3 (um primário) / +0."""
    bonus = 0
    if forca_primario and constituicao_primario:
        bonus = 6
    elif forca_primario or constituicao_primario:
        bonus = 3
    return max(1, int(valor_forca) + bonus)


IDS_CORPO_CINTO: frozenset[str] = frozenset(
    {
        # Cinto e porte rápido
        "cantil",
        "cantil_1_5_litros",
        "cinto_para_componentes",
        "aljava_duzia",
        "aljava_vinte",
        "simbolo_sagrado_madeira",
        "simbolo_sagrado_prata",
        "rosario",
        "apito",
        "corneta",
        "lanterna_corta_luz",
        "lampada_aberta",
        "farol",
        # Cordas e escalada (amarradas por fora / no cinto)
        "corda_20_metros",
        "corda_de_canhamo_15_metros",
        "corda_de_seda_15_metros",
        "cordao_45_metros",
        "gancho_de_escalada",
        # Acampamento e volumosos presos por fora da mochila
        "saco_de_dormir",
        "cobertor_inverno",
        "rede_de_dormir",
        "tenda_pequena",
        "tenda_media",
        "tenda_grande",
        # Ferramentas longas e instrumentos musicais grandes
        "cajado_3_metros",
        "pa",
        "picareta_de_mineiro",
        "marreta",
        "cavadeira",
        "vassoura",
        "gaita_de_fole",
        "harpa",
        "tambor",
        "gongo",
        # Serviços / consumo imediato de taberna e estalagem (não vão na mochila)
        "alojamento_estalagem_comum",
        "alojamento_estalagem_boa",
        "alojamento_estalagem_pobre",
        "refeicao_de_taberna_comum",
        "refeicao_de_taberna_boa",
        "licor_dose",
        "licor_barril",
    }
)

IDS_PRIORIDADE_MOCHILA: frozenset[str] = frozenset(
    {
        "racoes_1_dia",
        "tocha",
        "oleo_frasco",
        "oleo_para_armadura_e_arma",
        "agua_benta_frasco",
        "frasco",
        "frasco_30_ml",
        "garrafa",
        "cabaca",
        "caixa_de_fogo_10_usos",
        "pederneira_e_isqueiro",
        "vela",
        "bandagem",
        "giz_por_unidade",
        "saco_de_po_de_giz",
        "sabao_por_barra",
        "graxa_pote_meio_quilo",
        "papel_folha",
        "pergaminho_folha",
        "velino_folha",
        "tinta_ml",
        "estojo_para_mapas_pergaminho",
        "cera_de_lacrar",
        "incenso_vareta",
        "meias_de_la",
        "cachimbo",
        "bolinhas_saco_com_25",
    }
)

IDS_RECIPIENTES_LIQUIDO: frozenset[str] = frozenset({"cabaca", "garrafa"})


def _eh_item_corpo_cinto(it: dict[str, Any]) -> bool:
    """Indica se o item é portado no corpo, no cinto ou amarrado por fora da mochila."""
    return it.get("categoria") in {"roupas", "transporte_e_arreios"} or str(it.get("id") or "") in IDS_CORPO_CINTO


def _eh_prioridade_mochila(it: dict[str, Any]) -> bool:
    """Indica se o item é suprimento típico de mochila (rações, óleos, tochas, etc.)."""
    return it.get("categoria") == "provisoes_e_alojamento" or str(it.get("id") or "") in IDS_PRIORIDADE_MOCHILA


def _eh_recipiente_equipamento(it: dict[str, Any]) -> bool:
    """Indica se o item é um Item de Capacidade para carga de equipamentos (exclui garrafas/cabaças)."""
    if str(it.get("id") or "") in IDS_RECIPIENTES_LIQUIDO:
        return False
    return _parse_capacidade_numerica(it.get("capacidade")) is not None


def _parse_capacidade_numerica(cap: Any) -> int | None:
    """Extrai a capacidade em quantidade de itens de recipientes oficiais (ex.: Mochila '8', Saco '10')."""
    if cap is None or isinstance(cap, bool):
        return None
    if isinstance(cap, (int, float)):
        val = int(cap)
        return val if val > 0 else None
    txt = str(cap).strip()
    if txt.isdigit():
        val = int(txt)
        return val if val > 0 else None
    return None


def analisar_capacidade_e_recipientes(
    itens_equipados: list[dict[str, Any]],
    outros_itens: list[dict[str, Any]],
) -> dict[str, Any]:
    """Aplica a regra oficial de Itens de Capacidade, Nota `*` e limite de cinto (pp. 109–111).

    Retorna dicionário completo com `sb_efetiva`, `sb_bruta`, `sb_mitigada`,
    `mapa_guardados` e `gestao_recipientes`.
    """
    sb_equipados = sum(float(x.get("sb") or 0) for x in itens_equipados)
    sb_bruta = sb_equipados + sum(float(x.get("sb") or 0) for x in outros_itens)

    recipientes: list[dict[str, Any]] = []
    avulsos: list[tuple[int, dict[str, Any], float]] = []
    sb_recipientes = 0.0
    qtd_bg = 0
    qtd_bp = 0
    qtd_itens_miudos_fora = 0

    for idx, it in enumerate(outros_itens):
        item_id = str(it.get("id") or "")
        if item_id == "bolsa_de_cinto_grande":
            qtd_bg += 1
        elif item_id == "bolsa_de_cinto_pequena":
            qtd_bp += 1

        sb_it = float(it.get("sb") or 0)
        if _eh_item_corpo_cinto(it):
            sb_equipados += sb_it
            if sb_it <= 0:
                sb_texto = str(it.get("sb_texto") or "").strip()
                if sb_texto == "*" or (sb_it == 0 and sb_texto != "—"):
                    qtd_itens_miudos_fora += 1
            continue

        cap = _parse_capacidade_numerica(it.get("capacidade")) if _eh_recipiente_equipamento(it) else None
        if cap is not None:
            recipientes.append(
                {
                    "idx": idx,
                    "id": item_id,
                    "nome": it["nome"],
                    "cap": cap,
                    "livres": cap,
                    "usados": 0,
                    "sb": sb_it,
                    "sb_mitigada": 0.0,
                    "itens_guardados": [],
                }
            )
            sb_recipientes += sb_it
        else:
            avulsos.append((idx, it, sb_it))

    # Prioriza os recipientes de maior capacidade e acomoda primeiro suprimentos típicos de mochila (rações, óleos, tochas, etc.)
    recipientes.sort(key=lambda r: (-r["cap"], r["idx"]))
    avulsos_ordenados = sorted(avulsos, key=lambda x: (0 if _eh_prioridade_mochila(x[1]) else 1, -x[2], x[0]))

    mapa_guardados: dict[int, str] = {}
    avulsos_fora: list[dict[str, Any]] = []
    sb_avulsos_fora = 0.0

    for idx, it, sb_it in avulsos_ordenados:
        if sb_it <= 0:
            if recipientes:
                mapa_guardados[idx] = recipientes[0]["nome"]
            else:
                sb_texto = str(it.get("sb_texto") or "").strip()
                if sb_texto == "*" or (sb_it == 0 and sb_texto != "—"):
                    qtd_itens_miudos_fora += 1
            continue

        guardado = False
        for rec in recipientes:
            if rec["livres"] > 0 and sb_it < rec["cap"]:
                rec["livres"] -= 1
                rec["usados"] += 1
                rec["sb_mitigada"] = round(rec["sb_mitigada"] + sb_it, 2)
                rec["itens_guardados"].append(
                    {"id": str(it.get("id") or ""), "nome": it["nome"], "sb": round(sb_it, 1)}
                )
                mapa_guardados[idx] = rec["nome"]
                guardado = True
                break

        if not guardado:
            sb_avulsos_fora += sb_it
            if not recipientes:
                motivo = "Sem recipiente"
            elif not any(sb_it < rec["cap"] for rec in recipientes):
                motivo = "SB igual ou maior que a capacidade dos recipientes"
            else:
                motivo = "Recipientes cheios"
            avulsos_fora.append(
                {
                    "id": str(it.get("id") or ""),
                    "nome": it["nome"],
                    "sb": round(sb_it, 1),
                    "motivo": motivo,
                }
            )

    sb_itens_miudos = (qtd_itens_miudos_fora // 10) if qtd_itens_miudos_fora > 10 else 0
    alertas: list[str] = []
    if sb_itens_miudos > 0:
        alertas.append(
            f"Regra de itens miúdos (*): {qtd_itens_miudos_fora} itens sem SB apreciável fora de recipientes "
            f"adicionam +{sb_itens_miudos} SB (1 SB a cada 10 unidades acima de 10)."
        )
    if qtd_bg > 2 or qtd_bp > 1:
        alertas.append(
            "Limite de cinto excedido: personagem de tamanho humano pode levar no cinto no máximo "
            f"2 bolsas grandes e 1 bolsa pequena (atual: {qtd_bg} grande(s), {qtd_bp} pequena(s))."
        )

    sb_efetiva = round(sb_equipados + sb_recipientes + sb_avulsos_fora + sb_itens_miudos, 1)
    sb_mitigada = round(max(0.0, sb_bruta - (sb_equipados + sb_recipientes + sb_avulsos_fora)), 1)

    recipientes_saida = [
        {
            "id": r["id"],
            "nome": r["nome"],
            "sb": round(r["sb"], 1),
            "capacidade": r["cap"],
            "usados": r["usados"],
            "livres": r["livres"],
            "sb_mitigada": round(r["sb_mitigada"], 1),
            "itens_guardados": r["itens_guardados"],
        }
        for r in sorted(recipientes, key=lambda item: item["idx"])
    ]

    capacidade_total_slots = sum(r["capacidade"] for r in recipientes_saida)
    capacidade_usada_slots = sum(r["usados"] for r in recipientes_saida)

    return {
        "sb_efetiva": sb_efetiva,
        "sb_bruta": sb_bruta,
        "sb_mitigada": sb_mitigada,
        "mapa_guardados": mapa_guardados,
        "gestao_recipientes": {
            "sb_equipados": round(sb_equipados, 1),
            "sb_recipientes": round(sb_recipientes, 1),
            "sb_avulsos_fora": round(sb_avulsos_fora, 1),
            "sb_itens_miudos": sb_itens_miudos,
            "qtd_itens_miudos_fora": qtd_itens_miudos_fora,
            "sb_mitigada": round(sb_mitigada, 1),
            "capacidade_total_slots": capacidade_total_slots,
            "capacidade_usada_slots": capacidade_usada_slots,
            "recipientes": recipientes_saida,
            "avulsos_fora": avulsos_fora,
            "alertas": alertas,
        },
    }


def calcular_sb_com_capacidade(
    itens_equipados: list[dict[str, Any]],
    outros_itens: list[dict[str, Any]],
) -> tuple[float, dict[int, str], float]:
    """Aplica a regra oficial de Itens de Capacidade (pp. 109–111):
    itens guardados dentro de um recipiente (SB < Capacidade) não somam sua SB ao total;
    conta-se apenas a SB do próprio recipiente.

    Retorna `(sb_efetiva, mapa_indice_outros_para_nome_recipiente, sb_bruta)`.
    """
    res = analisar_capacidade_e_recipientes(itens_equipados, outros_itens)
    return res["sb_efetiva"], res["mapa_guardados"], res["sb_bruta"]


def classificar_sobrecarga(
    sb_total: float,
    cs: int,
    movimento_base_m: float,
) -> dict[str, Any]:
    """Classifica o nível de carga (Descarregado, Carregado ou Sobrecarregado) e ajusta o movimento."""
    if sb_total <= cs:
        return {
            "categoria_id": "descarregado",
            "categoria_nome": "Descarregado",
            "sb_total": round(sb_total, 1),
            "categoria_sobrecarga_cs": cs,
            "limite_carregado": cs * 3,
            "movimento_ajustado_m": movimento_base_m,
            "penalidade_nd_destreza": 0,
            "perde_bonus_des_ca": False,
            "efeito": "Sem penalidades.",
        }
    if sb_total <= cs * 3:
        mov_adj = max(1.5, float(movimento_base_m) - 3.0)
        return {
            "categoria_id": "carregado",
            "categoria_nome": "Carregado",
            "sb_total": round(sb_total, 1),
            "categoria_sobrecarga_cs": cs,
            "limite_carregado": cs * 3,
            "movimento_ajustado_m": mov_adj,
            "penalidade_nd_destreza": 2,
            "perde_bonus_des_ca": False,
            "efeito": "-3 m no Movimento (mínimo 1,5 m) e +2 no ND de testes baseados em Destreza.",
        }
    return {
        "categoria_id": "sobrecarregado",
        "categoria_nome": "Sobrecarregado",
        "sb_total": round(sb_total, 1),
        "categoria_sobrecarga_cs": cs,
        "limite_carregado": cs * 3,
        "movimento_ajustado_m": 1.5,
        "penalidade_nd_destreza": None,
        "perde_bonus_des_ca": True,
        "efeito": "Movimento reduzido para 1,5 m, falha automática em testes de Destreza e perde bônus de Destreza na CA.",
    }


def processar_equipamentos(
    classe_id: str,
    valor_forca: int,
    forca_primario: bool,
    constituicao_primario: bool,
    movimento_base_m: float,
    armadura_id: str | None = None,
    escudo_id: str | None = None,
    elmo_id: str | None = None,
    armas_ids: list[str] | None = None,
    itens_ids: list[str] | None = None,
    modo_ouro: str = "media",
    ouro_manual_po: float | None = None,
    seed: int | None = None,
    ouro_info_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Valida itens selecionados, calcula custo total, saldo em moedas e Sobrecarga (SB)."""
    catalogo = mapa_todos_equipamentos()

    def _buscar(item_id: str | None, esperado_cat: str | tuple[str, ...] | None = None) -> dict[str, Any] | None:
        if not item_id:
            return None
        if item_id not in catalogo:
            raise ValueError(f"Item de equipamento desconhecido: {item_id!r}")
        it = catalogo[item_id]
        if esperado_cat is not None:
            cats = (esperado_cat,) if isinstance(esperado_cat, str) else esperado_cat
            if it["categoria"] not in cats:
                raise ValueError(f"Item {item_id!r} pertence à categoria {it['categoria']!r}, esperado {cats}.")
        return it

    armadura = _buscar(armadura_id, "armaduras")
    escudo = _buscar(escudo_id, "escudos")
    elmo = _buscar(elmo_id, "elmos")

    armas: list[dict[str, Any]] = []
    for aid in _expandir_entradas_itens(armas_ids):
        arma = _buscar(aid, ("armas_corpo_a_corpo", "armas_projeteis"))
        if arma:
            armas.append(arma)

    outros_itens: list[dict[str, Any]] = []
    for iid in _expandir_entradas_itens(itens_ids):
        it = _buscar(iid)
        if it:
            outros_itens.append(it)

    itens_equipados = [x for x in [armadura, escudo, elmo] if x is not None] + armas
    todos_itens = itens_equipados + outros_itens

    custo_total_pc = sum(int(x.get("custo_pc") or 0) for x in todos_itens)
    analise_cap = analisar_capacidade_e_recipientes(itens_equipados, outros_itens)
    sb_total = analise_cap["sb_efetiva"]
    mapa_guardados = analise_cap["mapa_guardados"]
    sb_bruta = analise_cap["sb_bruta"]

    ouro_info = ouro_info_override if ouro_info_override is not None else obter_ouro_inicial(
        classe_id, modo=modo_ouro, ouro_manual_po=ouro_manual_po, seed=seed
    )
    saldo_pc = ouro_info["inicial_pc"] - custo_total_pc
    moedas_restantes = converter_pc_em_moedas(saldo_pc)

    cs = calcular_categoria_sobrecarga(valor_forca, forca_primario, constituicao_primario)
    sobrecarga = classificar_sobrecarga(sb_total, cs, movimento_base_m)
    sobrecarga["sb_bruta"] = round(sb_bruta, 1)
    sobrecarga["sb_mitigada"] = round(analise_cap["sb_mitigada"], 1)
    sobrecarga["itens_em_recipientes"] = len(mapa_guardados)
    sobrecarga["gestao_recipientes"] = analise_cap["gestao_recipientes"]

    avisos: list[str] = []
    if saldo_pc < 0:
        avisos.append(
            f"O custo total dos equipamentos ({custo_total_pc / 100:.2f} po) excede o ouro inicial "
            f"({ouro_info['inicial_po']:.2f} po) em {abs(saldo_pc) / 100:.2f} po."
        )
    avisos.extend(analise_cap["gestao_recipientes"]["alertas"])

    offset_outros = len(itens_equipados)
    grupos_itens: dict[tuple[str, bool], dict[str, Any]] = {}
    for idx, x in enumerate(todos_itens):
        rec_nome = mapa_guardados.get(idx - offset_outros) if idx >= offset_outros else None
        na_mochila = bool(rec_nome)
        chave = (x["id"], na_mochila)
        if chave not in grupos_itens:
            grupos_itens[chave] = {"item": x, "na_mochila": na_mochila, "qtd": 0, "recs": []}
        grupos_itens[chave]["qtd"] += 1
        grupos_itens[chave]["recs"].append(rec_nome)

    itens_corpo_cinto: list[dict[str, Any]] = []
    itens_mochila: list[dict[str, Any]] = []
    for grp in grupos_itens.values():
        x = grp["item"]
        qtd = grp["qtd"]
        na_mochila = grp["na_mochila"]
        recs_validos = [r for r in grp["recs"] if r]
        if not recs_validos:
            rec_resumo = None
        else:
            unicos = list(dict.fromkeys(recs_validos))
            rec_resumo = ", ".join(unicos)

        sb_unit = float(x.get("sb") or 0)
        sb_total_grp = round(sb_unit * qtd, 1)
        sb_resumo: int | float = int(sb_total_grp) if sb_total_grp == int(sb_total_grp) else sb_total_grp

        custo_unit_pc = int(x.get("custo_pc") or 0)
        custo_total_grp_pc = custo_unit_pc * qtd
        custo_resumo = x.get("custo", "") if qtd == 1 else formatar_custo_pc(custo_total_grp_pc)

        entrada = {
            "id": x["id"],
            "nome": f"{x['nome']}: {qtd}" if qtd > 1 else x["nome"],
            "nome_base": x["nome"],
            "quantidade": qtd,
            "categoria": x["categoria"],
            "sb_unitario": x.get("sb", 0),
            "sb": sb_resumo,
            "custo_unitario": x.get("custo", ""),
            "custo_total_pc": custo_total_grp_pc,
            "custo": custo_resumo,
            "guardado_em": rec_resumo,
            "na_mochila": na_mochila,
            "local": "mochila" if na_mochila else "corpo_cinto",
        }
        if na_mochila:
            itens_mochila.append(entrada)
        else:
            itens_corpo_cinto.append(entrada)

    todos_itens_resumo = itens_corpo_cinto + itens_mochila

    return {
        "ouro_inicial": ouro_info,
        "custo_total_pc": custo_total_pc,
        "custo_total_po": round(custo_total_pc / 100.0, 2),
        "moedas_restantes": moedas_restantes,
        "armadura": armadura,
        "escudo": escudo,
        "elmo": elmo,
        "armas": armas,
        "itens": outros_itens,
        "todos_itens_resumo": todos_itens_resumo,
        "sobrecarga": sobrecarga,
        "avisos": avisos,
    }
