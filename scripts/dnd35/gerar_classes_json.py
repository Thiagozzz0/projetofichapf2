"""Gerador e validador de dados/dnd35/classes.json a partir de ref/3.5/3.5 - classes básico.pdf (pp. 21–60)."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_SAIDA = RAIZ_PROJETO / "dados" / "dnd35" / "classes.json"

TENDENCIAS_TODAS = ["LB", "NB", "CB", "LN", "N", "CN", "LM", "NM", "CM"]
TENDENCIAS_NAO_LEAIS = ["NB", "CB", "N", "CN", "NM", "CM"]
TENDENCIAS_NEUTRAS_EIXO = ["NB", "LN", "N", "CN", "NM"]
TENDENCIAS_LEAIS = ["LB", "LN", "LM"]


def _slugify(texto: str) -> str:
    """Converte um nome em identificador snake_case ASCII."""
    normalizado = unicodedata.normalize("NFKD", texto)
    sem_acentos = "".join(c for c in normalizado if not unicodedata.combining(c))
    return re.sub(r"[^a-zA-Z0-9]+", "_", sem_acentos.lower()).strip("_")


def _bba_por_nivel(nivel: int, tipo: str) -> int:
    """Calcula o Bônus Base de Ataque conforme a Tabela 3–1."""
    if tipo == "bom":
        return nivel
    if tipo == "medio":
        return (3 * nivel) // 4
    if tipo == "ruim":
        return nivel // 2
    raise ValueError(f"Tipo de BBA inválido: {tipo}")


def _ataques_iterativos(bba: int) -> list[int]:
    """Retorna a lista de bônus de ataques iterativos para um BBA (ex.: +11/+6/+1)."""
    if bba <= 0:
        return [0]
    return list(range(bba, 0, -5))


def _resistencia_por_nivel(nivel: int, boa: bool) -> int:
    """Calcula o bônus base de resistência (Bom ou Ruim) conforme a Tabela 3–1."""
    return 2 + (nivel // 2) if boa else nivel // 3


def _habilidade(
    nome: str,
    nivel_aquisicao: int,
    descricao: str,
    tipo: str | None = None,
) -> dict[str, Any]:
    """Cria uma entrada normalizada de característica de classe."""
    return {
        "id": _slugify(nome),
        "nome": nome,
        "tipo": tipo,
        "nivel_aquisicao": nivel_aquisicao,
        "descricao": descricao,
    }


def _construir_progressao_padrao(
    bba_tipo: str,
    resistencias_boas: list[str],
    eventos: dict[int, list[str]],
) -> list[dict[str, Any]]:
    """Gera os 20 níveis padrão de progressão (BBA, Fort/Ref/Von e especiais)."""
    linhas: list[dict[str, Any]] = []
    boas = set(resistencias_boas)
    for nivel in range(1, 21):
        bba = _bba_por_nivel(nivel, bba_tipo)
        linhas.append(
            {
                "nivel": nivel,
                "bba": bba,
                "ataques_iterativos": _ataques_iterativos(bba),
                "fortitude": _resistencia_por_nivel(nivel, "fortitude" in boas),
                "reflexos": _resistencia_por_nivel(nivel, "reflexos" in boas),
                "vontade": _resistencia_por_nivel(nivel, "vontade" in boas),
                "especiais": eventos.get(nivel, []),
            }
        )
    return linhas


def _tabela_magias(linhas_por_nivel: dict[int, dict[str, int]]) -> dict[str, dict[str, int]]:
    """Converte chaves inteiras de nível em chaves string '1'..'20' preservando círculos."""
    return {str(nivel): dict(circulos) for nivel, circulos in linhas_por_nivel.items()}


def _construir_classe(
    *,
    id_classe: str,
    nome: str,
    abreviacao: str,
    paginas_livro: str,
    funcao: str,
    descricao: str,
    habilidades_chave: list[str],
    tendencia_regra: str,
    tendencias_permitidas: list[str],
    dado_vida: str,
    bba_tipo: str,
    resistencias_boas: list[str],
    pericias_por_nivel: int,
    pericias_de_classe: list[str],
    proficiencias: dict[str, Any],
    habilidades: list[dict[str, Any]],
    progressao: list[dict[str, Any]],
    conjuracao: dict[str, Any] | None = None,
    ex_membro: str | None = None,
    extras: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Monta o dicionário completo de uma classe básica de D&D 3.5."""
    dados: dict[str, Any] = {
        "id": id_classe,
        "nome": nome,
        "abreviacao": abreviacao,
        "paginas_livro": paginas_livro,
        "funcao": funcao,
        "descricao": descricao,
        "habilidades_chave": habilidades_chave,
        "tendencia": {
            "regra": tendencia_regra,
            "permitidas": tendencias_permitidas,
        },
        "dado_vida": dado_vida,
        "dado_vida_lados": int(dado_vida[1:]),
        "bba_tipo": bba_tipo,
        "resistencias_boas": resistencias_boas,
        "pericias_por_nivel": pericias_por_nivel,
        "pericias_multiplicador_nivel_1": 4,
        "pericias_de_classe": pericias_de_classe,
        "pericias_de_classe_ids": [_slugify(p) for p in pericias_de_classe],
        "proficiencias": proficiencias,
        "conjuracao": conjuracao,
        "habilidades": habilidades,
        "progressao": progressao,
        "ex_membro": ex_membro,
    }
    if extras:
        dados.update(extras)
    return dados


