"""Helpers visuais Old School em Preto e Branco (estilo livro clássico AD&D / C&C) para PDFs."""

from __future__ import annotations

from typing import Any, Callable

import pymupdf

from motor.motor_cc.exportacao.comum import coletar_referencia_completa_cc

PRETO = (0.05, 0.05, 0.05)
CINZA_ESCURO = (0.28, 0.28, 0.28)
CINZA_BORDA = (0.72, 0.72, 0.72)
CINZA_CLARO = (0.94, 0.94, 0.94)
BRANCO = (1.0, 1.0, 1.0)

FONT_REG = pymupdf.Font("tiro")
FONT_BOLD = pymupdf.Font("tibo")
FONT_ITAL = pymupdf.Font("tiit")
_MAPA_FONTES = {"tiro": FONT_REG, "tibo": FONT_BOLD, "tiit": FONT_ITAL}


def sanitizar_bw(texto: str) -> str:
    """Normaliza pontuação Unicode para renderização limpa nas fontes Base-14 serifadas."""
    rep = {
        "—": "-",
        "–": "-",
        "•": "*",
        "“": '"',
        "”": '"',
        "‘": "'",
        "’": "'",
        "…": "...",
    }
    out = texto or ""
    for k, v in rep.items():
        out = out.replace(k, v)
    return out


def quebrar_linhas_serif(
    texto: str,
    max_w: float,
    fontsize: float,
    bold: bool = False,
) -> list[str]:
    """Quebra parágrafos usando medição exata de fonte serifada com margem de segurança à direita."""
    corpo = sanitizar_bw(texto.replace("\r\n", "\n")).strip()
    if not corpo:
        return []

    font_obj = FONT_BOLD if bold else FONT_REG
    limite = max(40.0, max_w - 4.0)
    linhas_out: list[str] = []

    for parag in [p.strip() for p in corpo.split("\n") if p.strip()]:
        palavras = parag.split()
        idx = 0
        while idx < len(palavras):
            atual = palavras[idx]
            idx += 1
            while idx < len(palavras):
                cand = f"{atual} {palavras[idx]}"
                if font_obj.text_length(cand, fontsize=fontsize) <= limite:
                    atual = cand
                    idx += 1
                else:
                    break
            linhas_out.append(atual)
    return linhas_out


def inserir_texto_alinhado(
    page: pymupdf.Page,
    rect: tuple[float, float, float, float] | pymupdf.Rect,
    texto: str,
    fontsize: float = 9.0,
    fontname: str = "tiro",
    align: int = pymupdf.TEXT_ALIGN_LEFT,
    color: tuple[float, float, float] = PRETO,
    min_fontsize: float = 5.5,
) -> None:
    """Insere 1 linha centralizada verticalmente em `rect` via insert_text (nunca descarta texto)."""
    txt = sanitizar_bw(texto or "").strip()
    if not txt:
        return
    r = pymupdf.Rect(rect)
    font_obj = _MAPA_FONTES.get(fontname, FONT_REG)
    tam = fontsize
    max_w = max(12.0, r.width)
    while tam > min_fontsize and font_obj.text_length(txt, fontsize=tam) > max_w:
        tam = round(tam - 0.5, 2)

    txt_w = font_obj.text_length(txt, fontsize=tam)
    if align == pymupdf.TEXT_ALIGN_CENTER:
        px = r.x0 + max(0.0, (r.width - txt_w) / 2.0)
    elif align == pymupdf.TEXT_ALIGN_RIGHT:
        px = max(r.x0, r.x1 - txt_w)
    else:
        px = r.x0

    baseline_y = r.y0 + (r.height + tam * 0.72) / 2.0
    page.insert_text(
        pymupdf.Point(px, baseline_y),
        txt,
        fontsize=tam,
        fontname=fontname,
        color=color,
    )


def desenhar_icone_mochila_bw(
    page: pymupdf.Page,
    x: float,
    y: float,
    tamanho: float = 7.0,
    cor: tuple[float, float, float] = PRETO,
) -> None:
    """Desenha um pequeno ícone vetorial monocromático de mochila em (x, y)."""
    w = tamanho
    h = tamanho
    # Alça superior
    alca = pymupdf.Rect(x + w * 0.28, y, x + w * 0.72, y + h * 0.30)
    page.draw_rect(alca, color=cor, width=0.7)
    # Corpo da mochila
    corpo = pymupdf.Rect(x + w * 0.12, y + h * 0.22, x + w * 0.88, y + h * 0.96)
    page.draw_rect(corpo, color=cor, fill=BRANCO, width=0.8)
    # Aba superior e bolso frontal
    page.draw_line(
        pymupdf.Point(x + w * 0.12, y + h * 0.50),
        pymupdf.Point(x + w * 0.88, y + h * 0.50),
        color=cor,
        width=0.6,
    )
    page.draw_line(
        pymupdf.Point(x + w * 0.32, y + h * 0.72),
        pymupdf.Point(x + w * 0.68, y + h * 0.72),
        color=cor,
        width=0.6,
    )


