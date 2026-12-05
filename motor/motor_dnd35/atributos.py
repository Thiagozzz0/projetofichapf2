"""Geração, validação, sugestão procedural e cálculo final de atributos em D&D 3.5."""

from __future__ import annotations

import random
from typing import Any

from .bonus import AcumuladorBonus, Modificador
from .dados import carregar_atributos, mapa_metodos_atributos, mapa_racas

ORDEM_ATRIBUTOS = (
    "forca",
    "destreza",
    "constituicao",
    "inteligencia",
    "sabedoria",
    "carisma",
)
NIVEIS_AUMENTO_ATRIBUTO = (4, 8, 12, 16, 20)


def calcular_modificador(valor: int) -> int:
    """Calcula o modificador de atributo oficial D&D 3.5: floor((valor - 10) / 2)."""
    return (int(valor) - 10) // 2


def aumentos_permitidos_por_nivel(nivel: int) -> int:
    """Retorna quantos aumentos de atributo (+1) são obtidos nos níveis 4, 8, 12, 16 e 20."""
    niv = int(nivel)
    if niv < 1:
        raise ValueError(f"Nível inválido: {nivel!r}. Deve ser >= 1.")
    return sum(1 for marco in NIVEIS_AUMENTO_ATRIBUTO if marco <= niv)


def _normalizar_prioridades(prioridades: list[str] | tuple[str, ...]) -> list[str]:
    """Valida e completa a lista de prioridades contendo todos os 6 atributos."""
    vistos: list[str] = []
    for item in prioridades:
        chave = str(item).strip().lower()
        if chave not in ORDEM_ATRIBUTOS:
            raise ValueError(f"Atributo desconhecido em prioridades: {item!r}")
        if chave not in vistos:
            vistos.append(chave)
    for atr in ORDEM_ATRIBUTOS:
        if atr not in vistos:
            vistos.append(atr)
    return vistos


def calcular_custo_point_buy(
    valores: dict[str, int],
    pontos_disponiveis: int = 25,
) -> dict[str, Any]:
    """Valida e calcula o gasto de Compra por Pontos conforme tabela oficial do Livro do Mestre."""
    cfg = carregar_atributos()["compra_por_pontos"]
    minimo = int(cfg["valor_minimo"])
    maximo = int(cfg["valor_maximo"])
    tabela = {int(k): int(v) for k, v in cfg["tabela_custos"].items()}
    orcamento = int(pontos_disponiveis)

    erros: list[str] = []
    custos_por_atributo: dict[str, int] = {}
    valores_norm: dict[str, int] = {}

    if not isinstance(valores, dict):
        raise TypeError("O parâmetro 'valores' deve ser um dicionário de atributos.")

    for atr in ORDEM_ATRIBUTOS:
        if atr not in valores:
            erros.append(f"Atributo ausente: {atr}.")
            continue
        bruto = valores[atr]
        if isinstance(bruto, bool):
            erros.append(f"Valor inválido para {atr}: {bruto!r}.")
            continue
        if not isinstance(bruto, int):
            try:
                val = int(bruto)
            except (TypeError, ValueError):
                erros.append(f"Valor inválido para {atr}: {bruto!r}.")
                continue
        else:
            val = bruto

        valores_norm[atr] = val
        if val < minimo or val > maximo:
            erros.append(f"Atributo {atr} ({val}) fora do intervalo permitido [{minimo}, {maximo}].")
            continue
        custos_por_atributo[atr] = tabela[val]

    pontos_gastos = sum(custos_por_atributo.values())
    pontos_restantes = orcamento - pontos_gastos
    if pontos_restantes < 0:
        erros.append(
            f"Orçamento excedido: {pontos_gastos} pontos gastos de {orcamento} disponíveis."
        )

    return {
        "valido": len(erros) == 0,
        "erros": erros,
        "pontos_disponiveis": orcamento,
        "pontos_gastos": pontos_gastos,
        "pontos_restantes": pontos_restantes,
        "custos_por_atributo": custos_por_atributo,
        "valores": valores_norm,
    }


def _rolar_conjunto_dados(
    rng: random.Random,
    dados_por_habilidade: int,
    faces: int,
    descartar_menores: int,
    quantidade_jogadas: int,
) -> tuple[list[int], list[list[int]], list[list[int]]]:
    """Executa ``quantidade_jogadas`` rolagens retornando totais, dados brutos e mantidos."""
    totais: list[int] = []
    dados_brutos: list[list[int]] = []
    dados_mantidos: list[list[int]] = []
    for _ in range(quantidade_jogadas):
        rolagem = [rng.randint(1, faces) for _ in range(dados_por_habilidade)]
        ordenada = sorted(rolagem)
        mantidos = ordenada[descartar_menores:] if descartar_menores > 0 else list(ordenada)
        dados_brutos.append(rolagem)
        dados_mantidos.append(mantidos)
        totais.append(sum(mantidos))
    return totais, dados_brutos, dados_mantidos