def _regras_gerais() -> dict[str, Any]:
    """Constrói Tabela 3–1, Tabela 3–2, Dados de Vida e regras de Multiclasse (pp. 22–23, 59–60)."""
    tabela_xp = []
    niveis_talento = {1, 3, 6, 9, 12, 15, 18}
    niveis_atributo = {4, 8, 12, 16, 20}
    talento_num = 0
    atributo_num = 0
    for n in range(1, 21):
        if n in niveis_talento:
            talento_num += 1
        if n in niveis_atributo:
            atributo_num += 1
        grad_classe = n + 3
        tabela_xp.append(
            {
                "nivel": n,
                "xp_minimo": (n * (n - 1) // 2) * 1000,
                "graduacao_max_classe": grad_classe,
                "graduacao_max_cruzada": grad_classe / 2,
                "ganha_talento": n in niveis_talento,
                "numero_talento": talento_num if n in niveis_talento else None,
                "ganha_aumento_atributo": n in niveis_atributo,
                "numero_aumento_atributo": atributo_num if n in niveis_atributo else None,
            }
        )

    progressoes_base = []
    for n in range(1, 21):
        progressoes_base.append(
            {
                "nivel_classe": n,
                "resistencia_boa": _resistencia_por_nivel(n, True),
                "resistencia_ruim": _resistencia_por_nivel(n, False),
                "bba_bom": _bba_por_nivel(n, "bom"),
                "bba_bom_ataques": _ataques_iterativos(_bba_por_nivel(n, "bom")),
                "bba_medio": _bba_por_nivel(n, "medio"),
                "bba_medio_ataques": _ataques_iterativos(_bba_por_nivel(n, "medio")),
                "bba_ruim": _bba_por_nivel(n, "ruim"),
                "bba_ruim_ataques": _ataques_iterativos(_bba_por_nivel(n, "ruim")),
            }
        )

    return {
        "tabela_xp_e_beneficios": tabela_xp,
        "progressoes_base": progressoes_base,
        "dados_de_vida": {
            "d4": ["feiticeiro", "mago"],
            "d6": ["bardo", "ladino"],
            "d8": ["clerigo", "druida", "monge", "ranger"],
            "d10": ["guerreiro", "paladino"],
            "d12": ["barbaro"],
            "regra_nivel_1": "No 1º nível de personagem, o Dado de Vida fornece o valor máximo + modificador de Constituição (mínimo 1 PV por nível).",
            "regra_niveis_subsequentes": "A partir do 2º nível, joga-se 1 DV da classe escolhida + modificador de Constituição (mínimo 1 PV por nível).",
        },
        "avancando_nivel": {
            "regra_xp_excedente": "Um personagem só pode avançar um nível por vez; XP excedente suficiente para dois níveis é reduzido para 1 XP abaixo do nível seguinte.",
            "aumento_constituicao_retroativo": "Se o modificador de Constituição aumentar permanentemente (ex.: nos níveis 4, 8, 12, 16, 20), adicione +1 PV por nível de personagem já possuído.",
            "pontos_pericia_minimo": 1,
        },
        "multiclasse": {
            "acumulo_bba_e_resistencias": "Some os bônus base de ataque e de resistência (Fortitude, Reflexos, Vontade) de cada classe; ataques iterativos derivam do BBA total.",
            "pericias": "Se uma perícia for perícia de classe de qualquer uma das classes do personagem, o teto é nível do personagem + 3; porém no momento da compra, cada ponto segue o custo (1:1 ou 2:1) da classe adquirida naquele nível.",
            "talentos_e_atributos": "Talentos (1, 3, 6, 9, 12, 15, 18) e aumentos de atributo (4, 8, 12, 16, 20) dependem do nível total de personagem.",
            "adicionando_nova_classe": "Não concede PV máximo no 1º DV da nova classe, nem ×4 nos pontos de perícia, nem equipamento/dinheiro inicial.",
            "penalidade_xp": "20% de penalidade de XP para cada classe não favorecida com 2 ou mais níveis de diferença em relação à classe não favorecida mais alta (classe favorecida racial é ignorada; humanos e meio-elfos ignoram sua classe de maior nível).",
            "restricoes_especiais": [
                "Monge e Paladino que avançarem em outra classe nunca mais podem adquirir níveis em Monge ou Paladino, respectivamente.",
                "Personagem que adquire Bárbaro não se torna analfabeto; Bárbaro que adquire outra classe torna-se alfabetizado.",
                "Níveis de Bárbaro e Ladino acumulam para Esquiva Sobrenatural; Clérigo e Paladino (nível 4+) acumulam para Expulsar Mortos-Vivos (nível de clérigo + nível de paladino - 3); Feiticeiro e Mago acumulam para Familiar; Druida e Ranger (nível 4+) acumulam para Companheiro Animal (nível de druida + 1/2 nível de ranger).",
            ],
        },
    }


def _companheiros_e_montarias() -> dict[str, Any]:
    """Estrutura Familiares, Companheiro Animal (Druida/Ranger) e Montaria Especial (Paladino)."""
    return {
        "familiares": {
            "classes": ["feiticeiro", "mago"],
            "custo_invocacao_po": 100,
            "tempo_invocacao": "24 horas",
            "pv_mestre": "Metade dos PV totais do mestre (arredondado para baixo).",
            "morte_ou_dispensa": "Teste de Fortitude CD 15; fracasso perde 200 XP por nível de classe (sucesso perde metade); substituição somente após 1 ano e 1 dia.",
            "opcoes": [
                {"id": "cobra", "nome": "Cobra (víbora pequena)", "bonus_mestre": "+3 em Blefar"},
                {"id": "coruja", "nome": "Coruja", "bonus_mestre": "+3 em Observar na penumbra"},
                {"id": "corvo", "nome": "Corvo", "bonus_mestre": "+3 em Avaliação e fala um idioma à escolha do mestre"},
                {"id": "falcao", "nome": "Falcão", "bonus_mestre": "+3 em Observar em locais iluminados"},
                {"id": "gato", "nome": "Gato", "bonus_mestre": "+3 em Furtividade"},
                {"id": "lagarto", "nome": "Lagarto", "bonus_mestre": "+3 em Escalar"},
                {"id": "morcego", "nome": "Morcego", "bonus_mestre": "+3 em Ouvir"},
                {"id": "rato", "nome": "Rato", "bonus_mestre": "+2 em Fortitude"},
                {"id": "sapo", "nome": "Sapo", "bonus_mestre": "+3 pontos de vida"},
                {"id": "texugo", "nome": "Texugo", "bonus_mestre": "+2 em Reflexos"},
            ],
            "progressao": [
                {"niveis_mestre": "1–2", "armadura_natural": 1, "inteligencia": 6, "especiais": ["Prontidão", "Evasão aprimorada", "Partilhar magias", "Vínculo empático"]},
                {"niveis_mestre": "3–4", "armadura_natural": 2, "inteligencia": 7, "especiais": ["Transmitir magias de toque"]},
                {"niveis_mestre": "5–6", "armadura_natural": 3, "inteligencia": 8, "especiais": ["Falar com mestre"]},
                {"niveis_mestre": "7–8", "armadura_natural": 4, "inteligencia": 9, "especiais": ["Falar com animais de sua espécie"]},
                {"niveis_mestre": "9–10", "armadura_natural": 5, "inteligencia": 10, "especiais": []},
                {"niveis_mestre": "11–12", "armadura_natural": 6, "inteligencia": 11, "especiais": ["Resistência à magia (nível do mestre + 5)"]},
                {"niveis_mestre": "13–14", "armadura_natural": 7, "inteligencia": 12, "especiais": ["Vidência no familiar (1/dia)"]},
                {"niveis_mestre": "15–16", "armadura_natural": 8, "inteligencia": 13, "especiais": []},
                {"niveis_mestre": "17–18", "armadura_natural": 9, "inteligencia": 14, "especiais": []},
                {"niveis_mestre": "19–20", "armadura_natural": 10, "inteligencia": 15, "especiais": []},
            ],
        },
        "companheiro_animal": {
            "classes": ["druida", "ranger"],
            "regra_ranger": "O ranger adquire Companheiro Animal no 4º nível e usa metade do seu nível de ranger como nível efetivo de druida.",
            "iniciais_nivel_1": {
                "terrestres": ["Águia", "Cachorro", "Cachorro de montaria", "Camelo", "Cavalo leve", "Cavalo pesado", "Coruja", "Falcão", "Lobo", "Pônei", "Rato atroz", "Texugo", "Víbora Pequena", "Víbora Média"],
                "aquaticos": ["Crocodilo", "Golfinho", "Lula", "Tubarão Médio"],
            },
            "alternativos": [
                {
                    "nivel_druida_min": 4,
                    "ajuste_nivel": -3,
                    "terrestres": ["Búfalo", "Carcaju", "Cobra constritora", "Cobra víbora Grande", "Doninha atroz", "Gorila", "Guepardo", "Javali", "Lagarto", "Leopardo", "Morcego atroz", "Texugo atroz", "Urso negro"],
                    "aquaticos": ["Crocodilo", "Tubarão Grande"],
                },
                {
                    "nivel_druida_min": 7,
                    "ajuste_nivel": -6,
                    "terrestres": ["Carcaju atroz", "Cobra víbora Enorme", "Deinonychus", "Gorila atroz", "Leão", "Lobo atroz", "Porco-do-mato atroz", "Rinoceronte", "Tigre", "Urso marrom"],
                    "aquaticos": ["Crocodilo gigante", "Elasmossauro"],
                },
                {
                    "nivel_druida_min": 10,
                    "ajuste_nivel": -9,
                    "terrestres": ["Cobra constritora gigante", "Leão atroz", "Megaraptor", "Urso polar"],
                    "aquaticos": ["Baleia orca", "Tubarão enorme"],
                },
                {
                    "nivel_druida_min": 13,
                    "ajuste_nivel": -12,
                    "terrestres": ["Elefante", "Urso atroz"],
                    "aquaticos": ["Polvo gigante"],
                },
                {
                    "nivel_druida_min": 16,
                    "ajuste_nivel": -15,
                    "terrestres": ["Tigre atroz", "Tiranossauro", "Triceratops"],
                    "aquaticos": ["Lula gigante", "Tubarão atroz"],
                },
            ],
            "progressao": [
                {"nivel_druida": "1–2", "dv_adicional": 0, "armadura_natural": 0, "bonus_for_des": 0, "truques_adicionais": 1, "especiais": ["Vínculo com companheiro animal", "Partilhar magias"]},
                {"nivel_druida": "3–5", "dv_adicional": 2, "armadura_natural": 2, "bonus_for_des": 1, "truques_adicionais": 2, "especiais": ["Evasão"]},
                {"nivel_druida": "6–8", "dv_adicional": 4, "armadura_natural": 4, "bonus_for_des": 2, "truques_adicionais": 3, "especiais": ["Devoção (+4 Vontade contra encantamento)"]},
                {"nivel_druida": "9–11", "dv_adicional": 6, "armadura_natural": 6, "bonus_for_des": 3, "truques_adicionais": 4, "especiais": ["Ataques múltiplos"]},
                {"nivel_druida": "12–14", "dv_adicional": 8, "armadura_natural": 8, "bonus_for_des": 4, "truques_adicionais": 5, "especiais": []},
                {"nivel_druida": "15–17", "dv_adicional": 10, "armadura_natural": 10, "bonus_for_des": 5, "truques_adicionais": 6, "especiais": ["Evasão aprimorada"]},
                {"nivel_druida": "18–20", "dv_adicional": 12, "armadura_natural": 12, "bonus_for_des": 6, "truques_adicionais": 7, "especiais": []},
            ],
        },
        "montaria_especial": {
            "classe": "paladino",
            "nivel_inicio": 5,
            "padrao_medio": "Cavalo de guerra pesado",
            "padrao_pequeno": "Pônei de guerra",
            "progressao": [
                {"nivel_paladino": "5–7", "dv_adicional": 2, "armadura_natural": 4, "bonus_forca": 1, "inteligencia": 6, "especiais": ["Vínculo empático", "Evasão aprimorada", "Partilhar magias", "Partilhar testes de resistência"]},
                {"nivel_paladino": "8–10", "dv_adicional": 4, "armadura_natural": 6, "bonus_forca": 2, "inteligencia": 7, "especiais": ["Deslocamento aprimorado (+3 m)"]},
                {"nivel_paladino": "11–14", "dv_adicional": 6, "armadura_natural": 8, "bonus_forca": 3, "inteligencia": 8, "especiais": ["Comandar criaturas de sua espécie"]},
                {"nivel_paladino": "15–20", "dv_adicional": 8, "armadura_natural": 10, "bonus_forca": 4, "inteligencia": 9, "especiais": ["Resistência à Magia (5 + nível de paladino)"]},
            ],
        },
    }


def _barbaro() -> dict[str, Any]:
    eventos = {
        1: ["Movimento rápido", "Analfabetismo", "Fúria 1/dia"],
        2: ["Esquiva sobrenatural"],
        3: ["Sentir armadilhas +1"],
        4: ["Fúria 2/dia"],
        5: ["Esquiva sobrenatural aprimorada"],
        6: ["Sentir armadilhas +2"],
        7: ["Redução de dano 1/-"],
        8: ["Fúria 3/dia"],
        9: ["Sentir armadilhas +3"],
        10: ["Redução de dano 2/-"],
        11: ["Fúria maior"],
        12: ["Fúria 4/dia", "Sentir armadilhas +4"],
        13: ["Redução de dano 3/-"],
        14: ["Vontade inabalável"],
        15: ["Sentir armadilhas +5"],
        16: ["Redução de dano 4/-", "Fúria 5/dia"],
        17: ["Fúria incansável"],
        18: ["Sentir armadilhas +6"],
        19: ["Redução de dano 5/-"],
        20: ["Fúria poderosa", "Fúria 6/dia"],
    }
    return _construir_classe(
        id_classe="barbaro",
        nome="Bárbaro",
        abreviacao="Bbr",
        paginas_livro="24–26",
        funcao="Combatente de linha de frente e batedor veloz das regiões selvagens.",
        descricao="Um combatente violento, que usa a fúria e o instinto para derrotar seus inimigos.",
        habilidades_chave=["forca", "destreza", "constituicao", "sabedoria"],
        tendencia_regra="Qualquer uma, exceto Leal.",
        tendencias_permitidas=TENDENCIAS_NAO_LEAIS,
        dado_vida="d12",
        bba_tipo="bom",
        resistencias_boas=["fortitude"],
        pericias_por_nivel=4,
        pericias_de_classe=[
            "Adestrar Animais", "Cavalgar", "Escalar", "Intimidação",
            "Natação", "Ofícios", "Ouvir", "Saltar", "Sobrevivência",
        ],
        proficiencias={
            "armas": ["Todas as armas simples", "Todas as armas comuns"],
            "armaduras": ["Armaduras leves", "Armaduras médias"],
            "escudos": ["Todos os escudos (exceto escudo de corpo)"],
            "observacoes": None,
        },
        habilidades=[
            _habilidade("Movimento Rápido", 1, "Deslocamento básico +3 m quando sem armadura ou com armadura leve ou média e sem carga pesada.", "Ext"),
            _habilidade("Analfabetismo", 1, "Não sabe ler/escrever automaticamente; aprende por 2 pontos de perícia ou ao adquirir nível em outra classe.", None),
            _habilidade("Fúria", 1, "1/dia (aumenta nos níveis 4, 8, 12, 16 e 20; máx. 6/dia). Concede +4 FOR, +4 CON (+2 PV/nível) e +2 moral em Vontade, com -2 na CA. Dura 3 + mod. CON ajustado em rodadas; deixa fatigado ao terminar.", "Ext"),
            _habilidade("Esquiva Sobrenatural", 2, "Mantém bônus de Destreza na CA mesmo surpreso ou contra atacante invisível (perde se imobilizado). Acumula com outras classes para Esquiva Sobrenatural Aprimorada.", "Ext"),
            _habilidade("Sentir Armadilhas", 3, "+1 em Reflexos contra armadilhas e +1 de esquiva na CA contra armadilhas (aumenta +1 a cada 3 níveis: 6º, 9º, 12º, 15º e 18º).", "Ext"),
            _habilidade("Esquiva Sobrenatural Aprimorada", 5, "Não pode ser flanqueado; somente ladinos com pelo menos 4 níveis acima do nível de bárbaro podem flanqueá-lo para ataque furtivo.", "Ext"),
            _habilidade("Redução de Dano", 7, "Ignora 1/- de dano de armas e ataques naturais no 7º nível, aumentando +1 a cada 3 níveis (2/- no 10º, 3/- no 13º, 4/- no 16º e 5/- no 19º).", "Ext"),
            _habilidade("Fúria Maior", 11, "Durante a fúria, bônus de Força e Constituição sobe para +6 e bônus de moral em Vontade sobe para +3 (penalidade na CA continua -2).", "Ext"),
            _habilidade("Vontade Inabalável", 14, "Enquanto em fúria, recebe +4 de bônus em testes de Vontade contra magias de encantamento (acumula com bônus de moral da fúria).", "Ext"),
            _habilidade("Fúria Incansável", 17, "Não fica mais fatigado ao término da fúria.", "Ext"),
            _habilidade("Fúria Poderosa", 20, "Durante a fúria, bônus de Força e Constituição sobe para +8 e bônus de moral em Vontade sobe para +4 (penalidade na CA continua -2).", "Ext"),
        ],
        progressao=_construir_progressao_padrao("bom", ["fortitude"], eventos),
        ex_membro="Um bárbaro que se torne Leal perde a habilidade Fúria e não pode mais adquirir níveis de bárbaro, mantendo as demais características.",
    )


def _bardo() -> dict[str, Any]:
    eventos = {
        1: ["Música de bardo", "Conhecimento de bardo", "Música de proteção", "Fascinar", "Inspirar coragem +1"],
        3: ["Inspirar competência"],
        6: ["Sugestão"],
        8: ["Inspirar coragem +2"],
        9: ["Inspirar grandeza"],
        12: ["Melodia da libertação"],
        14: ["Inspirar coragem +3"],
        15: ["Inspirar heroísmo"],
        18: ["Sugestão em massa"],
        20: ["Inspirar coragem +4"],
    }
    magias_dia = _tabela_magias({
        1: {"0": 2},
        2: {"0": 3, "1": 0},
        3: {"0": 3, "1": 1},
        4: {"0": 3, "1": 2, "2": 0},
        5: {"0": 3, "1": 3, "2": 1},
        6: {"0": 3, "1": 3, "2": 2},
        7: {"0": 3, "1": 3, "2": 2, "3": 0},
        8: {"0": 3, "1": 3, "2": 3, "3": 1},
        9: {"0": 3, "1": 3, "2": 3, "3": 2},
        10: {"0": 3, "1": 3, "2": 3, "3": 2, "4": 0},
        11: {"0": 3, "1": 3, "2": 3, "3": 3, "4": 1},
        12: {"0": 3, "1": 3, "2": 3, "3": 3, "4": 2},
        13: {"0": 3, "1": 3, "2": 3, "3": 3, "4": 2, "5": 0},
        14: {"0": 4, "1": 3, "2": 3, "3": 3, "4": 3, "5": 1},
        15: {"0": 4, "1": 4, "2": 3, "3": 3, "4": 3, "5": 2},
        16: {"0": 4, "1": 4, "2": 4, "3": 3, "4": 3, "5": 2, "6": 0},
        17: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 3, "5": 3, "6": 1},
        18: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 4, "5": 3, "6": 2},
        19: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 4, "5": 4, "6": 3},
        20: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 4, "5": 4, "6": 4},
    })
    magias_conhecidas = _tabela_magias({
        1: {"0": 4},
        2: {"0": 5, "1": 2},
        3: {"0": 6, "1": 3},
        4: {"0": 6, "1": 3, "2": 2},
        5: {"0": 6, "1": 4, "2": 3},
        6: {"0": 6, "1": 4, "2": 3},
        7: {"0": 6, "1": 4, "2": 4, "3": 2},
        8: {"0": 6, "1": 4, "2": 4, "3": 3},
        9: {"0": 6, "1": 4, "2": 4, "3": 3},
        10: {"0": 6, "1": 4, "2": 4, "3": 4, "4": 2},
        11: {"0": 6, "1": 4, "2": 4, "3": 4, "4": 3},
        12: {"0": 6, "1": 4, "2": 4, "3": 4, "4": 3},
        13: {"0": 6, "1": 4, "2": 4, "3": 4, "4": 4, "5": 2},
        14: {"0": 6, "1": 4, "2": 4, "3": 4, "4": 4, "5": 3},
        15: {"0": 6, "1": 4, "2": 4, "3": 4, "4": 4, "5": 3},
        16: {"0": 6, "1": 5, "2": 4, "3": 4, "4": 4, "5": 4, "6": 2},
        17: {"0": 6, "1": 5, "2": 5, "3": 4, "4": 4, "5": 4, "6": 3},
        18: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 4, "5": 4, "6": 3},
        19: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 5, "5": 4, "6": 4},
        20: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 5, "5": 5, "6": 4},
    })
    return _construir_classe(
        id_classe="bardo",
        nome="Bardo",
        abreviacao="Brd",
        paginas_livro="26–30",
        funcao="Suporte versátil, porta-voz social, conjurador arcano espontâneo e especialista em perícias.",
        descricao="Um artista cuja música cria magia — um viajante, um contador de histórias e um faz-tudo.",
        habilidades_chave=["carisma", "destreza", "inteligencia"],
        tendencia_regra="Qualquer uma, exceto Leal.",
        tendencias_permitidas=TENDENCIAS_NAO_LEAIS,
        dado_vida="d6",
        bba_tipo="medio",
        resistencias_boas=["reflexos", "vontade"],
        pericias_por_nivel=6,
        pericias_de_classe=[
            "Acrobacia", "Arte da Fuga", "Atuação", "Avaliação", "Blefar",
            "Concentração", "Conhecimento (todos)", "Decifrar Escrita", "Diplomacia",
            "Disfarces", "Equilíbrio", "Escalar", "Esconder-se", "Falar Idioma",
            "Furtividade", "Identificar Magia", "Natação", "Obter Informação",
            "Ofícios", "Ouvir", "Prestidigitação", "Profissão", "Saltar",
            "Sentir Motivação", "Usar Instrumento Mágico",
        ],
        proficiencias={
            "armas": [
                "Todas as armas simples", "Espada longa", "Sabre", "Bastão",
                "Espada curta", "Arco curto", "Chicote",
            ],
            "armaduras": ["Armaduras leves"],
            "escudos": ["Escudos (exceto escudo de corpo)"],
            "observacoes": "Conjura magias de bardo em armadura leve sem falha de magia arcana; armaduras médias/pesadas e escudos causam falha arcana normal.",
        },
        conjuracao={
            "tipo": "arcana",
            "estilo": "espontanea",
            "atributo": "carisma",
            "nivel_inicio": 1,
            "circulo_maximo": 6,
            "espaco_dominio_extra": False,
            "magias_por_dia": magias_dia,
            "magias_conhecidas": magias_conhecidas,
            "troca_magia_niveis": [5, 8, 11, 14, 17, 20],
            "observacoes": "Todas as magias de bardo possuem componente verbal; 0 na tabela indica apenas espaços bônus de Carisma.",
        },
        habilidades=[
            _habilidade("Música de Bardo", 1, "1 uso/dia por nível de bardo. Ativa efeitos mágicos por música ou poesia mediante requisitos em Atuação (20% falha se ensurdecido).", None),
            _habilidade("Conhecimento de Bardo", 1, "Teste com 1d20 + nível de bardo + mod. Inteligência (+2 com 5 graduações em Conhecimento [história]) para lembrar lendas, itens e figuras locais.", None),
            _habilidade("Música de Proteção", 1, "Requer 3 graduações em Atuação. Aliados a até 9 m usam teste de Atuação no lugar de resistência contra efeitos sônicos ou dependentes de idioma (até 10 rodadas).", "Sob"),
            _habilidade("Fascinar", 1, "Requer 3 graduações em Atuação. Fascina 1 criatura (+1 a cada 3 níveis após o 1º) a até 27 m; Vontade CD = teste de Atuação.", "SM"),
            _habilidade("Inspirar Coragem", 1, "Requer 3 graduações em Atuação. Aliados que ouvirem recebem +1 moral em ataques, dano e resistência contra medo/encantamento (+2 no 8º, +3 no 14º, +4 no 20º).", "Sob"),
            _habilidade("Inspirar Competência", 3, "Requer 6 graduações em Atuação. Um aliado a até 9 m recebe +2 de competência em uma perícia por até 2 minutos.", "Sob"),
            _habilidade("Sugestão", 6, "Requer 9 graduações em Atuação. Aplica efeito similar a Sugestão em criatura fascinada (Vontade CD 10 + 1/2 nível + mod. CAR).", "SM"),
            _habilidade("Inspirar Grandeza", 9, "Requer 12 graduações em Atuação. Concede a si ou aliado (+1 alvo a cada 3 níveis após o 9º) +2 DV (d10), +2 ataque e +1 Fortitude.", "Sob"),
            _habilidade("Melodia da Libertação", 12, "Requer 15 graduações em Atuação. Após 1 min de música, aplica Cancelar Encantamento em um aliado a até 9 m.", "SM"),
            _habilidade("Inspirar Heroísmo", 15, "Requer 18 graduações em Atuação. Concede a si ou aliado (+1 alvo a cada 3 níveis após o 15º) +4 moral em resistências e +4 esquiva na CA.", "Sob"),
            _habilidade("Sugestão em Massa", 18, "Requer 21 graduações em Atuação. Aplica Sugestão simultânea a quaisquer criaturas fascinadas.", "SM"),
        ],
        progressao=_construir_progressao_padrao("medio", ["reflexos", "vontade"], eventos),
        ex_membro="Um bardo que se torne Leal não pode adquirir mais níveis de bardo, mas conserva todas as habilidades anteriores.",
    )