def desenhar_moldura_dupla(
    page: pymupdf.Page,
    rect: tuple[float, float, float, float] | pymupdf.Rect,
    fill: tuple[float, float, float] = BRANCO,
) -> None:
    """Desenha caixa clássica de borda dupla (1.5pt externa + 0.5pt interna)."""
    r = pymupdf.Rect(rect)
    page.draw_rect(r, color=PRETO, fill=fill, width=1.5)
    r_in = pymupdf.Rect(r.x0 + 2.5, r.y0 + 2.5, r.x1 - 2.5, r.y1 - 2.5)
    page.draw_rect(r_in, color=PRETO, fill=None, width=0.5)


def desenhar_faixa_secao_bw(
    page: pymupdf.Page,
    x0: float,
    x1: float,
    y: float,
    titulo: str,
) -> float:
    """Desenha barra preta sólida com título em branco (Times-Bold 9pt) e retorna próximo `y`."""
    h = 17.0
    page.draw_rect(pymupdf.Rect(x0, y, x1, y + h), color=PRETO, fill=PRETO, width=0.6)
    inserir_texto_alinhado(
        page,
        (x0 + 7.0, y, x1 - 7.0, y + h),
        titulo.upper(),
        fontsize=9.0,
        fontname="tibo",
        align=pymupdf.TEXT_ALIGN_LEFT,
        color=BRANCO,
    )
    page.draw_line(pymupdf.Point(x0, y + h + 1.8), pymupdf.Point(x1, y + h + 1.8), color=PRETO, width=0.6)
    return y + h + 7.0


def desenhar_losango_bw(
    page: pymupdf.Page,
    cx: float,
    cy: float,
    raio: float = 2.3,
) -> None:
    """Desenha marcador vetorial em forma de losango preto."""
    shape = page.new_shape()
    pts = [
        pymupdf.Point(cx, cy - raio),
        pymupdf.Point(cx + raio, cy),
        pymupdf.Point(cx, cy + raio),
        pymupdf.Point(cx - raio, cy),
    ]
    shape.draw_polyline([*pts, pts[0]])
    shape.finish(color=PRETO, fill=PRETO, width=0.5)
    shape.commit()


def desenhar_rodape_bw(
    page: pymupdf.Page,
    x0: float,
    x1: float,
    page_h: float,
    texto_esq: str,
    num_pag: int,
) -> None:
    """Desenha rodapé clássico preto e branco com filete horizontal e número da página."""
    y_line = page_h - 22.0
    page.draw_line(pymupdf.Point(x0, y_line), pymupdf.Point(x1, y_line), color=PRETO, width=0.5)
    inserir_texto_alinhado(
        page,
        (x0, y_line + 1.0, x1 - 72.0, page_h - 6.0),
        texto_esq,
        fontsize=7.2,
        fontname="tiit",
        align=pymupdf.TEXT_ALIGN_LEFT,
        color=CINZA_ESCURO,
    )
    inserir_texto_alinhado(
        page,
        (x1 - 70.0, y_line + 1.0, x1, page_h - 6.0),
        f"Pág. {num_pag}",
        fontsize=7.5,
        fontname="tibo",
        align=pymupdf.TEXT_ALIGN_RIGHT,
        color=PRETO,
    )


