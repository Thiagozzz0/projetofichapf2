"""Gerador e validador de dados/dnd35/equipamentos.json a partir de ref/3.5/3.5 Equipamentos.pdf (pp. 111–132)."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_SAIDA = RAIZ_PROJETO / "dados" / "dnd35" / "equipamentos.json"
CAMINHO_CLASSES = RAIZ_PROJETO / "dados" / "dnd35" / "classes.json"
CAMINHO_PERICIAS = RAIZ_PROJETO / "dados" / "dnd35" / "pericias.json"

PROFICIENCIAS_VALIDAS = {"simples", "comum", "exotica"}
CATEGORIAS_USO_VALIDAS = {
    "desarmado",
    "leve_corpo_a_corpo",
    "uma_mao_corpo_a_corpo",
    "duas_maos_corpo_a_corpo",
    "ataque_a_distancia",
    "municao",
}
CATEGORIAS_ARMADURA_VALIDAS = {"leve", "media", "pesada"}
CATEGORIAS_ITENS_VALIDAS = {
    "equipamento_de_aventura",
    "substancias_e_itens_especiais",
    "ferramentas_e_kits_de_pericia",
    "roupas",
    "alimentos_bebidas_hospedagem",
    "montarias_e_equipamentos",
    "transporte",
    "servicos_e_magias",
}


def _slugify(texto: str) -> str:
    """Converte um nome em identificador snake_case ASCII."""
    normalizado = unicodedata.normalize("NFKD", texto)
    sem_acentos = "".join(c for c in normalizado if not unicodedata.combining(c))
    return re.sub(r"[^a-zA-Z0-9]+", "_", sem_acentos.lower()).strip("_")


def _parse_decisivo(decisivo: str) -> tuple[int | None, int | None, int | None]:
    """Extrai margem de ameaça e multiplicador(es) de decisivo a partir da notação da Tabela 7-5."""
    if decisivo in {"—", "-", ""}:
        return None, None, None
    if decisivo == "x3/x4":
        return 20, 3, 4
    match = re.fullmatch(r"(?:(\d+)-\d+/)?x(\d+)", decisivo)
    if not match:
        raise ValueError(f"Formato de decisivo inválido: {decisivo!r}")
    margem = int(match.group(1)) if match.group(1) else 20
    mult = int(match.group(2))
    return margem, mult, None


def _arma(
    nome: str,
    proficiencia: str,
    categoria_uso: str,
    custo_texto: str,
    custo_po: float | None,
    dano_p: str | None,
    dano_m: str | None,
    decisivo: str,
    incremento_distancia_m: int | None,
    peso_kg: float | None,
    tipos_dano: list[str],
    *,
    id_custom: str | None = None,
    custo_especial: str | None = None,
    peso_especial: str | None = None,
    modo_tipos_dano: str | None = None,
    dano_nao_letal: bool = False,
    propriedades: list[str] | None = None,
    quantidade_por_compra: int | None = None,
    compativel_com: list[str] | None = None,
    resumo: str | None = None,
    observacao: str | None = None,
) -> dict[str, Any]:
    """Constrói uma entrada normalizada de arma ou munição da Tabela 7-5."""
    margem, mult, mult_sec = _parse_decisivo(decisivo)
    if modo_tipos_dano is None:
        modo = "unico" if len(tipos_dano) == 1 else None
    else:
        modo = modo_tipos_dano
    return {
        "id": id_custom or _slugify(nome),
        "nome": nome,
        "proficiencia": proficiencia,
        "categoria_uso": categoria_uso,
        "custo_texto": custo_texto,
        "custo_po": custo_po,
        "custo_especial": custo_especial,
        "dano_p": dano_p,
        "dano_m": dano_m,
        "dano_nao_letal": dano_nao_letal,
        "decisivo": decisivo,
        "margem_ameaca": margem,
        "multiplicador_decisivo": mult,
        "multiplicador_secundario": mult_sec,
        "incremento_distancia_m": incremento_distancia_m,
        "peso_kg": peso_kg,
        "peso_especial": peso_especial,
        "tipos_dano": tipos_dano,
        "modo_tipos_dano": modo,
        "propriedades": propriedades or [],
        "quantidade_por_compra": quantidade_por_compra,
        "compativel_com": compativel_com or [],
        "resumo": resumo,
        "observacao": observacao,
    }


def _armadura(
    nome: str,
    categoria: str,
    custo_texto: str,
    custo_po: float,
    bonus_ca: int,
    bonus_max_destreza: int,
    penalidade_armadura: int,
    falha_magia_arcana_pct: int,
    deslocamento_base_9m: float,
    deslocamento_base_6m: float,
    peso_kg: float,
    metalica: bool,
    *,
    id_custom: str | None = None,
    nome_alternativo: str | None = None,
    inclui: str | None = None,
    resumo: str | None = None,
) -> dict[str, Any]:
    """Constrói uma entrada normalizada de armadura da Tabela 7-6."""
    return {
        "id": id_custom or _slugify(nome),
        "nome": nome,
        "nome_alternativo": nome_alternativo,
        "categoria": categoria,
        "custo_texto": custo_texto,
        "custo_po": custo_po,
        "bonus_ca": bonus_ca,
        "bonus_max_destreza": bonus_max_destreza,
        "penalidade_armadura": penalidade_armadura,
        "falha_magia_arcana_pct": falha_magia_arcana_pct,
        "deslocamento_base_9m": deslocamento_base_9m,
        "deslocamento_base_6m": deslocamento_base_6m,
        "multiplicador_corrida": 3 if categoria == "pesada" else 4,
        "peso_kg": peso_kg,
        "metalica": metalica,
        "inclui": inclui,
        "resumo": resumo,
    }


def _escudo(
    nome: str,
    material: str,
    custo_texto: str,
    custo_po: float,
    bonus_ca: int,
    bonus_max_destreza: int | None,
    penalidade_armadura: int,
    falha_magia_arcana_pct: int,
    peso_kg: float,
    *,
    id_custom: str | None = None,
    aceita_cravos: bool = True,
    ataque_com_escudo: bool = True,
    arma_ataque_id: str | None = None,
    resumo: str | None = None,
    observacao: str | None = None,
) -> dict[str, Any]:
    """Constrói uma entrada normalizada de escudo da Tabela 7-6."""
    return {
        "id": id_custom or _slugify(nome),
        "nome": nome,
        "material": material,
        "custo_texto": custo_texto,
        "custo_po": custo_po,
        "bonus_ca": bonus_ca,
        "bonus_max_destreza": bonus_max_destreza,
        "penalidade_armadura": penalidade_armadura,
        "falha_magia_arcana_pct": falha_magia_arcana_pct,
        "peso_kg": peso_kg,
        "aceita_cravos": aceita_cravos,
        "ataque_com_escudo": ataque_com_escudo,
        "arma_ataque_id": arma_ataque_id,
        "resumo": resumo,
        "observacao": observacao,
    }


def _item(
    nome: str,
    categoria: str,
    custo_texto: str,
    custo_po: float | None,
    peso_kg: float | None,
    *,
    id_custom: str | None = None,
    subgrupo: str | None = None,
    custo_formula: str | None = None,
    peso_quarto_para_pequenos: bool = False,
    bonus_pericia: list[dict[str, Any]] | None = None,
    resumo: str | None = None,
    observacao: str | None = None,
) -> dict[str, Any]:
    """Constrói um item, serviço ou conjuração da Tabela 7-8."""
    return {
        "id": id_custom or _slugify(nome),
        "nome": nome,
        "categoria": categoria,
        "subgrupo": subgrupo,
        "custo_texto": custo_texto,
        "custo_po": custo_po,
        "custo_formula": custo_formula,
        "peso_kg": peso_kg,
        "peso_quarto_para_pequenos": peso_quarto_para_pequenos,
        "bonus_pericia": bonus_pericia or [],
        "resumo": resumo,
        "observacao": observacao,
    }


def _bonus(
    pericia_id: str,
    valor: int,
    *,
    tipo: str = "circunstancia",
    condicao: str | None = None,
) -> dict[str, Any]:
    """Representa um bônus ou penalidade em perícia concedido por equipamento."""
    return {
        "pericia_id": pericia_id,
        "valor": valor,
        "tipo": tipo,
        "condicao": condicao,
    }


def _regras_gerais() -> dict[str, Any]:
    """Retorna as tabelas e regras gerais do Capítulo 7."""
    return {
        "disponibilidade": {
            "limite_item_nao_listado_po": 3000,
            "regra_venda_padrao": "Itens comuns, armas e armaduras podem ser vendidos pela metade (50%) do preço indicado; bens de troca são negociados pelo valor integral.",
        },
        "roupa_inicial_gratuita": [
            "Traje de artesão",
            "Traje de entretenimento",
            "Traje de explorador",
            "Traje de monge",
            "Traje de plebeu",
            "Traje de sábio",
            "Traje de viajante",
        ],
        "recursos_iniciais_por_classe": [
            {"classe_id": "barbaro", "nome": "Bárbaro", "rolagem": "4d4 x 10 PO", "media_po": 100.0},
            {"classe_id": "bardo", "nome": "Bardo", "rolagem": "4d4 x 10 PO", "media_po": 100.0},
            {"classe_id": "clerigo", "nome": "Clérigo", "rolagem": "5d4 x 10 PO", "media_po": 125.0},
            {"classe_id": "druida", "nome": "Druida", "rolagem": "2d4 x 10 PO", "media_po": 50.0},
            {"classe_id": "feiticeiro", "nome": "Feiticeiro", "rolagem": "3d4 x 10 PO", "media_po": 75.0},
            {"classe_id": "guerreiro", "nome": "Guerreiro", "rolagem": "6d4 x 10 PO", "media_po": 150.0},
            {"classe_id": "ladino", "nome": "Ladino", "rolagem": "5d4 x 10 PO", "media_po": 125.0},
            {"classe_id": "mago", "nome": "Mago", "rolagem": "3d4 x 10 PO", "media_po": 75.0},
            {"classe_id": "monge", "nome": "Monge", "rolagem": "5d4 PO", "media_po": 12.5, "media_texto": "12 PO, 5 PP"},
            {"classe_id": "paladino", "nome": "Paladino", "rolagem": "6d4 x 10 PO", "media_po": 150.0},
            {"classe_id": "ranger", "nome": "Ranger", "rolagem": "6d4 x 10 PO", "media_po": 150.0},
        ],
        "moedas": {
            "peso_por_moeda_gramas": 10,
            "moedas_por_kg": 100,
            "tabela_7_2": [
                {"id": "pc", "nome": "Peça de Cobre (PC)", "sigla": "PC", "valor_em_pc": 1, "valor_em_pp": 0.1, "valor_em_po": 0.01, "valor_em_pl": 0.001},
                {"id": "pp", "nome": "Peça de Prata (PP)", "sigla": "PP", "valor_em_pc": 10, "valor_em_pp": 1, "valor_em_po": 0.1, "valor_em_pl": 0.01},
                {"id": "po", "nome": "Peça de Ouro (PO)", "sigla": "PO", "valor_em_pc": 100, "valor_em_pp": 10, "valor_em_po": 1, "valor_em_pl": 0.1},
                {"id": "pl", "nome": "Peça de Platina (PL)", "sigla": "PL", "valor_em_pc": 1000, "valor_em_pp": 100, "valor_em_po": 10, "valor_em_pl": 1},
            ],
        },
        "bens_de_troca": [
            {"item": "Trigo, 1 kg", "custo_texto": "2 PC", "custo_po": 0.02},
            {"item": "Farinha, 1 kg, ou uma galinha", "custo_texto": "4 PC", "custo_po": 0.04},
            {"item": "Ferro, 1 kg", "custo_texto": "2 PP", "custo_po": 0.2},
            {"item": "Tabaco ou cobre, 1 kg", "custo_texto": "1 PO", "custo_po": 1.0},
            {"item": "Canela, 0,5 kg, ou um bode", "custo_texto": "1 PO", "custo_po": 1.0},
            {"item": "Gengibre ou pimenta, 0,5 kg, ou uma ovelha", "custo_texto": "2 PO", "custo_po": 2.0},
            {"item": "Um porco", "custo_texto": "3 PO", "custo_po": 3.0},
            {"item": "Linho, 1 m²", "custo_texto": "4 PO", "custo_po": 4.0},
            {"item": "Sal ou prata, 0,5 kg", "custo_texto": "5 PO", "custo_po": 5.0},
            {"item": "Seda, 1 m², ou uma vaca", "custo_texto": "10 PO", "custo_po": 10.0},
            {"item": "Açafrão ou alho, 0,5 kg, ou um boi", "custo_texto": "15 PO", "custo_po": 15.0},
            {"item": "Ouro, 0,5 kg", "custo_texto": "50 PO", "custo_po": 50.0},
            {"item": "Platina, 0,5 kg", "custo_texto": "500 PO", "custo_po": 500.0},
        ],
        "escala_dano_armas": [
            {"media": "1d2", "miuda": "—", "grande": "1d3"},
            {"media": "1d3", "miuda": "1", "grande": "1d4"},
            {"media": "1d4", "miuda": "1d2", "grande": "1d6"},
            {"media": "1d6", "miuda": "1d3", "grande": "1d8"},
            {"media": "1d8", "miuda": "1d4", "grande": "2d6"},
            {"media": "1d10", "miuda": "1d6", "grande": "2d8"},
            {"media": "1d12", "miuda": "1d8", "grande": "3d6"},
            {"media": "2d4", "miuda": "1d10", "grande": "2d6"},
            {"media": "2d6", "miuda": "1d12", "grande": "3d6"},
            {"media": "2d8", "miuda": "2d4", "grande": "3d8"},
            {"media": "2d10", "miuda": "2d6", "grande": "4d8"},
        ],
        "obras_primas": {
            "arma": {
                "bonus_ataque_melhoria": 1,
                "custo_adicional_po": 300,
                "custo_adicional_arma_dupla_po": 600,
                "custo_adicional_por_municao_po": 6,
                "observacao": "Não pode ser adicionada após a fabricação; bônus de melhoria não acumula com armas mágicas; armas mágicas já são obras-primas.",
            },
            "armadura_ou_escudo": {
                "reducao_penalidade_armadura": 1,
                "custo_adicional_po": 150,
                "concede_bonus_ataque_ou_dano": False,
                "observacao": "Reduz a penalidade de armadura em 1 ponto (mínimo 0); armaduras e escudos mágicos já são obras-primas.",
            },
        },
        "regras_armas_e_combate": {
            "penalidade_sem_talento": -4,
            "tamanho_inadequado_penalidade_por_categoria": -2,
            "arma_grande_multiplicador_custo": 2,
            "arma_pequena_multiplicador_peso": 0.5,
            "arma_grande_multiplicador_peso": 2.0,
            "arremesso_sem_incremento_penalidade": -4,
            "arremesso_sem_incremento_alcance_m": 3,
            "alcance_maximo_incrementos": {"arremesso": 5, "disparo": 10},
            "municao_perdida_se_errar_pct": 50,
            "armas_improvisadas": {
                "penalidade_ataque": -4,
                "decisivo": "19-20/x2",
                "incremento_distancia_m": 3,
            },
        },
        "armaduras_criaturas_incomuns": [
            {"tamanho": "Miúdo ou menor", "humanoide_custo": 0.5, "humanoide_peso": 0.1, "nao_humanoide_custo": 1.0, "nao_humanoide_peso": 0.1, "observacao": "Divida o bônus de armadura por 2."},
            {"tamanho": "Pequeno", "humanoide_custo": 1.0, "humanoide_peso": 0.5, "nao_humanoide_custo": 2.0, "nao_humanoide_peso": 0.5},
            {"tamanho": "Médio", "humanoide_custo": 1.0, "humanoide_peso": 1.0, "nao_humanoide_custo": 2.0, "nao_humanoide_peso": 1.0},
            {"tamanho": "Grande", "humanoide_custo": 2.0, "humanoide_peso": 2.0, "nao_humanoide_custo": 4.0, "nao_humanoide_peso": 2.0},
            {"tamanho": "Enorme", "humanoide_custo": 4.0, "humanoide_peso": 5.0, "nao_humanoide_custo": 8.0, "nao_humanoide_peso": 5.0},
            {"tamanho": "Imenso", "humanoide_custo": 8.0, "humanoide_peso": 8.0, "nao_humanoide_custo": 16.0, "nao_humanoide_peso": 8.0},
            {"tamanho": "Colossal", "humanoide_custo": 16.0, "humanoide_peso": 12.0, "nao_humanoide_custo": 32.0, "nao_humanoide_peso": 12.0},
        ],
        "vestindo_armadura": [
            {
                "grupo": "Escudo (qualquer)",
                "vestir": "1 ação de movimento",
                "vestir_rapidamente": "Inaplicável",
                "retirar": "1 ação de movimento",
                "penalidade_vestir_rapidamente": None,
            },
            {
                "grupo": "Acolchoada, couro, gibão de peles, couro batido ou camisão de cota de malha",
                "vestir": "1 minuto",
                "vestir_rapidamente": "5 rodadas",
                "retirar": "1 minuto (metade com auxílio)",
                "penalidade_vestir_rapidamente": "Reduz bônus de CA em 1 e piora penalidade de armadura em -1.",
            },
            {
                "grupo": "Peitoral de aço, brunea, cota de malha, cota de talas ou loriga segmentada",
                "vestir": "4 minutos (metade com auxílio)",
                "vestir_rapidamente": "1 minuto",
                "retirar": "1 minuto (metade com auxílio)",
                "penalidade_vestir_rapidamente": "Reduz bônus de CA em 1 e piora penalidade de armadura em -1.",
            },
            {
                "grupo": "Meia-armadura ou armadura de batalha",
                "vestir": "4 minutos (exige auxílio; sem ajuda só veste rapidamente)",
                "vestir_rapidamente": "4 minutos (metade com auxílio)",
                "retirar": "1d4+1 minutos (metade com auxílio)",
                "penalidade_vestir_rapidamente": "Reduz bônus de CA em 1 e piora penalidade de armadura em -1.",
            },
        ],
    }


def _armas() -> list[dict[str, Any]]:
    """Retorna todas as armas e munições da Tabela 7-5."""
    return [
        # Armas Simples — Ataque Desarmado
        _arma(
            "Ataque desarmado", "simples", "desarmado", "—", 0.0, "1d2", "1d3", "x2", None, 0.0, ["concussao"],
            dano_nao_letal=True,
            propriedades=["nao_letal", "sempre_arma_leve", "acuidade_permitida"],
            resumo="Dano por contusão (letal com Ataque Desarmado Aprimorado ou Monge); sempre considerada arma leve.",
        ),
        _arma(
            "Manopla", "simples", "desarmado", "2 PO", 2.0, "1d2", "1d3", "x2", None, 0.5, ["concussao"],
            propriedades=["sempre_arma_leve", "dano_letal_desarmado", "inclui_armadura_media_pesada_exceto_peitoral"],
            resumo="Permite causar dano letal em ataques desarmados; preço e peso por unidade.",
        ),
        # Armas Simples — Leves Corpo a Corpo
        _arma(
            "Adaga de soco", "simples", "leve_corpo_a_corpo", "2 PO", 2.0, "1d3", "1d4", "x3", None, 0.5, ["perfurante"],
            resumo="Adaga de empunhadura transversal com multiplicador decisivo x3.",
        ),
        _arma(
            "Adaga", "simples", "leve_corpo_a_corpo", "2 PO", 2.0, "1d3", "1d4", "19-20/x2", 3, 0.5, ["perfurante", "cortante"],
            modo_tipos_dano="ou",
            propriedades=["arremesso", "bonus_esconder_prestidigitacao_2"],
            resumo="+2 em Prestidigitação para esconder a adaga no corpo; pode ser arremessada.",
        ),
        _arma(
            "Foice curta", "simples", "leve_corpo_a_corpo", "6 PO", 6.0, "1d4", "1d6", "x2", None, 1.0, ["concussao", "perfurante"],
            modo_tipos_dano="e",
            propriedades=["imobilizacao"],
            resumo="Permite executar ataques de imobilização (pode soltá-la se falhar para não ser imobilizado).",
        ),
        _arma(
            "Maça leve", "simples", "leve_corpo_a_corpo", "5 PO", 5.0, "1d4", "1d6", "x2", None, 2.0, ["concussao"],
            resumo="Maça inteiramente metálica, difícil de quebrar.",
        ),
        _arma(
            "Manopla com cravos", "simples", "leve_corpo_a_corpo", "5 PO", 5.0, "1d3", "1d4", "x2", None, 0.5, ["perfurante"],
            propriedades=["imune_a_desarme"],
            resumo="Oponente não pode desarmar uma manopla com cravos; conta como ataque desarmado.",
        ),
        # Armas Simples — Uma Mão Corpo a Corpo
        _arma(
            "Clava", "simples", "uma_mao_corpo_a_corpo", "—", 0.0, "1d4", "1d6", "x2", 3, 1.5, ["concussao"],
            propriedades=["arremesso"],
            resumo="Clava simples de madeira sem custo; pode ser arremessada.",
        ),
        _arma(
            "Lança curta", "simples", "uma_mao_corpo_a_corpo", "1 PO", 1.0, "1d4", "1d6", "x2", 6, 1.5, ["perfurante"],
            propriedades=["arremesso"],
            resumo="Lança pequena o bastante para empunhar com uma única mão ou arremessar.",
        ),
        _arma(
            "Maça pesada", "simples", "uma_mao_corpo_a_corpo", "12 PO", 12.0, "1d6", "1d8", "x2", None, 4.0, ["concussao"],
            resumo="Maça pesada toda em metal.",
        ),
        _arma(
            "Maça-estrela", "simples", "uma_mao_corpo_a_corpo", "8 PO", 8.0, "1d6", "1d8", "x2", None, 3.0, ["concussao", "perfurante"],
            modo_tipos_dano="e",
            resumo="Combina impacto de clava com cravos perfurantes.",
        ),
        # Armas Simples — Duas Mãos Corpo a Corpo
        _arma(
            "Bordão", "simples", "duas_maos_corpo_a_corpo", "—", 0.0, "1d4/1d4", "1d6/1d6", "x2", None, 2.0, ["concussao"],
            propriedades=["arma_dupla", "especial_monge"],
            resumo="Arma dupla (mão hábil normal e inábil leve); arma especial para monges.",
        ),
        _arma(
            "Lança", "simples", "duas_maos_corpo_a_corpo", "2 PO", 2.0, "1d6", "1d8", "x3", 6, 3.0, ["perfurante"],
            propriedades=["arremesso", "dobro_dano_contra_investida"],
            resumo="Pode ser arremessada; causa o dobro do dano se preparada contra uma Investida.",
        ),
        _arma(
            "Lança longa", "simples", "duas_maos_corpo_a_corpo", "5 PO", 5.0, "1d6", "1d8", "x3", None, 4.5, ["perfurante"],
            propriedades=["arma_de_haste", "dobro_dano_contra_investida"],
            resumo="Arma de haste (alcance dobrado, não atinge adjacentes); dobra dano se preparada contra Investida.",
        ),
        # Armas Simples — Ataque à Distância e Munições
        _arma(
            "Azagaia", "simples", "ataque_a_distancia", "1 PO", 1.0, "1d4", "1d6", "x2", 9, 1.0, ["perfurante"],
            propriedades=["arremesso", "penalidade_corpo_a_corpo_4"],
            resumo="Lança leve de arremesso (-4 em combate corporal por ser improvisada).",
        ),
        _arma(
            "Besta leve", "simples", "ataque_a_distancia", "35 PO", 35.0, "1d6", "1d8", "19-20/x2", 24, 2.0, ["perfurante"],
            propriedades=["disparo", "recarga_acao_movimento"],
            resumo="Recarrega com ação de movimento (provoca AdO); pode disparar com uma mão (-2 ataque).",
        ),
        _arma(
            "Besta pesada", "simples", "ataque_a_distancia", "50 PO", 50.0, "1d8", "1d10", "19-20/x2", 36, 4.0, ["perfurante"],
            propriedades=["disparo", "recarga_acao_rodada_completa"],
            resumo="Recarrega com ação de rodada completa (provoca AdO); pode disparar com uma mão (-4 ataque).",
        ),
        _arma(
            "Virotes de besta (10)", "simples", "municao", "1 PO", 1.0, None, None, "—", None, 0.5, [],
            id_custom="virotes_de_besta_10",
            quantidade_por_compra=10,
            compativel_com=["besta_leve", "besta_pesada", "besta_leve_de_repeticao", "besta_pesada_de_repeticao", "besta_de_mao"],
            resumo="Caixa de madeira para 10 virotes (5 para bestas de repetição).",
            observacao="Também listada na Tabela 7-5 sob Besta leve, Besta pesada e Armas Exóticas de besta.",
        ),
        _arma(
            "Dardo", "simples", "ataque_a_distancia", "5 PP", 0.5, "1d3", "1d4", "x2", 6, 0.25, ["perfurante"],
            propriedades=["arremesso"],
            resumo="Arma de arremesso leve equilibrada.",
        ),
        _arma(
            "Funda", "simples", "ataque_a_distancia", "—", 0.0, "1d3", "1d4", "x2", 15, 0.0, ["concussao"],
            propriedades=["disparo", "usa_forca_no_dano", "recarga_acao_movimento"],
            resumo="Aplica modificador de Força no dano; com pedras comuns reduz dano em 1 categoria e sofre -1 no ataque.",
        ),
        _arma(
            "Balas de funda (10)", "simples", "municao", "1 PP", 0.1, None, None, "—", None, 2.5, [],
            id_custom="balas_de_funda_10",
            quantidade_por_compra=10,
            compativel_com=["funda"],
            resumo="Bolsa de couro com 10 esferas metálicas para funda.",
            observacao="Na Tabela 7-5 consta como 'Balas de funda' (quantidade 10 indicada na descrição, p. 115).",
        ),
        # Armas Comuns — Leves Corpo a Corpo
        _arma(
            "Armaduras com cravos", "comum", "leve_corpo_a_corpo", "especial", None, "1d4", "1d6", "x2", None, None, ["perfurante"],
            custo_especial="+50 PO sobre a armadura",
            peso_especial="+5 kg sobre a armadura",
            propriedades=["cravos_agarrar"],
            resumo="Causa dano perfurante extra ao vencer manobra Agarrar ou em ataques com mão inábil.",
        ),
        _arma(
            "Escudo pequeno", "comum", "leve_corpo_a_corpo", "especial", None, "1d2", "1d3", "x2", None, None, ["concussao"],
            custo_especial="Conforme material (3 PO madeira / 9 PO metal)",
            peso_especial="Conforme material (2,5 kg madeira / 3 kg metal)",
            propriedades=["ataque_com_escudo"],
            resumo="Ataque com escudo perde o bônus de escudo na CA até a próxima ação.",
        ),
        _arma(
            "Escudo pequeno com cravos", "comum", "leve_corpo_a_corpo", "especial", None, "1d3", "1d4", "x2", None, None, ["perfurante"],
            custo_especial="+10 PO sobre escudo pequeno",
            peso_especial="+2,5 kg sobre escudo pequeno",
            propriedades=["ataque_com_escudo"],
            resumo="Aumenta o dano do ataque com escudo pequeno para perfurante.",
        ),
        _arma(
            "Espada curta", "comum", "leve_corpo_a_corpo", "10 PO", 10.0, "1d4", "1d6", "19-20/x2", None, 1.0, ["perfurante"],
            resumo="Arma clássica para mão inábil.",
        ),
        _arma(
            "Kukri", "comum", "leve_corpo_a_corpo", "8 PO", 8.0, "1d3", "1d4", "18-20/x2", None, 1.0, ["cortante"],
            resumo="Adaga curva pesada com ampla margem de ameaça.",
        ),
        _arma(
            "Machadinha", "comum", "leve_corpo_a_corpo", "6 PO", 6.0, "1d4", "1d6", "x3", None, 1.5, ["cortante"],
            resumo="Machado leve apreciado na mão inábil.",
        ),
        _arma(
            "Machado de arremesso", "comum", "leve_corpo_a_corpo", "8 PO", 8.0, "1d4", "1d6", "x2", 3, 1.0, ["cortante"],
            propriedades=["arremesso"],
            resumo="Machado balanceado tanto para corpo a corpo quanto arremesso.",
        ),
        _arma(
            "Martelo leve", "comum", "leve_corpo_a_corpo", "1 PO", 1.0, "1d3", "1d4", "x2", 6, 1.0, ["concussao"],
            propriedades=["arremesso"],
            resumo="Martelo compacto próprio para combate ou arremesso.",
        ),
        _arma(
            "Picareta leve", "comum", "leve_corpo_a_corpo", "4 PO", 4.0, "1d3", "1d4", "x4", None, 1.5, ["perfurante"],
            resumo="Concentra o impacto para perfurar armaduras (decisivo x4).",
        ),
        _arma(
            "Porrete", "comum", "leve_corpo_a_corpo", "1 PO", 1.0, "1d4", "1d6", "x2", None, 1.0, ["concussao"],
            dano_nao_letal=True,
            propriedades=["nao_letal"],
            resumo="Causa dano por contusão para deixar oponentes inconscientes.",
        ),
        # Armas Comuns — Uma Mão Corpo a Corpo
        _arma(
            "Cimitarra", "comum", "uma_mao_corpo_a_corpo", "15 PO", 15.0, "1d4", "1d6", "18-20/x2", None, 2.0, ["cortante"],
            resumo="Lâmina curva com margem de ameaça 18-20.",
        ),
        _arma(
            "Escudo grande", "comum", "uma_mao_corpo_a_corpo", "especial", None, "1d3", "1d4", "x2", None, None, ["concussao"],
            custo_especial="Conforme material (7 PO madeira / 20 PO metal)",
            peso_especial="Conforme material (5 kg madeira / 7,5 kg metal)",
            propriedades=["ataque_com_escudo"],
            resumo="Considerado arma de uma única mão para penalidades de combate com duas armas.",
        ),
        _arma(
            "Escudo grande com cravos", "comum", "uma_mao_corpo_a_corpo", "especial", None, "1d4", "1d6", "x2", None, None, ["perfurante"],
            custo_especial="+10 PO sobre escudo grande",
            peso_especial="+2,5 kg sobre escudo grande",
            propriedades=["ataque_com_escudo"],
            resumo="Converte o ataque com escudo grande para dano perfurante.",
        ),
        _arma(
            "Espada longa", "comum", "uma_mao_corpo_a_corpo", "15 PO", 15.0, "1d6", "1d8", "19-20/x2", None, 2.0, ["cortante"],
            resumo="Lâmina reta clássica da cavalaria e paladinos.",
        ),
        _arma(
            "Machado de batalha", "comum", "uma_mao_corpo_a_corpo", "10 PO", 10.0, "1d6", "1d8", "x3", None, 3.0, ["cortante"],
            resumo="Arma branca mais comum entre os anões.",
        ),
        _arma(
            "Mangual", "comum", "uma_mao_corpo_a_corpo", "8 PO", 8.0, "1d6", "1d8", "x2", None, 2.5, ["concussao"],
            propriedades=["desarme_bonus_2", "imobilizacao"],
            resumo="+2 em testes para desarmar; permite ataque de imobilização.",
        ),
        _arma(
            "Martelo de guerra", "comum", "uma_mao_corpo_a_corpo", "12 PO", 12.0, "1d6", "1d8", "x3", None, 2.5, ["concussao"],
            resumo="Martelo pesado de uma mão favorito dos anões.",
        ),
        _arma(
            "Picareta pesada", "comum", "uma_mao_corpo_a_corpo", "8 PO", 8.0, "1d4", "1d6", "x4", None, 3.0, ["perfurante"],
            resumo="Versão pesada com multiplicador decisivo x4.",
        ),
        _arma(
            "Sabre", "comum", "uma_mao_corpo_a_corpo", "20 PO", 20.0, "1d4", "1d6", "18-20/x2", None, 1.0, ["perfurante"],
            propriedades=["acuidade_permitida", "sem_1_5x_forca_duas_maos"],
            resumo="Aceita Acuidade com Arma; nunca aplica 1,5x Força mesmo com duas mãos.",
        ),
        _arma(
            "Tridente", "comum", "uma_mao_corpo_a_corpo", "15 PO", 15.0, "1d6", "1d8", "x2", 3, 2.0, ["perfurante"],
            propriedades=["arremesso", "dobro_dano_contra_investida"],
            resumo="Pode ser arremessado; causa dano dobrado quando preparado contra Investida.",
        ),
        # Armas Comuns — Duas Mãos Corpo a Corpo
        _arma(
            "Alabarda", "comum", "duas_maos_corpo_a_corpo", "10 PO", 10.0, "1d8", "1d10", "x3", None, 6.0, ["perfurante", "cortante"],
            modo_tipos_dano="ou",
            propriedades=["dobro_dano_contra_investida", "imobilizacao"],
            resumo="Dano dobrado contra Investida quando preparada; permite manobra de imobilização.",
        ),
        _arma(
            "Clava grande", "comum", "duas_maos_corpo_a_corpo", "5 PO", 5.0, "1d8", "1d10", "x2", None, 4.0, ["concussao"],
            resumo="Versão de duas mãos da clava comum.",
        ),
        _arma(
            "Espada larga", "comum", "duas_maos_corpo_a_corpo", "50 PO", 50.0, "1d10", "2d6", "19-20/x2", None, 4.0, ["cortante"],
            resumo="Pesada espada de duas mãos de alto dano.",
        ),
        _arma(
            "Falcione", "comum", "duas_maos_corpo_a_corpo", "75 PO", 75.0, "1d6", "2d4", "18-20/x2", None, 4.0, ["cortante"],
            resumo="Cimitarra de duas mãos com margem de ameaça 18-20.",
        ),
        _arma(
            "Foice longa", "comum", "duas_maos_corpo_a_corpo", "18 PO", 18.0, "1d6", "2d4", "x4", None, 5.0, ["perfurante", "cortante"],
            modo_tipos_dano="ou",
            propriedades=["imobilizacao"],
            resumo="Permite ataques de imobilização; multiplicador decisivo x4.",
        ),
        _arma(
            "Glaive", "comum", "duas_maos_corpo_a_corpo", "8 PO", 8.0, "1d8", "1d10", "x3", None, 5.0, ["cortante"],
            propriedades=["arma_de_haste"],
            resumo="Arma de haste (alcance dobrado; não atinge oponentes adjacentes).",
            observacao="Grafado como 'Claive' por erro tipográfico na Tabela 7-5 da edição PT-BR; descrição na p. 119 usa 'Glaive'.",
        ),
        _arma(
            "Guisarme", "comum", "duas_maos_corpo_a_corpo", "9 PO", 9.0, "1d6", "2d4", "x3", None, 6.0, ["cortante"],
            propriedades=["arma_de_haste", "imobilizacao"],
            resumo="Arma de haste; permite ataques de imobilização.",
        ),
        _arma(
            "Lança montada", "comum", "duas_maos_corpo_a_corpo", "10 PO", 10.0, "1d6", "1d8", "x3", None, 5.0, ["perfurante"],
            propriedades=["arma_de_haste", "dobra_dano_investida_montada", "uma_mao_quando_montado"],
            resumo="Dobra dano em Investida montada; pode ser empunhada com uma mão quando montado.",
        ),
        _arma(
            "Machado grande", "comum", "duas_maos_corpo_a_corpo", "20 PO", 20.0, "1d10", "1d12", "x3", None, 6.0, ["cortante"],
            resumo="Machado pesado de duas mãos.",
        ),
        _arma(
            "Mangual pesado", "comum", "duas_maos_corpo_a_corpo", "15 PO", 15.0, "1d8", "1d10", "19-20/x2", None, 5.0, ["concussao"],
            propriedades=["desarme_bonus_2", "imobilizacao"],
            resumo="+2 em testes para desarmar; permite ataque de imobilização.",
        ),
        _arma(
            "Ranseur", "comum", "duas_maos_corpo_a_corpo", "10 PO", 10.0, "1d6", "2d4", "x3", None, 6.0, ["perfurante"],
            propriedades=["arma_de_haste", "desarme_bonus_2"],
            resumo="Arma de haste; concede +2 de bônus nos testes para desarmar.",
        ),
        # Armas Comuns — Ataque à Distância e Munição
        _arma(
            "Arco curto", "comum", "ataque_a_distancia", "30 PO", 30.0, "1d4", "1d6", "x3", 18, 1.0, ["perfurante"],
            propriedades=["disparo", "uso_montado_permitido", "penalidade_forca_aplica"],
            resumo="Exige duas mãos; pode ser disparado montado.",
        ),
        _arma(
            "Arco curto composto", "comum", "ataque_a_distancia", "75 PO", 75.0, "1d4", "1d6", "x3", 21, 1.0, ["perfurante"],
            propriedades=["disparo", "uso_montado_permitido", "forca_composta_75_po_por_ponto"],
            resumo="Cada +1 de bônus máximo de Força no dano custa +75 PO.",
            observacao="Unidade 'PO' omitida na linha 75 da Tabela 7-5 PT-BR; confirmada no texto da p. 114.",
        ),
        _arma(
            "Arco longo", "comum", "ataque_a_distancia", "75 PO", 75.0, "1d6", "1d8", "x3", 30, 1.5, ["perfurante"],
            propriedades=["disparo", "incompativel_montado", "penalidade_forca_aplica"],
            resumo="Desbalanceado demais para ser disparado montado.",
        ),
        _arma(
            "Arco longo composto", "comum", "ataque_a_distancia", "100 PO", 100.0, "1d6", "1d8", "x3", 33, 1.5, ["perfurante"],
            propriedades=["disparo", "uso_montado_permitido", "forca_composta_100_po_por_ponto"],
            resumo="Pode ser disparado montado; cada +1 de bônus máximo de Força no dano custa +100 PO.",
        ),
        _arma(
            "Flechas (20)", "comum", "municao", "1 PO", 1.0, None, None, "—", None, 1.5, [],
            id_custom="flechas_20",
            quantidade_por_compra=20,
            compativel_com=["arco_curto", "arco_curto_composto", "arco_longo", "arco_longo_composto"],
            resumo="Aljava de couro com 20 flechas.",
        ),
        # Armas Exóticas — Leves Corpo a Corpo
        _arma(
            "Kama", "exotica", "leve_corpo_a_corpo", "2 PO", 2.0, "1d4", "1d6", "x2", None, 1.0, ["cortante"],
            propriedades=["especial_monge", "imobilizacao"],
            resumo="Arma especial para monges; permite ataques de imobilização.",
        ),
        _arma(
            "Nunchaku", "exotica", "leve_corpo_a_corpo", "2 PO", 2.0, "1d4", "1d6", "x2", None, 1.0, ["concussao"],
            propriedades=["especial_monge", "desarme_bonus_2"],
            resumo="Arma especial para monges; +2 nos testes para desarmar.",
        ),
        _arma(
            "Sai", "exotica", "leve_corpo_a_corpo", "1 PO", 1.0, "1d3", "1d4", "x2", 3, 0.5, ["concussao"],
            propriedades=["especial_monge", "arremesso", "desarme_bonus_4"],
            resumo="Arma especial para monges; +4 nos testes para desarmar.",
        ),
        _arma(
            "Siangham", "exotica", "leve_corpo_a_corpo", "3 PO", 3.0, "1d4", "1d6", "x2", None, 0.5, ["perfurante"],
            propriedades=["especial_monge"],
            resumo="Arma especial para monges.",
        ),
        # Armas Exóticas — Uma Mão Corpo a Corpo
        _arma(
            "Chicote", "exotica", "uma_mao_corpo_a_corpo", "1 PO", 1.0, "1d2", "1d3", "x2", None, 1.0, ["cortante"],
            dano_nao_letal=True,
            propriedades=["nao_letal", "arma_de_haste", "alcance_4_5m", "alcance_adjacente_permitido", "nao_ameaca_area", "provoca_ado", "imobilizacao", "desarme_bonus_2", "acuidade_permitida"],
            resumo="Alcance de 4,5 m sem dano contra armadura +1+ ou natural +3+; aceita Acuidade com Arma.",
        ),
        _arma(
            "Espada bastarda", "exotica", "uma_mao_corpo_a_corpo", "35 PO", 35.0, "1d8", "1d10", "19-20/x2", None, 3.0, ["cortante"],
            propriedades=["duas_maos_comum"],
            resumo="Pode ser empunhada com duas mãos como arma comum.",
        ),
        _arma(
            "Machado de guerra anão", "exotica", "uma_mao_corpo_a_corpo", "30 PO", 30.0, "1d8", "1d10", "x3", None, 4.0, ["cortante"],
            propriedades=["duas_maos_comum", "comum_para_anoes"],
            resumo="Comum com duas mãos (ou com uma mão para anões e criaturas Grandes).",
        ),
        # Armas Exóticas — Duas Mãos Corpo a Corpo
        _arma(
            "Corrente com cravos", "exotica", "duas_maos_corpo_a_corpo", "25 PO", 25.0, "1d6", "2d4", "x2", None, 5.0, ["perfurante"],
            propriedades=["arma_de_haste", "alcance_3m", "alcance_adjacente_permitido", "imobilizacao", "desarme_bonus_2", "acuidade_permitida"],
            resumo="Alcance 3 m inclusive adjacentes; permite imobilização, +2 para desarmar e Acuidade com Arma.",
        ),
        _arma(
            "Espada de duas lâminas", "exotica", "duas_maos_corpo_a_corpo", "100 PO", 100.0, "1d6/1d6", "1d8/1d8", "19-20/x2", None, 5.0, ["cortante"],
            propriedades=["arma_dupla"],
            resumo="Arma dupla; +600 PO para versão obra-prima.",
        ),
        _arma(
            "Machado orc duplo", "exotica", "duas_maos_corpo_a_corpo", "60 PO", 60.0, "1d6/1d6", "1d8/1d8", "x3", None, 7.5, ["cortante"],
            propriedades=["arma_dupla"],
            resumo="Arma dupla; +600 PO para versão obra-prima.",
        ),
        _arma(
            "Mangual atroz", "exotica", "duas_maos_corpo_a_corpo", "90 PO", 90.0, "1d6/1d6", "1d8/1d8", "x2", None, 5.0, ["concussao"],
            propriedades=["arma_dupla", "desarme_bonus_2", "imobilizacao"],
            resumo="Arma dupla; +2 para desarmar e permite ataques de imobilização.",
        ),
        _arma(
            "Martelo gnomo com gancho", "exotica", "duas_maos_corpo_a_corpo", "20 PO", 20.0, "1d6/1d4", "1d8/1d6", "x3/x4", None, 3.0, ["concussao", "perfurante"],
            modo_tipos_dano="e",
            propriedades=["arma_dupla", "imobilizacao", "comum_para_gnomos"],
            resumo="Arma dupla (concussão x3 / perfurante x4); comum para gnomos; permite imobilização.",
        ),
        _arma(
            "Urgrosh anão", "exotica", "duas_maos_corpo_a_corpo", "50 PO", 50.0, "1d6/1d4", "1d8/1d6", "x3", None, 6.0, ["cortante", "perfurante"],
            modo_tipos_dano="ou",
            propriedades=["arma_dupla", "dobro_dano_contra_investida_lança", "comum_para_anoes"],
            resumo="Arma dupla (machado cortante / lança perfurante); comum para anões; dobra dano contra Investida usando a ponta de lança.",
        ),
        # Armas Exóticas — Ataque à Distância
        _arma(
            "Besta leve de repetição", "exotica", "ataque_a_distancia", "250 PO", 250.0, "1d6", "1d8", "19-20/x2", 24, 3.0, ["perfurante"],
            propriedades=["disparo", "carregador_5_virotes", "recarga_alavanca_acao_livre"],
            resumo="Comporta caixa com 5 virotes; ação livre para engatilhar, rodada completa para trocar caixa.",
        ),
        _arma(
            "Besta pesada de repetição", "exotica", "ataque_a_distancia", "400 PO", 400.0, "1d8", "1d10", "19-20/x2", 36, 6.0, ["perfurante"],
            propriedades=["disparo", "carregador_5_virotes", "recarga_alavanca_acao_livre"],
            resumo="Comporta caixa com 5 virotes; ação livre para engatilhar, rodada completa para trocar caixa.",
        ),
        _arma(
            "Besta de mão", "exotica", "ataque_a_distancia", "100 PO", 100.0, "1d3", "1d4", "19-20/x2", 9, 1.0, ["perfurante"],
            propriedades=["disparo", "dispara_uma_mao_sem_penalidade", "recarga_acao_movimento"],
            resumo="Disparada com uma única mão sem penalidade; recarga exige mão livre e ação de movimento.",
        ),
        _arma(
            "Boleadeira", "exotica", "ataque_a_distancia", "5 PO", 5.0, "1d3", "1d4", "x2", 3, 1.0, ["concussao"],
            dano_nao_letal=True,
            propriedades=["arremesso", "nao_letal", "imobilizacao_a_distancia"],
            resumo="Permite realizar ataques de imobilização à distância sem risco de ser imobilizado.",
        ),
        _arma(
            "Rede", "exotica", "ataque_a_distancia", "20 PO", 20.0, None, None, "—", 3, 3.0, [],
            propriedades=["arremesso", "enreda", "ataque_toque_a_distancia"],
            resumo="Ataque de toque à distância (alcance máx. 3 m) que enreda o alvo; -4 se desdobrada.",
        ),
        _arma(
            "Shuriken", "exotica", "ataque_a_distancia", "1 PO", 1.0, "1", "1d2", "x2", 3, 0.25, ["perfurante"],
            propriedades=["arremesso", "especial_monge", "tratada_como_municao"],
            resumo="Arma especial para monges; tratada como munição para recarga, fabricação obra-prima e quebra.",
        ),
    ]


def _armaduras() -> list[dict[str, Any]]:
    """Retorna as 12 armaduras oficiais da Tabela 7-6."""
    return [
        # Leves
        _armadura("Acolchoada", "leve", "5 PO", 5.0, 1, 8, 0, 5, 9.0, 6.0, 5.0, False, resumo="Capas acolchoadas de tecido reforçado."),
        _armadura("Couro", "leve", "10 PO", 10.0, 2, 6, 0, 10, 9.0, 6.0, 7.5, False, nome_alternativo="Corselete de Couro", resumo="Peitoral e ombreiras de couro enrijecido em óleo."),
        _armadura("Couro batido", "leve", "25 PO", 25.0, 3, 5, -1, 15, 9.0, 6.0, 10.0, False, nome_alternativo="Corselete de Couro Batido", resumo="Couro resistente reforçado com rebites metálicos."),
        _armadura("Camisão de cota de malha", "leve", "100 PO", 100.0, 4, 4, -2, 20, 9.0, 6.0, 12.5, True, inclui="Gibão acolchoado e elmo de metal", resumo="Protege o torso deixando os membros livres."),
        # Médias
        _armadura("Gibão de peles", "media", "15 PO", 15.0, 3, 4, -3, 20, 6.0, 4.5, 12.5, False, resumo="Armadura não metálica de peles, preferida por druidas."),
        _armadura("Brunea", "media", "50 PO", 50.0, 4, 3, -4, 25, 6.0, 4.5, 15.0, True, inclui="Par de manoplas", resumo="Couro coberto com plaquetas metálicas sobrepostas."),
        _armadura("Cota de malha", "media", "150 PO", 150.0, 5, 2, -5, 30, 6.0, 4.5, 20.0, True, inclui="Gibão acolchoado e par de manoplas", resumo="Pequenos anéis metálicos entrelaçados."),
        _armadura("Peitoral de aço", "media", "200 PO", 200.0, 5, 3, -4, 25, 6.0, 4.5, 15.0, True, inclui="Elmo e proteção de metal para pernas (não inclui manoplas)", resumo="Recobre tórax e costas sem restringir muito os braços."),
        # Pesadas
        _armadura("Cota de talas", "pesada", "200 PO", 200.0, 6, 0, -7, 40, 6.0, 4.5, 22.5, True, inclui="Gibão acolchoado e par de manoplas", resumo="Talas verticais metálicas sobre couro e cota nas juntas."),
        _armadura("Loriga segmentada", "pesada", "250 PO", 250.0, 6, 1, -6, 35, 6.0, 4.5, 17.5, True, inclui="Par de manoplas", resumo="Tiras verticais metálicas sobrepostas com peso bem distribuído."),
        _armadura("Meia armadura", "pesada", "600 PO", 600.0, 7, 0, -7, 40, 6.0, 4.5, 25.0, True, inclui="Par de manoplas", resumo="Combinação de cota de malha e placas metálicas para áreas vitais."),
        _armadura("Armadura de batalha", "pesada", "1.500 PO", 1500.0, 8, 1, -6, 35, 6.0, 4.5, 25.0, True, nome_alternativo="Armadura Completa", inclui="Manoplas, botas pesadas, elmo com visor e gibão acolchoado", resumo="Placas articuladas sob medida (adaptação de peça recuperada custa 2d4 x 100 PO)."),
    ]


def _escudos() -> list[dict[str, Any]]:
    """Retorna os 6 escudos oficiais da Tabela 7-6."""
    return [
        _escudo("Broquel", "metal", "15 PO", 15.0, 1, None, -1, 5, 2.5, aceita_cravos=False, ataque_com_escudo=False, resumo="Preso ao antebraço; permite usar arco/besta sem penalidade ou arma na mão inábil (-1 ataque, perde bônus na CA)."),
        _escudo("Escudo pequeno de madeira", "madeira", "3 PO", 3.0, 1, None, -1, 5, 2.5, arma_ataque_id="escudo_pequeno", resumo="Permite carregar outro item na mão inábil (não arma)."),
        _escudo("Escudo pequeno de metal", "metal", "9 PO", 9.0, 1, None, -1, 5, 3.0, arma_ataque_id="escudo_pequeno", resumo="Permite carregar outro item na mão inábil (não arma)."),
        _escudo("Escudo grande de madeira", "madeira", "7 PO", 7.0, 2, None, -2, 15, 5.0, arma_ataque_id="escudo_grande", resumo="Pesado demais para segurar outro objeto na mão do escudo."),
        _escudo("Escudo grande de metal", "metal", "20 PO", 20.0, 2, None, -2, 15, 7.5, arma_ataque_id="escudo_grande", resumo="Pesado demais para segurar outro objeto na mão do escudo."),
        _escudo("Escudo de corpo", "madeira", "30 PO", 30.0, 4, 2, -10, 50, 22.5, aceita_cravos=False, ataque_com_escudo=False, resumo="Pode fornecer cobertura total; impõe -2 nas jogadas de ataque em combate."),
    ]


def _extras_armadura() -> list[dict[str, Any]]:
    """Retorna os 3 acessórios de armadura/escudo da Tabela 7-6."""
    return [
        {
            "id": "cravos_para_armadura",
            "nome": "Cravos para armadura",
            "custo_texto": "+ 50 PO",
            "custo_po": 50.0,
            "peso_texto": "+ 5 kg",
            "peso_kg": 5.0,
            "arma_ataque_id": "armaduras_com_cravos",
            "resumo": "Permite causar 1d4 (P) / 1d6 (M) perfurante ao vencer Agarrar ou atacar como arma leve comum.",
        },
        {
            "id": "manopla_de_seguranca",
            "nome": "Manopla de segurança",
            "custo_texto": "8 PO",
            "custo_po": 8.0,
            "peso_texto": "+ 2,5 kg",
            "peso_kg": 2.5,
            "penalidade_armadura_especial": "A mão presa à arma não fica livre para conjurar magias com componente gestual ou usar perícias.",
            "resumo": "+10 para resistir a tentativas de desarme; exige ação de rodada completa para prender ou soltar a arma.",
        },
        {
            "id": "cravos_para_escudos",
            "nome": "Cravos para escudos",
            "custo_texto": "+ 10 PO",
            "custo_po": 10.0,
            "peso_texto": "+ 2,5 kg",
            "peso_kg": 2.5,
            "incompativel_com": ["broquel", "escudo_de_corpo"],
            "resumo": "Converte o ataque com escudo em arma comum perfurante (+1 categoria de dano); incompatível com broquel ou escudo de corpo.",
        },
    ]


def _itens_e_servicos() -> dict[str, list[dict[str, Any]]]:
    """Retorna todos os itens e serviços da Tabela 7-8 agrupados por categoria."""
    equipamento_de_aventura = [
        _item("Agulha de costura", "equipamento_de_aventura", "5 PP", 0.5, 0.0),
        _item("Algemas (obra-prima)", "equipamento_de_aventura", "50 PO", 50.0, 1.0, resumo="Dureza 10, 10 PV; Arte da Fuga CD 50 ou Força CD 28."),
        _item("Algemas", "equipamento_de_aventura", "15 PO", 15.0, 1.0, resumo="Dureza 10, 10 PV; Arte da Fuga CD 30 ou Força CD 26."),
        _item("Algibeira", "equipamento_de_aventura", "1 PO", 1.0, 0.25, peso_quarto_para_pequenos=True),
        _item("Anzol", "equipamento_de_aventura", "1 PP", 0.1, 0.0),
        _item("Apito de advertência", "equipamento_de_aventura", "8 PP", 0.8, 0.0),
        _item("Aríete", "equipamento_de_aventura", "10 PO", 10.0, 10.0, resumo="+2 de circunstância em Força para arrombar portas."),
        _item("Arpéu", "equipamento_de_aventura", "1 PO", 1.0, 2.0, resumo="Usar Cordas (CD 10 + 2 por 3 m) para prender."),
        _item("Balde (vazio)", "equipamento_de_aventura", "5 PP", 0.5, 1.0),
        _item("Barril (vazio)", "equipamento_de_aventura", "2 PO", 2.0, 15.0),
        _item("Baú (vazio)", "equipamento_de_aventura", "2 PO", 2.0, 12.5),
        _item("Caneco de cerâmica", "equipamento_de_aventura", "2 PC", 0.02, 0.5),
        _item("Caneta tinteiro", "equipamento_de_aventura", "1 PP", 0.1, 0.0),
        _item("Cantil", "equipamento_de_aventura", "1 PO", 1.0, 2.0, peso_quarto_para_pequenos=True),
        _item("Cesto (vazio)", "equipamento_de_aventura", "4 PP", 0.4, 0.5),
        _item("Cobertor de inverno", "equipamento_de_aventura", "5 PP", 0.5, 1.5, peso_quarto_para_pequenos=True),
        _item("Corda de cânhamo (15 m)", "equipamento_de_aventura", "1 PO", 1.0, 5.0, resumo="2 PV; Força CD 23 para romper."),
        _item("Corda de seda (15 m)", "equipamento_de_aventura", "10 PO", 10.0, 2.5, bonus_pericia=[_bonus("usar_cordas", 2, condicao="flexibilidade da corda")], resumo="4 PV; Força CD 24; +2 circunstância em Usar Cordas."),
        _item("Corrente (3 m)", "equipamento_de_aventura", "30 PO", 30.0, 1.0),
        _item("Escada (3 m)", "equipamento_de_aventura", "5 PC", 0.05, 10.0),
        _item("Esmeril", "equipamento_de_aventura", "2 PC", 0.02, 0.5),
        _item("Espelho de metal pequeno", "equipamento_de_aventura", "10 PO", 10.0, 0.25),
        _item("Estrepes", "equipamento_de_aventura", "1 PO", 1.0, 1.0, resumo="Cobre 1,5 m²; ataque +0 para 1 dano e metade do deslocamento."),
        _item("Fechadura muito simples", "equipamento_de_aventura", "20 PO", 20.0, 0.5, subgrupo="Fechadura", resumo="Abrir Fechaduras CD 20."),
        _item("Fechadura padrão", "equipamento_de_aventura", "40 PO", 40.0, 0.5, subgrupo="Fechadura", resumo="Abrir Fechaduras CD 25."),
        _item("Fechadura boa", "equipamento_de_aventura", "80 PO", 80.0, 0.5, subgrupo="Fechadura", resumo="Abrir Fechaduras CD 30."),
        _item("Fechadura incrível", "equipamento_de_aventura", "150 PO", 150.0, 0.5, subgrupo="Fechadura", resumo="Abrir Fechaduras CD 40."),
        _item("Frasco (vazio)", "equipamento_de_aventura", "3 PC", 0.03, 0.75, resumo="Comporta 500 ml."),
        _item("Garrafa de vinho (vidro)", "equipamento_de_aventura", "2 PO", 2.0, 0.0),
        _item("Giz (1 pedaço)", "equipamento_de_aventura", "1 PC", 0.01, 0.0),
        _item("Jarro de cerâmica", "equipamento_de_aventura", "3 PC", 0.03, 4.5, resumo="Comporta 4 litros."),
        _item("Lâmpada", "equipamento_de_aventura", "1 PO", 1.0, 0.5, resumo="Ilumina raio de 4,5 m por 6 h com 500 ml de óleo."),
        _item("Lanterna coberta", "equipamento_de_aventura", "7 PO", 7.0, 1.0, resumo="Cone de 9 m claro / 18 m precário por 6 h com 500 ml de óleo."),
        _item("Lanterna furta-fogo", "equipamento_de_aventura", "12 PO", 12.0, 1.5, resumo="Cone de 18 m claro / 36 m precário por 6 h com 500 ml de óleo."),
        _item("Lenha (por dia)", "equipamento_de_aventura", "1 PC", 0.01, 10.0),
        _item("Lona (m²)", "equipamento_de_aventura", "1 PP", 0.1, 0.1),
        _item("Luneta", "equipamento_de_aventura", "1.000 PO", 1000.0, 0.5, resumo="Dobra o tamanho aparente dos objetos observados."),
        _item("Marreta", "equipamento_de_aventura", "1 PO", 1.0, 5.0),
        _item("Martelo", "equipamento_de_aventura", "5 PP", 0.5, 1.0),
        _item("Mochila (vazia)", "equipamento_de_aventura", "2 PO", 2.0, 1.0, peso_quarto_para_pequenos=True),
        _item("Óleo (500 ml)", "equipamento_de_aventura", "1 PP", 0.1, 0.5, resumo="Queima 6 h em lanterna ou 2 rodadas (1d3 fogo em 1,5 m²)."),
        _item("Pá", "equipamento_de_aventura", "2 PO", 2.0, 4.0),
        _item("Panela de ferro", "equipamento_de_aventura", "5 PP", 0.5, 5.0),
        _item("Papel (folha)", "equipamento_de_aventura", "4 PP", 0.4, 0.0),
        _item("Parafina", "equipamento_de_aventura", "1 PO", 1.0, 0.5),
        _item("Pé de cabra", "equipamento_de_aventura", "2 PO", 2.0, 2.5, resumo="+2 em testes de Força para forçar portas ou recipientes."),
        _item("Pederneira e isqueiro", "equipamento_de_aventura", "1 PO", 1.0, 0.0, resumo="Acende tocha com ação de rodada completa."),
        _item("Pergaminho (folha)", "equipamento_de_aventura", "2 PP", 0.2, 0.0),
        _item("Picareta de mina", "equipamento_de_aventura", "3 PO", 3.0, 5.0),
        _item("Píton", "equipamento_de_aventura", "1 PP", 0.1, 0.25),
        _item("Porta-mapas", "equipamento_de_aventura", "1 PO", 1.0, 0.25),
        _item("Pote de cerâmica", "equipamento_de_aventura", "2 PC", 0.02, 2.5),
        _item("Rações de viagem (por dia)", "equipamento_de_aventura", "5 PP", 0.5, 0.5, peso_quarto_para_pequenos=True),
        _item("Rede de pesca (5 x 5 m)", "equipamento_de_aventura", "4 PO", 4.0, 2.5),
        _item("Sabão (por kg)", "equipamento_de_aventura", "5 PP", 0.5, 0.5),
        _item("Saco (vazio)", "equipamento_de_aventura", "1 PP", 0.1, 0.25, peso_quarto_para_pequenos=True),
        _item("Saco de dormir", "equipamento_de_aventura", "1 PP", 0.1, 2.5, peso_quarto_para_pequenos=True),
        _item("Sinete", "equipamento_de_aventura", "5 PO", 5.0, 0.0),
        _item("Sino", "equipamento_de_aventura", "1 PO", 1.0, 0.0),
        _item("Talha ou sisal", "equipamento_de_aventura", "5 PO", 5.0, 2.5),
        _item("Tenda", "equipamento_de_aventura", "10 PO", 10.0, 10.0, peso_quarto_para_pequenos=True, resumo="Espaço para duas pessoas."),
        _item("Tinta (vidro de 30 ml)", "equipamento_de_aventura", "8 PO", 8.0, 0.0, resumo="Tinta preta (outras cores custam o dobro)."),
        _item("Tocha", "equipamento_de_aventura", "1 PC", 0.01, 0.5, resumo="Queima 1 h (6 m claro / 12 m precário); arma improvisada +1 dano de fogo."),
        _item("Vara (3 m)", "equipamento_de_aventura", "2 PP", 0.2, 4.0),
        _item("Vela", "equipamento_de_aventura", "1 PC", 0.01, 0.0, resumo="Ilumina 1,5 m de raio por 1 h."),
        _item("Vidro para tinta ou poção", "equipamento_de_aventura", "1 PO", 1.0, 0.05, resumo="Peso indicado na tabela: 1/20 kg (0,05 kg); comporta 500 ml."),
    ]

    substancias_e_itens_especiais = [
        _item("Ácido (frasco)", "substancias_e_itens_especiais", "10 PO", 10.0, 0.5, resumo="Toque à distância (3 m): 1d6 direto, 1 dispersão (1,5 m)."),
        _item("Água benta (frasco)", "substancias_e_itens_especiais", "25 PO", 25.0, 0.5, resumo="Toque à distância (3 m): 2d4 direto / 1 dispersão vs mortos-vivos e extra-planares malignos."),
        _item("Antídoto (vidro)", "substancias_e_itens_especiais", "50 PO", 50.0, 0.0, resumo="+5 bônus alquímico em Fortitude contra venenos por 1 h."),
        _item("Bastão de fumaça", "substancias_e_itens_especiais", "20 PO", 20.0, 0.25, resumo="Preenche cubo de 3 m com fumaça opaca por 1 rodada."),
        _item("Bastão solar", "substancias_e_itens_especiais", "2 PO", 2.0, 0.5, resumo="Ilumina raio de 9 m claro / 18 m precário por 6 h."),
        _item("Bolsa de cola", "substancias_e_itens_especiais", "50 PO", 50.0, 2.0, resumo="Toque à distância (3 m): -2 ataque, -4 DES, Reflexos CD 15 ou preso por 2d4 rodadas."),
        _item("Fogo alquímico (frasco)", "substancias_e_itens_especiais", "20 PO", 20.0, 0.5, resumo="Toque à distância (3 m): 1d6 fogo direto + 1d6 na rodada seguinte, 1 dispersão."),
        _item("Fósforo", "substancias_e_itens_especiais", "1 PO", 1.0, 0.0, resumo="Acende tocha com ação padrão."),
        _item("Pedra trovão", "substancias_e_itens_especiais", "30 PO", 30.0, 0.5, resumo="Ataque sônico (3 m de raio, inc. 6 m): Fortitude ou surdo por 1 h."),
        _item("Tocha da chama eterna", "substancias_e_itens_especiais", "110 PO", 110.0, 0.5, resumo="Chama contínua permanente (6 m claro / 12 m precário)."),
    ]

    ferramentas_e_kits_de_pericia = [
        _item("Ampulheta", "ferramentas_e_kits_de_pericia", "25 PO", 25.0, 0.5),
        _item("Azevinho e visco", "ferramentas_e_kits_de_pericia", "—", 0.0, 0.0, resumo="Foco divino padrão gratuito para druidas."),
        _item("Balança de mercador", "ferramentas_e_kits_de_pericia", "2 PO", 2.0, 0.5, bonus_pericia=[_bonus("avaliacao", 2, condicao="objetos avaliados pelo peso")]),
        _item("Bolsa de componentes de magia", "ferramentas_e_kits_de_pericia", "5 PO", 5.0, 1.0, resumo="Fornece todos os componentes materiais e focos sem custo específico."),
        _item("Clepsidra", "ferramentas_e_kits_de_pericia", "1.000 PO", 1000.0, 100.0, resumo="Relógio de água estacionário."),
        _item("Ferramenta (obra-prima)", "ferramentas_e_kits_de_pericia", "50 PO", 50.0, 0.5, resumo="+2 bônus de circunstância na perícia específica associada (não acumula com outras ferramentas obra-prima)."),
        _item("Ferramentas de artesão (obra-prima)", "ferramentas_e_kits_de_pericia", "55 PO", 55.0, 2.5, subgrupo="Ferramentas de artesão", bonus_pericia=[_bonus("oficios", 2, condicao="ofício correspondente")]),
        _item("Ferramentas de artesão", "ferramentas_e_kits_de_pericia", "5 PO", 5.0, 2.5, subgrupo="Ferramentas de artesão", resumo="Evita a penalidade de -2 por ferramentas improvisadas em Ofícios."),
        _item("Grimório de mago (em branco)", "ferramentas_e_kits_de_pericia", "15 PO", 15.0, 1.5, resumo="100 páginas de pergaminho (1 página por nível de magia; nível 0 ocupa 1 página)."),
        _item("Instrumento musical (obra-prima)", "ferramentas_e_kits_de_pericia", "100 PO", 100.0, 1.5, subgrupo="Instrumento musical", peso_quarto_para_pequenos=True, bonus_pericia=[_bonus("atuacao", 2, condicao="uso do instrumento")]),
        _item("Instrumento musical comum", "ferramentas_e_kits_de_pericia", "5 PO", 5.0, 1.5, subgrupo="Instrumento musical", peso_quarto_para_pequenos=True),
        _item("Instrumentos de ladrão (obra-prima)", "ferramentas_e_kits_de_pericia", "100 PO", 100.0, 1.0, bonus_pericia=[_bonus("operar_mecanismo", 2), _bonus("abrir_fechaduras", 2)]),
        _item("Instrumentos de ladrão", "ferramentas_e_kits_de_pericia", "30 PO", 30.0, 0.5, resumo="Evita -2 de penalidade em Operar Mecanismo e Abrir Fechaduras."),
        _item("Kit de disfarces", "ferramentas_e_kits_de_pericia", "50 PO", 50.0, 4.0, peso_quarto_para_pequenos=True, bonus_pericia=[_bonus("disfarces", 2)], resumo="10 usos; +2 circunstância em Disfarces."),
        _item("Kit de escalada", "ferramentas_e_kits_de_pericia", "80 PO", 80.0, 2.5, peso_quarto_para_pequenos=True, bonus_pericia=[_bonus("escalar", 2)], resumo="+2 circunstância em Escalar."),
        _item("Kit de primeiros socorros", "ferramentas_e_kits_de_pericia", "50 PO", 50.0, 0.5, bonus_pericia=[_bonus("cura", 2)], resumo="10 usos; +2 circunstância em Cura."),
        _item("Laboratório alquímico", "ferramentas_e_kits_de_pericia", "500 PO", 500.0, 20.0, bonus_pericia=[_bonus("oficios", 2, condicao="Ofícios (alquimia)")], resumo="+2 circunstância em Ofícios (alquimia); não reduz custo de fabricação."),
        _item("Lente de aumento", "ferramentas_e_kits_de_pericia", "100 PO", 100.0, 0.0, bonus_pericia=[_bonus("avaliacao", 2, condicao="itens pequenos ou detalhados")]),
        _item("Símbolo sagrado de madeira", "ferramentas_e_kits_de_pericia", "1 PO", 1.0, 0.0, subgrupo="Símbolo sagrado", resumo="Foco divino para clérigos e paladinos (ou profano)."),
        _item("Símbolo sagrado de prata", "ferramentas_e_kits_de_pericia", "25 PO", 25.0, 0.5, subgrupo="Símbolo sagrado", resumo="Foco divino de maior prestígio para clérigos e paladinos (ou profano)."),
    ]

    roupas = [
        _item("Traje de artesão", "roupas", "1 PO", 1.0, 2.0, peso_quarto_para_pequenos=True),
        _item("Traje de clima frio", "roupas", "8 PO", 8.0, 3.5, peso_quarto_para_pequenos=True, resumo="+5 circunstância em Fortitude contra frio extremo."),
        _item("Traje da corte", "roupas", "30 PO", 30.0, 3.0, peso_quarto_para_pequenos=True, resumo="Evita -2 em testes baseados em Carisma para influenciar nobres (requer 50 PO em joias)."),
        _item("Traje de entretenimento", "roupas", "3 PO", 3.0, 2.0, peso_quarto_para_pequenos=True),
        _item("Traje de explorador", "roupas", "10 PO", 10.0, 4.0, peso_quarto_para_pequenos=True),
        _item("Traje de monge", "roupas", "5 PO", 5.0, 1.0, peso_quarto_para_pequenos=True),
        _item("Traje de nobre", "roupas", "75 PO", 75.0, 5.0, peso_quarto_para_pequenos=True, resumo="Requer sinete e ao menos 100 PO em joias para passar por nobre."),
        _item("Traje de plebeu", "roupas", "1 PP", 0.1, 1.0, peso_quarto_para_pequenos=True),
        _item("Traje de sábio", "roupas", "5 PO", 5.0, 3.0, peso_quarto_para_pequenos=True),
        _item("Traje de viajante", "roupas", "1 PO", 1.0, 2.5, peso_quarto_para_pequenos=True),
        _item("Traje real", "roupas", "200 PO", 200.0, 7.5, peso_quarto_para_pequenos=True),
        _item("Vestimentas de clérigo", "roupas", "5 PO", 5.0, 3.0, peso_quarto_para_pequenos=True),
    ]

    alimentos_bebidas_hospedagem = [
        _item("Acomodação em alojamento pobre (por dia)", "alimentos_bebidas_hospedagem", "2 PP", 0.2, 0.0, subgrupo="Acomodação em Alojamento (por dia)"),
        _item("Acomodação em alojamento padrão (por dia)", "alimentos_bebidas_hospedagem", "5 PP", 0.5, 0.0, subgrupo="Acomodação em Alojamento (por dia)"),
        _item("Acomodação em alojamento bom (por dia)", "alimentos_bebidas_hospedagem", "2 PO", 2.0, 0.0, subgrupo="Acomodação em Alojamento (por dia)"),
        _item("Banquete (por pessoa)", "alimentos_bebidas_hospedagem", "10 PO", 10.0, 0.0),
        _item("Carne (pedaço)", "alimentos_bebidas_hospedagem", "3 PP", 0.3, 0.25),
        _item("Cerveja (caneca)", "alimentos_bebidas_hospedagem", "4 PC", 0.04, 0.5, subgrupo="Cerveja"),
        _item("Cerveja (jarra)", "alimentos_bebidas_hospedagem", "2 PP", 0.2, 4.0, subgrupo="Cerveja"),
        _item("Pão", "alimentos_bebidas_hospedagem", "2 PC", 0.02, 0.25),
        _item("Queijo (pedaço)", "alimentos_bebidas_hospedagem", "1 PP", 0.1, 0.25),
        _item("Refeições pobres (por dia)", "alimentos_bebidas_hospedagem", "1 PP", 0.1, 0.0, subgrupo="Refeições (por dia)"),
        _item("Refeições padrão (por dia)", "alimentos_bebidas_hospedagem", "3 PP", 0.3, 0.0, subgrupo="Refeições (por dia)"),
        _item("Refeições boas (por dia)", "alimentos_bebidas_hospedagem", "5 PP", 0.5, 0.0, subgrupo="Refeições (por dia)"),
        _item("Vinho normal (jarro)", "alimentos_bebidas_hospedagem", "2 PP", 0.2, 3.0, subgrupo="Vinho"),
        _item("Vinho bom (garrafa)", "alimentos_bebidas_hospedagem", "10 PO", 10.0, 0.75, subgrupo="Vinho"),
    ]

    montarias_e_equipamentos = [
        _item("Alforje", "montarias_e_equipamentos", "4 PO", 4.0, 4.0, observacao="Unidade 'PO' omitida na Tabela 7-8 impressa PT-BR ('4')."),
        _item("Alimentação de montaria (por dia)", "montarias_e_equipamentos", "5 PC", 0.05, 5.0, id_custom="alimentacao_montaria_por_dia", observacao="Unidade omitida na tabela PT-BR ('5'); padrão D&D 3.5 é 5 PC/dia."),
        _item("Armadura de montaria (criatura Grande)", "montarias_e_equipamentos", "x 4", None, None, subgrupo="Armadura de montaria", custo_formula="4x custo da armadura humanoide Média; peso 2x", resumo="Reduz deslocamento 12/15/18 m para 9/10,5/12 m em armadura média ou pesada."),
        _item("Armadura de montaria (criatura Média)", "montarias_e_equipamentos", "x 2", None, None, subgrupo="Armadura de montaria", custo_formula="2x custo da armadura humanoide Média; peso 1x"),
        _item("Cachorro de montaria", "montarias_e_equipamentos", "150 PO", 150.0, 0.0, resumo="Montaria Média de combate para humanoides Pequenos.", observacao="Unidade omitida na tabela PT-BR ('150')."),
        _item("Cão de guarda", "montarias_e_equipamentos", "25 PO", 25.0, 0.0, observacao="Unidade omitida na tabela PT-BR ('25')."),
        _item("Cavalo de guerra leve", "montarias_e_equipamentos", "105 PO", 105.0, 0.0, subgrupo="Cavalo", observacao="Na tabela impressa PT-BR (p. 129) consta '105' sem unidade (errata comum da edição: 150 PO no original)."),
        _item("Cavalo de guerra pesado", "montarias_e_equipamentos", "400 PO", 400.0, 0.0, subgrupo="Cavalo", observacao="Unidade omitida na tabela PT-BR ('400')."),
        _item("Cavalo leve", "montarias_e_equipamentos", "75 PO", 75.0, 0.0, subgrupo="Cavalo", observacao="Unidade omitida na tabela PT-BR ('75')."),
        _item("Cavalo pesado", "montarias_e_equipamentos", "200 PO", 200.0, 0.0, subgrupo="Cavalo", observacao="Unidade omitida na tabela PT-BR ('200')."),
        _item("Pônei de guerra", "montarias_e_equipamentos", "100 PO", 100.0, 0.0, subgrupo="Cavalo", observacao="Unidade omitida na tabela PT-BR ('100')."),
        _item("Pônei", "montarias_e_equipamentos", "30 PO", 30.0, 0.0, subgrupo="Cavalo", observacao="Unidade omitida na tabela PT-BR ('30')."),
        _item("Estábulo (por dia)", "montarias_e_equipamentos", "5 PP", 0.5, 0.0, observacao="Unidade omitida na tabela PT-BR ('5'); padrão D&D 3.5 é 5 PP/dia."),
        _item("Freio e rédeas", "montarias_e_equipamentos", "2 PO", 2.0, 0.5, observacao="Unidade omitida na tabela PT-BR ('2')."),
        _item("Jumento ou mula", "montarias_e_equipamentos", "8 PO", 8.0, 0.0, observacao="Unidade omitida na tabela PT-BR ('8')."),
        _item("Sela de carga", "montarias_e_equipamentos", "5 PO", 5.0, 7.5, subgrupo="Sela", observacao="Unidade omitida na tabela PT-BR ('5')."),
        _item("Sela militar", "montarias_e_equipamentos", "20 PO", 20.0, 15.0, subgrupo="Sela", bonus_pericia=[_bonus("cavalgar", 2, condicao="permanecer na sela")], resumo="+2 circunstância em Cavalgar para permanecer na sela; 75% de chance se inconsciente.", observacao="Unidade omitida na tabela PT-BR ('20')."),
        _item("Sela de montaria", "montarias_e_equipamentos", "10 PO", 10.0, 12.5, subgrupo="Sela", resumo="50% de chance de permanecer na sela se inconsciente.", observacao="Unidade omitida na tabela PT-BR ('10')."),
        _item("Sela exótica de carga", "montarias_e_equipamentos", "15 PO", 15.0, 10.0, subgrupo="Sela exótica", observacao="Unidade omitida na tabela PT-BR ('15')."),
        _item("Sela exótica militar", "montarias_e_equipamentos", "60 PO", 60.0, 20.0, subgrupo="Sela exótica", bonus_pericia=[_bonus("cavalgar", 2, condicao="permanecer na sela")], observacao="Unidade omitida na tabela PT-BR ('60')."),
        _item("Sela exótica de montaria", "montarias_e_equipamentos", "30 PO", 30.0, 15.0, subgrupo="Sela exótica", observacao="Unidade omitida na tabela PT-BR ('30')."),
    ]

    transporte = [
        _item("Barco a remo", "transporte", "50 PO", 50.0, 50.0, resumo="2,25 km/h; 2 a 3 passageiros Médios."),
        _item("Remo", "transporte", "2 PO", 2.0, 5.0),
        _item("Barcaça", "transporte", "3.000 PO", 3000.0, 0.0, resumo="1,5 km/h; 40–50 t de carga ou 100 soldados."),
        _item("Carroça", "transporte", "35 PO", 35.0, 200.0, resumo="4 rodas, aberta; inclui arreios."),
        _item("Carruagem", "transporte", "100 PO", 100.0, 300.0, resumo="Cabine fechada (4 passageiros + 2 condutores); inclui arreios."),
        _item("Charrete", "transporte", "15 PO", 15.0, 100.0, resumo="2 rodas; inclui arreios."),
        _item("Galeão", "transporte", "30.000 PO", 30000.0, 0.0, resumo="6 km/h; 150 t ou 250 soldados; aríete opcional +8.000 PO."),
        _item("Navio de guerra", "transporte", "25.000 PO", 25000.0, 0.0, resumo="3,75 km/h; 160 soldados."),
        _item("Navio", "transporte", "10.000 PO", 10000.0, 0.0, resumo="4,5 km/h; 50 t ou 120 soldados; oceânico."),
        _item("Trenó", "transporte", "20 PO", 20.0, 150.0, resumo="Para neve/gelo; inclui arreios."),
        _item("Veleiro", "transporte", "10.000 PO", 10000.0, 0.0, resumo="3 km/h; 150 t; viagens marítimas."),
    ]

    servicos_e_magias = [
        _item("Condução de carroça", "servicos_e_magias", "3 PC a cada 1,5 km", 0.03, 0.0, custo_formula="3 PC / 1,5 km entre cidades (1 PC dentro da cidade)"),
        _item("Mensageiro", "servicos_e_magias", "2 PC a cada 1,5 km", 0.02, 0.0, custo_formula="2 PC / 1,5 km"),
        _item("Passagem de navio", "servicos_e_magias", "1 PP a cada 1,5 km", 0.1, 0.0, custo_formula="1 PP / 1,5 km (dobrado para criaturas Grandes+)"),
        _item("Trabalhador treinado (por dia)", "servicos_e_magias", "3 PP por dia", 0.3, 0.0, subgrupo="Trabalhador"),
        _item("Trabalhador sem treinamento (por dia)", "servicos_e_magias", "1 PP por dia", 0.1, 0.0, subgrupo="Trabalhador"),
        _item("Pedágio (estrada ou portão)", "servicos_e_magias", "1 PC", 0.01, 0.0),
        _item("Magia, nível 0", "servicos_e_magias", "NC x 5 PO", None, 0.0, id_custom="magia_nivel_0", custo_formula="NC * 5 PO + componentes/10% foco + 5 PO/XP"),
        _item("Magia, 1º nível", "servicos_e_magias", "NC x 10 PO", None, 0.0, id_custom="magia_nivel_1", custo_formula="NC * 10 PO + componentes/10% foco + 5 PO/XP"),
        _item("Magia, 2º nível", "servicos_e_magias", "NC x 20 PO", None, 0.0, id_custom="magia_nivel_2", custo_formula="NC * 20 PO + componentes/10% foco + 5 PO/XP"),
        _item("Magia, 3º nível", "servicos_e_magias", "NC x 30 PO", None, 0.0, id_custom="magia_nivel_3", custo_formula="NC * 30 PO + componentes/10% foco + 5 PO/XP"),
        _item("Magia, 4º nível", "servicos_e_magias", "NC x 40 PO", None, 0.0, id_custom="magia_nivel_4", custo_formula="NC * 40 PO + componentes/10% foco + 5 PO/XP"),
        _item("Magia, 5º nível", "servicos_e_magias", "NC x 50 PO", None, 0.0, id_custom="magia_nivel_5", custo_formula="NC * 50 PO + componentes/10% foco + 5 PO/XP"),
        _item("Magia, 6º nível", "servicos_e_magias", "NC x 60 PO", None, 0.0, id_custom="magia_nivel_6", custo_formula="NC * 60 PO + componentes/10% foco + 5 PO/XP"),
        _item("Magia, 7º nível", "servicos_e_magias", "NC x 70 PO", None, 0.0, id_custom="magia_nivel_7", custo_formula="NC * 70 PO + componentes/10% foco + 5 PO/XP"),
        _item("Magia, 8º nível", "servicos_e_magias", "NC x 80 PO", None, 0.0, id_custom="magia_nivel_8", custo_formula="NC * 80 PO + componentes/10% foco + 5 PO/XP"),
        _item("Magia, 9º nível", "servicos_e_magias", "NC x 90 PO", None, 0.0, id_custom="magia_nivel_9", custo_formula="NC * 90 PO + componentes/10% foco + 5 PO/XP"),
    ]

    return {
        "equipamento_de_aventura": equipamento_de_aventura,
        "substancias_e_itens_especiais": substancias_e_itens_especiais,
        "ferramentas_e_kits_de_pericia": ferramentas_e_kits_de_pericia,
        "roupas": roupas,
        "alimentos_bebidas_hospedagem": alimentos_bebidas_hospedagem,
        "montarias_e_equipamentos": montarias_e_equipamentos,
        "transporte": transporte,
        "servicos_e_magias": servicos_e_magias,
    }


def construir_equipamentos() -> dict[str, Any]:
    """Monta a estrutura completa de dados/dnd35/equipamentos.json."""
    return {
        "metadados": {
            "sistema": "Dungeons & Dragons 3.5",
            "edicao": "Livro do Jogador (Edição Revisada em Português)",
            "capitulo": "Capítulo 7: Equipamento",
            "paginas": "111–132",
            "fonte_pdf": "ref/3.5/3.5 Equipamentos.pdf",
            "observacao_unidades": (
                "Custos padronizados em peças de ouro (custo_po) preservando o texto original (custo_texto); "
                "pesos em quilogramas (peso_kg) para personagens Médios."
            ),
        },
        "regras_gerais": _regras_gerais(),
        "armas": _armas(),
        "armaduras": _armaduras(),
        "escudos": _escudos(),
        "extras_armadura": _extras_armadura(),
        "itens_e_servicos": _itens_e_servicos(),
    }


def validar_equipamentos(dados: dict[str, Any]) -> list[str]:
    """Valida integridade estrutural e referências cruzadas com classes.json e pericias.json."""
    erros: list[str] = []

    classes_json = json.loads(CAMINHO_CLASSES.read_text(encoding="utf-8"))
    pericias_json = json.loads(CAMINHO_PERICIAS.read_text(encoding="utf-8"))
    classes_validas = {c["id"] for c in classes_json["classes"]}
    pericias_validas = {p["id"] for p in pericias_json["pericias"]}

    recursos = dados["regras_gerais"]["recursos_iniciais_por_classe"]
    ids_recursos = {r["classe_id"] for r in recursos}
    if ids_recursos != classes_validas:
        erros.append(f"Divergência em recursos_iniciais_por_classe: faltando={classes_validas - ids_recursos}, extras={ids_recursos - classes_validas}")

    ids_armas: set[str] = set()
    for arma in dados["armas"]:
        aid = arma["id"]
        if aid in ids_armas:
            erros.append(f"ID de arma duplicado: {aid}")
        ids_armas.add(aid)
        if arma["proficiencia"] not in PROFICIENCIAS_VALIDAS:
            erros.append(f"Proficiência inválida em {aid}: {arma['proficiencia']}")
        if arma["categoria_uso"] not in CATEGORIAS_USO_VALIDAS:
            erros.append(f"Categoria de uso inválida em {aid}: {arma['categoria_uso']}")

    for arma in dados["armas"]:
        for alvo in arma.get("compativel_com", []):
            if alvo not in ids_armas:
                erros.append(f"Munição {arma['id']} referencia arma inexistente: {alvo}")

    ids_armaduras: set[str] = set()
    for arm in dados["armaduras"]:
        if arm["id"] in ids_armaduras:
            erros.append(f"ID de armadura duplicado: {arm['id']}")
        ids_armaduras.add(arm["id"])
        if arm["categoria"] not in CATEGORIAS_ARMADURA_VALIDAS:
            erros.append(f"Categoria de armadura inválida em {arm['id']}: {arm['categoria']}")
    if len(dados["armaduras"]) != 12:
        erros.append(f"Esperado 12 armaduras na Tabela 7-6, encontrado {len(dados['armaduras'])}")

    ids_escudos: set[str] = set()
    for esc in dados["escudos"]:
        if esc["id"] in ids_escudos:
            erros.append(f"ID de escudo duplicado: {esc['id']}")
        ids_escudos.add(esc["id"])
        if esc["arma_ataque_id"] and esc["arma_ataque_id"] not in ids_armas:
            erros.append(f"Escudo {esc['id']} referencia arma_ataque_id inexistente: {esc['arma_ataque_id']}")
    if len(dados["escudos"]) != 6:
        erros.append(f"Esperado 6 escudos na Tabela 7-6, encontrado {len(dados['escudos'])}")

    for extra in dados["extras_armadura"]:
        if extra.get("arma_ataque_id") and extra["arma_ataque_id"] not in ids_armas:
            erros.append(f"Extra {extra['id']} referencia arma_ataque_id inexistente: {extra['arma_ataque_id']}")
        for esc_id in extra.get("incompativel_com", []):
            if esc_id not in ids_escudos:
                erros.append(f"Extra {extra['id']} referencia escudo inexistente: {esc_id}")

    cats = set(dados["itens_e_servicos"].keys())
    if cats != CATEGORIAS_ITENS_VALIDAS:
        erros.append(f"Categorias de itens divergentes: {cats ^ CATEGORIAS_ITENS_VALIDAS}")

    ids_itens: set[str] = set()
    for cat, lista in dados["itens_e_servicos"].items():
        for item in lista:
            iid = item["id"]
            if iid in ids_itens:
                erros.append(f"ID de item duplicado: {iid}")
            ids_itens.add(iid)
            if item["categoria"] != cat:
                erros.append(f"Item {iid} em categoria {cat} tem campo categoria={item['categoria']}")
            for b in item.get("bonus_pericia", []):
                if b["pericia_id"] not in pericias_validas:
                    erros.append(f"Item {iid} referencia pericia_id inexistente: {b['pericia_id']}")

    return erros


def main() -> None:
    """Gera dados/dnd35/equipamentos.json e executa validação cruzada."""
    dados = construir_equipamentos()
    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    CAMINHO_SAIDA.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    recarregado = json.loads(CAMINHO_SAIDA.read_text(encoding="utf-8"))
    erros = validar_equipamentos(recarregado)
    if erros:
        for erro in erros:
            print(f"ERRO: {erro}")
        raise SystemExit(1)

    total_itens = sum(len(v) for v in recarregado["itens_e_servicos"].values())
    print(
        f"equipamentos.json gerado e validado com sucesso! "
        f"({len(recarregado['armas'])} armas/munições, "
        f"{len(recarregado['armaduras'])} armaduras, "
        f"{len(recarregado['escudos'])} escudos, "
        f"{len(recarregado['extras_armadura'])} acessórios, "
        f"{total_itens} itens/serviços em {len(recarregado['itens_e_servicos'])} categorias)"
    )


if __name__ == "__main__":
    main()