def _clerigo() -> dict[str, Any]:
    eventos = {1: ["Expulsar ou fascinar mortos-vivos"]}
    magias_dia = _tabela_magias({
        1: {"0": 3, "1": 1},
        2: {"0": 4, "1": 2},
        3: {"0": 4, "1": 2, "2": 1},
        4: {"0": 5, "1": 3, "2": 2},
        5: {"0": 5, "1": 3, "2": 2, "3": 1},
        6: {"0": 5, "1": 3, "2": 3, "3": 2},
        7: {"0": 6, "1": 4, "2": 3, "3": 2, "4": 1},
        8: {"0": 6, "1": 4, "2": 3, "3": 3, "4": 2},
        9: {"0": 6, "1": 4, "2": 4, "3": 3, "4": 2, "5": 1},
        10: {"0": 6, "1": 4, "2": 4, "3": 3, "4": 3, "5": 2},
        11: {"0": 6, "1": 5, "2": 4, "3": 4, "4": 3, "5": 2, "6": 1},
        12: {"0": 6, "1": 5, "2": 4, "3": 4, "4": 3, "5": 3, "6": 2},
        13: {"0": 6, "1": 5, "2": 5, "3": 4, "4": 4, "5": 3, "6": 2, "7": 1},
        14: {"0": 6, "1": 5, "2": 5, "3": 4, "4": 4, "5": 3, "6": 3, "7": 2},
        15: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 4, "5": 4, "6": 3, "7": 2, "8": 1},
        16: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 4, "5": 4, "6": 3, "7": 3, "8": 2},
        17: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 5, "5": 4, "6": 4, "7": 3, "8": 2, "9": 1},
        18: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 5, "5": 4, "6": 4, "7": 3, "8": 3, "9": 2},
        19: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 5, "5": 5, "6": 4, "7": 4, "8": 3, "9": 3},
        20: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 5, "5": 5, "6": 4, "7": 4, "8": 4, "9": 4},
    })
    return _construir_classe(
        id_classe="clerigo",
        nome="Clérigo",
        abreviacao="Clr",
        paginas_livro="30–33",
        funcao="Principal curandeiro, suporte mágico divino e combatente defensivo.",
        descricao="Um mestre da magia divina e um guerreiro treinado.",
        habilidades_chave=["sabedoria", "constituicao", "carisma"],
        tendencia_regra="A tendência do clérigo deve estar a até um passo da tendência de sua divindade (St. Cuthbert só LB ou LN). Não pode ser Neutro autêntico a menos que a divindade seja Neutra.",
        tendencias_permitidas=TENDENCIAS_TODAS,
        dado_vida="d8",
        bba_tipo="medio",
        resistencias_boas=["fortitude", "vontade"],
        pericias_por_nivel=2,
        pericias_de_classe=[
            "Concentração", "Conhecimento (arcano)", "Conhecimento (história)",
            "Conhecimento (planos)", "Conhecimento (religião)", "Cura",
            "Diplomacia", "Identificar Magia", "Ofícios", "Profissão",
        ],
        proficiencias={
            "armas": ["Todas as armas simples"],
            "armaduras": ["Armaduras leves", "Armaduras médias", "Armaduras pesadas"],
            "escudos": ["Escudos (exceto escudo de corpo)"],
            "observacoes": "Domínio Guerra concede Foco em Arma e Usar Arma Comum na arma predileta da divindade, se aplicável.",
        },
        conjuracao={
            "tipo": "divina",
            "estilo": "preparada",
            "atributo": "sabedoria",
            "nivel_inicio": 1,
            "circulo_maximo": 9,
            "espaco_dominio_extra": True,
            "magias_por_dia": magias_dia,
            "magias_conhecidas": None,
            "observacoes": "Recebe +1 magia de domínio por dia em cada círculo do 1º ao 9º (não conta para bônus de Sabedoria). Possui Conversão Espontânea (Curar ou Infligir).",
        },
        habilidades=[
            _habilidade("Aura", 1, "Emana aura poderosa correspondente à tendência de sua divindade ou dos domínios Caos/Mal/Bem/Ordem.", "Ext"),
            _habilidade("Domínios e Magias de Domínio", 1, "Escolhe 2 domínios de sua divindade (ou filosofia), recebendo 2 poderes concedidos e +1 espaço de magia de domínio por círculo (1º–9º).", None),
            _habilidade("Conversão Espontânea", 1, "Clérigos Bons (ou Neutros que escolham energia positiva) convertem magias preparadas não-domínio em magias de Curar; Maus (ou energia negativa) convertem em Infligir.", None),
            _habilidade("Expulsar ou Fascinar Mortos-Vivos", 1, "3 + mod. Carisma usos/dia (+2 no teste com 5 graduações em Conhecimento [religião]). Bons expulsam/destroem; Maus fascinam/comandam.", "Sob"),
        ],
        progressao=_construir_progressao_padrao("medio", ["fortitude", "vontade"], eventos),
        ex_membro="Clérigo que viole gravemente o código de sua divindade perde magias e habilidades de classe (mantém armas, armaduras e escudos) até realizar Penitência.",
        extras={
            "idiomas_adicionais": ["Celestial", "Abissal", "Infernal"],
            "dominios_pericias_extras": {
                "animais": ["Conhecimento (natureza)"],
                "plantas": ["Conhecimento (natureza)"],
                "conhecimento": ["Conhecimento (todos)"],
                "viagem": ["Sobrevivência"],
                "enganacao": ["Blefar", "Disfarces", "Esconder-se"],
            },
        },
    )