def desenhar_cabecalho_grimorio_bw(
    page: pymupdf.Page,
    x0: float,
    x1: float,
    y: float,
    titulo: str,
    resumo: str,
) -> float:
    """Desenha cabeçalho Old School do Grimório (faixa preta + faixa cinza de resumo)."""
    largura = x1 - x0
    h_bar = 18.0
    page.draw_rect(pymupdf.Rect(x0, y, x1, y + h_bar), color=PRETO, fill=PRETO, width=0.8)
    inserir_texto_alinhado(
        page,
        (x0 + 8.0, y, x1 - 8.0, y + h_bar),
        titulo.upper(),
        fontsize=9.4,
        fontname="tibo",
        align=pymupdf.TEXT_ALIGN_CENTER,
        color=BRANCO,
    )
    y += h_bar + 1.8
    page.draw_line(pymupdf.Point(x0, y), pymupdf.Point(x1, y), color=PRETO, width=0.7)
    y += 2.5

    if resumo:
        linhas_res = quebrar_linhas_serif(resumo, largura - 14.0, 8.0, bold=False)
        box_h = max(16.0, len(linhas_res) * 10.5 + 6.0)
        page.draw_rect(pymupdf.Rect(x0, y, x1, y + box_h), color=PRETO, fill=CINZA_CLARO, width=0.6)
        ry = y + 3.5
        for ln_r in linhas_res:
            page.insert_text(
                pymupdf.Point(x0 + 7.0, ry + 7.0),
                ln_r,
                fontsize=8.0,
                fontname="tiit",
                color=PRETO,
            )
            ry += 10.5
        y += box_h + 7.0
    else:
        y += 4.5
    return y


def desenhar_subfaixa_circulo_bw(
    page: pymupdf.Page,
    x0: float,
    x1: float,
    y: float,
    titulo_circulo: str,
) -> float:
    """Desenha subfaixa divisória Old School de Truques ou Círculo de Magias."""
    h = 16.0
    page.draw_rect(pymupdf.Rect(x0, y, x1, y + h), color=CINZA_BORDA, fill=CINZA_CLARO, width=0.4)
    page.draw_line(pymupdf.Point(x0, y), pymupdf.Point(x1, y), color=PRETO, width=1.0)
    page.draw_line(pymupdf.Point(x0, y + h), pymupdf.Point(x1, y + h), color=PRETO, width=1.0)
    desenhar_losango_bw(page, x0 + 7.0, y + h / 2.0, raio=2.5)
    inserir_texto_alinhado(
        page,
        (x0 + 14.0, y, x1 - 6.0, y + h),
        titulo_circulo.upper(),
        fontsize=8.8,
        fontname="tibo",
        align=pymupdf.TEXT_ALIGN_LEFT,
        color=PRETO,
    )
    return y + h + 6.0


def desenhar_cabecalho_subgrupo_classe_bw(
    page: pymupdf.Page,
    x0: float,
    x1: float,
    y: float,
    titulo_subgrupo: str,
) -> float:
    """Desenha subtítulo indicativo da classe conjuradora dentro de um círculo do Grimório."""
    inserir_texto_alinhado(
        page,
        (x0 + 4.0, y, x1 - 4.0, y + 12.0),
        titulo_subgrupo,
        fontsize=8.4,
        fontname="tibo",
        align=pymupdf.TEXT_ALIGN_LEFT,
        color=PRETO,
    )
    page.draw_line(pymupdf.Point(x0 + 4.0, y + 12.5), pymupdf.Point(x1 - 4.0, y + 12.5), color=CINZA_ESCURO, width=0.5)
    return y + 15.0


def desenhar_divisoria_classe_bw(
    page: pymupdf.Page,
    x0: float,
    x1: float,
    y: float,
) -> float:
    """Desenha divisória horizontal simples separando classes conjuradoras dentro do mesmo círculo."""
    y_line = y + 2.5
    page.draw_line(pymupdf.Point(x0 + 6.0, y_line), pymupdf.Point(x1 - 6.0, y_line), color=CINZA_ESCURO, width=0.6)
    return y + 8.0


