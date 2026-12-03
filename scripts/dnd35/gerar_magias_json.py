"""Gerador e validador de dados/dnd35/magias.json a partir dos PDFs de Magias de D&D 3.5."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

import pymupdf

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_PDF_P1 = RAIZ_PROJETO / "ref" / "3.5" / "3.5 magias parte 1.pdf"
CAMINHO_PDF_P2 = RAIZ_PROJETO / "ref" / "3.5" / "3.5 magias 2.pdf"
CAMINHO_PDF_P3 = RAIZ_PROJETO / "ref" / "3.5" / "3.5 magias 3.pdf"
CAMINHO_PDF_P4 = RAIZ_PROJETO / "ref" / "3.5" / "3.5 magias 4.pdf"
CAMINHO_SAIDA = RAIZ_PROJETO / "dados" / "dnd35" / "magias.json"
CAMINHO_DESCRICAO = RAIZ_PROJETO / "dados" / "dnd35" / "descricao.json"

ESCOLAS_MAP = {
    "Abjur": "Abjuração",
    "Adiv": "Adivinhação",
    "Conj": "Conjuração",
    "Encan": "Encantamento",
    "Evoc": "Evocação",
    "Ilus": "Ilusão",
    "Necro": "Necromancia",
    "Trans": "Transmutação",
    "Univ": "Universal",
}
ESCOLAS_ORDEM = list(ESCOLAS_MAP.keys())
ESCOLAS_NOMES_COMPLETOS = set(ESCOLAS_MAP.values())

CLASSES_CHAVES_OBRIGATORIAS: dict[str, tuple[int, int]] = {
    "bardo": (0, 6),
    "clerigo": (0, 9),
    "druida": (0, 9),
    "paladino": (1, 4),
    "ranger": (1, 4),
    "feiticeiro_mago": (0, 9),
}

CLASSES_ABREV = {
    "Brd": "bardo",
    "Clr": "clerigo",
    "Drd": "druida",
    "Pal": "paladino",
    "Rgr": "ranger",
    "Fet/Mag": "feiticeiro_mago",
    "Fet/ Mag": "feiticeiro_mago",
    "Fet/Mago": "feiticeiro_mago",
    "Fet": "feiticeiro",
    "Mag": "mago",
}

ROTULOS_CABECALHO = [
    ("Nível", "nivel_texto"),
    ("Componentes", "componentes"),
    ("Tempo de Execução", "tempo_execucao"),
    ("Tempo de Formulação", "tempo_execucao"),
    ("Alcance", "alcance"),
    ("Alvos, Efeito ou Área", "alvo_efeito_area"),
    ("Alvo, Efeito ou Área", "alvo_efeito_area"),
    ("Área ou Efeito", "area_ou_efeito"),
    ("Alvos/Efeito", "alvo_ou_efeito"),
    ("Alvo/Efeito", "alvo_ou_efeito"),
    ("Alvos ou Efeito", "alvo_ou_efeito"),
    ("Alvo ou Efeito", "alvo_ou_efeito"),
    ("Alvos ou Área", "alvo_ou_area"),
    ("Alvo ou Área", "alvo_ou_area"),
    ("Alvo ou Alvos", "alvo"),
    ("Alvos", "alvo"),
    ("Alvo", "alvo"),
    ("Área", "area"),
    ("Efeito", "efeito"),
    ("Duração", "duracao"),
    ("Teste de Resistência", "teste_resistencia"),
    ("Resistência à Magia", "resistencia_magia"),
    ("Resistência ã Magia", "resistencia_magia"),
]

COMPONENTE_INLINE_RE = re.compile(
    r"\s+(?=(?:Nível|Componentes|Tempo de Execução|Tempo de Formulação|Alcance|Alvos?, Efeito ou Área|Área ou Efeito|Alvos?/Efeito|Alvos? ou Efeito|Alvos? ou Área|Alvo ou Alvos|(?<!ou )Alvos|(?<!ou )Alvo|(?<!ou )Área|(?<!ou )Efeito|Duração|Teste de Resistência|Resistência [àãa] Magia):)"
)

COMPOSTOS_HIFEN_REAIS = {
    "extra-planar",
    "extra-planares",
    "meio-elfo",
    "meio-elfos",
    "meio-orc",
    "meio-orcs",
    "maça-estrela",
    "semi-plano",
    "anti-magia",
    "furta-fogo",
    "bem-sucedido",
    "bem-sucedida",
    "mal-sucedido",
    "recém-criado",
    "larga-escala",
    "guarda-costas",
    "curto-alcance",
    "longo-alcance",
}


def _slugify(texto: str) -> str:
    """Converte um nome em identificador snake_case ASCII."""
    normalizado = unicodedata.normalize("NFKD", texto)
    sem_acentos = "".join(c for c in normalizado if not unicodedata.combining(c))
    return re.sub(r"[^a-zA-Z0-9]+", "_", sem_acentos.lower()).strip("_")


def _limpar_espacos(texto: str) -> str:
    """Normaliza múltiplos espaços mantendo conteúdo limpo."""
    return re.sub(r"\s+", " ", texto).strip()


def _juntar_fragmentos(partes: list[str]) -> str:
    """Une fragmentos de linha removendo hifenizações tipográficas de quebra de linha."""
    if not partes:
        return ""
    resultado = partes[0].strip()
    for prox in partes[1:]:
        prox = prox.strip()
        if not prox:
            continue
        if resultado.endswith("-") and len(resultado) >= 2 and resultado[-2].isalpha():
            ultima_palavra = re.split(r"[^a-zA-ZÀ-ÿ-]+", resultado.lower())[-1]
            prim_parte_prox = re.split(r"[^a-zA-ZÀ-ÿ-]+", prox.lower())[0]
            candidato = f"{ultima_palavra}{prim_parte_prox}"
            if candidato in COMPOSTOS_HIFEN_REAIS or prox[0].isupper():
                resultado = resultado + prox
            else:
                resultado = resultado[:-1] + prox
        else:
            resultado = f"{resultado} {prox}"
    return _limpar_espacos(resultado)


def _limpar_nome_e_marcadores(nome_bruto: str, supers: list[str]) -> tuple[str, list[str]]:
    """Separa marcadores sobrescritos (M, F, X, *) do nome da magia."""
    marcadores = [s for s in supers if s in {"M", "F", "X", "*"}]
    nome = nome_bruto.strip()

    if nome.endswith("*"):
        if "*" not in marcadores:
            marcadores.append("*")
        nome = nome[:-1].strip()

    # Caso um marcador tenha ficado colado ao final do nome como ' M', ' F', ' X' ou ' FX'
    match = re.match(r"^(.*?)\s+([MFX]{1,2})$", nome)
    if match:
        candidato_nome, tag = match.group(1).strip(), match.group(2)
        if len(candidato_nome) >= 3:
            nome = candidato_nome
            for ch in tag:
                if ch not in marcadores:
                    marcadores.append(ch)

    # Normaliza eventuais asteriscos ou marcadores concatenados sem espaço por causa de span
    for sup in list(marcadores):
        if sup != "*" and nome.endswith(sup) and len(nome) > len(sup) + 2 and nome[-len(sup) - 1].islower():
            nome = nome[: -len(sup)].strip()

    dedup: list[str] = []
    for m in marcadores:
        if m not in dedup:
            dedup.append(m)
    return _limpar_espacos(nome), dedup


def _extrair_linhas_pagina(
    page: pymupdf.Page,
    *,
    num_cols: int,
    cuts: tuple[float, ...],
    y_min: float = 0.0,
    y_max: float = 795.0,
) -> list[dict[str, Any]]:
    """Extrai linhas ordenadas por (coluna, baseline_y, x0) mesclando spans da mesma linha visual."""
    brutas: list[dict[str, Any]] = []
    for b in page.get_text("dict")["blocks"]:
        if b["type"] != 0:
            continue
        for l in b["lines"]:
            x0, y0, x1, y1 = l["bbox"]
            if x0 < 30 or x0 > 540 or y0 > y_max:
                continue
            spans = l["spans"]
            if not spans:
                continue
            fonts = {s["font"] for s in spans if s["text"].strip()}
            if fonts and fonts.issubset({"AlchemyGoldA24", "P22DaVinciForward", "Historical-FellTypeRoman", "Wingdings-Regular"}):
                continue
            if "Wingdings-Regular" in fonts:
                continue

            # Ignora glifo isolado 'º' em Cambria para não vazar para a linha abaixo
            if fonts == {"Cambria"} and l["spans"] and "".join(s["text"] for s in l["spans"]).strip() in {"º", "°"}:
                continue

            # Determina baseline real evitando saltos do bbox gigante de 'º' em Cambria
            baselines = [s["origin"][1] for s in spans if s["font"] != "Cambria" and s["text"].strip()]
            if not baselines:
                baselines = [s["origin"][1] for s in spans]
            baseline_y = min(baselines) if baselines else y0
            if baseline_y < y_min:
                continue

            raw_text = "".join(s["text"] for s in spans)
            has_tab = raw_text.startswith("\t") or (x0 < 315 and raw_text.strip() == "")
            if not raw_text.strip() and not has_tab:
                continue

            if num_cols == 2:
                col = 0 if x0 < cuts[0] else 1
            else:
                col = 0 if x0 < cuts[0] else (1 if x0 < cuts[1] else 2)

            pterra_sizes = [round(s["size"], 1) for s in spans if s["font"] == "Pterra-dactyl" and s["text"].strip()]
            brutas.append(
                {
                    "col": col,
                    "y": baseline_y,
                    "x0": x0,
                    "x1": x1,
                    "spans": spans,
                    "raw_text": raw_text,
                    "has_tab": has_tab,
                    "pterra_sizes": pterra_sizes,
                }
            )

    brutas.sort(key=lambda item: (item["col"], item["y"], item["x0"]))

    # Mescla fragmentos na mesma coluna e mesma linha visual (|dy| <= 2.5 pt)
    mescladas: list[dict[str, Any]] = []
    for item in brutas:
        if (
            mescladas
            and mescladas[-1]["col"] == item["col"]
            and abs(mescladas[-1]["y"] - item["y"]) <= 2.5
        ):
            anterior = mescladas[-1]
            anterior["spans"].extend(item["spans"])
            anterior["x0"] = min(anterior["x0"], item["x0"])
            anterior["x1"] = max(anterior["x1"], item["x1"])
            anterior["has_tab"] = anterior["has_tab"] or item["has_tab"]
            anterior["pterra_sizes"].extend(item["pterra_sizes"])
        else:
            mescladas.append(item)

    linhas_finais: list[dict[str, Any]] = []
    for item in mescladas:
        spans_ord = sorted(item["spans"], key=lambda s: s["bbox"][0])
        partes_txt: list[str] = []
        supers: list[str] = []
        supers_antes_dois_pontos: list[str] = []
        viu_dois_pontos = False

        # Base real do texto após tabulação inicial se houver
        x_texto = item["x0"]
        for s in spans_ord:
            t = s["text"]
            if t.strip():
                x_texto = s["bbox"][0]
                break

        for s in spans_ord:
            t = s["text"]
            if ":" in t:
                viu_dois_pontos = True
            if round(s["size"], 1) < 6.0 and t.strip() in {"M", "F", "X", "*"}:
                tag = t.strip()
                supers.append(tag)
                if not viu_dois_pontos:
                    supers_antes_dois_pontos.append(tag)
                # Separa com espaço antes do marcador para evitar colagem ao nome
                if partes_txt and not partes_txt[-1].endswith(" "):
                    partes_txt.append(" " + tag)
                else:
                    partes_txt.append(tag)
            else:
                partes_txt.append(t)

        texto = _limpar_espacos("".join(partes_txt).replace("\t", " "))
        if not texto and not item["has_tab"]:
            continue

        linhas_finais.append(
            {
                "col": item["col"],
                "y": round(item["y"], 1),
                "x0": round(item["x0"], 1),
                "x_texto": round(x_texto, 1),
                "texto": texto,
                "has_tab": item["has_tab"],
                "pterra_size": max(item["pterra_sizes"]) if item["pterra_sizes"] else None,
                "supers_titulo": supers_antes_dois_pontos,
                "supers": supers,
            }
        )
    return linhas_finais


def _extrair_linhas_listas_e_dominios(doc: pymupdf.Document) -> list[dict[str, Any]]:
    """Extrai linhas ordenadas das páginas 1 a 17 (listas por classe e 22 domínios)."""
    todas: list[dict[str, Any]] = []
    for pno in range(1, 18):
        page = doc[pno - 1]
        cut = (305.0,) if (pno % 2 == 0) else (275.0,)
        y_min = 520.0 if pno == 1 else 0.0
        y_max = 420.0 if pno == 17 else 795.0
        linhas = _extrair_linhas_pagina(page, num_cols=2, cuts=cut, y_min=y_min, y_max=y_max)
        for ln in linhas:
            ln["pno"] = pno
            todas.append(ln)
    return todas


def _carregar_mapa_deuses() -> dict[str, str]:
    """Lê dados/dnd35/descricao.json para mapear nomes de divindades em seus IDs."""
    desc = json.loads(CAMINHO_DESCRICAO.read_text(encoding="utf-8"))
    mapa = {d["nome"].lower(): d["id"] for d in desc["religiao"]["deuses"]}
    mapa["carl glittergold"] = "garl_glittergold"
    mapa["wee jas"] = "wee_jas"
    mapa["obad-hai"] = "obad_hai"
    mapa["st. cuthbert"] = "st_cuthbert"
    mapa["corellon larethian"] = "corellon_larethian"
    mapa["garl glittergold"] = "garl_glittergold"
    return mapa


def _mapear_deuses_texto(texto: str, mapa_deuses: dict[str, str]) -> list[str]:
    """Converte o texto de deuses do domínio para lista ordenada de IDs válidos."""
    limpo = texto.rstrip(".").strip()
    if limpo.lower().startswith("nenhum"):
        return []
    partes = re.split(r",|\be\b", limpo)
    ids: list[str] = []
    for p in partes:
        nome = p.strip().lower()
        if not nome:
            continue
        if nome in mapa_deuses:
            did = mapa_deuses[nome]
            if did not in ids:
                ids.append(did)
    return ids


def _extrair_listas_e_dominios(doc: pymupdf.Document) -> tuple[dict[str, dict[str, list[dict[str, Any]]]], list[dict[str, Any]]]:
    """Processa as listas por classe e os 22 domínios de clérigo das pp. 181–197."""
    linhas = _extrair_linhas_listas_e_dominios(doc)
    mapa_deuses = _carregar_mapa_deuses()

    listas_por_classe: dict[str, dict[str, list[dict[str, Any]]]] = {
        k: {str(n): [] for n in range(ini, fim + 1)}
        for k, (ini, fim) in CLASSES_CHAVES_OBRIGATORIAS.items()
    }
    dominios: list[dict[str, Any]] = []

    modo: str | None = None
    classe_atual: str | None = None
    nivel_atual: str | None = None
    escola_idx_fm: int = 0

    dominio_atual: dict[str, Any] | None = None
    campo_dom_atual: str | None = None
    buffer_dom_deus: list[str] = []
    buffer_dom_poder: list[str] = []
    nota_rodape_dom: list[str] = []

    item_lista_atual: dict[str, Any] | None = None
    partes_resumo: list[str] = []
    base_x_col: float = 0.0
    ultimo_col_lista: tuple[int, int] | None = None

    def _fechar_item_lista() -> None:
        nonlocal item_lista_atual, partes_resumo
        if item_lista_atual is None:
            return
        resumo = _juntar_fragmentos(partes_resumo)
        item_lista_atual["resumo"] = resumo
        if modo == "classe" and classe_atual and nivel_atual is not None:
            listas_por_classe[classe_atual][nivel_atual].append(item_lista_atual)
        elif modo == "dominios" and dominio_atual is not None:
            dominio_atual["magias"].append(item_lista_atual)
        item_lista_atual = None
        partes_resumo = []

    def _fechar_dominio() -> None:
        nonlocal dominio_atual, buffer_dom_deus, buffer_dom_poder, nota_rodape_dom, campo_dom_atual
        _fechar_item_lista()
        if dominio_atual is None:
            return
        deus_txt = _juntar_fragmentos(buffer_dom_deus)
        deus_txt = re.sub(r"^Deus(?:es)?:\s*", "", deus_txt).strip()
        poder_txt = _juntar_fragmentos(buffer_dom_poder)
        poder_txt = re.sub(r"^Poder(?:es)? Concedidos?:\s*", "", poder_txt).strip()
        dominio_atual["deuses_texto"] = deus_txt
        dominio_atual["deuses_ids"] = _mapear_deuses_texto(deus_txt, mapa_deuses)
        dominio_atual["poder_concedido"] = poder_txt
        if nota_rodape_dom:
            dominio_atual["nota_rodape"] = _juntar_fragmentos(nota_rodape_dom)
        dominios.append(dominio_atual)
        dominio_atual = None
        campo_dom_atual = None
        buffer_dom_deus = []
        buffer_dom_poder = []
        nota_rodape_dom = []

    for ln in linhas:
        txt = ln["texto"]
        psize = ln["pterra_size"]

        # Cabeçalhos principais (16pt)
        if psize and psize >= 14.0:
            if "DOMÍNIOS DE CLÉRIGO" in txt:
                _fechar_item_lista()
                modo = "dominios"
                classe_atual = None
                continue
            if "BARDO" in txt:
                _fechar_dominio()
                modo = "classe"
                classe_atual = "bardo"
                continue
            if "CLÉRIGO" in txt:
                _fechar_dominio()
                modo = "classe"
                classe_atual = "clerigo"
                continue
            if "DRUIDA" in txt:
                _fechar_dominio()
                modo = "classe"
                classe_atual = "druida"
                continue
            if "PALADINO" in txt:
                _fechar_dominio()
                modo = "classe"
                classe_atual = "paladino"
                continue
            if "RANGER" in txt:
                _fechar_dominio()
                modo = "classe"
                classe_atual = "ranger"
                continue
            if "FEITICEIRO" in txt or "MAGIAS DE" in txt:
                if "FEITICEIRO" in txt:
                    _fechar_dominio()
                    modo = "classe"
                    classe_atual = "feiticeiro_mago"
                continue

        # Subcabeçalhos (9pt–10pt)
        if psize and psize >= 8.5:
            if txt == "(TRUQUES)":
                continue
            if txt.startswith("DOMÍNIO "):
                _fechar_dominio()
                modo = "dominios"
                nome_dom = txt.replace("DOMÍNIO ", "", 1).strip().title()
                # Ajusta preposições em minúscula
                for prep in (" Da ", " Do ", " Das ", " Dos ", " De "):
                    nome_dom = nome_dom.replace(prep, prep.lower())
                dominio_atual = {
                    "id": _slugify(nome_dom),
                    "nome": nome_dom,
                    "deuses_texto": "",
                    "deuses_ids": [],
                    "poder_concedido": "",
                    "magias": [],
                }
                campo_dom_atual = None
                continue
            if txt.startswith("Magias do Domínio"):
                campo_dom_atual = "magias"
                base_x_col = 0.0
                ultimo_col_lista = None
                continue
            match_nv = re.search(r"NÍVEL\s+(\d)|(\d)\s*(?:[º°]\s*)?NÍVEL", txt)
            if match_nv:
                _fechar_item_lista()
                nv = match_nv.group(1) or match_nv.group(2)
                nivel_atual = nv
                escola_idx_fm = 0
                base_x_col = 0.0
                ultimo_col_lista = None
                # Caso o cabeçalho indique a classe explicitamente
                if "BARDO" in txt:
                    classe_atual = "bardo"
                elif "CLÉRIGO" in txt:
                    classe_atual = "clerigo"
                elif "DRUIDA" in txt:
                    classe_atual = "druida"
                elif "PALADINO" in txt:
                    classe_atual = "paladino"
                elif "RANGER" in txt:
                    classe_atual = "ranger"
                elif "FEITICEIRO" in txt:
                    classe_atual = "feiticeiro_mago"
                continue

        if modo == "dominios" and dominio_atual is not None:
            if campo_dom_atual is None and re.match(r"^Deus(?:es)?:", txt):
                campo_dom_atual = "deus"
                buffer_dom_deus.append(txt)
                continue
            if re.match(r"^Poder(?:es)? Concedidos?:", txt):
                campo_dom_atual = "poder"
                buffer_dom_poder.append(txt)
                continue
            if campo_dom_atual == "deus":
                buffer_dom_deus.append(txt)
                continue
            if campo_dom_atual == "poder":
                buffer_dom_poder.append(txt)
                continue
            if campo_dom_atual == "magias":
                # Nota de rodapé do domínio (ex: '* Somente como magia de domínio...')
                if txt.startswith("*"):
                    _fechar_item_lista()
                    nota_rodape_dom.append(txt)
                    campo_dom_atual = "nota"
                    continue
                match_mag = re.match(r"^(\d)\s+([^:]+):\s*(.*)$", txt)
                if match_mag:
                    _fechar_item_lista()
                    circulo = int(match_mag.group(1))
                    nome_limpo, marcadores = _limpar_nome_e_marcadores(match_mag.group(2), ln["supers_titulo"])
                    item_lista_atual = {
                        "circulo": circulo,
                        "magia_id": _slugify(nome_limpo),
                        "nome": nome_limpo,
                        "marcadores": marcadores,
                    }
                    partes_resumo = [match_mag.group(3)]
                    continue
                if item_lista_atual is not None:
                    partes_resumo.append(txt)
                    continue
            if campo_dom_atual == "nota":
                nota_rodape_dom.append(txt)
                continue

        if modo == "classe" and classe_atual is not None and nivel_atual is not None:
            # Ignora nota solta de rodapé fora de domínio (se existir)
            if txt.startswith("*"):
                continue
            chave_col_lista = (ln["pno"], ln["col"])
            if chave_col_lista != ultimo_col_lista:
                base_x_col = 0.0
                ultimo_col_lista = chave_col_lista

            if classe_atual == "feiticeiro_mago":
                # Detecta sigla explícita de escola no início da linha
                sigla_encontrada: str | None = None
                resto_txt = txt
                for sig in ESCOLAS_ORDEM:
                    if txt == sig:
                        sigla_encontrada = sig
                        resto_txt = ""
                        break
                    if txt.startswith(sig + " "):
                        sigla_encontrada = sig
                        resto_txt = txt[len(sig) + 1 :].strip()
                        break

                if sigla_encontrada:
                    escola_idx_fm = ESCOLAS_ORDEM.index(sigla_encontrada)
                    txt_proc = resto_txt
                else:
                    txt_proc = txt

                if not txt_proc:
                    continue

                match_entry = re.match(r"^([^:]{2,55}):\s*(.*)$", txt_proc)
                eh_nova = False
                if match_entry:
                    if sigla_encontrada is not None or ln["has_tab"]:
                        eh_nova = True
                    elif item_lista_atual is None or base_x_col == 0.0:
                        eh_nova = True
                    elif ln["x_texto"] <= base_x_col + 3.0:
                        eh_nova = True

                if eh_nova and match_entry:
                    nome_limpo, marcadores = _limpar_nome_e_marcadores(match_entry.group(1), ln["supers_titulo"])
                    if sigla_encontrada is None and item_lista_atual is not None:
                        if ln["has_tab"] or _slugify(nome_limpo) < _slugify(item_lista_atual["nome"]):
                            if escola_idx_fm + 1 < len(ESCOLAS_ORDEM):
                                escola_idx_fm += 1
                    _fechar_item_lista()
                    if base_x_col == 0.0:
                        base_x_col = ln["x_texto"] if sigla_encontrada is None else (
                            ln["x_texto"] if ln["x_texto"] not in {53.9, 85.0, 306.1, 337.3} else ln["x_texto"] + 22.7
                        )
                    elif sigla_encontrada is None and ln["x_texto"] < base_x_col:
                        base_x_col = ln["x_texto"]
                    item_lista_atual = {
                        "magia_id": _slugify(nome_limpo),
                        "nome": nome_limpo,
                        "escola_sigla": ESCOLAS_ORDEM[escola_idx_fm],
                        "marcadores": marcadores,
                    }
                    partes_resumo = [match_entry.group(2)]
                elif item_lista_atual is not None:
                    partes_resumo.append(txt_proc)
            else:
                match_entry = re.match(r"^([^:]{2,55}):\s*(.*)$", txt)
                eh_nova = bool(match_entry) and (
                    item_lista_atual is None or base_x_col == 0.0 or ln["x_texto"] <= base_x_col + 3.0
                )
                if eh_nova and match_entry:
                    _fechar_item_lista()
                    base_x_col = ln["x_texto"] if base_x_col == 0.0 else min(base_x_col, ln["x_texto"])
                    nome_limpo, marcadores = _limpar_nome_e_marcadores(match_entry.group(1), ln["supers_titulo"])
                    item_lista_atual = {
                        "magia_id": _slugify(nome_limpo),
                        "nome": nome_limpo,
                        "marcadores": marcadores,
                    }
                    partes_resumo = [match_entry.group(2)]
                elif item_lista_atual is not None:
                    partes_resumo.append(txt)

    _fechar_dominio()
    _fechar_item_lista()
    return listas_por_classe, dominios


def _parse_escola(escola_txt: str) -> tuple[str, str | None, list[str]]:
    """Extrai escola principal, subescola entre parênteses e descritores entre colchetes."""
    descritores: list[str] = []
    sem_colchetes = escola_txt
    for m in re.finditer(r"[\[\(]([^\[\]\(\)]+)\]|\[([^\[\]\)]+)[\]\)]", escola_txt):
        conteudo = m.group(1) if m.group(1) is not None else m.group(2)
        for parte in conteudo.split(","):
            d = parte.strip()
            if d:
                descritores.append(d)
    sem_colchetes = re.sub(r"[\[\(][^\[\]\(\)]+\]|\[[^\[\]\)]+[\]\)]", "", sem_colchetes).strip()

    subescola: str | None = None
    m_sub = re.search(r"\(([^)]+)\)", sem_colchetes)
    if m_sub:
        subescola = m_sub.group(1).strip()
        sem_colchetes = re.sub(r"\([^)]+\)", "", sem_colchetes).strip()
    else:
        m_sub_aberto = re.search(r"\(([^)]+)$", sem_colchetes)
        if m_sub_aberto:
            subescola = m_sub_aberto.group(1).strip()
            sem_colchetes = sem_colchetes[: m_sub_aberto.start()].strip()

    escola = _limpar_espacos(sem_colchetes).rstrip(" *").strip()
    return escola, subescola, descritores


def _parse_niveis(nivel_txt: str, dominios_ids_map: dict[str, str]) -> dict[str, int]:
    """Converte 'Brd 2, Clr 2, Ordem 2' em {'bardo': 2, 'clerigo': 2, 'dominio_ordem': 2}."""
    niveis: dict[str, int] = {}
    for parte in re.split(r"[,;.]", nivel_txt):
        parte = parte.strip()
        if not parte:
            continue
        m = re.match(r"^(.*?)\s+(\d+)$", parte)
        if not m:
            continue
        chave_bruta = m.group(1).strip()
        val = int(m.group(2))
        if chave_bruta in CLASSES_ABREV:
            niveis[CLASSES_ABREV[chave_bruta]] = val
        else:
            slug = _slugify(chave_bruta)
            if slug in dominios_ids_map:
                niveis[f"dominio_{dominios_ids_map[slug]}"] = val
            else:
                niveis[f"dominio_{slug}"] = val
    return niveis


def _eh_titulo_colado_escola(titulo: str, prox_linha_texto: str | None) -> tuple[str, str | None]:
    """Separa escola colada no título (ex.: 'Armadilha Transmutação') apenas se a próxima linha já for cabeçalho."""
    if prox_linha_texto and any(prox_linha_texto.startswith(r + ":") for r, _ in ROTULOS_CABECALHO):
        for esc in ESCOLAS_NOMES_COMPLETOS:
            if titulo.endswith(" " + esc) and len(titulo) > len(esc) + 1:
                return titulo[: -len(esc) - 1].strip(), esc
    return titulo, None


def _extrair_magias_descricoes(
    paginas_desc: list[tuple[int, pymupdf.Page]],
    resumos_lista: dict[str, str],
    dominios_ids_map: dict[str, str],
) -> list[dict[str, Any]]:
    """Extrai as descrições completas das magias a partir de uma sequência contínua de páginas do livro."""
    linhas_desc: list[dict[str, Any]] = []
    for book_page, page in paginas_desc:
        cuts = (225.0, 395.0) if (book_page % 2 == 0) else (195.0, 360.0)
        y_min = 445.0 if book_page == 197 else 0.0
        linhas = _extrair_linhas_pagina(page, num_cols=3, cuts=cuts, y_min=y_min, y_max=795.0)
        for ln in linhas:
            ln["pno"] = book_page
            partes_split = COMPONENTE_INLINE_RE.split(ln["texto"])
            if len(partes_split) > 1:
                for p_idx, p_txt in enumerate(partes_split):
                    copia = {**ln, "texto": p_txt.strip()}
                    if p_idx > 0:
                        copia["pterra_size"] = None
                        copia["y"] = ln["y"] + (p_idx * 0.1)
                    linhas_desc.append(copia)
            else:
                linhas_desc.append(ln)

    # Junta rótulos de cabeçalho que quebraram entre duas linhas (ex.: '... Alvos ou\nÁrea: ...')
    for idx_ln in range(len(linhas_desc) - 1):
        m_wrap = re.search(r"\s+(Alvos? ou|Alvo, Efeito ou)$", linhas_desc[idx_ln]["texto"])
        prox_t = linhas_desc[idx_ln + 1]["texto"]
        if m_wrap and re.match(r"^(?:Área|Efeito):", prox_t):
            linhas_desc[idx_ln]["texto"] = linhas_desc[idx_ln]["texto"][: m_wrap.start()].strip()
            linhas_desc[idx_ln + 1]["texto"] = f"{m_wrap.group(1)} {prox_t}"

    # Agrupa linhas por bloco de magia (iniciado por fonte Pterra-dactyl tamanho ~9.0)
    blocos: list[dict[str, Any]] = []
    bloco_atual: dict[str, Any] | None = None

    for idx_ln, ln in enumerate(linhas_desc):
        if ln["pterra_size"] == 9.0:
            heading_x = (68.0, 235.3, 402.5) if (ln["pno"] % 2 == 0) else (36.85, 204.1, 371.3)
            if abs(ln["x_texto"] - heading_x[ln["col"]]) > 3.5:
                # Rótulo de diagrama/ilustração em Pterra-dactyl 9.0 fora da margem de título (ex.: planta na pág. 283)
                continue
            # Se uma linha em Pterra-dactyl 9.0 ocorre imediatamente abaixo do título (antes da escola/nível):
            # ou é a escola (ex.: 'Transmutação') ou a segunda linha do título (ex.: '... em\nMassa').
            prim_palavra = re.split(r"[\s(\[*]", ln["texto"].strip())[0]
            if bloco_atual is not None and not bloco_atual["linhas"]:
                bloco_atual["pagina_fim"] = ln["pno"]
                if prim_palavra in ESCOLAS_NOMES_COMPLETOS:
                    bloco_atual["linhas"].append({**ln, "pterra_size": None})
                else:
                    prox_txt = linhas_desc[idx_ln + 1]["texto"] if idx_ln + 1 < len(linhas_desc) else None
                    t_part, esc_extra = _eh_titulo_colado_escola(ln["texto"], prox_txt)
                    bloco_atual["nome"] = _limpar_espacos(f"{bloco_atual['nome']} {t_part}")
                    if esc_extra is not None:
                        bloco_atual["linhas"].append({**ln, "texto": esc_extra, "pterra_size": None, "x_texto": ln["x_texto"] + 8.5})
                continue
            if bloco_atual is not None:
                blocos.append(bloco_atual)
            prox_txt = linhas_desc[idx_ln + 1]["texto"] if idx_ln + 1 < len(linhas_desc) else None
            titulo, esc_extra = _eh_titulo_colado_escola(ln["texto"], prox_txt)
            bloco_atual = {
                "nome": titulo,
                "pagina_inicio": ln["pno"],
                "pagina_fim": ln["pno"],
                "linhas": [],
            }
            if esc_extra is not None:
                bloco_atual["linhas"].append({**ln, "texto": esc_extra, "pterra_size": None, "x_texto": ln["x_texto"] + 8.5})
        elif bloco_atual is not None:
            bloco_atual["pagina_fim"] = ln["pno"]
            bloco_atual["linhas"].append(ln)

    if bloco_atual is not None:
        blocos.append(bloco_atual)

    magias: list[dict[str, Any]] = []
    for idx, bloco in enumerate(blocos):
        linhas = bloco["linhas"]
        if not linhas:
            continue

        # Separa bloco de escola + metadados do corpo narrativo
        escola_linhas: list[str] = []
        campos: dict[str, list[str]] = {}
        chave_atual: str | None = None
        i = 0

        # Linha(s) da escola até encontrar 'Nível:' ou outro rótulo de cabeçalho
        while i < len(linhas):
            t = linhas[i]["texto"]
            if any(t.startswith(r + ":") for r, _ in ROTULOS_CABECALHO):
                break
            escola_linhas.append(t)
            i += 1

        # Campos do cabeçalho
        base_x_cabecalho = linhas[i]["x_texto"] if i < len(linhas) else linhas[0]["x_texto"]
        ultima_y_cab = linhas[i]["y"] if i < len(linhas) else linhas[0]["y"]
        ultima_col_cab = linhas[i]["col"] if i < len(linhas) else linhas[0]["col"]
        ultima_pag_cab = linhas[i]["pno"] if i < len(linhas) else linhas[0]["pno"]

        while i < len(linhas):
            ln = linhas[i]
            t = ln["texto"]
            rotulo_encontrado = None
            for rotulo, chave in ROTULOS_CABECALHO:
                if t.startswith(rotulo + ":"):
                    rotulo_encontrado = (rotulo, chave)
                    break

            if rotulo_encontrado is not None:
                rotulo, chave = rotulo_encontrado
                chave_atual = chave
                valor = t[len(rotulo) + 1 :].strip()
                campos.setdefault(chave, [])
                if valor:
                    campos[chave].append(valor)
                ultima_y_cab = ln["y"]
                ultima_col_cab = ln["col"]
                ultima_pag_cab = ln["pno"]
                i += 1
                continue

            # Se mudou de parágrafo (espaço vertical >= 14 pt, mudança de coluna sem recuo de +8.5 pt, ou início narrativo explícito), começou a descrição
            mesma_col = ln["col"] == ultima_col_cab and ln["pno"] == ultima_pag_cab
            if mesma_col and (ln["y"] - ultima_y_cab) >= 14.5:
                break
            col_bases_padrao = (76.5, 243.8, 411.0) if (ln["pno"] % 2 == 0) else (45.4, 212.6, 379.8)
            if not mesma_col and ln["x_texto"] <= col_bases_padrao[ln["col"]] + 2.5:
                break
            if chave_atual is not None and ln["x_texto"] > base_x_cabecalho + 4.5 and (not mesma_col or (ln["y"] - ultima_y_cab) >= 12.5):
                break
            if chave_atual is not None and not mesma_col and re.match(r"^(?:Essa magia|Esta magia|Como |Você |O conjurador|Uma |Usando )", t):
                break
            if chave_atual == "resistencia_magia":
                if not re.match(r"^(?:ou\s|veja\s|apenas\s|\(|e\s)", t.lower()):
                    break

            if chave_atual is not None:
                campos[chave_atual].append(t)
                ultima_y_cab = ln["y"]
                ultima_col_cab = ln["col"]
                ultima_pag_cab = ln["pno"]
                i += 1
            else:
                break

        # Corpo descritivo em parágrafos (detecção por recuo x_texto >= col_base + 5)
        corpo_linhas = linhas[i:]
        paragrafos: list[list[str]] = []
        col_bases: dict[tuple[int, int], float] = {}
        for ln in corpo_linhas:
            chave_col = (ln["pno"], ln["col"])
            if chave_col not in col_bases:
                col_bases[chave_col] = ln["x_texto"]
            else:
                col_bases[chave_col] = min(col_bases[chave_col], ln["x_texto"])

        for ln in corpo_linhas:
            base_c = col_bases[(ln["pno"], ln["col"])]
            eh_recuo = ln["x_texto"] >= base_c + 5.0
            if not paragrafos or eh_recuo:
                paragrafos.append([ln["texto"]])
            else:
                paragrafos[-1].append(ln["texto"])

        descricao = "\n\n".join(_juntar_fragmentos(p) for p in paragrafos if p)

        escola_txt = _juntar_fragmentos(escola_linhas)
        # Se a primeira palavra de escola_txt não for uma escola conhecida, a segunda linha do título ficou presa no início da linha de escola
        prim_esc = re.split(r"[\s(\[*]", escola_txt.strip())[0] if escola_txt else ""
        if prim_esc not in ESCOLAS_NOMES_COMPLETOS:
            for esc_nome in sorted(ESCOLAS_NOMES_COMPLETOS, key=len, reverse=True):
                idx_esc = escola_txt.find(" " + esc_nome)
                if idx_esc != -1:
                    bloco["nome"] = _limpar_espacos(f"{bloco['nome']} {escola_txt[:idx_esc]}")
                    escola_txt = escola_txt[idx_esc + 1 :].strip()
                    break
        escola, subescola, descritores = _parse_escola(escola_txt)
        nivel_txt = _juntar_fragmentos(campos.get("nivel_texto", []))
        if not nivel_txt and escola_txt.startswith("Qualquer magia que tenha "):
            continue
        niveis = _parse_niveis(nivel_txt, dominios_ids_map)
        magia_id = _slugify(bloco["nome"])

        entrada: dict[str, Any] = {
            "id": magia_id,
            "nome": bloco["nome"],
            "escola_texto": escola_txt,
            "escola": escola,
            "subescola": subescola,
            "descritores": descritores,
            "nivel_texto": nivel_txt,
            "niveis": niveis,
            "componentes": _juntar_fragmentos(campos.get("componentes", [])) or None,
            "tempo_execucao": _juntar_fragmentos(campos.get("tempo_execucao", [])) or None,
            "alcance": _juntar_fragmentos(campos.get("alcance", [])) or None,
            "alvo": _juntar_fragmentos(campos.get("alvo", [])) or None,
            "area": _juntar_fragmentos(campos.get("area", [])) or None,
            "efeito": _juntar_fragmentos(campos.get("efeito", [])) or None,
            "duracao": _juntar_fragmentos(campos.get("duracao", [])) or None,
            "teste_resistencia": _juntar_fragmentos(campos.get("teste_resistencia", [])) or None,
            "resistencia_magia": _juntar_fragmentos(campos.get("resistencia_magia", [])) or None,
            "resumo_lista": resumos_lista.get(magia_id),
            "descricao": descricao,
            "paginas_livro": (
                f"{bloco['pagina_inicio']}"
                if bloco["pagina_inicio"] == bloco["pagina_fim"]
                else f"{bloco['pagina_inicio']}–{bloco['pagina_fim']}"
            ),
            "continua_proxima_parte": False,
        }
        for chave_comp in ("alvo_ou_efeito", "alvo_ou_area", "alvo_efeito_area", "area_ou_efeito"):
            if chave_comp in campos:
                entrada[chave_comp] = _juntar_fragmentos(campos[chave_comp])
        magias.append(entrada)

    return magias


def construir_magias() -> dict[str, Any]:
    """Extrai e monta dados/dnd35/magias.json completo (Partes 1 a 4)."""
    doc1 = pymupdf.open(CAMINHO_PDF_P1)
    doc2 = pymupdf.open(CAMINHO_PDF_P2)
    doc3 = pymupdf.open(CAMINHO_PDF_P3)
    doc4 = pymupdf.open(CAMINHO_PDF_P4)
    listas_por_classe, dominios = _extrair_listas_e_dominios(doc1)

    resumos_lista: dict[str, str] = {}
    for por_nivel in listas_por_classe.values():
        for itens in por_nivel.values():
            for item in itens:
                resumos_lista.setdefault(item["magia_id"], item["resumo"])
    for dom in dominios:
        for item in dom["magias"]:
            resumos_lista.setdefault(item["magia_id"], item["resumo"])

    paginas_desc: list[tuple[int, pymupdf.Page]] = []
    for pno in range(17, len(doc1) + 1):
        paginas_desc.append((180 + pno, doc1[pno - 1]))
    # Parte 2 repete a pág. 205 na pág. 1; continua continuamente a partir da pág. 2 (206)
    for pno in range(2, len(doc2) + 1):
        paginas_desc.append((204 + pno, doc2[pno - 1]))
    # Parte 3 repete a pág. 235 na pág. 1; continua continuamente a partir da pág. 2 (236)
    for pno in range(2, len(doc3) + 1):
        paginas_desc.append((234 + pno, doc3[pno - 1]))
    # Parte 4 começa diretamente na pág. 266 até a pág. 303
    for pno in range(1, len(doc4) + 1):
        paginas_desc.append((265 + pno, doc4[pno - 1]))

    dominios_ids_map = {_slugify(d["nome"]): d["id"] for d in dominios}
    magias = _extrair_magias_descricoes(paginas_desc, resumos_lista, dominios_ids_map)

    return {
        "metadados": {
            "sistema": "Dungeons & Dragons 3.5",
            "edicao": "Livro do Jogador (Edição Revisada em Português)",
            "capitulo": "Capítulo 11: Magias",
            "partes_integradas": ["parte_1", "parte_2", "parte_3", "parte_4"],
            "partes_pendentes": [],
            "paginas_extraidas": "181–303",
            "fontes_pdf": [
                "ref/3.5/3.5 magias parte 1.pdf",
                "ref/3.5/3.5 magias 2.pdf",
                "ref/3.5/3.5 magias 3.pdf",
                "ref/3.5/3.5 magias 4.pdf",
            ],
            "legendas_componentes_lista": {
                "M": "Componente Material caro ou especial (anotado no texto da magia).",
                "F": "Foco caro ou especial.",
                "X": "Custo em Pontos de Experiência (XP).",
                "*": "Restrição ou condição especial indicada em nota da tabela (ex.: apenas magia de domínio).",
            },
            "escolas_magia": ESCOLAS_MAP,
        },
        "listas_por_classe": listas_por_classe,
        "dominios": dominios,
        "magias": magias,
    }


def validar_magias(dados: dict[str, Any]) -> list[str]:
    """Valida a integridade estrutural de dados/dnd35/magias.json."""
    erros: list[str] = []
    desc = json.loads(CAMINHO_DESCRICAO.read_text(encoding="utf-8"))
    deuses_validos = {d["id"] for d in desc["religiao"]["deuses"]}

    listas = dados["listas_por_classe"]
    if set(listas.keys()) != set(CLASSES_CHAVES_OBRIGATORIAS.keys()):
        erros.append(f"Classes em listas_por_classe divergem: {set(listas.keys()) ^ set(CLASSES_CHAVES_OBRIGATORIAS.keys())}")

    for cls, (ini, fim) in CLASSES_CHAVES_OBRIGATORIAS.items():
        niveis_esp = {str(n) for n in range(ini, fim + 1)}
        niveis_enc = set(listas[cls].keys())
        if niveis_enc != niveis_esp:
            erros.append(f"Níveis de {cls} divergem: {niveis_enc ^ niveis_esp}")
        for nv, itens in listas[cls].items():
            if not itens:
                erros.append(f"Lista vazia em {cls} nível {nv}")
            for item in itens:
                if not item["nome"] or not item["resumo"]:
                    erros.append(f"Entrada incompleta em {cls} {nv}: {item}")

    dominios = dados["dominios"]
    if len(dominios) != 22:
        erros.append(f"Esperados 22 domínios de clérigo, encontrado {len(dominios)}")
    for dom in dominios:
        if not dom["poder_concedido"]:
            erros.append(f"Domínio {dom['id']} sem poder_concedido")
        circulos = [m["circulo"] for m in dom["magias"]]
        if circulos != list(range(1, 10)):
            erros.append(f"Domínio {dom['id']} com círculos inválidos: {circulos}")
        for did in dom["deuses_ids"]:
            if did not in deuses_validos:
                erros.append(f"Domínio {dom['id']} referencia deus inexistente: {did}")

    ids_vistos: set[str] = set()
    for mag in dados["magias"]:
        mid = mag["id"]
        if mid in ids_vistos:
            erros.append(f"ID de magia duplicado: {mid}")
        ids_vistos.add(mid)
        obrigatorios = ("nome", "escola", "nivel_texto") if mag.get("continua_proxima_parte") else ("nome", "escola", "nivel_texto", "descricao")
        for campo in obrigatorios:
            if not mag.get(campo):
                erros.append(f"Magia {mid} sem campo obrigatório '{campo}'")
        desc_lower = mag["descricao"].lower()
        eh_variante = (
            desc_lower.startswith(("como ", "similar a "))
            or "como " in desc_lower[:2000]
            or "semelhante a " in desc_lower[:120]
            or "funciona de forma idêntica a " in desc_lower[:120]
            or "funciona como " in desc_lower[:120]
            or "veja a magia " in desc_lower[:160]
            or "veja o texto para " in mag["escola_texto"].lower()
            or "veja texto para " in mag["escola_texto"].lower()
        )
        if not eh_variante and not mag.get("continua_proxima_parte"):
            campos_presentes = sum(1 for c in ("componentes", "tempo_execucao", "alcance", "duracao") if mag.get(c))
            if campos_presentes < 3:
                erros.append(f"Magia não-variante {mid} com cabeçalho incompleto ({campos_presentes}/4 campos)")
        if "CAPÍTULO 11:" in mag["descricao"]:
            erros.append(f"Artefato de cabeçalho na descrição de {mid}")

    return erros


def main() -> None:
    """Gera e valida dados/dnd35/magias.json."""
    dados = construir_magias()
    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    CAMINHO_SAIDA.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    recarregado = json.loads(CAMINHO_SAIDA.read_text(encoding="utf-8"))
    erros = validar_magias(recarregado)
    if erros:
        for e in erros:
            print(f"ERRO: {e}")
        raise SystemExit(1)

    total_lista = sum(
        len(itens)
        for por_nv in recarregado["listas_por_classe"].values()
        for itens in por_nv.values()
    )
    print(
        f"magias.json gerado e validado com sucesso! "
        f"({total_lista} entradas nas listas por classe, "
        f"{len(recarregado['dominios'])} domínios, "
        f"{len(recarregado['magias'])} magias detalhadas — Capítulo 11 completo (Partes 1–4)"
    )


if __name__ == "__main__":
    main()