def _druida() -> dict[str, Any]:
    eventos = {
        1: ["Companheiro animal", "Senso da natureza", "Empatia com a natureza"],
        2: ["Caminho da floresta"],
        3: ["Rastro invisível"],
        4: ["Resistir à tentação da natureza"],
        5: ["Forma selvagem (1/dia)"],
        6: ["Forma selvagem (2/dia)"],
        7: ["Forma selvagem (3/dia)"],
        8: ["Forma selvagem (Grande)"],
        9: ["Imunidade a venenos"],
        10: ["Forma selvagem (4/dia)"],
        11: ["Forma selvagem (Miúda)"],
        12: ["Forma selvagem (plantas)"],
        13: ["Mil faces"],
        14: ["Forma selvagem (5/dia)"],
        15: ["Corpo atemporal", "Forma selvagem (Enorme)"],
        16: ["Forma selvagem (elemental 1/dia)"],
        18: ["Forma selvagem (6/dia, elemental 2/dia)"],
        20: ["Forma selvagem (elemental 3/dia, elemental Enorme)"],
    }
    magias_dia = _tabela_magias({
        1: {"0": 3, "1": 1},
        2: {"0": 4, "1": 2},
        3: {"0": 4, "1": 2, "2": 1},
        4: {"0": 5, "1": 3, "2": 2},
        5: {"0": 5, "1": 3, "2": 2, "3": 1},
        6: {"0": 5, "1": 3, "2": 3, "3": 2},
        7: {"0": 6, "1": 4, "2": 3, "3": 2, "4": 1},
        8: {"0": 6, "1": 4, "2": 3, "3": 3, "4": 2},
        9: {"0": 6, "1": 4, "2": 4, "3": 3, "4": 2, "5": 1},
        10: {"0": 6, "1": 4, "2": 4, "3": 3, "4": 3, "5": 2},
        11: {"0": 6, "1": 5, "2": 4, "3": 4, "4": 3, "5": 2, "6": 1},
        12: {"0": 6, "1": 5, "2": 4, "3": 4, "4": 3, "5": 3, "6": 2},
        13: {"0": 6, "1": 5, "2": 5, "3": 4, "4": 4, "5": 3, "6": 2, "7": 1},
        14: {"0": 6, "1": 5, "2": 5, "3": 4, "4": 4, "5": 3, "6": 3, "7": 2},
        15: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 4, "5": 4, "6": 3, "7": 2, "8": 1},
        16: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 4, "5": 4, "6": 3, "7": 3, "8": 2},
        17: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 5, "5": 4, "6": 4, "7": 3, "8": 2, "9": 1},
        18: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 5, "5": 4, "6": 4, "7": 3, "8": 3, "9": 2},
        19: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 5, "5": 5, "6": 4, "7": 4, "8": 3, "9": 3},
        20: {"0": 6, "1": 5, "2": 5, "3": 5, "4": 5, "5": 5, "6": 4, "7": 4, "8": 4, "9": 4},
    })
    return _construir_classe(
        id_classe="druida",
        nome="Druida",
        abreviacao="Drd",
        paginas_livro="33–37",
        funcao="Conjurador divino versátil, combatente metamorfo (Forma Selvagem) e suporte natural.",
        descricao="Um sábio que extrai energia do mundo natural para conjurar magias divinas e adquirir estranhos poderes mágicos.",
        habilidades_chave=["sabedoria", "destreza"],
        tendencia_regra="Neutro e Bom, Leal e Neutro, Neutro, Caótico e Neutro ou Neutro e Mau.",
        tendencias_permitidas=TENDENCIAS_NEUTRAS_EIXO,
        dado_vida="d8",
        bba_tipo="medio",
        resistencias_boas=["fortitude", "vontade"],
        pericias_por_nivel=4,
        pericias_de_classe=[
            "Adestrar Animais", "Cavalgar", "Concentração", "Conhecimento (natureza)",
            "Cura", "Diplomacia", "Identificar Magia", "Natação", "Observar",
            "Ofícios", "Ouvir", "Profissão", "Sobrevivência",
        ],
        proficiencias={
            "armas": [
                "Adaga", "Bordão", "Cimitarra", "Clava", "Dardo", "Foice",
                "Funda", "Lança", "Lança curta", "Ataques naturais da Forma Selvagem",
            ],
            "armaduras": ["Armaduras leves e médias (não metálicas: acolchoada, corselete de couro, gibão de peles)"],
            "escudos": ["Escudos de madeira (exceto escudo de corpo)"],
            "observacoes": "Usar armadura metálica ou escudo proibido bloqueia magias e habilidades sobrenaturais/similares à magia por 24 horas.",
        },
        conjuracao={
            "tipo": "divina",
            "estilo": "preparada",
            "atributo": "sabedoria",
            "nivel_inicio": 1,
            "circulo_maximo": 9,
            "espaco_dominio_extra": False,
            "magias_por_dia": magias_dia,
            "magias_conhecidas": None,
            "observacoes": "Possui Conversão Espontânea para magias Invocar Aliado da Natureza do mesmo nível ou inferior.",
        },
        habilidades=[
            _habilidade("Companheiro Animal", 1, "Recebe um animal companheiro fiel que evolui conforme o nível de druida (listas alternativas a partir do 4º, 7º, 10º, 13º e 16º níveis).", "Ext"),
            _habilidade("Senso da Natureza", 1, "+2 de bônus nos testes de Conhecimento (natureza) e Sobrevivência.", "Ext"),
            _habilidade("Empatia com a Natureza", 1, "1d20 + nível de druida + mod. Carisma para melhorar atitude de animais (-4 para bestas mágicas com Int 1 ou 2).", "Ext"),
            _habilidade("Caminho da Floresta", 2, "Move-se através de terrenos naturais difíceis com deslocamento normal sem sofrer dano ou impedimentos.", "Ext"),
            _habilidade("Rastro Invisível", 3, "Não deixa rastros em ambientes naturais e não pode ser rastreado.", "Ext"),
            _habilidade("Resistir à Tentação da Natureza", 4, "+4 de bônus nos testes de resistência contra habilidades similares à magia de fadas.", "Ext"),
            _habilidade("Forma Selvagem", 5, "Assume forma de animal Pequeno/Médio 1/dia (2/dia N6, 3/dia N7, Grande N8, 4/dia N10, Miúdo N11, Plantas N12, 5/dia N14, Enorme N15, Elemental 1/dia N16, 6/dia e Elemental 2/dia N18, Elemental 3/dia e Enorme N20).", "Sob"),
            _habilidade("Imunidade a Venenos", 9, "Imunidade contra todos os venenos.", "Ext"),
            _habilidade("Mil Faces", 13, "Muda aparência à vontade como Transformação Momentânea (sem limite diário).", "Sob"),
            _habilidade("Corpo Atemporal", 15, "Não sofre mais penalidades por envelhecimento e é imune a envelhecimento mágico.", "Ext"),
        ],
        progressao=_construir_progressao_padrao("medio", ["fortitude", "vontade"], eventos),
        ex_membro="Druida que deixe de reverenciar a natureza, adote tendência proibida ou ensine Druídico a não-druida perde magias, habilidades e companheiro animal até realizar Penitência.",
        extras={"idiomas_gratuitos": ["Druídico"], "idiomas_adicionais": ["Silvestre"]},
    )


