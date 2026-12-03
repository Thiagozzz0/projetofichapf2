"""Gerador e validador de dados/dnd35/estrutura_ficha.json a partir de dados/dnd35/templates/ficha_oficial_dnd35.pdf."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

import pymupdf

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_TEMPLATE_PDF = RAIZ_PROJETO / "dados" / "dnd35" / "templates" / "ficha_oficial_dnd35.pdf"
CAMINHO_SAIDA = RAIZ_PROJETO / "dados" / "dnd35" / "estrutura_ficha.json"
CAMINHO_PERICIAS = RAIZ_PROJETO / "dados" / "dnd35" / "pericias.json"

LARGURA_PAGINA = 595.3
ALTURA_PAGINA = 841.9


def _slugify(texto: str) -> str:
    """Converte um rótulo em identificador snake_case ASCII."""
    normalizado = unicodedata.normalize("NFKD", texto)
    sem_acentos = "".join(c for c in normalizado if not unicodedata.combining(c))
    return re.sub(r"[^a-zA-Z0-9]+", "_", sem_acentos.lower()).strip("_")


def _r(vals: list[float] | tuple[float, ...]) -> list[float]:
    """Arredonda uma lista de 4 coordenadas para 1 casa decimal."""
    return [round(float(v), 1) for v in vals]


def _construir_pagina_1(page: pymupdf.Page) -> dict[str, Any]:
    """Extrai o mapeamento vetorial completo da Página 1 (Combate, Atributos, TRs e Perícias)."""
    # Cabeçalho (3 linhas sublinhadas no topo esquerdo)
    cabecalho = {
        "rotulo_oficial": "IDENTIFICAÇÃO DO PERSONAGEM",
        "campos": [
            {"id": "nome_personagem", "rotulo": "Nome do Personagem", "tipo": "texto", "rect": [41.3, 39.0, 207.5, 50.0]},
            {"id": "jogador", "rotulo": "Jogador", "tipo": "texto", "rect": [212.7, 39.0, 382.6, 50.0]},
            {"id": "classe_e_nivel", "rotulo": "Classe e Nível", "tipo": "texto", "rect": [41.3, 58.5, 207.5, 69.5]},
            {"id": "raca", "rotulo": "Raça", "tipo": "texto", "rect": [212.3, 58.5, 271.4, 69.5]},
            {"id": "tendencia", "rotulo": "Tendência", "tipo": "texto", "rect": [275.3, 58.5, 327.0, 69.5]},
            {"id": "deus", "rotulo": "Deus", "tipo": "texto", "rect": [330.9, 58.5, 382.6, 69.5]},
            {"id": "tamanho", "rotulo": "Tamanho", "tipo": "texto", "rect": [40.8, 78.0, 77.7, 89.0]},
            {"id": "idade", "rotulo": "Idade", "tipo": "numero", "rect": [81.6, 78.0, 118.5, 89.0]},
            {"id": "sexo", "rotulo": "Sexo", "tipo": "texto", "rect": [123.3, 78.0, 160.2, 89.0]},
            {"id": "altura", "rotulo": "Altura", "tipo": "texto", "rect": [163.1, 78.0, 207.4, 89.0]},
            {"id": "peso", "rotulo": "Peso", "tipo": "texto", "rect": [212.2, 78.0, 249.1, 89.0]},
            {"id": "olhos", "rotulo": "Olhos", "tipo": "texto", "rect": [253.0, 78.0, 293.6, 89.0]},
            {"id": "cabelo", "rotulo": "Cabelo", "tipo": "texto", "rect": [297.5, 78.0, 338.1, 89.0]},
            {"id": "pele", "rotulo": "Pele (impresso como 'pelo')", "tipo": "texto", "rect": [342.1, 78.0, 382.8, 89.0]},
        ],
    }

    # 6 Atributos (y0 exatos medidos nos desenhos vetoriais)
    atributos_def = [
        ("forca", "FOR", 117.0),
        ("destreza", "DES", 133.6),
        ("constituicao", "CON", 150.2),
        ("inteligencia", "INT", 166.9),
        ("sabedoria", "SAB", 183.5),
        ("carisma", "CAR", 200.1),
    ]
    atributos = {
        "rotulo_oficial": "HABILIDADES",
        "lista": [
            {
                "id": aid,
                "sigla": sigla,
                "campos": {
                    "valor": _r([85.9, y0, 105.1, y0 + 12.6]),
                    "modificador": _r([111.8, y0, 131.0, y0 + 12.6]),
                    "valor_temporario": _r([138.5, y0 + 0.5, 156.0, y0 + 12.1]),
                    "modificador_temporario": _r([165.3, y0 + 0.5, 182.7, y0 + 12.1]),
                },
            }
            for aid, sigla, y0 in atributos_def
        ],
    }

    saude_e_movimento = {
        "rotulo_oficial": "PV E DESLOCAMENTO",
        "campos": [
            {"id": "pv_total", "rotulo": "PV Total", "tipo": "numero", "rect": [232.2, 117.0, 251.4, 129.6]},
            {"id": "ferimentos_pv_atual", "rotulo": "Ferimentos / PV Atual", "tipo": "texto", "rect": [256.9, 117.0, 404.5, 129.6]},
            {"id": "dano_por_contusao", "rotulo": "Dano por Contusão", "tipo": "texto", "rect": [411.8, 117.0, 445.7, 129.6]},
            {"id": "deslocamento", "rotulo": "Deslocamento", "tipo": "texto", "rect": [456.9, 117.0, 554.1, 129.6]},
        ],
    }

    classe_de_armadura = {
        "rotulo_oficial": "CA — CLASSE DE ARMADURA",
        "campos": [
            {"id": "ca_total", "rotulo": "CA Total", "tipo": "numero", "rect": [232.2, 133.6, 251.4, 146.2]},
            {"id": "bonus_armadura", "rotulo": "Bônus de Armadura", "tipo": "numero", "rect": [286.9, 133.2, 306.2, 145.8]},
            {"id": "bonus_escudo", "rotulo": "Bônus de Escudo", "tipo": "numero", "rect": [318.4, 133.2, 338.1, 145.8]},
            {"id": "mod_destreza", "rotulo": "Mod. de Destreza", "tipo": "numero", "rect": [350.5, 133.2, 369.7, 145.8]},
            {"id": "mod_tamanho", "rotulo": "Mod. de Tamanho", "tipo": "numero", "rect": [382.1, 133.2, 401.3, 145.8]},
            {"id": "armadura_natural", "rotulo": "Armadura Natural", "tipo": "numero", "rect": [413.7, 133.2, 432.9, 145.8]},
            {"id": "mod_deflexao", "rotulo": "Mod. de Deflexão", "tipo": "numero", "rect": [445.3, 133.2, 464.5, 145.8]},
            {"id": "outros_mod", "rotulo": "Outros Mod.", "tipo": "numero", "rect": [476.9, 133.2, 496.1, 145.8]},
            {"id": "reducao_de_dano", "rotulo": "Redução de Dano", "tipo": "texto", "rect": [502.5, 143.4, 555.5, 156.0]},
            {"id": "ca_toque", "rotulo": "CA Toque", "tipo": "numero", "rect": [232.2, 166.7, 251.4, 179.2]},
            {"id": "ca_surpresa", "rotulo": "CA Surpresa", "tipo": "numero", "rect": [314.7, 166.7, 333.9, 179.2]},
        ],
    }

    iniciativa = {
        "rotulo_oficial": "INICIATIVA",
        "campos": [
            {"id": "iniciativa_total", "rotulo": "Total", "tipo": "numero", "rect": [257.1, 191.4, 276.3, 204.0]},
            {"id": "iniciativa_mod_destreza", "rotulo": "Mod. de Destreza", "tipo": "numero", "rect": [284.4, 191.4, 303.6, 204.0]},
            {"id": "iniciativa_outros", "rotulo": "Outros", "tipo": "numero", "rect": [311.6, 191.4, 330.8, 204.0]},
        ],
    }

    trs_def = [
        ("fortitude", "FORTITUDE (Constituição)", 233.3),
        ("reflexos", "REFLEXOS (Destreza)", 249.9),
        ("vontade", "VONTADE (Sabedoria — impresso como '(destreza)')", 266.6),
    ]
    testes_de_resistencia = {
        "rotulo_oficial": "TESTE DE RESISTÊNCIA",
        "lista": [
            {
                "id": tid,
                "rotulo": rot,
                "campos": {
                    "total": _r([118.2, y0, 137.4, y0 + 12.6]),
                    "base": _r([145.1, y0, 164.3, y0 + 12.6]),
                    "mod_habilidade": _r([171.9, y0, 191.1, y0 + 12.6]),
                    "mod_magico": _r([198.8, y0, 218.0, y0 + 12.6]),
                    "outros": _r([224.7, y0, 243.9, y0 + 12.6]),
                    "temporario": _r([252.7, y0 + 0.6, 270.1, y0 + 12.2]),
                },
            }
            for tid, rot, y0 in trs_def
        ],
        "mod_condicionais": {"id": "tr_mod_condicionais", "tipo": "texto_multilinha", "rect": [277.3, 223.4, 332.9, 280.8]},
    }

    combate_base = {
        "rotulo_oficial": "BÔNUS BASE DE ATAQUE, RESISTÊNCIA À MAGIA E AGARRAR",
        "campos": [
            {"id": "bba", "rotulo": "Bônus Base de Ataque", "tipo": "texto", "rect": [183.6, 293.4, 212.3, 305.9]},
            {"id": "resistencia_a_magia", "rotulo": "Resistência à Magia", "tipo": "numero", "rect": [286.2, 293.4, 305.4, 305.9]},
        ],
        "agarrar": {
            "total": [138.2, 319.2, 162.6, 331.8],
            "bba": [176.0, 319.2, 205.1, 331.8],
            "mod_forca": [218.0, 319.2, 237.2, 331.8],
            "mod_tamanho": [251.2, 319.2, 270.4, 331.8],
            "outros": [284.5, 319.2, 303.7, 331.8],
        },
    }

    # 6 blocos idênticos de Ataque (passo exacto medido nas caixas ATK_HEAD)
    y_heads_ataque = [353.7, 427.7, 501.6, 575.6, 649.6, 723.5]
    ataques = {
        "rotulo_oficial": "ATAQUES",
        "total_blocos": 6,
        "blocos": [
            {
                "indice": idx,
                "arma": _r([43.8, yh + 13.3, 151.4, yh + 29.9]),
                "bonus_ataque": _r([151.4, yh + 13.3, 234.5, yh + 29.9]),
                "dano": _r([234.5, yh + 13.3, 284.4, yh + 29.9]),
                "sucesso_decisivo": _r([284.4, yh + 13.3, 333.7, yh + 29.9]),
                "alcance": _r([43.8, yh + 38.3, 76.6, yh + 54.4]),
                "tipo": _r([76.6, yh + 38.3, 121.7, yh + 54.4]),
                "notas": _r([121.7, yh + 38.3, 333.7, yh + 54.4]),
                "municao": _r([76.0, yh + 56.5, 160.0, yh + 67.5]),
            }
            for idx, yh in enumerate(y_heads_ataque, start=1)
        ],
    }

    # Perícias: extrai caixas exatas da coluna direita da página 1
    caixas_total = sorted(
        {
            (round(d["rect"].y0, 1), round(d["rect"].y1, 1))
            for d in page.get_drawings()
            if abs(d["rect"].x0 - 462.1) < 1.5 and abs(d["rect"].width - 19.5) < 1.5 and 199.0 <= d["rect"].y0 <= 765.0
        }
    )

    # Lê os rótulos de cada linha de perícia alinhados verticalmente às 52 caixas
    linhas_txt_pericias = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for ln in b["lines"]:
            x0, y0, x1, y1 = ln["bbox"]
            if 348.0 <= x0 <= 435.0 and 199.0 <= y0 <= 765.0:
                txt = "".join(s["text"] for s in ln["spans"]).strip()
                if txt:
                    linhas_txt_pericias.append((y0, txt))

    linhas_pericias: list[dict[str, Any]] = []
    for idx_linha, (y0_box, y1_box) in enumerate(caixas_total, start=1):
        # Encontra texto cujo y0 está dentro de [-1.5, +4.5] pt da caixa total
        candidatos = [t for y_t, t in linhas_txt_pericias if (y0_box - 1.5) <= y_t <= (y0_box + 4.5)]
        rotulo_bruto = " ".join(candidatos).strip() if candidatos else ""
        # Remove marcadores gráficos e parênteses de preenchimento
        rotulo_limpo = re.sub(r"[\uf0a2\u25a0_()]|\b(?:for|des|con|int|sab|car)\*?", " ", rotulo_bruto)
        rotulo_limpo = re.sub(r"\s+", " ", rotulo_limpo).strip()
        slug = _slugify(rotulo_limpo) if rotulo_limpo else ""

        pericia_id: str | None = None
        if slug:
            pericia_id = slug

        y_linha = round(y0_box + 0.5, 1)
        linhas_pericias.append(
            {
                "indice": idx_linha,
                "rotulo_impresso": rotulo_limpo or None,
                "pericia_id": pericia_id,
                "subtipo_personalizado": pericia_id in {"atuacao", "conhecimento", "oficios", "profissao"} or pericia_id is None,
                "rect_classe_checkbox": _r([341.6, y0_box + 3.8, 346.9, y0_box + 9.1]),
                "rect_nome": _r([349.9, y_linha, 439.5, y_linha + 9.0]),
                "rect_total": _r([462.1, y0_box, 481.5, y1_box]),
                "rect_mod_habilidade": _r([488.0, y_linha, 507.0, y_linha + 9.0]),
                "rect_graduacao": _r([511.0, y_linha, 530.0, y_linha + 9.0]),
                "rect_outros": _r([534.0, y_linha, 553.5, y_linha + 9.0]),
            }
        )

    pericias = {
        "rotulo_oficial": "PERÍCIAS",
        "graduacao_maxima_classe": [528.6, 166.6, 538.9, 177.3],
        "graduacao_maxima_cruzada": [542.5, 166.6, 552.9, 177.3],
        "total_linhas": len(linhas_pericias),
        "linhas": linhas_pericias,
    }

    return {
        "numero_pagina_pdf": 1,
        "titulo": "Ficha de Personagem — Frente (Identificação, Atributos, Combate e Perícias)",
        "blocos": {
            "cabecalho": cabecalho,
            "atributos": atributos,
            "saude_e_movimento": saude_e_movimento,
            "classe_de_armadura": classe_de_armadura,
            "iniciativa": iniciativa,
            "testes_de_resistencia": testes_de_resistencia,
            "combate_base": combate_base,
            "ataques": ataques,
            "pericias": pericias,
        },
    }


def _construir_pagina_2(page: pymupdf.Page) -> dict[str, Any]:
    """Extrai o mapeamento vetorial completo da Página 2 (Equipamento, Talentos, Idiomas e Magias)."""
    campanha_e_xp = {
        "rotulo_oficial": "CAMPANHA E EXPERIÊNCIA",
        "campos": [
            {"id": "campanha", "rotulo": "Campanha", "tipo": "texto", "rect": [38.8, 52.0, 293.1, 66.6]},
            {"id": "pontos_experiencia", "rotulo": "Pontos de Experiência", "tipo": "numero", "rect": [39.1, 81.6, 292.7, 97.1]},
        ],
    }

    # Equipamentos de Proteção (Armadura, Escudo, 2 Itens de Proteção)
    equipamento_protecao = {
        "rotulo_oficial": "EQUIPAMENTO — ARMADURA, ESCUDO E ITENS DE PROTEÇÃO",
        "armadura": {
            "nome": [38.8, 141.9, 146.8, 158.0],
            "tipo": [146.8, 141.9, 188.3, 158.0],
            "bonus_ca": [189.8, 141.9, 253.0, 158.0],
            "des_max": [253.4, 141.9, 292.6, 158.0],
            "penalidade_armadura": [39.2, 166.8, 88.6, 183.0],
            "falha_magia_arcana": [88.6, 166.8, 138.5, 183.0],
            "deslocamento": [138.5, 166.8, 171.7, 183.0],
            "peso": [171.7, 166.8, 205.0, 183.0],
            "propriedades_especiais": [205.1, 166.8, 292.6, 183.0],
        },
        "escudo": {
            "nome": [38.8, 202.3, 138.5, 218.5],
            "bonus_ca": [138.5, 202.3, 191.2, 218.5],
            "peso": [191.2, 202.3, 224.9, 218.5],
            "penalidade_armadura": [224.9, 202.3, 292.6, 218.5],
            "falha_magia_arcana": [39.2, 227.3, 91.1, 243.4],
            "propriedades_especiais": [91.1, 227.3, 292.6, 243.4],
        },
        "itens_protecao": [
            {
                "indice": 1,
                "nome": [38.8, 262.8, 138.5, 278.9],
                "bonus_ca": [138.5, 262.8, 174.3, 278.9],
                "peso": [174.3, 262.8, 203.1, 278.9],
                "propriedades_especiais": [203.1, 262.8, 292.6, 278.9],
            },
            {
                "indice": 2,
                "nome": [38.8, 298.3, 138.5, 314.4],
                "bonus_ca": [138.5, 298.3, 174.3, 314.4],
                "peso": [174.3, 298.3, 203.1, 314.4],
                "propriedades_especiais": [203.1, 298.3, 292.6, 314.4],
            },
        ],
    }

    # Outros Itens: 24 linhas horizontais (y=339.0..658.8, passo 13.9 pt) divididas em 2 subcolunas
    y_itens = sorted(
        {
            round(d["rect"].y0, 1)
            for d in page.get_drawings()
            if abs(d["rect"].x0 - 39.0) <= 1.0 and abs(d["rect"].width - 253.8) <= 1.0 and 338.0 <= d["rect"].y0 <= 660.0
        }
    )
    linhas_itens_esq = []
    linhas_itens_dir = []
    for idx, y_bot in enumerate(y_itens, start=1):
        y_top = round(y_bot - 11.5, 1)
        linhas_itens_esq.append(
            {
                "indice": idx,
                "item": [39.0, y_top, 129.0, y_bot],
                "preco": [129.5, y_top, 149.0, y_bot],
                "peso": [149.5, y_top, 165.0, y_bot],
            }
        )
        linhas_itens_dir.append(
            {
                "indice": idx + len(y_itens),
                "item": [167.0, y_top, 258.0, y_bot],
                "preco": [258.5, y_top, 277.0, y_bot],
                "peso": [277.5, y_top, 293.0, y_bot],
            }
        )

    outros_itens = {
        "rotulo_oficial": "OUTROS ITENS",
        "total_linhas_por_coluna": len(y_itens),
        "coluna_esquerda": linhas_itens_esq,
        "coluna_direita": linhas_itens_dir,
        "peso_total_carregado": [260.0, 645.8, 292.4, 659.0],
    }

    carga = {
        "rotulo_oficial": "CAPACIDADE DE CARGA",
        "campos": [
            {"id": "carga_leve", "rotulo": "Carga Leve", "tipo": "texto", "rect": [58.0, 669.9, 88.6, 685.4]},
            {"id": "carga_media", "rotulo": "Carga Média", "tipo": "texto", "rect": [95.1, 669.9, 125.7, 685.4]},
            {"id": "carga_pesada", "rotulo": "Carga Pesada", "tipo": "texto", "rect": [132.1, 669.9, 162.8, 685.4]},
            {"id": "erguer_sobre_cabeca", "rotulo": "Erguer Sobre a Cabeça (1x)", "tipo": "texto", "rect": [169.2, 669.9, 199.8, 685.4]},
            {"id": "erguer_do_chao", "rotulo": "Erguer do Chão (2x)", "tipo": "texto", "rect": [206.3, 669.9, 236.9, 685.4]},
            {"id": "empurrar_ou_arrastar", "rotulo": "Empurrar ou Arrastar (5x)", "tipo": "texto", "rect": [243.4, 669.9, 274.0, 685.4]},
        ],
    }

    dinheiro = {
        "rotulo_oficial": "DINHEIRO",
        "campos": [
            {"id": "pc", "rotulo": "PC", "tipo": "numero", "rect": [63.0, 732.0, 292.0, 744.0]},
            {"id": "pp", "rotulo": "PP", "tipo": "numero", "rect": [63.0, 745.0, 292.0, 757.0]},
            {"id": "po", "rotulo": "PO", "tipo": "numero", "rect": [63.0, 758.0, 292.0, 770.0]},
            {"id": "pl", "rotulo": "PL", "tipo": "numero", "rect": [63.0, 771.0, 292.0, 783.0]},
        ],
    }

    # Coluna central (x = 301.1..401.2): Talentos, Habilidades Especiais e Idiomas
    linhas_meio = sorted(
        {
            round(d["rect"].y0, 1)
            for d in page.get_drawings()
            if abs(d["rect"].x0 - 301.1) <= 0.5 and abs(d["rect"].width - 100.1) <= 0.5
        }
    )
    linhas_talentos = [y for y in linhas_meio if 75.0 <= y <= 250.0]
    linhas_habilidades = [y for y in linhas_meio if 270.0 <= y <= 685.0]
    linhas_idiomas = [y for y in linhas_meio if 715.0 <= y <= 795.0]

    talentos = {
        "rotulo_oficial": "TALENTOS",
        "total_linhas": len(linhas_talentos),
        "linhas": [
            {
                "indice": i,
                "nome": _r([301.1, y - 11.5, 386.0, y]),
                "pagina": _r([387.0, y - 11.5, 401.2, y]),
            }
            for i, y in enumerate(linhas_talentos, start=1)
        ],
    }

    habilidades_especiais = {
        "rotulo_oficial": "HABILIDADES ESPECIAIS",
        "total_linhas": len(linhas_habilidades),
        "linhas": [
            {
                "indice": i,
                "nome": _r([301.1, y - 11.5, 386.0, y]),
                "pagina": _r([387.0, y - 11.5, 401.2, y]),
            }
            for i, y in enumerate(linhas_habilidades, start=1)
        ],
    }

    idiomas = {
        "rotulo_oficial": "IDIOMAS",
        "total_linhas": len(linhas_idiomas),
        "linhas": [_r([301.1, y - 11.5, 401.2, y]) for y in linhas_idiomas],
    }

    # Magias (coluna direita, x=412..556)
    linhas_lista_magias_raw: list[tuple[float, str]] = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for ln in b["lines"]:
            x0, y0, _, _ = ln["bbox"]
            if 414.0 <= x0 <= 417.0 and 78.0 <= y0 <= 520.0:
                t = "".join(s["text"] for s in ln["spans"]).strip()
                if t:
                    linhas_lista_magias_raw.append((round(y0, 1), t))
    linhas_lista_magias_raw.sort()

    circulos_lista: dict[str, list[list[float]]] = {str(n): [] for n in range(10)}
    circulo_corrente = "0"
    for y0, t in linhas_lista_magias_raw[1:]:  # pula sublinha de Domínios/Especialização
        m_c = re.match(r"^(\d)[º°]?:", t)
        if m_c:
            circulo_corrente = m_c.group(1)
            x_ini = 428.0
        else:
            x_ini = 415.3
        circulos_lista[circulo_corrente].append(_r([x_ini, y0 - 4.0, 552.1, y0 + 5.5]))

    # Tabela de slots de magias (níveis 0..9º, y0=633.0..783.0)
    y_slots = sorted(
        {
            round(b_y, 1)
            for b_y in [
                633.0 + k * 16.03 for k in range(10)
            ]
        }
    )
    # Ajusta usando as linhas reais dos rótulos '0', '1º'..'9º'
    y_rotulos_slots = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for ln in b["lines"]:
            x0, y0, _, y1 = ln["bbox"]
            if 478.0 <= x0 <= 490.0 and 630.0 <= y0 <= 795.0:
                t = "".join(s["text"] for s in ln["spans"]).strip()
                if t:
                    y_rotulos_slots.append((round(y0, 1), round(y1, 1), t))
    y_rotulos_slots.sort()

    tabela_slots = []
    for idx_s, (y0_s, y1_s, rot_s) in enumerate(y_rotulos_slots):
        nv = str(idx_s)
        y_top = round(y0_s - 2.4, 1)
        y_bot = round(y0_s + 10.3, 1)
        tabela_slots.append(
            {
                "circulo": idx_s,
                "rotulo": rot_s,
                "magias_conhecidas": _r([415.0, y_top, 434.3, y_bot]),
                "cd_trm": _r([442.6, y_top, 461.9, y_bot]),
                "magias_por_dia": _r([506.0, y_top, 525.3, y_bot]),
                "magias_adicionais": _r([533.6, y_top, 552.9, y_bot]) if idx_s > 0 else None,
            }
        )

    magias = {
        "rotulo_oficial": "MAGIAS",
        "dominios_especializacao": [415.1, 78.0, 551.9, 86.6],
        "mod_cd_tr": [518.4, 562.7, 537.6, 575.9],
        "chance_falha_arcana": [537.9, 562.8, 552.3, 575.3],
        "modificadores_condicionais": [412.7, 580.4, 554.7, 610.9],
        "linhas_por_circulo": circulos_lista,
        "tabela_slots": tabela_slots,
    }

    return {
        "numero_pagina_pdf": 2,
        "titulo": "Ficha de Personagem — Verso (Equipamento, Carga, Talentos, Idiomas e Magias)",
        "blocos": {
            "campanha_e_xp": campanha_e_xp,
            "equipamento_protecao": equipamento_protecao,
            "outros_itens": outros_itens,
            "carga": carga,
            "dinheiro": dinheiro,
            "talentos": talentos,
            "habilidades_especiais": habilidades_especiais,
            "idiomas": idiomas,
            "magias": magias,
        },
    }


def construir_estrutura_ficha() -> dict[str, Any]:
    """Extrai e monta dados/dnd35/estrutura_ficha.json a partir do template oficial."""
    doc = pymupdf.open(CAMINHO_TEMPLATE_PDF)
    pagina1 = _construir_pagina_1(doc[0])
    pagina2 = _construir_pagina_2(doc[1])

    return {
        "meta": {
            "titulo": "Dungeons & Dragons 3.5 — Estrutura Oficial da Ficha de Personagem",
            "sistema": "Dungeons & Dragons 3.5 (Edição Revisada em Português)",
            "fonte_pdf": "ref/3.5/3.5 ficha.pdf",
            "template_pdf": "dados/dnd35/templates/ficha_oficial_dnd35.pdf",
            "total_paginas": len(doc),
            "dimensoes_pt": {
                "largura": round(float(doc[0].rect.width), 1),
                "altura": round(float(doc[0].rect.height), 1),
            },
            "tipo_formulario": "estatico_vetorial_sem_acroform",
            "observacoes": [
                "Ficha oficial de 2 páginas (A4 595.3 x 841.9 pt), sem campos AcroForm; preenchimento via coordenadas vetoriais [x0, y0, x1, y1].",
                "Na Página 1, a ficha impressa PT-BR traz erro tipográfico '(destreza)' sob VONTADE (a regra oficial utiliza Sabedoria) e rótulo 'pelo' no lugar de 'pele' no cabeçalho.",
                "Na Página 1 há 55 linhas na seção de Perícias (50 pré-impressas + 5 linhas em branco extras) e 6 blocos completos de Ataque.",
                "Na Página 2 há 24 linhas por coluna em Outros Itens (48 linhas no total), caixas de Carga (Leve/Média/Pesada/Erguer/Empurrar), Dinheiro (PC/PP/PO/PL), Talentos, Habilidades Especiais, Idiomas e tabela de Magias (círculos 0 a 9º).",
            ],
        },
        "paginas": [pagina1, pagina2],
        "mapeamento_motor": {
            "atributos": ["forca", "destreza", "constituicao", "inteligencia", "sabedoria", "carisma"],
            "testes_de_resistencia": ["fortitude", "reflexos", "vontade"],
            "moedas": ["pc", "pp", "po", "pl"],
            "circulos_magia": [str(n) for n in range(10)],
        },
    }


def _validar_rects_recursivo(obj: Any, caminho: str, erros: list[str]) -> None:
    """Verifica recursivamente se todas as listas de 4 coordenadas são retângulos válidos dentro da página A4."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if (k == "rect" or k.startswith("rect_") or (isinstance(v, list) and len(v) == 4 and all(isinstance(x, (int, float)) for x in v))):
                x0, y0, x1, y1 = v
                if not (0.0 <= x0 < x1 <= LARGURA_PAGINA + 0.5 and 0.0 <= y0 < y1 <= ALTURA_PAGINA + 0.5):
                    erros.append(f"Retângulo fora dos limites em {caminho}.{k}: {v}")
            else:
                _validar_rects_recursivo(v, f"{caminho}.{k}", erros)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            if isinstance(item, list) and len(item) == 4 and all(isinstance(x, (int, float)) for x in item):
                x0, y0, x1, y1 = item
                if not (0.0 <= x0 < x1 <= LARGURA_PAGINA + 0.5 and 0.0 <= y0 < y1 <= ALTURA_PAGINA + 0.5):
                    erros.append(f"Retângulo fora dos limites em {caminho}[{idx}]: {item}")
            else:
                _validar_rects_recursivo(item, f"{caminho}[{idx}]", erros)


