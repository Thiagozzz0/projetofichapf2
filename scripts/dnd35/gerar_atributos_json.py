"""Gerador e validador de dados/dnd35/atributos.json a partir de ref/3.5/Estilos de Rolagens de Atributos.pdf (pp. 169–170)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_SAIDA = RAIZ_PROJETO / "dados" / "dnd35" / "atributos.json"

ORDEM_ATRIBUTOS = ["forca", "destreza", "constituicao", "inteligencia", "sabedoria", "carisma"]
CATEGORIAS_VALIDAS = {"rolagem", "compra_pontos", "arranjo_fixo"}


def _metodo_rolagem(
    id_metodo: str,
    numero_variacao: int | None,
    nome: str,
    dados_por_habilidade: int,
    faces: int,
    descartar_menores: int,
    distribuicao_livre: bool,
    descricao: str,
    *,
    rolagem_extra_menor_dado_uma_vez: bool = False,
    rerolar_uma_habilidade_mantendo_maior: bool = False,
    trocar_duas_habilidades: bool = False,
    regra_rerolagem_completa: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Constrói um método de geração por rolagem de dados."""
    return {
        "id": id_metodo,
        "numero_variacao": numero_variacao,
        "nome": nome,
        "categoria": "rolagem",
        "distribuicao_livre": distribuicao_livre,
        "ordem_fixa": None if distribuicao_livre else list(ORDEM_ATRIBUTOS),
        "parametros": {
            "dados": f"{dados_por_habilidade}d{faces}",
            "dados_por_habilidade": dados_por_habilidade,
            "faces": faces,
            "descartar_menores": descartar_menores,
            "quantidade_jogadas": 6,
            "rolagem_extra_menor_dado_uma_vez": rolagem_extra_menor_dado_uma_vez,
            "rerolar_uma_habilidade_mantendo_maior": rerolar_uma_habilidade_mantendo_maior,
            "trocar_duas_habilidades": trocar_duas_habilidades,
            "regra_rerolagem_completa": regra_rerolagem_completa,
        },
        "descricao": descricao,
    }


def _metodo_compra_pontos(
    id_metodo: str,
    numero_variacao: int,
    nome: str,
    pontos_disponiveis: int | list[int],
    descricao: str,
    *,
    perfis_campanha: list[str] | None = None,
) -> dict[str, Any]:
    """Constrói um método de geração por compra de pontos."""
    return {
        "id": id_metodo,
        "numero_variacao": numero_variacao,
        "nome": nome,
        "categoria": "compra_pontos",
        "distribuicao_livre": True,
        "ordem_fixa": None,
        "parametros": {
            "valor_inicial": 8,
            "valor_minimo": 8,
            "valor_maximo": 18,
            "pontos_disponiveis": pontos_disponiveis,
            "perfis_campanha": perfis_campanha or [],
            "usa_tabela_custos_padrao": True,
        },
        "descricao": descricao,
    }


def _metodo_arranjo_fixo(
    id_metodo: str,
    numero_variacao: int,
    nome: str,
    valores: list[int],
    descricao: str,
) -> dict[str, Any]:
    """Constrói um método de geração por arranjo fixo de valores."""
    return {
        "id": id_metodo,
        "numero_variacao": numero_variacao,
        "nome": nome,
        "categoria": "arranjo_fixo",
        "distribuicao_livre": True,
        "ordem_fixa": None,
        "parametros": {
            "valores": valores,
        },
        "descricao": descricao,
    }