def _feiticeiro() -> dict[str, Any]:
    eventos = {1: ["Invocar familiar"]}
    magias_dia = _tabela_magias({
        1: {"0": 5, "1": 3},
        2: {"0": 6, "1": 4},
        3: {"0": 6, "1": 5},
        4: {"0": 6, "1": 6, "2": 3},
        5: {"0": 6, "1": 6, "2": 4},
        6: {"0": 6, "1": 6, "2": 5, "3": 3},
        7: {"0": 6, "1": 6, "2": 6, "3": 4},
        8: {"0": 6, "1": 6, "2": 6, "3": 5, "4": 3},
        9: {"0": 6, "1": 6, "2": 6, "3": 6, "4": 4},
        10: {"0": 6, "1": 6, "2": 6, "3": 6, "4": 5, "5": 3},
        11: {"0": 6, "1": 6, "2": 6, "3": 6, "4": 6, "5": 4},
        12: {"0": 6, "1": 6, "2": 6, "3": 6, "4": 6, "5": 5, "6": 3},
        13: {"0": 6, "1": 6, "2": 6, "3": 6, "4": 6, "5": 6, "6": 4},
        14: {"0": 6, "1": 6, "2": 6, "3": 6, "4": 6, "5": 6, "6": 5, "7": 3},
        15: {"0": 6, "1": 6, "2": 6, "3": 6, "4": 6, "5": 6, "6": 6, "7": 4},
        16: {"0": 6, "1": 6, "2": 6, "3": 6, "4": 6, "5": 6, "6": 6, "7": 5, "8": 3},
        17: {"0": 6, "1": 6, "2": 6, "3": 6, "4": 6, "5": 6, "6": 6, "7": 6, "8": 4},
        18: {"0": 6, "1": 6, "2": 6, "3": 6, "4": 6, "5": 6, "6": 6, "7": 6, "8": 5, "9": 3},
        19: {"0": 6, "1": 6, "2": 6, "3": 6, "4": 6, "5": 6, "6": 6, "7": 6, "8": 6, "9": 4},
        20: {"0": 6, "1": 6, "2": 6, "3": 6, "4": 6, "5": 6, "6": 6, "7": 6, "8": 6, "9": 6},
    })
    magias_conhecidas = _tabela_magias({
        1: {"0": 4, "1": 2},
        2: {"0": 5, "1": 2},
        3: {"0": 5, "1": 3},
        4: {"0": 6, "1": 3, "2": 1},
        5: {"0": 6, "1": 4, "2": 2},
        6: {"0": 7, "1": 4, "2": 2, "3": 1},
        7: {"0": 7, "1": 5, "2": 3, "3": 2},
        8: {"0": 8, "1": 5, "2": 3, "3": 2, "4": 1},
        9: {"0": 8, "1": 5, "2": 4, "3": 3, "4": 2},
        10: {"0": 9, "1": 5, "2": 4, "3": 3, "4": 2, "5": 1},
        11: {"0": 9, "1": 5, "2": 5, "3": 4, "4": 3, "5": 2},
        12: {"0": 9, "1": 5, "2": 5, "3": 4, "4": 3, "5": 2, "6": 1},
        13: {"0": 9, "1": 5, "2": 5, "3": 4, "4": 4, "5": 3, "6": 2},
        14: {"0": 9, "1": 5, "2": 5, "3": 4, "4": 4, "5": 3, "6": 2, "7": 1},
        15: {"0": 9, "1": 5, "2": 5, "3": 4, "4": 4, "5": 4, "6": 3, "7": 2},
        16: {"0": 9, "1": 5, "2": 5, "3": 4, "4": 4, "5": 4, "6": 3, "7": 2, "8": 1},
        17: {"0": 9, "1": 5, "2": 5, "3": 4, "4": 4, "5": 4, "6": 3, "7": 3, "8": 2},
        18: {"0": 9, "1": 5, "2": 5, "3": 4, "4": 4, "5": 4, "6": 3, "7": 3, "8": 2, "9": 1},
        19: {"0": 9, "1": 5, "2": 5, "3": 4, "4": 4, "5": 4, "6": 3, "7": 3, "8": 3, "9": 2},
        20: {"0": 9, "1": 5, "2": 5, "3": 4, "4": 4, "5": 4, "6": 3, "7": 3, "8": 3, "9": 3},
    })
    return _construir_classe(
        id_classe="feiticeiro",
        nome="Feiticeiro",
        abreviacao="Fet",
        paginas_livro="37–41",
        funcao="Conjurador arcano espontâneo ofensivo ou de controle e porta-voz carismático.",
        descricao="Um conjurador com habilidades mágicas inatas.",
        habilidades_chave=["carisma", "destreza", "constituicao"],
        tendencia_regra="Qualquer uma.",
        tendencias_permitidas=TENDENCIAS_TODAS,
        dado_vida="d4",
        bba_tipo="ruim",
        resistencias_boas=["vontade"],
        pericias_por_nivel=2,
        pericias_de_classe=[
            "Blefar", "Concentração", "Conhecimento (arcano)",
            "Identificar Magia", "Ofícios", "Profissão",
        ],
        proficiencias={
            "armas": ["Todas as armas simples"],
            "armaduras": [],
            "escudos": [],
            "observacoes": "Não sabe usar armaduras nem escudos; armaduras impõem chance de falha de magia arcana em magias com componente gestual.",
        },
        conjuracao={
            "tipo": "arcana",
            "estilo": "espontanea",
            "atributo": "carisma",
            "nivel_inicio": 1,
            "circulo_maximo": 9,
            "espaco_dominio_extra": False,
            "magias_por_dia": magias_dia,
            "magias_conhecidas": magias_conhecidas,
            "troca_magia_niveis": [4, 6, 8, 10, 12, 14, 16, 18, 20],
            "observacoes": "Usa lista Feiticeiro/Mago. Pode trocar 1 magia conhecida (2 círculos abaixo do máximo) nos níveis pares a partir do 4º.",
        },
        habilidades=[
            _habilidade("Invocar Familiar", 1, "Ritual de 24h e 100 PO em materiais mágicos para vincular um familiar (besta mágica) que concede bônus ao mestre e evolui com seus níveis arcanos.", None),
        ],
        progressao=_construir_progressao_padrao("ruim", ["vontade"], eventos),
        ex_membro=None,
    )


def _guerreiro() -> dict[str, Any]:
    eventos = {n: ["Talento adicional"] for n in [1, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20]}
    return _construir_classe(
        id_classe="guerreiro",
        nome="Guerreiro",
        abreviacao="Gue",
        paginas_livro="41–43",
        funcao="Combatente versátil de linha de frente ou arqueiro especialista em táticas e armas.",
        descricao="Um combatente com técnicas de combate excepcionais e habilidade inigualável com armas.",
        habilidades_chave=["forca", "constituicao", "destreza"],
        tendencia_regra="Qualquer uma.",
        tendencias_permitidas=TENDENCIAS_TODAS,
        dado_vida="d10",
        bba_tipo="bom",
        resistencias_boas=["fortitude"],
        pericias_por_nivel=2,
        pericias_de_classe=[
            "Adestrar Animais", "Cavalgar", "Escalar", "Intimidação",
            "Natação", "Ofícios", "Saltar",
        ],
        proficiencias={
            "armas": ["Todas as armas simples", "Todas as armas comuns"],
            "armaduras": ["Armaduras leves", "Armaduras médias", "Armaduras pesadas"],
            "escudos": ["Todos os escudos (incluindo escudos de corpo)"],
            "observacoes": None,
        },
        habilidades=[
            _habilidade("Talentos Adicionais", 1, "Recebe um talento adicional de combate no 1º, 2º, 4º, 6º, 8º, 10º, 12º, 14º, 16º, 18º e 20º níveis (lista de talentos adicionais do guerreiro, devendo cumprir pré-requisitos).", None),
        ],
        progressao=_construir_progressao_padrao("bom", ["fortitude"], eventos),
        ex_membro=None,
    )


def _ladino() -> dict[str, Any]:
    eventos = {
        1: ["Ataque furtivo +1d6", "Encontrar armadilhas"],
        2: ["Evasão"],
        3: ["Ataque furtivo +2d6", "Sentir armadilhas +1"],
        4: ["Esquiva sobrenatural"],
        5: ["Ataque furtivo +3d6"],
        6: ["Sentir armadilhas +2"],
        7: ["Ataque furtivo +4d6"],
        8: ["Esquiva sobrenatural aprimorada"],
        9: ["Ataque furtivo +5d6", "Sentir armadilhas +3"],
        10: ["Habilidade especial"],
        11: ["Ataque furtivo +6d6"],
        12: ["Sentir armadilhas +4"],
        13: ["Ataque furtivo +7d6", "Habilidade especial"],
        15: ["Ataque furtivo +8d6", "Sentir armadilhas +5"],
        16: ["Habilidade especial"],
        17: ["Ataque furtivo +9d6"],
        18: ["Sentir armadilhas +6"],
        19: ["Ataque furtivo +10d6", "Habilidade especial"],
    }
    return _construir_classe(
        id_classe="ladino",
        nome="Ladino",
        abreviacao="Lad",
        paginas_livro="43–45",
        funcao="Batedor furtivo, especialista em perícias/armadilhas e combatente de precisão.",
        descricao="Um espião repleto de perícias e truques, que prefere vencer através da furtividade em vez da força bruta.",
        habilidades_chave=["destreza", "inteligencia", "sabedoria"],
        tendencia_regra="Qualquer uma.",
        tendencias_permitidas=TENDENCIAS_TODAS,
        dado_vida="d6",
        bba_tipo="medio",
        resistencias_boas=["reflexos"],
        pericias_por_nivel=8,
        pericias_de_classe=[
            "Abrir Fechaduras", "Acrobacia", "Arte da Fuga", "Atuação", "Avaliação",
            "Blefar", "Conhecimento (local)", "Decifrar Escrita", "Diplomacia",
            "Disfarces", "Equilíbrio", "Escalar", "Esconder-se", "Falsificação",
            "Furtividade", "Intimidação", "Natação", "Observar", "Obter Informação",
            "Ofícios", "Operar Mecanismo", "Ouvir", "Prestidigitação", "Procurar",
            "Profissão", "Saltar", "Sentir Motivação", "Usar Cordas",
            "Usar Instrumento Mágico",
        ],
        proficiencias={
            "armas": [
                "Todas as armas simples", "Besta de mão", "Sabre", "Porrete",
                "Arco curto", "Espada curta",
            ],
            "armaduras": ["Armaduras leves"],
            "escudos": [],
            "observacoes": None,
        },
        habilidades=[
            _habilidade("Ataque Furtivo", 1, "Causa +1d6 de dano adicional (+1d6 a cada 2 níveis, até +10d6 no 19º) quando o alvo perde bônus de Destreza na CA ou está flanqueado (até 9 m à distância).", None),
            _habilidade("Encontrar Armadilhas", 1, "Usa Procurar para localizar armadilhas com CD > 20 (ou mágicas CD 25 + nível da magia) e Operar Mecanismo para desarmar armadilhas mágicas.", None),
            _habilidade("Evasão", 2, "Sem armadura ou com armadura leve, não sofre dano ao passar em teste de Reflexos que normalmente causaria metade do dano.", "Ext"),
            _habilidade("Sentir Armadilhas", 3, "+1 em Reflexos contra armadilhas e +1 de esquiva na CA contra armadilhas (aumenta +1 a cada 3 níveis: 6º, 9º, 12º, 15º e 18º).", "Ext"),
            _habilidade("Esquiva Sobrenatural", 4, "Conserva bônus de Destreza na CA mesmo surpreso ou contra atacante invisível (perde se imobilizado).", "Ext"),
            _habilidade("Esquiva Sobrenatural Aprimorada", 8, "Não pode ser flanqueado; somente ladinos com pelo menos 4 níveis acima do personagem podem flanqueá-lo.", "Ext"),
            _habilidade("Habilidades Especiais", 10, "Nos níveis 10, 13, 16 e 19 escolhe uma habilidade: Ataque Incapacitante, Amortecer Impacto, Evasão Aprimorada, Oportunismo, Maestria em Perícia, Mente Escorregadia ou um Talento adicional.", None),
        ],
        progressao=_construir_progressao_padrao("medio", ["reflexos"], eventos),
        ex_membro=None,
        extras={
            "habilidades_especiais_opcoes": [
                {"id": "ataque_incapacitante", "nome": "Ataque Incapacitante", "tipo": "Ext", "descricao": "Ataque furtivo causa também 2 pontos de dano em Força."},
                {"id": "amortecer_impacto", "nome": "Amortecer Impacto", "tipo": "Ext", "descricao": "1/dia reduz à metade dano letal de ataque físico com Reflexos CD = dano sofrido."},
                {"id": "evasao_aprimorada", "nome": "Evasão Aprimorada", "tipo": "Ext", "descricao": "Sofre 0 de dano no sucesso e apenas metade do dano no fracasso em Reflexos para metade."},
                {"id": "oportunismo", "nome": "Oportunismo", "tipo": "Ext", "descricao": "1/rodada realiza ataque de oportunidade contra inimigo atingido em combate por outro personagem."},
                {"id": "maestria_em_pericia", "nome": "Maestria em Perícia", "tipo": None, "descricao": "Escolhe 3 + mod. Inteligência perícias nas quais pode escolher 10 mesmo sob tensão."},
                {"id": "mente_escorregadia", "nome": "Mente Escorregadia", "tipo": "Ext", "descricao": "Permite repetir teste de resistência contra encantamento após 1 rodada em caso de falha."},
                {"id": "talento_adicional", "nome": "Talento Adicional", "tipo": None, "descricao": "Escolhe um talento adicional no lugar da habilidade especial."},
            ]
        },
    )