def _atende_regra_rerolagem(totais: list[int], regra: dict[str, Any] | None) -> bool:
    """Verifica se o conjunto cumpre os critérios mínimos do Livro do Mestre."""
    if not regra:
        return True
    soma_mod = sum(calcular_modificador(v) for v in totais)
    maior = max(totais)
    return (
        soma_mod > int(regra["soma_modificadores_min_exclusiva"])
        and maior >= int(regra["maior_atributo_min"])
    )


def rolar_atributos_dnd35(
    metodo: str = "padrao_4d6_descarta_menor",
    seed: int | str | None = None,
    orcamento_pontos: int | None = None,
    troca_organico: tuple[str, str] | None = None,
) -> dict[str, Any]:
    """Gera atributos ou configuração inicial conforme qualquer um dos 9 métodos oficiais."""
    metodos = mapa_metodos_atributos()
    if metodo not in metodos:
        raise ValueError(f"Método de atributos desconhecido: {metodo!r}")

    definicao = metodos[metodo]
    categoria = definicao["categoria"]
    params = definicao["parametros"]

    if categoria == "arranjo_fixo":
        valores = [int(v) for v in params["valores"]]
        return {
            "metodo": metodo,
            "nome": definicao["nome"],
            "categoria": categoria,
            "distribuicao_livre": bool(definicao["distribuicao_livre"]),
            "valores": valores,
        }

    if categoria == "compra_pontos":
        cfg_pb = carregar_atributos()["compra_por_pontos"]
        pontos_cfg = params["pontos_disponiveis"]
        if isinstance(pontos_cfg, list):
            permitidos = [int(p) for p in pontos_cfg]
            orcamento = int(orcamento_pontos) if orcamento_pontos is not None else 28
            if orcamento not in permitidos:
                raise ValueError(
                    f"Orçamento {orcamento} inválido para {metodo!r}; permitidos: {permitidos}."
                )
        else:
            orcamento_fixo = int(pontos_cfg)
            if orcamento_pontos is not None and int(orcamento_pontos) != orcamento_fixo:
                raise ValueError(
                    f"Orçamento {orcamento_pontos} inválido para {metodo!r}; valor fixo oficial: {orcamento_fixo}."
                )
            orcamento = orcamento_fixo

        valor_inicial = int(params["valor_inicial"])
        return {
            "metodo": metodo,
            "nome": definicao["nome"],
            "categoria": categoria,
            "distribuicao_livre": True,
            "pontos_disponiveis": orcamento,
            "valores_iniciais": {atr: valor_inicial for atr in ORDEM_ATRIBUTOS},
            "tabela_custos": dict(cfg_pb["tabela_custos"]),
        }

    # Categoria: rolagem
    rng = random.Random(seed)
    dados_qtd = int(params["dados_por_habilidade"])
    faces = int(params["faces"])
    descartar = int(params["descartar_menores"])
    qtd_jogadas = int(params["quantidade_jogadas"])
    regra_rerolagem = params.get("regra_rerolagem_completa")

    tentativas = 0
    while True:
        tentativas += 1
        totais, dados_brutos, dados_mantidos = _rolar_conjunto_dados(
            rng, dados_qtd, faces, descartar, qtd_jogadas
        )
        if _atende_regra_rerolagem(totais, regra_rerolagem) or tentativas >= 200:
            break

    detalhes_extras: dict[str, Any] = {"tentativas_conjunto": tentativas}

    if params.get("rolagem_extra_menor_dado_uma_vez"):
        idx_jogada = min(range(len(dados_mantidos)), key=lambda i: (min(dados_mantidos[i]), totais[i]))
        menor_dado = min(dados_mantidos[idx_jogada])
        novo_dado = rng.randint(1, faces)
        if novo_dado > menor_dado:
            pos_menor = dados_mantidos[idx_jogada].index(menor_dado)
            dados_mantidos[idx_jogada][pos_menor] = novo_dado
            totais[idx_jogada] = sum(dados_mantidos[idx_jogada])
        detalhes_extras["jogada_flutuante"] = {
            "indice_jogada": idx_jogada,
            "dado_anterior": menor_dado,
            "novo_dado": novo_dado,
            "aplicado": novo_dado > menor_dado,
        }

    if params.get("rerolar_uma_habilidade_mantendo_maior"):
        idx_menor = min(range(len(totais)), key=lambda i: totais[i])
        nova_totais, nova_bruta, nova_mantida = _rolar_conjunto_dados(
            rng, dados_qtd, faces, descartar, 1
        )
        anterior = totais[idx_menor]
        novo_val = nova_totais[0]
        if novo_val > anterior:
            totais[idx_menor] = novo_val
            dados_brutos[idx_menor] = nova_bruta[0]
            dados_mantidos[idx_menor] = nova_mantida[0]
        detalhes_extras["rerolagem_habilidade"] = {
            "indice": idx_menor,
            "anterior": anterior,
            "novo_valor": novo_val,
            "mantido": max(anterior, novo_val),
        }

    resultado: dict[str, Any] = {
        "metodo": metodo,
        "nome": definicao["nome"],
        "categoria": categoria,
        "distribuicao_livre": bool(definicao["distribuicao_livre"]),
        "valores": totais,
        "dados_brutos": dados_brutos,
        "dados_mantidos": dados_mantidos,
        "detalhes": detalhes_extras,
    }

    ordem_fixa = definicao.get("ordem_fixa")
    if ordem_fixa:
        em_ordem = {str(atr): int(totais[i]) for i, atr in enumerate(ordem_fixa)}
        if params.get("trocar_duas_habilidades") and troca_organico is not None:
            if len(troca_organico) != 2:
                raise ValueError("troca_organico deve conter exatamente dois atributos.")
            atr_a, atr_b = (str(troca_organico[0]).strip().lower(), str(troca_organico[1]).strip().lower())
            if atr_a not in em_ordem or atr_b not in em_ordem:
                raise ValueError(f"Atributos inválidos para troca: {troca_organico!r}")
            em_ordem[atr_a], em_ordem[atr_b] = em_ordem[atr_b], em_ordem[atr_a]
            resultado["troca_aplicada"] = [atr_a, atr_b]
        resultado["atributos_em_ordem"] = em_ordem

    return resultado


