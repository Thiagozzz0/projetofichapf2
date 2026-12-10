"""Exportador de ficha oficial de Castles & Crusades em PDF vetorial preenchido."""

from __future__ import annotations

from typing import Any

import pymupdf

from motor.motor_cc.atributos import ORDEM_ATRIBUTOS
from motor.motor_cc.dados import TEMPLATE_PDF_CC, carregar_estrutura_ficha
from motor.motor_cc.exportacao.comum import (
    carregar_bytes_icone_mochila_cc,
    fmt_mod,
    fmt_movimento,
    formatar_nivel_cabecalho_cc,
    formatar_registro_pv,
    salvar_pdf_somente_leitura,
)
from motor.motor_cc.exportacao.pdf_oldschool import (
    PRETO,
    desenhar_faixa_secao_bw,
    desenhar_icone_mochila_bw,
    desenhar_moldura_dupla,
    desenhar_rodape_bw,
    inserir_texto_alinhado,
    quebrar_linhas_serif,
    renderizar_secoes_referencia_bw,
    sanitizar_bw,
)

_COR_TINTA = (0.08, 0.11, 0.17)
_COR_SUBTITULO = (0.28, 0.33, 0.40)


def _escrever_caixa(
    page: pymupdf.Page,
    rect_coords: list[float],
    texto: str,
    fontsize: float = 9.0,
    min_fontsize: float = 4.5,
    fontname: str = "helv",
    align: int = pymupdf.TEXT_ALIGN_LEFT,
    color: tuple[float, float, float] = _COR_TINTA,
) -> None:
    """Insere texto dentro de `rect_coords`, reduzindo a fonte em scratch se preciso para não cortar."""
    if not texto:
        return
    rect = pymupdf.Rect(rect_coords)

    # Usa documento scratch de 1 página para medir o ajuste sem sujar a página real
    scratch_doc = pymupdf.open()
    try:
        scratch_page = scratch_doc.new_page(width=page.rect.width, height=page.rect.height)
        tam = fontsize
        escolhido = min_fontsize
        while tam >= min_fontsize:
            rc = scratch_page.insert_textbox(
                rect,
                texto,
                fontsize=tam,
                fontname=fontname,
                align=align,
                color=color,
            )
            if rc >= 0:
                escolhido = tam
                break
            tam = round(tam - 0.5, 2)
    finally:
        scratch_doc.close()

    page.insert_textbox(
        rect,
        texto,
        fontsize=escolhido,
        fontname=fontname,
        align=align,
        color=color,
    )


def _quebrar_linha_helv(texto: str, font_obj: pymupdf.Font, max_w: float, fontsize: float) -> list[str]:
    palavras = (texto or "").split()
    if not palavras:
        return []
    linhas: list[str] = []
    idx = 0
    while idx < len(palavras):
        atual = palavras[idx]
        idx += 1
        while idx < len(palavras):
            cand = f"{atual} {palavras[idx]}"
            if font_obj.text_length(cand, fontsize=fontsize) <= max_w:
                atual = cand
                idx += 1
            else:
                break
        linhas.append(atual)
    return linhas