def construir_atributos() -> dict[str, Any]:
    """Monta a estrutura completa de dados/dnd35/atributos.json."""
    tabela_custos = {
        "8": 0,
        "9": 1,
        "10": 2,
        "11": 3,
        "12": 4,
        "13": 5,
        "14": 6,
        "15": 8,
        "16": 10,
        "17": 13,
        "18": 16,
    }

    orcamentos_campanha = [
        {"id": "campanha_poder_reduzido", "nome": "Campanha de poder reduzido", "pontos": 15},
        {"id": "campanha_desafiadora", "nome": "Campanha desafiadora", "pontos": 22},
        {"id": "padrao", "nome": "Compra por Pontos Padrão", "pontos": 25},
        {"id": "campanha_dificil", "nome": "Campanha difícil", "pontos": 28},
        {"id": "campanha_poder_elevado", "nome": "Campanha de poder elevado", "pontos": 32},
    ]

    metodos = [
        _metodo_rolagem(
            "padrao_4d6_descarta_menor",
            None,
            "Método Padrão (4d6, descarta o menor)",
            4,
            6,
            1,
            True,
            "Jogar 4d6 seis vezes, descartar o menor resultado de cada jogada e distribuir os seis totais entre as habilidades conforme desejar (Livro do Jogador).",
        ),
        _metodo_compra_pontos(
            "compra_por_pontos_padrao",
            1,
            "Compra por Pontos Padrão",
            25,
            "Todas as habilidades começam no valor 8 e o jogador distribui 25 pontos conforme a tabela de custos (1 ponto até 14; custo progressivo de 15 a 18).",
            perfis_campanha=["padrao"],
        ),
        _metodo_compra_pontos(
            "compra_por_pontos_opcional",
            2,
            "Método Opcional de Compra por Pontos",
            [15, 22, 28, 32],
            "Usa a mesma tabela da Compra por Pontos Padrão, variando o orçamento conforme o nível de poder da campanha (15, 22, 28 ou 32 pontos).",
            perfis_campanha=[
                "campanha_poder_reduzido",
                "campanha_desafiadora",
                "campanha_dificil",
                "campanha_poder_elevado",
            ],
        ),
        _metodo_arranjo_fixo(
            "valores_de_elite",
            3,
            "Valores de Elite",
            [15, 14, 13, 12, 10, 8],
            "Distribua os valores fixos 15, 14, 13, 12, 10 e 8 entre as seis habilidades conforme desejar (método padrão dos exemplos de PdMs do Capítulo 4).",
        ),
        _metodo_rolagem(
            "jogada_flutuante",
            4,
            "Jogada Flutuante",
            4,
            6,
            1,
            True,
            "Jogue 4d6 seis vezes descartando o menor resultado. Uma única vez durante todo o processo, pode-se jogar novamente o dado que obtiver o menor resultado. Distribuição livre.",
            rolagem_extra_menor_dado_uma_vez=True,
        ),
        _metodo_rolagem(
            "personagens_organicos",
            5,
            "Personagens Orgânicos",
            4,
            6,
            1,
            False,
            "Jogue 4d6 seis vezes descartando o menor resultado e atribua na ordem (FOR, DES, CON, INT, SAB, CAR). Jogue novamente uma habilidade à escolha mantendo o maior valor e depois troque os valores entre duas habilidades.",
            rerolar_uma_habilidade_mantendo_maior=True,
            trocar_duas_habilidades=True,
        ),
        _metodo_rolagem(
            "personagens_padrao_personalizados",
            6,
            "Personagens Padrão Personalizados",
            3,
            6,
            0,
            True,
            "Jogue 3d6 seis vezes e distribua livremente. Re-role todo o conjunto se a soma dos modificadores for <= -3 ou se nenhuma habilidade for >= 12.",
            regra_rerolagem_completa={
                "soma_modificadores_min_exclusiva": -3,
                "maior_atributo_min": 12,
            },
        ),
        _metodo_rolagem(
            "personagens_padrao_aleatorios",
            7,
            "Personagens Padrão Aleatórios",
            3,
            6,
            0,
            False,
            "Jogue 3d6 seis vezes e atribua em ordem (FOR, DES, CON, INT, SAB, CAR). Re-role todo o conjunto se a soma dos modificadores for <= -3 ou se nenhuma habilidade for >= 12.",
            regra_rerolagem_completa={
                "soma_modificadores_min_exclusiva": -3,
                "maior_atributo_min": 12,
            },
        ),
        _metodo_rolagem(
            "personagens_poderosos",
            8,
            "Personagens Poderosos",
            5,
            6,
            2,
            True,
            "Jogue 5d6 seis vezes, descartando sempre os dois resultados menores, e distribua livremente. Re-role todo o conjunto se a soma dos modificadores for <= +2 ou se nenhuma habilidade for >= 15.",
            regra_rerolagem_completa={
                "soma_modificadores_min_exclusiva": 2,
                "maior_atributo_min": 15,
            },
        ),
    ]

    return {
        "metadados": {
            "sistema": "Dungeons & Dragons 3.5",
            "edicao": "Livro do Mestre (Edição Revisada em Português)",
            "capitulo": "Capítulo 6: Personagens — Valores de Habilidades",
            "paginas": "169–170",
            "fonte_pdf": "ref/3.5/Estilos de Rolagens de Atributos.pdf",
        },
        "regras_base": {
            "ordem_atributos": list(ORDEM_ATRIBUTOS),
            "formula_modificador": "floor((valor - 10) / 2)",
            "niveis_aumento_atributo": [4, 8, 12, 16, 20],
        },
        "compra_por_pontos": {
            "valor_inicial": 8,
            "valor_minimo": 8,
            "valor_maximo": 18,
            "tabela_custos": tabela_custos,
            "orcamentos_campanha": orcamentos_campanha,
        },
        "metodos": metodos,
        "nota_rpga": (
            "No programa de campanhas administrado pela RPGA Network, os PJs utilizam o método de compra por pontos padrão (25 pontos); "
            "campanhas anteriores como Living Greyhawk utilizavam o método opcional com 28 pontos."
        ),
    }