def renderizar_secoes_referencia_bw(
    doc: pymupdf.Document,
    ficha: dict[str, Any],
    nova_pagina_fn: Callable[[], tuple[pymupdf.Page, float, int]],
    y_inicial: float,
    x0: float,
    x1: float,
    y_max: float,
    page_atual: pymupdf.Page | None,
    num_pag_inicial: int,
) -> tuple[pymupdf.Page | None, float, int]:
    """Renderiza todas as seções de Referência Completa em estilo Old School P&B legível."""
    secoes = ficha.get("referencia_completa") or coletar_referencia_completa_cc(ficha)
    if not secoes:
        return page_atual, y_inicial, num_pag_inicial

    largura = x1 - x0
    page = page_atual
    y = y_inicial
    num_pag = num_pag_inicial
    if page is None:
        page, y, num_pag = nova_pagina_fn()

    fs_titulo = 9.0
    lh_titulo = 11.5
    fs_comp = 8.1
    lh_comp = 10.6
    fs_corpo = 8.8
    lh_corpo = 11.8
    recuo_corpo = 10.0

    def _desenhar_lista_itens(itens: list[dict[str, Any]], comp_italico: bool = False) -> None:
        nonlocal page, y, num_pag
        for idx_it, item in enumerate(itens):
            linhas_tit = quebrar_linhas_serif(str(item["titulo"]), largura - recuo_corpo, fs_titulo, bold=True)
            comp_txt = str(item.get("componentes") or "").strip() if comp_italico else ""
            linhas_comp = (
                quebrar_linhas_serif(f"Componentes: {comp_txt}", largura - recuo_corpo, fs_comp, bold=False)
                if comp_txt
                else []
            )
            linhas_txt = quebrar_linhas_serif(str(item.get("descricao") or ""), largura - recuo_corpo, fs_corpo, bold=False)
            if not linhas_tit:
                continue

            alt_min = (
                len(linhas_tit) * lh_titulo
                + len(linhas_comp) * lh_comp
                + (lh_corpo if linhas_txt else 0.0)
                + 4.0
            )
            if y + max(28.0, alt_min) > y_max:
                page, y, num_pag = nova_pagina_fn()

            desenhar_losango_bw(page, x0 + 3.5, y + fs_titulo * 0.52, raio=2.2)
            for l_tit in linhas_tit:
                if y + lh_titulo > y_max:
                    page, y, num_pag = nova_pagina_fn()
                page.insert_text(
                    pymupdf.Point(x0 + recuo_corpo, y + fs_titulo * 0.85),
                    l_tit,
                    fontsize=fs_titulo,
                    fontname="tibo",
                    color=PRETO,
                )
                y += lh_titulo

            for l_cmp in linhas_comp:
                if y + lh_comp > y_max:
                    page, y, num_pag = nova_pagina_fn()
                page.insert_text(
                    pymupdf.Point(x0 + recuo_corpo, y + fs_comp * 0.85),
                    l_cmp,
                    fontsize=fs_comp,
                    fontname="tiit",
                    color=CINZA_ESCURO,
                )
                y += lh_comp

            for l_txt in linhas_txt:
                if y + lh_corpo > y_max:
                    page, y, num_pag = nova_pagina_fn()
                page.insert_text(
                    pymupdf.Point(x0 + recuo_corpo, y + fs_corpo * 0.85),
                    l_txt,
                    fontsize=fs_corpo,
                    fontname="tiro",
                    color=PRETO,
                )
                y += lh_corpo

            y += 3.0
            if idx_it < len(itens) - 1 and y + 6.0 < y_max:
                page.draw_line(
                    pymupdf.Point(x0 + recuo_corpo, y),
                    pymupdf.Point(x1, y),
                    color=CINZA_BORDA,
                    width=0.35,
                )
                y += 4.5
            else:
                y += 2.5

    for sec_idx, secao in enumerate(secoes):
        if secao.get("id") == "magias" and secao.get("grupos"):
            if y + 68.0 > y_max:
                page, y, num_pag = nova_pagina_fn()
            elif sec_idx > 0:
                y += 4.0

            y = desenhar_cabecalho_grimorio_bw(
                page,
                x0,
                x1,
                y,
                secao["titulo"],
                str(secao.get("resumo_conjuracao") or ""),
            )
            for grupo in secao["grupos"]:
                if y + 48.0 > y_max:
                    page, y, num_pag = nova_pagina_fn()
                y = desenhar_subfaixa_circulo_bw(page, x0, x1, y, grupo["titulo"])
                subgrupos = grupo.get("subgrupos") or []
                if subgrupos:
                    for idx_sg, sg in enumerate(subgrupos):
                        if idx_sg > 0:
                            if y + 36.0 > y_max:
                                page, y, num_pag = nova_pagina_fn()
                            else:
                                y = desenhar_divisoria_classe_bw(page, x0, x1, y)
                        if y + 32.0 > y_max:
                            page, y, num_pag = nova_pagina_fn()
                        y = desenhar_cabecalho_subgrupo_classe_bw(page, x0, x1, y, sg["titulo"])
                        _desenhar_lista_itens(sg.get("itens") or [], comp_italico=True)
                else:
                    _desenhar_lista_itens(grupo.get("itens") or [], comp_italico=True)
                y += 2.0
            continue

        if y + 44.0 > y_max:
            page, y, num_pag = nova_pagina_fn()
        elif sec_idx > 0:
            y += 4.0

        y = desenhar_faixa_secao_bw(page, x0, x1, y, secao["titulo"])
        _desenhar_lista_itens(secao.get("itens") or [], comp_italico=False)

    return page, y, num_pag