def _mago() -> dict[str, Any]:
    eventos = {
        1: ["Invocar familiar", "Escrever Pergaminho"],
        5: ["Talento adicional"],
        10: ["Talento adicional"],
        15: ["Talento adicional"],
        20: ["Talento adicional"],
    }
    magias_dia = _tabela_magias({
        1: {"0": 3, "1": 1},
        2: {"0": 4, "1": 2},
        3: {"0": 4, "1": 2, "2": 1},
        4: {"0": 4, "1": 3, "2": 2},
        5: {"0": 4, "1": 3, "2": 2, "3": 1},
        6: {"0": 4, "1": 3, "2": 3, "3": 2},
        7: {"0": 4, "1": 4, "2": 3, "3": 2, "4": 1},
        8: {"0": 4, "1": 4, "2": 3, "3": 3, "4": 2},
        9: {"0": 4, "1": 4, "2": 4, "3": 3, "4": 2, "5": 1},
        10: {"0": 4, "1": 4, "2": 4, "3": 3, "4": 3, "5": 2},
        11: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 3, "5": 2, "6": 1},
        12: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 3, "5": 3, "6": 2},
        13: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 4, "5": 3, "6": 2, "7": 1},
        14: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 4, "5": 3, "6": 3, "7": 2},
        15: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 4, "5": 4, "6": 3, "7": 2, "8": 1},
        16: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 4, "5": 4, "6": 3, "7": 3, "8": 2},
        17: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 4, "5": 4, "6": 4, "7": 3, "8": 2, "9": 1},
        18: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 4, "5": 4, "6": 4, "7": 3, "8": 3, "9": 2},
        19: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 4, "5": 4, "6": 4, "7": 4, "8": 3, "9": 3},
        20: {"0": 4, "1": 4, "2": 4, "3": 4, "4": 4, "5": 4, "6": 4, "7": 4, "8": 4, "9": 4},
    })
    return _construir_classe(
        id_classe="mago",
        nome="Mago",
        abreviacao="Mag",
        paginas_livro="45–48",
        funcao="Conjurador arcano versátil preparado por grimório, controle de campo e utilidade.",
        descricao="Um conjurador poderoso, versado nas artes arcanas.",
        habilidades_chave=["inteligencia", "destreza", "constituicao"],
        tendencia_regra="Qualquer uma.",
        tendencias_permitidas=TENDENCIAS_TODAS,
        dado_vida="d4",
        bba_tipo="ruim",
        resistencias_boas=["vontade"],
        pericias_por_nivel=2,
        pericias_de_classe=[
            "Concentração", "Conhecimento (todos)", "Decifrar Escrita",
            "Identificar Magia", "Ofícios", "Profissão",
        ],
        proficiencias={
            "armas": ["Clava", "Adaga", "Besta pesada", "Besta leve", "Bordão"],
            "armaduras": [],
            "escudos": [],
            "observacoes": "Não sabe usar armaduras nem escudos; armaduras impõem chance de falha de magia arcana em magias com componente gestual.",
        },
        conjuracao={
            "tipo": "arcana",
            "estilo": "preparada_grimorio",
            "atributo": "inteligencia",
            "nivel_inicio": 1,
            "circulo_maximo": 9,
            "espaco_dominio_extra": False,
            "magias_por_dia": magias_dia,
            "magias_conhecidas": None,
            "observacoes": "Grimório inicial possui todas as magias de nível 0 (exceto escolas proibidas) + 3 magias de 1º nível + 1 por ponto de mod. Inteligência; ganha 2 novas magias no grimório por nível. Especialista prepara +1 magia/dia por círculo da escola escolhida.",
        },
        habilidades=[
            _habilidade("Especialização em Escola", 1, "Opcional no 1º nível: escolhe 1 escola para preparar +1 magia/dia por círculo e +2 em Identificar Magia para aprender magias dela; abdica de 2 escolas proibidas (ou 1 se Adivinhação; nunca Adivinhação).", None),
            _habilidade("Invocar Familiar", 1, "Ritual de 24h e 100 PO para vincular um familiar que concede bônus ao mestre e evolui com níveis de mago/feiticeiro.", None),
            _habilidade("Escrever Pergaminho", 1, "Recebe Escrever Pergaminho como talento adicional no 1º nível.", None),
            _habilidade("Grimório", 1, "Prepara magias estudando seu grimório por 1 hora após descanso (Ler Magias pode ser preparada de memória).", None),
            _habilidade("Talentos Adicionais", 5, "Nos níveis 5, 10, 15 e 20 escolhe um talento metamágico, de criação de item ou Dominar Magia.", None),
        ],
        progressao=_construir_progressao_padrao("ruim", ["vontade"], eventos),
        ex_membro=None,
        extras={
            "idiomas_adicionais": ["Dracônico"],
            "escolas_magia": [
                {"id": "abjuracao", "nome": "Abjuração", "especialista": "Abjurador", "escolas_proibidas_qtd": 2},
                {"id": "adivinhacao", "nome": "Adivinhação", "especialista": "Adivinho", "escolas_proibidas_qtd": 1},
                {"id": "conjuracao", "nome": "Conjuração", "especialista": "Invocador", "escolas_proibidas_qtd": 2},
                {"id": "encantamento", "nome": "Encantamento", "especialista": "Encantador", "escolas_proibidas_qtd": 2},
                {"id": "evocacao", "nome": "Evocação", "especialista": "Evocador", "escolas_proibidas_qtd": 2},
                {"id": "ilusao", "nome": "Ilusão", "especialista": "Ilusionista", "escolas_proibidas_qtd": 2},
                {"id": "necromancia", "nome": "Necromancia", "especialista": "Necromante", "escolas_proibidas_qtd": 2},
                {"id": "transmutacao", "nome": "Transmutação", "especialista": "Transmutador", "escolas_proibidas_qtd": 2},
            ],
        },
    )