def validar_atributos(dados: dict[str, Any]) -> list[str]:
    """Valida a integridade matemática e estrutural de dados/dnd35/atributos.json."""
    erros: list[str] = []

    if dados["regras_base"]["ordem_atributos"] != ORDEM_ATRIBUTOS:
        erros.append("ordem_atributos diverge dos 6 atributos padrão.")

    compra = dados["compra_por_pontos"]
    tabela = compra["tabela_custos"]
    chaves_esperadas = [str(v) for v in range(8, 19)]
    if list(tabela.keys()) != chaves_esperadas:
        erros.append(f"Chaves de tabela_custos divergentes: {list(tabela.keys())}")
    elif tabela["8"] != 0:
        erros.append(f"Custo do valor base 8 deve ser 0, encontrado {tabela['8']}")
    else:
        valores_custo = [tabela[k] for k in chaves_esperadas]
        if any(valores_custo[i] >= valores_custo[i + 1] for i in range(len(valores_custo) - 1)):
            erros.append(f"tabela_custos não é estritamente crescente: {valores_custo}")

    orcamentos = compra["orcamentos_campanha"]
    perfis_validos = {o["id"] for o in orcamentos}
    pontos_orcamentos = [o["pontos"] for o in orcamentos]
    if pontos_orcamentos != [15, 22, 25, 28, 32]:
        erros.append(f"Orçamentos de campanha divergentes: {pontos_orcamentos}")

    metodos = dados["metodos"]
    if len(metodos) != 9:
        erros.append(f"Esperados 9 métodos oficiais, encontrado {len(metodos)}")

    ids_vistos: set[str] = set()
    for m in metodos:
        mid = m["id"]
        if mid in ids_vistos:
            erros.append(f"ID de método duplicado: {mid}")
        ids_vistos.add(mid)

        cat = m["categoria"]
        if cat not in CATEGORIAS_VALIDAS:
            erros.append(f"Categoria inválida em {mid}: {cat}")
            continue

        params = m["parametros"]
        if cat == "rolagem":
            if params["dados_por_habilidade"] <= params["descartar_menores"]:
                erros.append(f"Rolagem inválida em {mid}: dados <= descartados")
            if m["distribuicao_livre"] and m["ordem_fixa"] is not None:
                erros.append(f"Método livre {mid} não deveria ter ordem_fixa")
            if not m["distribuicao_livre"] and m["ordem_fixa"] != ORDEM_ATRIBUTOS:
                erros.append(f"Método em ordem {mid} sem ordem_fixa completa")
        elif cat == "compra_pontos":
            for pid in params["perfis_campanha"]:
                if pid not in perfis_validos:
                    erros.append(f"Método {mid} referencia perfil inexistente: {pid}")
        elif cat == "arranjo_fixo":
            vals = params["valores"]
            if len(vals) != 6:
                erros.append(f"Arranjo fixo {mid} deve ter 6 valores, encontrado {len(vals)}")
            else:
                custo_total = sum(tabela[str(v)] for v in vals)
                if custo_total != 25:
                    erros.append(f"Arranjo de elite deve equivaler a 25 pontos, encontrado {custo_total}")

    return erros


def main() -> None:
    """Gera e valida dados/dnd35/atributos.json."""
    dados = construir_atributos()
    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    CAMINHO_SAIDA.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    recarregado = json.loads(CAMINHO_SAIDA.read_text(encoding="utf-8"))
    erros = validar_atributos(recarregado)
    if erros:
        for e in erros:
            print(f"ERRO: {e}")
        raise SystemExit(1)

    print(
        f"atributos.json gerado e validado com sucesso! "
        f"({len(recarregado['metodos'])} métodos oficiais, "
        f"{len(recarregado['compra_por_pontos']['orcamentos_campanha'])} perfis de campanha)"
    )


if __name__ == "__main__":
    main()