def _renderizar_caixa_equipamentos_pdf(
    page: pymupdf.Page,
    rect_coords: list[float],
    eq: dict[str, Any],
) -> None:
    """Renderiza carga, espaço livre/usado da mochila e lista ordenada com ícone PNG proporcional à fonte."""
    rect = pymupdf.Rect(rect_coords)
    sc = eq["sobrecarga"]
    recs = (sc.get("gestao_recipientes") or {}).get("recipientes") or []
    itens_res = eq.get("todos_itens_resumo", [])
    icone_bytes = carregar_bytes_icone_mochila_cc()

    font_reg = pymupdf.Font("helv")
    font_bold = pymupdf.Font("hebo")

    carga_txt = f"Carga: SB {sc['sb_total']}/{sc['categoria_sobrecarga_cs']} ({sc['categoria_nome']})"
    espaco_txt = (
        " | ".join(f"{r['nome']}: {r['usados']}/{r['capacidade']} ({r['livres']} livres)" for r in recs)
        if recs
        else ""
    )

    def _montar_layout(tam: float) -> tuple[list[str], list[str], list[tuple[bool, list[str]]], float]:
        lh = tam * 1.24
        ico_w = tam * 0.96
        gap_ico = 2.5
        linhas_carga = _quebrar_linha_helv(carga_txt, font_bold, rect.width, tam)
        linhas_esp = _quebrar_linha_helv(espaco_txt, font_reg, rect.width, max(4.5, tam - 0.3)) if espaco_txt else []
        blocos_itens: list[tuple[bool, list[str]]] = []
        total_linhas_itens = 0
        for it in itens_res:
            na_mochila = bool(it.get("na_mochila") or it.get("guardado_em"))
            if na_mochila:
                disp_w = max(20.0, rect.width - ico_w - gap_ico)
                lns = _quebrar_linha_helv(f"{it['nome']} (SB {it['sb']})", font_reg, disp_w, tam)
            else:
                lns = _quebrar_linha_helv(f"- {it['nome']} (SB {it['sb']})", font_reg, rect.width, tam)
            blocos_itens.append((na_mochila, lns))
            total_linhas_itens += max(1, len(lns))
        altura_total = (
            (len(linhas_carga) + len(linhas_esp)) * lh
            + 4.0
            + total_linhas_itens * lh
        )
        return linhas_carga, linhas_esp, blocos_itens, altura_total

    tam_escolhido = 4.5
    layout_escolhido = _montar_layout(tam_escolhido)
    for cand in (7.5, 7.0, 6.5, 6.0, 5.5, 5.0, 4.5):
        lay = _montar_layout(cand)
        tam_escolhido = cand
        layout_escolhido = lay
        if lay[3] <= rect.height:
            break

    linhas_carga, linhas_esp, blocos_itens, _ = layout_escolhido
    lh = tam_escolhido * 1.24
    y = rect.y0

    for ln in linhas_carga:
        if y + lh > rect.y1:
            return
        page.insert_text(
            pymupdf.Point(rect.x0, y + tam_escolhido * 0.86),
            ln,
            fontsize=tam_escolhido,
            fontname="hebo",
            color=_COR_TINTA,
        )
        y += lh

    tam_esp = max(4.5, tam_escolhido - 0.3)
    for ln in linhas_esp:
        if y + lh > rect.y1:
            return
        page.insert_text(
            pymupdf.Point(rect.x0, y + tam_esp * 0.86),
            ln,
            fontsize=tam_esp,
            fontname="helv",
            color=_COR_SUBTITULO,
        )
        y += lh

    y += 1.5
    page.draw_line(
        pymupdf.Point(rect.x0, y),
        pymupdf.Point(rect.x1, y),
        color=_COR_SUBTITULO,
        width=0.45,
    )
    y += 2.5

    ico_size = tam_escolhido * 0.96
    gap_ico = 2.5
    for na_mochila, lns in blocos_itens:
        for idx_ln, ln in enumerate(lns):
            if y + lh > rect.y1:
                return
            px = rect.x0
            if na_mochila:
                if idx_ln == 0:
                    iy0 = y + (tam_escolhido * 0.86 - ico_size) * 0.5 + 0.4
                    ico_rect = pymupdf.Rect(rect.x0, iy0, rect.x0 + ico_size, iy0 + ico_size)
                    if icone_bytes:
                        page.insert_image(ico_rect, stream=icone_bytes)
                    else:
                        desenhar_icone_mochila_bw(page, rect.x0, iy0, tamanho=ico_size, cor=_COR_TINTA)
                px = rect.x0 + ico_size + gap_ico
            page.insert_text(
                pymupdf.Point(px, y + tam_escolhido * 0.86),
                ln,
                fontsize=tam_escolhido,
                fontname="helv",
                color=_COR_TINTA,
            )
            y += lh