def sugerir_alocacao_atributos(
    valores: list[int] | tuple[int, ...],
    prioridades: list[str] | tuple[str, ...],
) -> dict[str, int]:
    """Aloca 6 valores numéricos em ordem decrescente seguindo a prioridade de atributos."""
    if len(valores) != len(ORDEM_ATRIBUTOS):
        raise ValueError(
            f"Esperados {len(ORDEM_ATRIBUTOS)} valores para alocação, recebidos {len(valores)}."
        )
    ordem = _normalizar_prioridades(prioridades)
    valores_ord = sorted((int(v) for v in valores), reverse=True)
    return {atr: valores_ord[idx] for idx, atr in enumerate(ordem)}


def sugerir_point_buy(
    prioridades: list[str] | tuple[str, ...],
    pontos_disponiveis: int = 25,
) -> dict[str, Any]:
    """Sugere uma distribuição válida de Compra por Pontos seguindo as prioridades."""
    cfg = carregar_atributos()["compra_por_pontos"]
    valor_inicial = int(cfg["valor_inicial"])
    maximo = int(cfg["valor_maximo"])
    tabela = {int(k): int(v) for k, v in cfg["tabela_custos"].items()}
    orcamento = int(pontos_disponiveis)
    if orcamento < 0:
        raise ValueError(f"Orçamento de pontos inválido: {pontos_disponiveis!r}")

    ordem = _normalizar_prioridades(prioridades)
    atributos = {atr: valor_inicial for atr in ORDEM_ATRIBUTOS}
    restante = orcamento

    # Fase 1: buscar alvos equilibrados (15, 14, 13, 12, 10, 8) conforme prioridade
    alvos_base = (15, 14, 13, 12, 10, 8)
    for idx, atr in enumerate(ordem):
        alvo = alvos_base[idx]
        while atributos[atr] < alvo:
            atual = atributos[atr]
            custo_delta = tabela[atual + 1] - tabela[atual]
            if custo_delta > restante:
                break
            atributos[atr] = atual + 1
            restante -= custo_delta

    # Fase 2: investir pontos extras (ex.: 28 ou 32 pontos) respeitando a prioridade
    while restante > 0:
        progrediu = False
        for atr in ordem:
            atual = atributos[atr]
            if atual >= maximo:
                continue
            custo_delta = tabela[atual + 1] - tabela[atual]
            if custo_delta <= restante:
                atributos[atr] = atual + 1
                restante -= custo_delta
                progrediu = True
                break
        if not progrediu:
            break

    validacao = calcular_custo_point_buy(atributos, pontos_disponiveis=orcamento)
    return {
        "atributos": atributos,
        **validacao,
    }