def validar_estrutura_ficha(dados: dict[str, Any]) -> list[str]:
    """Valida a integridade geométrica e referencial de dados/dnd35/estrutura_ficha.json."""
    erros: list[str] = []

    if not CAMINHO_TEMPLATE_PDF.exists():
        erros.append(f"Template PDF oficial não encontrado: {CAMINHO_TEMPLATE_PDF}")

    pericias_json = json.loads(CAMINHO_PERICIAS.read_text(encoding="utf-8"))
    pericias_validas = {p["id"] for p in pericias_json["pericias"]}
    bases_subtipos = {"conhecimento", "oficios", "profissao"}

    if len(dados.get("paginas", [])) != 2:
        erros.append(f"Esperadas 2 páginas, encontrado {len(dados.get('paginas', []))}")
        return erros

    p1 = dados["paginas"][0]["blocos"]
    p2 = dados["paginas"][1]["blocos"]

    if len(p1["atributos"]["lista"]) != 6:
        erros.append("Esperados 6 atributos na Página 1")
    if len(p1["testes_de_resistencia"]["lista"]) != 3:
        erros.append("Esperados 3 testes de resistência na Página 1")
    if len(p1["ataques"]["blocos"]) != 6:
        erros.append("Esperados 6 blocos de ataque na Página 1")
    if len(p1["pericias"]["linhas"]) != 55:
        erros.append(f"Esperadas 55 linhas de perícias na Página 1, encontrado {len(p1['pericias']['linhas'])}")

    for ln in p1["pericias"]["linhas"]:
        pid = ln["pericia_id"]
        if pid is not None and pid not in pericias_validas and pid not in bases_subtipos:
            erros.append(f"Linha {ln['indice']} referencia pericia_id desconhecido: {pid!r}")

    if len(p2["magias"]["tabela_slots"]) != 10:
        erros.append(f"Esperados 10 círculos na tabela_slots (0–9º), encontrado {len(p2['magias']['tabela_slots'])}")
    for circ in range(10):
        if not p2["magias"]["linhas_por_circulo"].get(str(circ)):
            erros.append(f"Sem linhas mapeadas para círculo {circ} em Magias")

    if len(p2["dinheiro"]["campos"]) != 4:
        erros.append("Esperados 4 campos de dinheiro (PC/PP/PO/PL)")

    _validar_rects_recursivo(dados["paginas"], "paginas", erros)
    return erros


def main() -> None:
    """Gera e valida dados/dnd35/estrutura_ficha.json."""
    dados = construir_estrutura_ficha()
    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    CAMINHO_SAIDA.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    recarregado = json.loads(CAMINHO_SAIDA.read_text(encoding="utf-8"))
    erros = validar_estrutura_ficha(recarregado)
    if erros:
        for e in erros:
            print(f"ERRO: {e}")
        raise SystemExit(1)

    p1 = recarregado["paginas"][0]["blocos"]
    p2 = recarregado["paginas"][1]["blocos"]
    print(
        f"estrutura_ficha.json gerado e validado com sucesso! "
        f"(2 páginas A4, {len(p1['pericias']['linhas'])} linhas de perícias, "
        f"{len(p1['ataques']['blocos'])} blocos de ataque, "
        f"{len(p2['outros_itens']['coluna_esquerda']) * 2} linhas de outros itens, "
        f"{len(p2['talentos']['linhas'])} talentos, "
        f"{len(p2['habilidades_especiais']['linhas'])} habilidades, "
        f"{len(p2['idiomas']['linhas'])} idiomas)"
    )


if __name__ == "__main__":
    main()