def _desenhar_losango_preenchido(page: pymupdf.Page, rect_coords: list[float]) -> None:
    r = pymupdf.Rect(rect_coords)
    cx = (r.x0 + r.x1) / 2.0
    cy = (r.y0 + r.y1) / 2.0
    dx = max(1.6, r.width * 0.28)
    dy = max(1.6, r.height * 0.28)
    pontos = [
        pymupdf.Point(cx, cy - dy),
        pymupdf.Point(cx + dx, cy),
        pymupdf.Point(cx, cy + dy),
        pymupdf.Point(cx - dx, cy),
    ]
    page.draw_polyline(pontos, color=_COR_TINTA, fill=_COR_TINTA, closePath=True, width=0.5)


def _adicionar_paginas_complementares_e_referencia_cc(
    doc: pymupdf.Document,
    ficha: dict[str, Any],
    pendencias: dict[str, Any],
) -> None:
    """Adiciona folha(s) contínua(s) P&B com eventuais excedentes (armas/PV/magias) + Referência Completa."""
    base_rect = doc[0].rect
    x0 = 30.0
    x1 = base_rect.width - 30.0
    largura = x1 - x0
    page_h = base_rect.height
    y_max = page_h - 32.0
    cab = ficha["cabecalho"]
    nivel_curto = formatar_nivel_cabecalho_cc(cab, compacto=True)
    rodape_txt = f"Castles & Crusades (1ª Ed. BR) | {cab['nome']} ({cab['classe_nome']} Nv. {nivel_curto})"
    tem_anexo = bool(pendencias)
    titulo_topo = (
        "ANEXO & REFERÊNCIA COMPLETA - RAÇA, CLASSE, MAGIAS E PARTICULARIDADES"
        if tem_anexo
        else "REFERÊNCIA COMPLETA - RAÇA, CLASSE, MAGIAS E PARTICULARIDADES"
    )
    num_folha = 0

    def _nova_pagina_cont() -> tuple[pymupdf.Page, float, int]:
        nonlocal num_folha
        num_folha += 1
        pag = doc.new_page(width=base_rect.width, height=page_h)
        desenhar_rodape_bw(pag, x0, x1, page_h, rodape_txt, len(doc))
        if num_folha == 1:
            desenhar_moldura_dupla(pag, (x0, 22.0, x1, 62.0))
            inserir_texto_alinhado(
                pag,
                (x0 + 8.0, 24.0, x1 - 8.0, 42.0),
                titulo_topo,
                fontsize=10.5,
                fontname="tibo",
                align=pymupdf.TEXT_ALIGN_CENTER,
                color=PRETO,
            )
            inserir_texto_alinhado(
                pag,
                (x0 + 8.0, 42.0, x1 - 8.0, 59.0),
                (
                    f"{cab['nome']} | {cab['raca_nome']} {cab['classe_nome']} Nv. {nivel_curto} | "
                    f"{cab['rotulo_metodo']} | {cab.get('rotulo_pv') or '-'}"
                ),
                fontsize=8.2,
                fontname="tiit",
                align=pymupdf.TEXT_ALIGN_CENTER,
                color=PRETO,
            )
            return pag, 72.0, len(doc)

        desenhar_moldura_dupla(pag, (x0, 22.0, x1, 44.0))
        inserir_texto_alinhado(
            pag,
            (x0 + 8.0, 24.0, x1 - 8.0, 42.0),
            f"REFERÊNCIA COMPLETA (CONTINUAÇÃO - FOLHA {num_folha}) | {cab['nome']}",
            fontsize=9.2,
            fontname="tibo",
            align=pymupdf.TEXT_ALIGN_CENTER,
            color=PRETO,
        )
        return pag, 54.0, len(doc)

    page, y, num_pag = _nova_pagina_cont()

    if pendencias.get("registro_hp"):
        reg_hp = pendencias["registro_hp"]
        y = desenhar_faixa_secao_bw(page, x0, x1, y, "Registro de Pontos de Vida (HP) por Nível")
        for ln in quebrar_linhas_serif(reg_hp["detalhe"], largura - 8.0, 8.8):
            if y + 12.0 > y_max:
                page, y, num_pag = _nova_pagina_cont()
            page.insert_text(pymupdf.Point(x0 + 4.0, y + 7.5), ln, fontsize=8.8, fontname="tiro", color=PRETO)
            y += 12.0
        if y + 13.0 > y_max:
            page, y, num_pag = _nova_pagina_cont()
        page.insert_text(pymupdf.Point(x0 + 4.0, y + 7.5), reg_hp["resumo"], fontsize=8.8, fontname="tibo", color=PRETO)
        y += 16.0

    if pendencias.get("armas_extra"):
        if y + 40.0 > y_max:
            page, y, num_pag = _nova_pagina_cont()
        y = desenhar_faixa_secao_bw(page, x0, x1, y, "Armas Adicionais")
        for a in pendencias["armas_extra"]:
            esp_b = int(a.get("especializacao_bonus") or 0)
            esp_tag = f" [Esp. +{esp_b}/+{esp_b}]" if esp_b > 0 else ""
            linha_a = (
                f"* {a['nome']}{esp_tag} - Ataque: {fmt_mod(a['total_ataque'])} "
                f"(BpA {a['bpa']} + Mod {fmt_mod(a['mod_ataque'])}) | Dano: {a['total_dano']} | Alcance: {a['alcance']}"
            )
            for ln in quebrar_linhas_serif(linha_a, largura - 8.0, 9.0):
                if y + 12.0 > y_max:
                    page, y, num_pag = _nova_pagina_cont()
                page.insert_text(pymupdf.Point(x0 + 4.0, y + 7.5), ln, fontsize=9.0, fontname="tiro", color=PRETO)
                y += 12.0
        y += 6.0

    esp_armas = ficha.get("combate", {}).get("especializacao_armas")
    if isinstance(esp_armas, dict) and esp_armas.get("resumo"):
        if y + 36.0 > y_max:
            page, y, num_pag = _nova_pagina_cont()
        y = desenhar_faixa_secao_bw(page, x0, x1, y, "Especialização em Armas (Combatente)")
        for ln in quebrar_linhas_serif(str(esp_armas["resumo"]), largura - 8.0, 9.0):
            if y + 12.0 > y_max:
                page, y, num_pag = _nova_pagina_cont()
            page.insert_text(pymupdf.Point(x0 + 4.0, y + 7.5), ln, fontsize=9.0, fontname="tiro", color=PRETO)
            y += 12.0
        y += 6.0

    lut_info = ficha.get("combate", {}).get("lutador")
    if isinstance(lut_info, dict) and lut_info.get("resumo"):
        if y + 36.0 > y_max:
            page, y, num_pag = _nova_pagina_cont()
        y = desenhar_faixa_secao_bw(page, x0, x1, y, "Artes Marciais (Lutador)")
        for ln in quebrar_linhas_serif(str(lut_info["resumo"]), largura - 8.0, 9.0):
            if y + 12.0 > y_max:
                page, y, num_pag = _nova_pagina_cont()
            page.insert_text(pymupdf.Point(x0 + 4.0, y + 7.5), ln, fontsize=9.0, fontname="tiro", color=PRETO)
            y += 12.0
        y += 6.0

    habs_calc = ficha.get("combate", {}).get("habilidades_calculadas") or []
    if habs_calc:
        if y + 36.0 > y_max:
            page, y, num_pag = _nova_pagina_cont()
        y = desenhar_faixa_secao_bw(page, x0, x1, y, "Quadros Calculados de Habilidades-Chave")
        for q in habs_calc:
            if not isinstance(q, dict) or not q.get("resumo"):
                continue
            linha_q = f"{q.get('rotulo') or q.get('classe_nome')}: {q['resumo']}"
            for ln in quebrar_linhas_serif(linha_q, largura - 8.0, 9.0):
                if y + 12.0 > y_max:
                    page, y, num_pag = _nova_pagina_cont()
                page.insert_text(pymupdf.Point(x0 + 4.0, y + 7.5), ln, fontsize=9.0, fontname="tiro", color=PRETO)
                y += 12.0
            y += 2.0
        y += 4.0

    if pendencias.get("feiticos_extra"):
        if y + 40.0 > y_max:
            page, y, num_pag = _nova_pagina_cont()
        y = desenhar_faixa_secao_bw(page, x0, x1, y, "Feitiços Conhecidos / Preparados (Círculos 4-9 e Excedentes)")
        for circ_str, info_esp, lista_f in pendencias["feiticos_extra"]:
            if y + 28.0 > y_max:
                page, y, num_pag = _nova_pagina_cont()
            cab_circ = f"Nível {circ_str} ({info_esp['total']}/dia):"
            page.insert_text(pymupdf.Point(x0 + 4.0, y + 7.5), cab_circ, fontsize=9.0, fontname="tibo", color=PRETO)
            y += 12.5
            nomes_f = ", ".join(f"{f['nome'].title()}{'*' if f.get('reversivel') else ''}" for f in lista_f) or "(Nenhum selecionado)"
            for ln in quebrar_linhas_serif(nomes_f, largura - 14.0, 8.8):
                if y + 12.0 > y_max:
                    page, y, num_pag = _nova_pagina_cont()
                page.insert_text(pymupdf.Point(x0 + 10.0, y + 7.5), ln, fontsize=8.8, fontname="tiro", color=PRETO)
                y += 11.8
            y += 4.0
        y += 4.0

    # Continua na mesma página imediatamente abaixo do anexo (sem salto em branco)
    renderizar_secoes_referencia_bw(
        doc=doc,
        ficha=ficha,
        nova_pagina_fn=_nova_pagina_cont,
        y_inicial=y,
        x0=x0,
        x1=x1,
        y_max=y_max,
        page_atual=page,
        num_pag_inicial=num_pag,
    )