def calcular_atributos_finais(
    atributos_base: dict[str, int],
    raca_id: str | None = None,
    nivel: int = 1,
    aumentos_nivel: dict[str, int] | None = None,
    modificadores_extras: dict[str, list[Modificador | dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Calcula os atributos finais aplicando raça, aumentos por nível e bônus tipados."""
    niv = int(nivel)
    if niv < 1:
        raise ValueError(f"Nível inválido: {nivel!r}. Deve ser >= 1.")

    if not isinstance(atributos_base, dict):
        raise TypeError("atributos_base deve ser um dicionário com os 6 atributos.")

    for atr in ORDEM_ATRIBUTOS:
        if atr not in atributos_base:
            raise ValueError(f"Atributo base ausente: {atr}.")
        if int(atributos_base[atr]) < 1:
            raise ValueError(f"Atributo base {atr} ({atributos_base[atr]}) deve ser >= 1.")

    raca_dados: dict[str, Any] | None = None
    ajustes_raciais: dict[str, int] = {}
    raca_nome = ""
    if raca_id:
        racas = mapa_racas()
        if raca_id not in racas:
            raise ValueError(f"Raça desconhecida: {raca_id!r}")
        raca_dados = racas[raca_id]
        raca_nome = str(raca_dados.get("nome") or raca_id)
        ajustes_raciais = {
            str(k): int(v) for k, v in (raca_dados.get("ajustes_atributos") or {}).items()
        }

    max_aumentos = aumentos_permitidos_por_nivel(niv)
    aumentos_norm: dict[str, int] = {}
    if aumentos_nivel:
        for atr, qtd in aumentos_nivel.items():
            chave = str(atr).strip().lower()
            if chave not in ORDEM_ATRIBUTOS:
                raise ValueError(f"Atributo desconhecido em aumentos_nivel: {atr!r}")
            qtd_int = int(qtd)
            if qtd_int < 0:
                raise ValueError(f"Aumento de nível para {chave} não pode ser negativo: {qtd_int}.")
            if qtd_int > 0:
                aumentos_norm[chave] = qtd_int

    total_aumentos = sum(aumentos_norm.values())
    if total_aumentos > max_aumentos:
        raise ValueError(
            f"Total de aumentos ({total_aumentos}) excede o permitido no nível {niv} ({max_aumentos})."
        )

    extras = modificadores_extras or {}
    atributos_calculados: dict[str, dict[str, Any]] = {}
    soma_modificadores = 0

    for atr in ORDEM_ATRIBUTOS:
        base_val = int(atributos_base[atr])
        acum = AcumuladorBonus()

        ajuste_raca = ajustes_raciais.get(atr, 0)
        ajuste_raca_efetivo = ajuste_raca
        piso_racial_aplicado = False
        # Regra oficial do Livro do Jogador: penalidade racial em Inteligência não reduz abaixo de 3
        if atr == "inteligencia" and ajuste_raca < 0:
            if base_val >= 3 and (base_val + ajuste_raca) < 3:
                ajuste_raca_efetivo = 3 - base_val
                piso_racial_aplicado = True
            elif base_val < 3:
                ajuste_raca_efetivo = 0
                piso_racial_aplicado = True

        if ajuste_raca_efetivo != 0:
            acum.adicionar(ajuste_raca_efetivo, tipo="racial", fonte=f"Raça: {raca_nome}")

        aumento = aumentos_norm.get(atr, 0)
        if aumento > 0:
            acum.adicionar(aumento, tipo="sem_tipo", fonte="Aumento por Nível")

        for mod in extras.get(atr, ()):
            acum.adicionar_modificador(mod)

        res = acum.resolver(base=base_val)
        total_bruto = res["total"]

        total_final = max(1, total_bruto)
        piso_aplicado = piso_racial_aplicado or (total_final != total_bruto)
        modificador = calcular_modificador(total_final)
        soma_modificadores += modificador

        atributos_calculados[atr] = {
            "base": base_val,
            "total": total_final,
            "modificador": modificador,
            "piso_minimo_aplicado": piso_aplicado,
            "calculo": res,
        }

    return {
        "raca_id": raca_id,
        "nivel": niv,
        "aumentos_permitidos": max_aumentos,
        "aumentos_utilizados": total_aumentos,
        "soma_modificadores": soma_modificadores,
        "atributos": atributos_calculados,
    }