def _monge() -> dict[str, Any]:
    eventos = {
        1: ["Talento adicional", "Rajada de golpes", "Ataque desarmado"],
        2: ["Talento adicional", "Evasão"],
        3: ["Mente tranquila"],
        4: ["Ataque chi (mágico)", "Queda lenta 6 m"],
        5: ["Pureza corporal"],
        6: ["Talento adicional", "Queda lenta 9 m"],
        7: ["Integridade corporal"],
        8: ["Queda lenta 12 m"],
        9: ["Evasão aprimorada"],
        10: ["Ataque chi (ordem)", "Queda lenta 15 m"],
        11: ["Corpo de diamante", "Rajada maior"],
        12: ["Passo etéreo", "Queda lenta 18 m"],
        13: ["Alma de diamante"],
        14: ["Queda lenta 21 m"],
        15: ["Mão vibrante"],
        16: ["Ataque chi (adamante)", "Queda lenta 24 m"],
        17: ["Corpo atemporal", "Idiomas do sol e da lua"],
        18: ["Queda lenta 27 m"],
        19: ["Corpo vazio"],
        20: ["Auto-perfeição", "Queda lenta qualquer distância"],
    }
    rajadas = {
        1: [-2, -2], 2: [-1, -1], 3: [0, 0], 4: [1, 1], 5: [2, 2],
        6: [3, 3], 7: [4, 4], 8: [5, 5, 0], 9: [6, 6, 1], 10: [7, 7, 2],
        11: [8, 8, 8, 3], 12: [9, 9, 9, 4], 13: [9, 9, 9, 4], 14: [10, 10, 10, 5],
        15: [11, 11, 11, 6, 1], 16: [12, 12, 12, 7, 2], 17: [12, 12, 12, 7, 2],
        18: [13, 13, 13, 8, 3], 19: [14, 14, 14, 9, 4], 20: [15, 15, 15, 10, 5],
    }
    danos_medios = {
        1: "1d6", 2: "1d6", 3: "1d6", 4: "1d8", 5: "1d8", 6: "1d8", 7: "1d8",
        8: "1d10", 9: "1d10", 10: "1d10", 11: "1d10", 12: "2d6", 13: "2d6", 14: "2d6",
        15: "2d6", 16: "2d8", 17: "2d8", 18: "2d8", 19: "2d8", 20: "2d10",
    }
    prog = _construir_progressao_padrao("medio", ["fortitude", "reflexos", "vontade"], eventos)
    for linha in prog:
        n = linha["nivel"]
        linha["rajada_de_golpes"] = rajadas[n]
        linha["dano_desarmado"] = danos_medios[n]
        linha["bonus_ca"] = n // 5
        linha["bonus_deslocamento_m"] = (n // 3) * 3

    return _construir_classe(
        id_classe="monge",
        nome="Monge",
        abreviacao="Mng",
        paginas_livro="48–51",
        funcao="Combatente oportunista de alta mobilidade, lutador desarmado e batedor furtivo.",
        descricao="Um artista marcial cujos ataques desarmados são rápidos e fortes — um mestre de poderes exóticos.",
        habilidades_chave=["sabedoria", "destreza", "forca"],
        tendencia_regra="Leal e Bom, Leal e Neutro ou Leal e Mau.",
        tendencias_permitidas=TENDENCIAS_LEAIS,
        dado_vida="d8",
        bba_tipo="medio",
        resistencias_boas=["fortitude", "reflexos", "vontade"],
        pericias_por_nivel=4,
        pericias_de_classe=[
            "Acrobacia", "Arte da Fuga", "Atuação", "Concentração",
            "Conhecimento (arcano)", "Conhecimento (religião)", "Diplomacia",
            "Equilíbrio", "Escalar", "Esconder-se", "Furtividade", "Natação",
            "Observar", "Ofícios", "Ouvir", "Profissão", "Saltar", "Sentir Motivação",
        ],
        proficiencias={
            "armas": [
                "Clava", "Besta leve", "Besta pesada", "Adaga", "Machadinha",
                "Azagaia", "Kama", "Nunchaku", "Bordão", "Sai", "Shuriken",
                "Siangham", "Funda",
            ],
            "armaduras": [],
            "escudos": [],
            "observacoes": "Armadura, escudo ou carga média/pesada desativam bônus de Sabedoria na CA, bônus de CA por nível, Movimento Rápido e Rajada de Golpes.",
        },
        habilidades=[
            _habilidade("Bônus na CA", 1, "Sem armadura e com carga leve ou inferior, adiciona mod. Sabedoria na CA (inclusive toque e surpresa) +1 a cada 5 níveis (+1 N5, +2 N10, +3 N15, +4 N20).", "Ext"),
            _habilidade("Rajada de Golpes", 1, "Sem armadura, em ataque total com ataques desarmados ou armas de monge, realiza 1 ataque extra no maior bônus (-2 em todos os ataques; -1 no N5; 0 no N9; 2º ataque extra no N11).", "Ext"),
            _habilidade("Ataque Desarmado", 1, "Recebe Ataque Desarmado Aprimorado no 1º nível; aplica 1× Força em todos os golpes, causa dano letal ou por contusão e usa progressão especial de dano.", None),
            _habilidade("Talentos Adicionais", 1, "N1: Agarrar Aprimorado ou Ataque Atordoante; N2: Reflexos de Combate ou Desviar Objetos; N6: Desarme Aprimorado ou Imobilização Aprimorada (sem pré-requisitos).", None),
            _habilidade("Evasão", 2, "Sem armadura ou armadura leve, não sofre dano ao passar em Reflexos que causariam metade do dano.", "Ext"),
            _habilidade("Movimento Rápido", 3, "Bônus de aprimoramento no deslocamento sem armadura e com carga leve: +3 m (N3), +6 m (N6), +9 m (N9), +12 m (N12), +15 m (N15), +18 m (N18).", "Ext"),
            _habilidade("Mente Tranquila", 3, "+2 nos testes de resistência contra magias e efeitos da escola de Encantamento.", "Ext"),
            _habilidade("Ataque Chi", 4, "Ataques desarmados superam Redução de Dano como arma mágica (N4), Ordeira (N10) e de adamante (N16, também supera dureza de objetos).", "Sob"),
            _habilidade("Queda Lenta", 4, "Adjacente a uma parede, reduz queda efetiva em 6 m (N4), +3 m a cada 2 níveis até 27 m (N18) e qualquer distância no 20º nível.", "Ext"),
            _habilidade("Pureza Corporal", 5, "Imunidade a todas as doenças não mágicas/sobrenaturais.", "Ext"),
            _habilidade("Integridade Corporal", 7, "Recupera até 2 × nível de monge em PV por dia, divididos como desejar.", "Sob"),
            _habilidade("Evasão Aprimorada", 9, "Sem armadura, sofre 0 no sucesso e metade do dano mesmo no fracasso em Reflexos para metade.", "Ext"),
            _habilidade("Corpo de Diamante", 11, "Imunidade a todos os tipos de veneno.", "Sob"),
            _habilidade("Passo Etéreo", 12, "1/dia desloca-se como Porta Dimensional (nível de conjurador = 1/2 nível de monge).", "Sob"),
            _habilidade("Alma de Diamante", 13, "Resistência à Magia igual a nível de monge + 10.", "Ext"),
            _habilidade("Mão Vibrante", 15, "1/semana pode matar alvo atingido posteriormente com Fortitude CD 10 + 1/2 nível + mod. SAB.", "Sob"),
            _habilidade("Corpo Atemporal", 17, "Imune a penalidades de envelhecimento e envelhecimento mágico.", "Ext"),
            _habilidade("Idiomas do Sol e da Lua", 17, "Pode falar com qualquer criatura viva.", "Ext"),
            _habilidade("Corpo Vazio", 19, "Fica etéreo (como Forma Etérea) por 1 rodada/nível por dia.", "Sob"),
            _habilidade("Auto-Perfeição", 20, "Passa a ser tratado como extra-planar (ainda pode ser ressuscitado) e ganha Redução de Dano 10/mágica.", None),
        ],
        progressao=prog,
        ex_membro="Monge que abandone a tendência Leal não pode adquirir mais níveis de monge (mantém habilidades). Monge que avance em outra classe nunca mais pode ganhar níveis de monge.",
        extras={
            "dano_desarmado_por_tamanho": [
                {"niveis": "1–3", "pequeno": "1d4", "medio": "1d6", "grande": "1d8"},
                {"niveis": "4–7", "pequeno": "1d6", "medio": "1d8", "grande": "2d6"},
                {"niveis": "8–11", "pequeno": "1d8", "medio": "1d10", "grande": "2d8"},
                {"niveis": "12–15", "pequeno": "1d10", "medio": "2d6", "grande": "3d6"},
                {"niveis": "16–19", "pequeno": "2d6", "medio": "2d8", "grande": "3d8"},
                {"niveis": "20", "pequeno": "2d8", "medio": "2d10", "grande": "4d8"},
            ]
        },
    )


def _paladino() -> dict[str, Any]:
    eventos = {
        1: ["Aura do bem", "Detectar o mal", "Destruir o mal 1/dia"],
        2: ["Graça divina", "Cura pelas mãos"],
        3: ["Aura de coragem", "Saúde divina"],
        4: ["Expulsar mortos-vivos"],
        5: ["Destruir o mal 2/dia", "Montaria especial"],
        6: ["Remover doenças 1/semana"],
        9: ["Remover doenças 2/semana"],
        10: ["Destruir o mal 3/dia"],
        12: ["Remover doenças 3/semana"],
        15: ["Remover doenças 4/semana", "Destruir o mal 4/dia"],
        18: ["Remover doenças 5/semana"],
        20: ["Destruir o mal 5/dia"],
    }
    magias_dia = _tabela_magias({
        1: {}, 2: {}, 3: {},
        4: {"1": 0},
        5: {"1": 0},
        6: {"1": 1},
        7: {"1": 1},
        8: {"1": 1, "2": 0},
        9: {"1": 1, "2": 0},
        10: {"1": 1, "2": 1},
        11: {"1": 1, "2": 1, "3": 0},
        12: {"1": 1, "2": 1, "3": 1},
        13: {"1": 1, "2": 1, "3": 1},
        14: {"1": 2, "2": 1, "3": 1, "4": 0},
        15: {"1": 2, "2": 1, "3": 1, "4": 1},
        16: {"1": 2, "2": 2, "3": 1, "4": 1},
        17: {"1": 2, "2": 2, "3": 2, "4": 1},
        18: {"1": 3, "2": 2, "3": 2, "4": 1},
        19: {"1": 3, "2": 3, "3": 3, "4": 2},
        20: {"1": 3, "2": 3, "3": 3, "4": 3},
    })
    return _construir_classe(
        id_classe="paladino",
        nome="Paladino",
        abreviacao="Pal",
        paginas_livro="51–55",
        funcao="Combatente blindado de linha de frente, líder moral, curandeiro auxiliar e destruidor do mal.",
        descricao="Um campeão da justiça e destruidor do mal, protegido e apoiado por uma enorme variedade de poderes divinos.",
        habilidades_chave=["carisma", "forca", "sabedoria"],
        tendencia_regra="Leal e Bom.",
        tendencias_permitidas=["LB"],
        dado_vida="d10",
        bba_tipo="bom",
        resistencias_boas=["fortitude"],
        pericias_por_nivel=2,
        pericias_de_classe=[
            "Adestrar Animais", "Cavalgar", "Concentração",
            "Conhecimento (nobreza e realeza)", "Conhecimento (religião)",
            "Cura", "Diplomacia", "Ofícios", "Profissão", "Sentir Motivação",
        ],
        proficiencias={
            "armas": ["Todas as armas simples", "Todas as armas comuns"],
            "armaduras": ["Armaduras leves", "Armaduras médias", "Armaduras pesadas"],
            "escudos": ["Escudos (exceto escudo de corpo)"],
            "observacoes": None,
        },
        conjuracao={
            "tipo": "divina",
            "estilo": "preparada",
            "atributo": "sabedoria",
            "nivel_inicio": 4,
            "circulo_maximo": 4,
            "espaco_dominio_extra": False,
            "nivel_conjurador_formula": "metade do nível de paladino a partir do 4º nível",
            "magias_por_dia": magias_dia,
            "magias_conhecidas": None,
            "observacoes": "Sem nível de conjurador até o 3º nível; 0 na tabela indica apenas espaços bônus por Sabedoria elevada.",
        },
        habilidades=[
            _habilidade("Aura do Bem", 1, "Emana aura de Bem com poder igual ao seu nível de paladino.", "Ext"),
            _habilidade("Detectar o Mal", 1, "Usa Detectar Maldade sem limite diário.", "SM"),
            _habilidade("Destruir o Mal", 1, "1/dia (+1 a cada 5 níveis até 5/dia no N20) soma mod. Carisma ao ataque corporal e +1 dano/nível contra criatura maligna.", "Sob"),
            _habilidade("Graça Divina", 2, "Soma modificador de Carisma (se positivo) em todos os testes de resistência.", "Sob"),
            _habilidade("Cura pelas Mãos", 2, "Com Carisma 12+, cura até nível de paladino × mod. Carisma em PV por dia (ou causa dano em mortos-vivos com ataque de toque).", "Sob"),
            _habilidade("Aura de Coragem", 3, "Imune a medo; aliados a até 3 m recebem +4 moral contra medo enquanto consciente.", "Sob"),
            _habilidade("Saúde Divina", 3, "Imune a todas as doenças, inclusive mágicas e sobrenaturais.", "Ext"),
            _habilidade("Expulsar Mortos-Vivos", 4, "3 + mod. Carisma vezes/dia, expulsa mortos-vivos como um clérigo de nível (paladino - 3).", "Sob"),
            _habilidade("Montaria Especial", 5, "Convoca 1/dia montaria celestial inteligente (2h/nível) que evolui com o paladino.", "SM"),
            _habilidade("Remover Doenças", 6, "Remove doenças 1/semana (+1 a cada 3 níveis: 9º, 12º, 15º e 18º).", "SM"),
        ],
        progressao=_construir_progressao_padrao("bom", ["fortitude"], eventos),
        ex_membro="Paladino que deixe de ser LB, cometa ato maligno voluntário ou viole código de conduta perde poderes e magias até Penitência. Se avançar em outra classe, nunca mais pode adquirir níveis de paladino.",
    )


def _ranger() -> dict[str, Any]:
    eventos = {
        1: ["1º inimigo predileto", "Rastrear", "Empatia com a natureza"],
        2: ["Estilo de combate"],
        3: ["Tolerância"],
        4: ["Companheiro animal"],
        5: ["2º inimigo predileto"],
        6: ["Estilo de combate aprimorado"],
        7: ["Caminho da floresta"],
        8: ["Rastreador eficaz"],
        9: ["Evasão"],
        10: ["3º inimigo predileto"],
        11: ["Domínio do estilo de combate"],
        13: ["Camuflagem"],
        15: ["4º inimigo predileto"],
        17: ["Mimetismo"],
        20: ["5º inimigo predileto"],
    }
    magias_dia = _tabela_magias({
        1: {}, 2: {}, 3: {},
        4: {"1": 0},
        5: {"1": 0},
        6: {"1": 1},
        7: {"1": 1},
        8: {"1": 1, "2": 0},
        9: {"1": 1, "2": 0},
        10: {"1": 1, "2": 1},
        11: {"1": 1, "2": 1, "3": 0},
        12: {"1": 1, "2": 1, "3": 1},
        13: {"1": 1, "2": 1, "3": 1},
        14: {"1": 2, "2": 1, "3": 1, "4": 0},
        15: {"1": 2, "2": 1, "3": 1, "4": 1},
        16: {"1": 2, "2": 2, "3": 1, "4": 1},
        17: {"1": 2, "2": 2, "3": 2, "4": 1},
        18: {"1": 3, "2": 2, "3": 2, "4": 1},
        19: {"1": 3, "2": 3, "3": 3, "4": 2},
        20: {"1": 3, "2": 3, "3": 3, "4": 3},
    })
    return _construir_classe(
        id_classe="ranger",
        nome="Ranger",
        abreviacao="Rgr",
        paginas_livro="55–58",
        funcao="Batedor selvagem, rastreador, arqueiro ou combatente de duas armas.",
        descricao="Um guerreiro da natureza sagaz e habilidoso.",
        habilidades_chave=["destreza", "forca", "sabedoria"],
        tendencia_regra="Qualquer uma.",
        tendencias_permitidas=TENDENCIAS_TODAS,
        dado_vida="d8",
        bba_tipo="bom",
        resistencias_boas=["fortitude", "reflexos"],
        pericias_por_nivel=6,
        pericias_de_classe=[
            "Adestrar Animais", "Cavalgar", "Concentração",
            "Conhecimento (geografia)", "Conhecimento (masmorras)",
            "Conhecimento (natureza)", "Cura", "Escalar", "Esconder-se",
            "Furtividade", "Natação", "Observar", "Ofícios", "Ouvir",
            "Procurar", "Profissão", "Saltar", "Sobrevivência", "Usar Cordas",
        ],
        proficiencias={
            "armas": ["Todas as armas simples", "Todas as armas comuns"],
            "armaduras": ["Armaduras leves"],
            "escudos": ["Escudos (exceto escudo de corpo)"],
            "observacoes": "Benefícios de Estilo de Combate só funcionam sem armadura ou com armadura leve.",
        },
        conjuracao={
            "tipo": "divina",
            "estilo": "preparada",
            "atributo": "sabedoria",
            "nivel_inicio": 4,
            "circulo_maximo": 4,
            "espaco_dominio_extra": False,
            "nivel_conjurador_formula": "metade do nível de ranger a partir do 4º nível",
            "magias_por_dia": magias_dia,
            "magias_conhecidas": None,
            "observacoes": "Sem nível de conjurador até o 3º nível; 0 na tabela indica apenas espaços bônus por Sabedoria elevada.",
        },
        habilidades=[
            _habilidade("Inimigo Predileto", 1, "Escolhe um tipo de criatura no 1º nível (+2 em Blefar, Ouvir, Sentir Motivação, Observar, Sobrevivência, ataque e dano). Ganha novo tipo nos níveis 5, 10, 15 e 20 e +2 adicional em um à escolha.", "Ext"),
            _habilidade("Rastrear", 1, "Recebe Rastrear como talento adicional.", None),
            _habilidade("Empatia com a Natureza", 1, "1d20 + nível de ranger + mod. Carisma para melhorar atitude de animais (-4 para bestas mágicas com Int 1 ou 2).", "Ext"),
            _habilidade("Estilo de Combate", 2, "Sem armadura ou com armadura leve, escolhe Arquearia (Tiro Rápido) ou Combate com Duas Armas (Combater com Duas Armas) sem pré-requisitos.", "Ext"),
            _habilidade("Tolerância", 3, "Recebe Tolerância como talento adicional.", None),
            _habilidade("Companheiro Animal", 4, "Recebe companheiro animal como druida de nível efetivo = metade do nível de ranger.", "Ext"),
            _habilidade("Estilo de Combate Aprimorado", 6, "Recebe Tiro Múltiplo (Arquearia) ou Combater com Duas Armas Aprimorado (Duas Armas) em armadura leve ou sem armadura.", "Ext"),
            _habilidade("Caminho da Floresta", 7, "Move-se através de terrenos naturais difíceis sem dano ou redução de movimento.", "Ext"),
            _habilidade("Rastreador Eficaz", 8, "Move-se em deslocamento normal rastreando sem penalidade (-5 vira 0) e com -10 (em vez de -20) no dobro do deslocamento.", "Ext"),
            _habilidade("Evasão", 9, "Sem armadura ou com armadura leve, sofre 0 de dano ao passar em Reflexos para metade.", "Ext"),
            _habilidade("Domínio do Estilo de Combate", 11, "Recebe Tiro Preciso Aprimorado (Arquearia) ou Combater com Duas Armas Maior (Duas Armas) em armadura leve ou sem armadura.", "Ext"),
            _habilidade("Camuflagem", 13, "Usa Esconder-se em qualquer terreno natural mesmo sem cobertura ou esconderijo.", "Ext"),
            _habilidade("Mimetismo", 17, "Usa Esconder-se em qualquer terreno natural mesmo enquanto está sendo observado.", "Ext"),
        ],
        progressao=_construir_progressao_padrao("bom", ["fortitude", "reflexos"], eventos),
        ex_membro=None,
        extras={
            "inimigos_prediletos_tipos": [
                "Aberração", "Animal", "Besta Mágica", "Constructo", "Dragão", "Elemental",
                "Extra-Planar (água)", "Extra-Planar (ar)", "Extra-Planar (bom)",
                "Extra-Planar (caótico)", "Extra-Planar (fogo)", "Extra-Planar (leal)",
                "Extra-Planar (mal)", "Extra-Planar (nativo)", "Extra-Planar (terra)",
                "Fada", "Gigante", "Humanoide (anão)", "Humanoide (aquático)",
                "Humanoide (elfo)", "Humanoide (gnoll)", "Humanoide (gnomo)",
                "Humanoide (goblinóide)", "Humanoide (halfling)", "Humanoide (humano)",
                "Humanoide (orc)", "Humanoide (réptil)", "Humanoide Monstruoso",
                "Inseto", "Limo", "Morto-vivo", "Planta",
            ],
        },
    )


def construir_classes() -> dict[str, Any]:
    """Constrói o documento completo dados/dnd35/classes.json."""
    return {
        "metadados": {
            "sistema": "Dungeons & Dragons 3.5",
            "edicao": "3.5 — Livro do Jogador (PT-BR)",
            "arquivo_fonte": "ref/3.5/3.5 - classes básico.pdf",
            "paginas_livro": "21–60",
            "total_paginas_pdf": 41,
            "niveis_cobertos": "1–20",
            "versao_schema": 1,
            "idioma": "pt-BR",
        },
        "regras_gerais": _regras_gerais(),
        "companheiros_e_montarias": _companheiros_e_montarias(),
        "classes": [
            _barbaro(),
            _bardo(),
            _clerigo(),
            _druida(),
            _feiticeiro(),
            _guerreiro(),
            _ladino(),
            _mago(),
            _monge(),
            _paladino(),
            _ranger(),
        ],
    }


def validar_classes(dados: dict[str, Any]) -> None:
    """Valida integridade estrutural e matemática de dados/dnd35/classes.json."""
    assert dados["metadados"]["sistema"] == "Dungeons & Dragons 3.5"
    assert dados["metadados"]["versao_schema"] == 1

    regras = dados["regras_gerais"]
    tabela_xp = regras["tabela_xp_e_beneficios"]
    assert len(tabela_xp) == 20
    for idx, linha in enumerate(tabela_xp, start=1):
        assert linha["nivel"] == idx
        assert linha["xp_minimo"] == (idx * (idx - 1) // 2) * 1000
        assert linha["graduacao_max_classe"] == idx + 3
        assert linha["graduacao_max_cruzada"] == (idx + 3) / 2
    assert [l["nivel"] for l in tabela_xp if l["ganha_talento"]] == [1, 3, 6, 9, 12, 15, 18]
    assert [l["nivel"] for l in tabela_xp if l["ganha_aumento_atributo"]] == [4, 8, 12, 16, 20]

    classes = dados["classes"]
    ids_esperados = [
        "barbaro", "bardo", "clerigo", "druida", "feiticeiro",
        "guerreiro", "ladino", "mago", "monge", "paladino", "ranger",
    ]
    assert [c["id"] for c in classes] == ids_esperados

    codigos_tendencia = set(TENDENCIAS_TODAS)
    for cls in classes:
        assert set(cls["tendencia"]["permitidas"]).issubset(codigos_tendencia)
        assert len(cls["tendencia"]["permitidas"]) >= 1
        assert len(cls["pericias_de_classe"]) == len(cls["pericias_de_classe_ids"])
        prog = cls["progressao"]
        assert len(prog) == 20
        assert [p["nivel"] for p in prog] == list(range(1, 21))
        boas = set(cls["resistencias_boas"])
        for p in prog:
            n = p["nivel"]
            bba_esp = _bba_por_nivel(n, cls["bba_tipo"])
            assert p["bba"] == bba_esp, f"BBA divergente em {cls['id']} N{n}"
            assert p["ataques_iterativos"] == _ataques_iterativos(bba_esp)
            assert p["fortitude"] == _resistencia_por_nivel(n, "fortitude" in boas)
            assert p["reflexos"] == _resistencia_por_nivel(n, "reflexos" in boas)
            assert p["vontade"] == _resistencia_por_nivel(n, "vontade" in boas)

        conj = cls["conjuracao"]
        if conj is not None:
            mpd = conj["magias_por_dia"]
            assert list(mpd.keys()) == [str(i) for i in range(1, 21)]
            if conj["magias_conhecidas"] is not None:
                assert list(conj["magias_conhecidas"].keys()) == [str(i) for i in range(1, 21)]

    por_id = {c["id"]: c for c in classes}
    assert por_id["barbaro"]["dado_vida"] == "d12"
    assert por_id["guerreiro"]["progressao"][19]["ataques_iterativos"] == [20, 15, 10, 5]
    assert por_id["clerigo"]["conjuracao"]["espaco_dominio_extra"] is True
    assert por_id["clerigo"]["conjuracao"]["magias_por_dia"]["1"] == {"0": 3, "1": 1}
    assert por_id["clerigo"]["conjuracao"]["magias_por_dia"]["20"]["9"] == 4
    assert por_id["bardo"]["conjuracao"]["magias_conhecidas"]["20"] == {"0": 6, "1": 5, "2": 5, "3": 5, "4": 5, "5": 5, "6": 4}
    assert por_id["feiticeiro"]["conjuracao"]["magias_por_dia"]["20"]["9"] == 6
    assert por_id["feiticeiro"]["conjuracao"]["magias_conhecidas"]["20"]["9"] == 3
    assert por_id["mago"]["conjuracao"]["magias_por_dia"]["20"]["9"] == 4
    assert por_id["paladino"]["conjuracao"]["magias_por_dia"]["4"] == {"1": 0}
    assert por_id["paladino"]["conjuracao"]["magias_por_dia"]["20"] == {"1": 3, "2": 3, "3": 3, "4": 3}
    assert por_id["ranger"]["conjuracao"]["magias_por_dia"]["20"] == {"1": 3, "2": 3, "3": 3, "4": 3}
    assert por_id["monge"]["progressao"][0]["rajada_de_golpes"] == [-2, -2]
    assert por_id["monge"]["progressao"][19]["rajada_de_golpes"] == [15, 15, 15, 10, 5]
    assert por_id["monge"]["progressao"][19]["dano_desarmado"] == "2d10"
    assert por_id["monge"]["progressao"][19]["bonus_ca"] == 4
    assert por_id["monge"]["progressao"][19]["bonus_deslocamento_m"] == 18


def main() -> None:
    """Gera `dados/dnd35/classes.json`, recarrega do disco e valida."""
    dados = construir_classes()
    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    CAMINHO_SAIDA.write_text(
        json.dumps(dados, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    recarregado = json.loads(CAMINHO_SAIDA.read_text(encoding="utf-8"))
    validar_classes(recarregado)
    total_habs = sum(len(c["habilidades"]) for c in recarregado["classes"])
    print(f"OK — {CAMINHO_SAIDA.relative_to(RAIZ_PROJETO)} gerado e validado com sucesso!")
    print(
        f"Classes: {len(recarregado['classes'])} | "
        f"Níveis por classe: 20 | Habilidades detalhadas: {total_habs}"
    )


if __name__ == "__main__":
    main()