def exportar_ficha_cc_pdf(ficha: dict[str, Any]) -> bytes:
    """Preenche a ficha oficial vetorial de Castles & Crusades e retorna os bytes do PDF."""
    if not TEMPLATE_PDF_CC.exists():
        raise FileNotFoundError(f"Template PDF oficial de C&C não encontrado em {TEMPLATE_PDF_CC}")

    estrutura = carregar_estrutura_ficha()
    blocos = estrutura["paginas"][0]["blocos"]

    doc = pymupdf.open(str(TEMPLATE_PDF_CC))
    try:
        page = doc[0]
        cab = ficha["cabecalho"]
        attrs = ficha["atributos"]["atributos"]
        comb = ficha["combate"]
        ca = comb["ca"]
        pv = comb["pv"]
        habs = ficha["habilidades"]
        eq = ficha["equipamentos"]
        magias = ficha["magias"]
        notas = ficha.get("notas", {})

        # 0. Campo explícito do Método de Geração de Atributos e Estilo de HP na margem superior do cabeçalho
        _escrever_caixa(
            page,
            [196.0, 19.0, 562.2, 33.0],
            f"Método: {cab['rotulo_metodo']} | {cab.get('rotulo_pv') or '—'}",
            fontsize=8.0,
            min_fontsize=5.5,
            fontname="hebo",
            align=pymupdf.TEXT_ALIGN_RIGHT,
            color=_COR_SUBTITULO,
        )

        # 1. Cabeçalho oficial (10 campos)
        raca_txt = cab["raca_nome"]
        if cab.get("linhagem_meio_elfo"):
            raca_txt += f" ({cab['linhagem_meio_elfo'].capitalize()})"
        disp_curta = cab["disposicao_nome"].split(" ou ")[0]
        valores_cab = {
            "nome": cab["nome"],
            "titulos": cab.get("titulos") or "",
            "raca": raca_txt,
            "classe": cab["classe_nome"],
            "nivel": formatar_nivel_cabecalho_cc(cab, compacto=True),
            "disposicao": disp_curta,
            "idiomas": ", ".join(cab.get("idiomas") or []),
            "movimento": fmt_movimento(cab["movimento_m"]),
            "exp": str(cab["exp"]),
            "prox_exp": str(cab["prox_exp"]) if cab.get("prox_exp") is not None else "Máx.",
        }
        for campo in blocos["cabecalho"]["campos"]:
            cid = campo["id"]
            val = valores_cab.get(cid, "")
            al = pymupdf.TEXT_ALIGN_CENTER if cid in {"nivel", "movimento"} else pymupdf.TEXT_ALIGN_LEFT
            rc = list(campo["rect"])
            if al == pymupdf.TEXT_ALIGN_LEFT:
                rc[0] += 3.0
            _escrever_caixa(page, rc, val, fontsize=8.5, min_fontsize=5.5, align=al)

        # 2. Atributos e bolinhas de Primários
        for campo_attr in blocos["atributos"]["campos"]:
            aid = campo_attr["id"]
            det = attrs[aid]
            if det["primario"]:
                pr = pymupdf.Rect(campo_attr["primario_circulo_rect"])
                centro = pymupdf.Point((pr.x0 + pr.x1) / 2.0, (pr.y0 + pr.y1) / 2.0)
                page.draw_circle(centro, 2.5, color=_COR_TINTA, fill=_COR_TINTA)
            _escrever_caixa(
                page,
                campo_attr["valor_rect"],
                str(det["valor"]),
                fontsize=12.0,
                fontname="hebo",
                align=pymupdf.TEXT_ALIGN_CENTER,
            )
            _escrever_caixa(
                page,
                campo_attr["modificador_rect"],
                fmt_mod(det["modificador"]),
                fontsize=12.0,
                fontname="hebo",
                align=pymupdf.TEXT_ALIGN_CENTER,
            )

        # 3. Classe de Armadura e Equipamento Defensivo
        bl_ca = blocos["classe_armadura"]
        # Substitui o rótulo 'Mod' da parcela de Destreza na CA por 'Des' (mais autoexplicativo)
        page.add_redact_annot(pymupdf.Rect(344.0, 125.4, 364.5, 133.1), fill=(1, 1, 1))
        page.apply_redactions(
            images=pymupdf.PDF_REDACT_IMAGE_NONE,
            graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
        )
        _escrever_caixa(
            page,
            [342.2, 125.6, 366.1, 133.1],
            "Des",
            fontsize=5.4,
            fontname="tiro",
            align=pymupdf.TEXT_ALIGN_CENTER,
            color=(0.137, 0.122, 0.125),
        )
        _escrever_caixa(
            page,
            bl_ca["ca_total_rect"],
            str(ca["total"]),
            fontsize=15.0,
            fontname="hebo",
            align=pymupdf.TEXT_ALIGN_CENTER,
        )
        for parc in bl_ca["parcelas"]:
            pid = parc["id"]
            v = ca.get(pid, 0)
            txt = fmt_mod(v) if pid == "mod_destreza" else str(v)
            _escrever_caixa(page, parc["rect"], txt, fontsize=9.0, fontname="hebo", align=pymupdf.TEXT_ALIGN_CENTER)

        if comb.get("ferimentos_e_condicoes"):
            _escrever_caixa(
                page,
                bl_ca["ferimentos_e_condicoes_rect"],
                comb["ferimentos_e_condicoes"],
                fontsize=7.5,
            )

        eq_def = bl_ca["equipamento_defensivo"]
        _escrever_caixa(page, eq_def["armadura_rect"], ca["armadura_nome"], fontsize=7.5)
        _escrever_caixa(page, eq_def["escudo_rect"], ca["escudo_nome"], fontsize=7.5)
        _escrever_caixa(page, eq_def["elmo_rect"], ca["elmo_nome"], fontsize=7.5)

        # 4. Pontos de Vida (Total + quadrinhos 1º..12º)
        bl_pv = blocos["pontos_de_vida"]
        _escrever_caixa(
            page,
            bl_pv["pv_total_rect"],
            str(pv["total"]),
            fontsize=14.0,
            fontname="hebo",
            align=pymupdf.TEXT_ALIGN_CENTER,
        )
        pv_lista = pv.get("por_nivel", [])
        for idx_box, box in enumerate(bl_pv["por_nivel"]):
            if idx_box < len(pv_lista):
                _escrever_caixa(
                    page,
                    box["rect"],
                    str(pv_lista[idx_box]["pv"]),
                    fontsize=8.5,
                    fontname="hebo",
                    align=pymupdf.TEXT_ALIGN_CENTER,
                )

        # Registro compacto logo abaixo do campo PV (ou ponteiro para folha 2 em níveis altos)
        reg_hp_completo = formatar_registro_pv(pv)
        reg_hp_curto = " | ".join(
            f"{p['nivel']}º:{p['rolagem']}{'+' + str(p['mod_con']) if p['mod_con'] > 0 else (str(p['mod_con']) if p['mod_con'] < 0 else '')}"
            if p.get("origem") != "fixo_pos_10"
            else f"{p['nivel']}º:+{p['pv']}"
            for p in pv_lista
        )
        linha_hp_p1 = f"DV {pv['dado_vida']} | {reg_hp_curto}"
        if len(pv_lista) > 3 or len(linha_hp_p1) > 34:
            linha_hp_p1 = f"DV {pv['dado_vida']} | Reg. HP completo p. 2"
        _escrever_caixa(
            page,
            [185.0, 210.5, 293.0, 219.5],
            linha_hp_p1,
            fontsize=5.8,
            min_fontsize=4.6,
            fontname="helv",
            align=pymupdf.TEXT_ALIGN_LEFT,
            color=_COR_SUBTITULO,
        )

        # 5. Armas (até 2 slots na página 1)
        ataques = comb.get("ataques", [])
        for idx_slot, slot in enumerate(blocos["armas"]["slots"]):
            if idx_slot >= len(ataques):
                break
            atq = ataques[idx_slot]
            cp = slot["campos"]
            mapa_arma = {
                "nome_arma": (atq["nome"], pymupdf.TEXT_ALIGN_LEFT),
                "bpa": (str(atq["bpa"]), pymupdf.TEXT_ALIGN_CENTER),
                "mod_ataque": (fmt_mod(atq["mod_ataque"]), pymupdf.TEXT_ALIGN_CENTER),
                "var_ataque": (str(atq["var_ataque"]), pymupdf.TEXT_ALIGN_CENTER),
                "magia_ataque": (str(atq["magia_ataque"]), pymupdf.TEXT_ALIGN_CENTER),
                "total_ataque": (fmt_mod(atq["total_ataque"]), pymupdf.TEXT_ALIGN_CENTER),
                "dano_base": (atq["dano_base"], pymupdf.TEXT_ALIGN_CENTER),
                "mod_dano": (fmt_mod(atq["mod_dano"]), pymupdf.TEXT_ALIGN_CENTER),
                "var_dano": (str(atq["var_dano"]), pymupdf.TEXT_ALIGN_CENTER),
                "magia_dano": (str(atq["magia_dano"]), pymupdf.TEXT_ALIGN_CENTER),
                "total_dano": (atq["total_dano"], pymupdf.TEXT_ALIGN_CENTER),
            }
            for k, (val, al) in mapa_arma.items():
                fn = "hebo" if k in {"total_ataque", "total_dano"} else "helv"
                _escrever_caixa(page, cp[k], val, fontsize=8.0, min_fontsize=5.5, fontname=fn, align=al)

        # 6. Habilidades da Raça e da Classe
        def _pad(rect_coords: list[float], dx: float = 3.0, dy: float = 2.0) -> list[float]:
            return [rect_coords[0] + dx, rect_coords[1] + dy, rect_coords[2] - dx, rect_coords[3] - dy]

        txt_raca = "\n".join(f"- {h['nome']}: {h['descricao']}" for h in habs.get("raca", []))
        _escrever_caixa(
            page,
            _pad(blocos["habilidades"]["habilidades_raca"]["rect"]),
            txt_raca,
            fontsize=7.2,
            min_fontsize=4.5,
        )

        txt_classe = "\n".join(
            f"- {h['nome']} ({h['nivel']}º{', ' + h['classe_origem'] if h.get('classe_origem') else ''}): {h['resumo']}"
            for h in habs.get("classe", [])
        )
        _escrever_caixa(
            page,
            _pad(blocos["habilidades"]["habilidades_classe"]["rect"]),
            txt_classe,
            fontsize=7.2,
            min_fontsize=4.5,
        )

        # 7. Equipamentos, Sobrecarga, Espaço na Mochila, Itens Mágicos, Poções e Moedas
        bl_eq = blocos["equipamentos_e_moedas"]
        _renderizar_caixa_equipamentos_pdf(page, _pad(bl_eq["itens_e_equipamentos"]["rect"]), eq)

        if notas.get("itens_magicos"):
            _escrever_caixa(
                page,
                _pad(bl_eq["itens_magicos"]["rect"]),
                "\n".join(f"- {x}" for x in notas["itens_magicos"]),
                fontsize=7.5,
                min_fontsize=5.0,
            )
        if notas.get("pocoes"):
            _escrever_caixa(
                page,
                _pad(bl_eq["pocoes"]["rect"]),
                "\n".join(f"- {x}" for x in notas["pocoes"]),
                fontsize=7.5,
                min_fontsize=5.0,
            )
        if notas.get("anotacoes"):
            _escrever_caixa(
                page,
                _pad(bl_eq["recursos_viagem"]["notas_rect"]),
                notas["anotacoes"],
                fontsize=7.0,
                min_fontsize=4.5,
            )

        moedas = eq["moedas_restantes"]
        for m_campo in bl_eq["moedas"]:
            mid = m_campo["id"]
            _escrever_caixa(
                page,
                m_campo["rect"],
                str(moedas.get(mid, 0)),
                fontsize=8.5,
                fontname="hebo",
                align=pymupdf.TEXT_ALIGN_CENTER,
            )

        # 8. Feitiços Conhecidos (Níveis 0–3 na página 1 + excedente em anexo)
        feiticos_extra_anexo: list[tuple[str, dict[str, int], list[dict[str, Any]]]] = []
        if magias.get("conjurador"):
            espacos = magias.get("espacos_por_circulo", {})
            por_circ = magias.get("feiticos_por_circulo", {})

            for niv_bloco in blocos["feiticos_conhecidos"]["niveis"]:
                c_str = str(niv_bloco["nivel"])
                info_esp = espacos.get(c_str)
                if info_esp:
                    esp_txt = f"{info_esp['total']}/dia"
                    if info_esp["bonus_atributo"]:
                        esp_txt += f" (+{info_esp['bonus_atributo']})"
                    _escrever_caixa(
                        page,
                        niv_bloco["espacos_dia_rect"],
                        esp_txt,
                        fontsize=8.0,
                        fontname="hebo",
                        align=pymupdf.TEXT_ALIGN_CENTER,
                    )

                lista_f = por_circ.get(c_str, [])
                for idx_l, linha_cfg in enumerate(niv_bloco["linhas"]):
                    if idx_l >= len(lista_f):
                        break
                    f_obj = lista_f[idx_l]
                    _desenhar_losango_preenchido(page, linha_cfg["preparado_losango_rect"])
                    nome_f = f"{f_obj['nome'].title()}{'*' if f_obj.get('reversivel') else ''}"
                    rc_f = [linha_cfg["nome_rect"][0] + 2.0, linha_cfg["nome_rect"][1], linha_cfg["nome_rect"][2], linha_cfg["nome_rect"][3]]
                    _escrever_caixa(page, rc_f, nome_f, fontsize=7.5, min_fontsize=5.0)

                if len(lista_f) > 7 and info_esp:
                    feiticos_extra_anexo.append((f"{c_str} (restante)", info_esp, lista_f[7:]))

            # Círculos 4–9 vão para a folha anexa
            for c_str in sorted(espacos.keys(), key=int):
                if int(c_str) >= 4:
                    feiticos_extra_anexo.append((c_str, espacos[c_str], por_circ.get(c_str, [])))

        # Página anexa condicional
        pendencias_anexo: dict[str, Any] = {}
        if pv_lista:
            pendencias_anexo["registro_hp"] = {
                "detalhe": reg_hp_completo,
                "resumo": f"Total: {pv['total']} PV (DV {pv['dado_vida']} | {cab.get('rotulo_pv') or pv['regra_pv']})",
            }
        if len(ataques) > 2:
            pendencias_anexo["armas_extra"] = ataques[2:]
        if feiticos_extra_anexo:
            pendencias_anexo["feiticos_extra"] = feiticos_extra_anexo

        _adicionar_paginas_complementares_e_referencia_cc(doc, ficha, pendencias_anexo)
        return salvar_pdf_somente_leitura(doc, pymupdf)
    finally:
        doc.close()
