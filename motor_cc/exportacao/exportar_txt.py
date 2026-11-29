"""Exportador de ficha de Castles & Crusades em texto plano (.txt UTF-8)."""

from __future__ import annotations

from typing import Any

import pymupdf

from motor_cc.atributos import ORDEM_ATRIBUTOS
from motor_cc.exportacao.comum import (
    coletar_referencia_completa_cc,
    fmt_mod,
    fmt_movimento,
    fmt_parcela_des_ca,
    salvar_pdf_somente_leitura,
)
from motor_cc.exportacao.pdf_oldschool import (
    CINZA_BORDA,
    CINZA_CLARO,
    CINZA_ESCURO,
    PRETO,
    desenhar_faixa_secao_bw,
    desenhar_moldura_dupla,
    desenhar_rodape_bw,
    inserir_texto_alinhado,
    quebrar_linhas_serif,
    renderizar_secoes_referencia_bw,
    sanitizar_bw,
)


def exportar_ficha_cc_txt(ficha: dict[str, Any]) -> str:
    """Formata uma ficha gerada pelo motor_cc em texto estruturado UTF-8."""
    cab = ficha["cabecalho"]
    attr_bloco = ficha["atributos"]
    attrs = attr_bloco["atributos"]
    comb = ficha["combate"]
    ca = comb["ca"]
    pv = comb["pv"]
    habs = ficha["habilidades"]
    eq = ficha["equipamentos"]
    magias = ficha["magias"]
    notas = ficha.get("notas", {})
    avisos = ficha.get("avisos", [])

    linhas: list[str] = []
    sep = "=" * 72
    subsep = "-" * 72

    linhas.append(sep)
    linhas.append("CASTLES & CRUSADES (1ª Edição Brasileira) — FICHA DE PERSONAGEM")
    linhas.append(sep)
    linhas.append(f"Método de Atributos: {cab['rotulo_metodo']} | Estilo de HP: {cab.get('rotulo_pv') or '—'}")
    linhas.append(f"Nome: {cab['nome']} | Títulos: {cab.get('titulos') or '—'}")
    if cab.get("jogador"):
        linhas.append(f"Jogador: {cab['jogador']}")
    raca_txt = cab["raca_nome"]
    if cab.get("linhagem_meio_elfo"):
        raca_txt += f" (Linhagem {cab['linhagem_meio_elfo'].capitalize()})"
    linhas.append(
        f"Raça: {raca_txt} | Classe: {cab['classe_nome']} | Nível: {cab['nivel']} | Disposição: {cab['disposicao_nome']}"
    )
    prox = cab["prox_exp"] if cab.get("prox_exp") is not None else "Máx."
    mov_str = fmt_movimento(cab["movimento_m"])
    if cab.get("movimento_base_m") and float(cab["movimento_m"]) < float(cab["movimento_base_m"]):
        mov_str += f" (base {fmt_movimento(cab['movimento_base_m'])} - {eq['sobrecarga']['categoria_nome']})"
    linhas.append(
        f"Idiomas: {', '.join(cab.get('idiomas', [])) or 'Comum'} | Movimento: {mov_str} | Exp: {cab['exp']} / Próx: {prox}"
    )

    linhas.append("")
    linhas.append("[ ATRIBUTOS & SISTEMA SIEGE ]")
    linhas.append(subsep)
    for key in ORDEM_ATRIBUTOS:
        a = attrs[key]
        tag = "[P]" if a["primario"] else "[S]"
        cb = a["classe_base_siege"]
        extra = f" | Bônus Meio-Elfo: +{a['bonus_extra_teste']}" if a.get("bonus_extra_teste") else ""
        jps = ", ".join(a.get("jogadas_protecao", []))
        linhas.append(
            f"  {a['sigla']:<3} {tag}  Valor: {a['valor']:>2}  Mod: {fmt_mod(a['modificador']):>3}  "
            f"(CB {cb}{extra})  —  JP: {jps}"
        )

    linhas.append("")
    linhas.append("[ COMBATE ]")
    linhas.append(subsep)
    linhas.append(
        f"CA: {ca['total']}  (= 10 + Armadura {ca['armadura']} + Escudo {ca['escudo']} "
        f"{fmt_parcela_des_ca(ca['mod_destreza'])} + Magia {ca['magia']} + Var {ca['var']})"
    )
    linhas.append(
        f"Proteções: Armadura: {ca['armadura_nome']} | Escudo: {ca['escudo_nome']} | Elmo: {ca['elmo_nome']}"
    )
    pv_lista = ", ".join(f"{p['nivel']}º:{p['pv']}" for p in pv.get("por_nivel", []))
    linhas.append(f"PV Total: {pv['total']} ({pv['dado_vida']}) | BpA: {fmt_mod(comb['bpa'])}")
    linhas.append(f"PV por Nível: {pv_lista}")
    if comb.get("ferimentos_e_condicoes"):
        linhas.append(f"Ferimentos e Condições: {comb['ferimentos_e_condicoes']}")

    if comb.get("ataques"):
        linhas.append("Armas:")
        for atq in comb["ataques"]:
            linhas.append(
                f"  - {atq['nome']} | Ataque: {fmt_mod(atq['total_ataque'])} "
                f"(BpA {atq['bpa']} + Mod {fmt_mod(atq['mod_ataque'])}) | Dano: {atq['total_dano']} | Alcance: {atq['alcance']}"
            )
    else:
        linhas.append("Armas: Nenhuma arma equipada.")

    linhas.append("")
    linhas.append("[ HABILIDADES DA RAÇA ]")
    linhas.append(subsep)
    for h in habs.get("raca", []):
        linhas.append(f"  * {h['nome']}: {h['descricao']}")

    linhas.append("")
    linhas.append("[ HABILIDADES DA CLASSE ]")
    linhas.append(subsep)
    for h in habs.get("classe", []):
        teste_str = f" [Teste: {h['teste'].upper()}]" if h.get("teste") else ""
        linhas.append(f"  * Nv.{h['nivel']} {h['nome']}{teste_str}: {h['resumo']}")

    linhas.append("")
    linhas.append("[ EQUIPAMENTOS, SOBRECARGA E MOEDAS ]")
    linhas.append(subsep)
    sc = eq["sobrecarga"]
    linhas.append(
        f"Sobrecarga: SB {sc['sb_total']} / CS {sc['categoria_sobrecarga_cs']} -> {sc['categoria_nome']} ({sc['efeito']})"
    )
    moedas = eq["moedas_restantes"]
    linhas.append(f"Moedas: Ouro: {moedas['ouro']} po | Prata: {moedas['prata']} pp | Cobre: {moedas['cobre']} pc")
    if eq.get("todos_itens_resumo"):
        for it in eq["todos_itens_resumo"]:
            linhas.append(f"  - {it['nome']} (SB {it['sb']}, {it['custo']})")
    else:
        linhas.append("  - Nenhum item comprado.")

    if notas.get("itens_magicos"):
        linhas.append("Itens Mágicos: " + ", ".join(str(x) for x in notas["itens_magicos"]))
    if notas.get("pocoes"):
        linhas.append("Poções: " + ", ".join(str(x) for x in notas["pocoes"]))
    if notas.get("anotacoes"):
        linhas.append("Anotações: " + notas["anotacoes"])

    if magias.get("conjurador"):
        linhas.append("")
        linhas.append("[ MAGIAS E FEITIÇOS ]")
        linhas.append(subsep)
        linhas.append(
            f"Tradição: {str(magias['tradicao']).capitalize()} | Atributo: {str(magias['atributo_conjuracao']).upper()} "
            f"({magias.get('valor_atributo_conjuracao')})"
        )
        espacos = magias.get("espacos_por_circulo", {})
        lista_feit = magias.get("feiticos_por_circulo", {})
        for circ in sorted(espacos.keys(), key=int):
            info = espacos[circ]
            bonus_txt = f" (+{info['bonus_atributo']} bônus)" if info["bonus_atributo"] else ""
            linhas.append(f"  Nível {circ} [{info['total']} espaços/dia{bonus_txt}]:")
            feitos = lista_feit.get(circ, [])
            if feitos:
                for f in feitos:
                    rev = "*" if f.get("reversivel") else ""
                    linhas.append(f"    - {f['nome']}{rev}: {f.get('resumo', '')}")
            else:
                linhas.append("    - (Nenhum feitiço selecionado)")

    if avisos:
        linhas.append("")
        linhas.append("[ AVISOS ]")
        linhas.append(subsep)
        for av in avisos:
            linhas.append(f"  ! {av}")

    secoes_ref = ficha.get("referencia_completa") or coletar_referencia_completa_cc(ficha)
    if secoes_ref:
        linhas.append("")
        linhas.append(sep)
        linhas.append("[ REFERÊNCIA COMPLETA - RAÇA, CLASSE, MAGIAS E PARTICULARIDADES ]")
        linhas.append(sep)
        for sec in secoes_ref:
            linhas.append("")
            linhas.append(f"--- {sec['titulo'].upper()} ---")
            if sec.get("grupos"):
                if sec.get("resumo_conjuracao"):
                    linhas.append(f"  {sec['resumo_conjuracao']}")
                for gr in sec["grupos"]:
                    linhas.append("")
                    linhas.append(f"  >> {gr['titulo']}")
                    for it in gr.get("itens", []):
                        comp_t = f" [Comp: {it['componentes']}]" if it.get("componentes") else ""
                        linhas.append(f"     * {it['titulo']}{comp_t}: {it['descricao']}")
            else:
                for it in sec.get("itens", []):
                    linhas.append(f"  * {it['titulo']}: {it['descricao']}")

    linhas.append(sep)
    return "\n".join(linhas) + "\n"


def exportar_ficha_cc_txt_pdf(ficha: dict[str, Any]) -> bytes:
    """Renderiza a ficha em estilo Old School Preto & Branco (serifado) + Referência Completa em PDF A4 somente leitura."""
    cab = ficha["cabecalho"]
    attrs = ficha["atributos"]["atributos"]
    comb = ficha["combate"]
    ca = comb["ca"]
    pv = comb["pv"]
    eq = ficha["equipamentos"]
    sc = eq["sobrecarga"]
    moedas = eq["moedas_restantes"]
    magias = ficha["magias"]
    notas = ficha.get("notas", {})
    avisos = ficha.get("avisos", [])

    doc = pymupdf.open()
    try:
        w, h = 595.0, 842.0  # A4
        x0, x1 = 30.0, w - 30.0
        largura = x1 - x0
        y_max = h - 32.0
        rodape_txt = f"Castles & Crusades (1ª Ed. Brasileira) | {cab['nome']} ({cab['classe_nome']} Nv. {cab['nivel']})"

        num_pag = 0
        page: pymupdf.Page | None = None
        y = 0.0

        def _nova_pagina() -> tuple[pymupdf.Page, float, int]:
            nonlocal page, y, num_pag
            num_pag += 1
            page = doc.new_page(width=w, height=h)
            desenhar_rodape_bw(page, x0, x1, h, rodape_txt, num_pag)
            if num_pag == 1:
                desenhar_moldura_dupla(page, (x0, 22.0, x1, 96.0))
                inserir_texto_alinhado(
                    page,
                    (x0 + 8.0, 25.0, x1 - 8.0, 38.0),
                    "CASTLES & CRUSADES (1ª ED. BRASILEIRA) - FICHA TEXTO SOMENTE LEITURA",
                    fontsize=7.6,
                    fontname="tibo",
                    align=pymupdf.TEXT_ALIGN_CENTER,
                    color=CINZA_ESCURO,
                )
                inserir_texto_alinhado(
                    page,
                    (x0 + 8.0, 38.0, x1 - 8.0, 56.0),
                    cab["nome"],
                    fontsize=14.0,
                    fontname="tibo",
                    align=pymupdf.TEXT_ALIGN_CENTER,
                    color=PRETO,
                )
                raca_sub = cab["raca_nome"]
                if cab.get("linhagem_meio_elfo"):
                    raca_sub += f" ({cab['linhagem_meio_elfo'].capitalize()})"
                tit = f" - {cab['titulos']}" if cab.get("titulos") else ""
                jog = f" | Jogador: {cab['jogador']}" if cab.get("jogador") else ""
                inserir_texto_alinhado(
                    page,
                    (x0 + 8.0, 56.0, x1 - 8.0, 69.0),
                    f"{raca_sub} * {cab['classe_nome']} Nv. {cab['nivel']} * {cab['disposicao_nome']}{tit}{jog}",
                    fontsize=8.6,
                    fontname="tiit",
                    align=pymupdf.TEXT_ALIGN_CENTER,
                    color=PRETO,
                )
                prox = cab["prox_exp"] if cab.get("prox_exp") is not None else "Máx."
                mov_str = fmt_movimento(cab["movimento_m"])
                if cab.get("movimento_base_m") and float(cab["movimento_m"]) < float(cab["movimento_base_m"]):
                    mov_str += f" (base {fmt_movimento(cab['movimento_base_m'])})"
                page.draw_rect(pymupdf.Rect(x0 + 5.0, 71.0, x1 - 5.0, 91.5), color=CINZA_BORDA, fill=CINZA_CLARO, width=0.5)
                inserir_texto_alinhado(
                    page,
                    (x0 + 8.0, 71.5, x1 - 8.0, 91.0),
                    (
                        f"{cab['rotulo_metodo']} | {cab.get('rotulo_pv') or '-'} | Mov.: {mov_str} | "
                        f"Exp: {cab['exp']}/{prox} | Idiomas: {', '.join(cab.get('idiomas', [])) or 'Comum'}"
                    ),
                    fontsize=7.6,
                    fontname="tibo",
                    align=pymupdf.TEXT_ALIGN_CENTER,
                    color=PRETO,
                )
                y = 105.0
            else:
                desenhar_moldura_dupla(page, (x0, 22.0, x1, 44.0))
                inserir_texto_alinhado(
                    page,
                    (x0 + 8.0, 24.0, x1 - 8.0, 42.0),
                    (
                        f"{cab['nome']} ({cab['raca_nome']} {cab['classe_nome']} Nv. {cab['nivel']}) - "
                        f"{cab['rotulo_metodo']} | {cab.get('rotulo_pv') or '-'}"
                    ),
                    fontsize=8.4,
                    fontname="tibo",
                    align=pymupdf.TEXT_ALIGN_CENTER,
                    color=PRETO,
                )
                y = 54.0
            return page, y, num_pag

        def _escrever_bloco_serif(texto: str, bold_prefix: str = "", fs: float = 8.6, lh: float = 11.5, indent: float = 4.0) -> None:
            nonlocal y
            completo = f"{bold_prefix} {texto}".strip() if bold_prefix else texto
            linhas = quebrar_linhas_serif(completo, largura - indent, fs, bold=False)
            for idx_l, ln in enumerate(linhas):
                if y + lh > y_max:
                    _nova_pagina()
                if idx_l == 0 and bold_prefix and ln.startswith(sanitizar_bw(bold_prefix)):
                    pref_s = sanitizar_bw(bold_prefix)
                    resto = ln[len(pref_s):]
                    page.insert_text(pymupdf.Point(x0 + indent, y + fs * 0.85), pref_s, fontsize=fs, fontname="tibo", color=PRETO)
                    pw = pymupdf.Font("tibo").text_length(pref_s, fontsize=fs)
                    if resto:
                        page.insert_text(pymupdf.Point(x0 + indent + pw, y + fs * 0.85), resto, fontsize=fs, fontname="tiro", color=PRETO)
                else:
                    page.insert_text(pymupdf.Point(x0 + indent, y + fs * 0.85), ln, fontsize=fs, fontname="tiro", color=PRETO)
                y += lh

        _nova_pagina()

        # 1. ATRIBUTOS & SISTEMA SIEGE (Tabela P&B estruturada)
        y = desenhar_faixa_secao_bw(page, x0, x1, y, "Atributos & Sistema SIEGE")
        cols = [
            (x0, 92.0, "Atributo", pymupdf.TEXT_ALIGN_LEFT),
            (x0 + 92.0, 56.0, "Tipo", pymupdf.TEXT_ALIGN_CENTER),
            (x0 + 148.0, 42.0, "Valor", pymupdf.TEXT_ALIGN_CENTER),
            (x0 + 190.0, 42.0, "Mod", pymupdf.TEXT_ALIGN_CENTER),
            (x0 + 232.0, 44.0, "CB", pymupdf.TEXT_ALIGN_CENTER),
            (x0 + 276.0, largura - 276.0, "Jogadas de Proteção", pymupdf.TEXT_ALIGN_LEFT),
        ]
        row_h = 15.0
        page.draw_rect(pymupdf.Rect(x0, y, x1, y + row_h), color=PRETO, fill=CINZA_CLARO, width=0.7)
        for cx, cw, ctit, calign in cols:
            inserir_texto_alinhado(
                page,
                (cx + 4.0, y, cx + cw - 4.0, y + row_h),
                ctit,
                fontsize=7.8,
                fontname="tibo",
                align=calign,
                color=PRETO,
            )
            if cx > x0:
                page.draw_line(pymupdf.Point(cx, y), pymupdf.Point(cx, y + row_h), color=CINZA_BORDA, width=0.5)
        y += row_h

        for key in ORDEM_ATRIBUTOS:
            a = attrs[key]
            eh_p = bool(a["primario"])
            fill_row = CINZA_CLARO if eh_p else None
            page.draw_rect(pymupdf.Rect(x0, y, x1, y + row_h), color=CINZA_BORDA, fill=fill_row, width=0.5)
            extra = f" (+{a['bonus_extra_teste']})" if a.get("bonus_extra_teste") else ""
            vals = [
                f"{a['sigla']} - {a['nome']}",
                "Prim. [P]" if eh_p else "Sec. [S]",
                str(a["valor"]),
                fmt_mod(a["modificador"]),
                f"CB {a['classe_base_siege']}{extra}",
                ", ".join(a.get("jogadas_protecao", [])),
            ]
            for idx_c, (cx, cw, _ctit, calign) in enumerate(cols):
                fn = "tibo" if (eh_p and idx_c in {0, 1, 2, 3, 4}) else "tiro"
                inserir_texto_alinhado(
                    page,
                    (cx + 4.0, y, cx + cw - 4.0, y + row_h),
                    vals[idx_c],
                    fontsize=7.9,
                    fontname=fn,
                    align=calign,
                    color=PRETO,
                )
                if cx > x0:
                    page.draw_line(pymupdf.Point(cx, y), pymupdf.Point(cx, y + row_h), color=CINZA_BORDA, width=0.4)
            y += row_h
        page.draw_rect(pymupdf.Rect(x0, y - len(ORDEM_ATRIBUTOS) * row_h - row_h, x1, y), color=PRETO, fill=None, width=0.8)
        y += 10.0

        # 2. COMBATE, CA & PONTOS DE VIDA
        if y + 95.0 > y_max:
            _nova_pagina()
        y = desenhar_faixa_secao_bw(page, x0, x1, y, "Combate, CA & Pontos de Vida")

        gap_box = 8.0
        box_w = (largura - 2 * gap_box) / 3.0
        box_h = 34.0
        resumos_comb = [
            ("CLASSE DE ARMADURA (CA)", str(ca["total"]), f"10 + Arm {ca['armadura']} + Esc {ca['escudo']} {fmt_parcela_des_ca(ca['mod_destreza'])}"),
            (f"PONTOS DE VIDA ({pv['dado_vida']})", str(pv["total"]), cab.get("rotulo_pv") or pv["regra_pv"]),
            ("BÔNUS P/ ACERTAR (BpA)", fmt_mod(comb["bpa"]), f"Classe: {cab['classe_nome']} Nv. {cab['nivel']}"),
        ]
        for idx_b, (tit_b, val_b, sub_b) in enumerate(resumos_comb):
            bx = x0 + idx_b * (box_w + gap_box)
            page.draw_rect(pymupdf.Rect(bx, y, bx + box_w, y + box_h), color=PRETO, fill=CINZA_CLARO, width=0.8)
            inserir_texto_alinhado(page, (bx + 4.0, y + 1.5, bx + box_w - 4.0, y + 11.5), tit_b, fontsize=6.6, fontname="tibo", align=pymupdf.TEXT_ALIGN_CENTER, color=CINZA_ESCURO)
            inserir_texto_alinhado(page, (bx + 4.0, y + 10.5, bx + box_w - 4.0, y + 24.5), val_b, fontsize=11.5, fontname="tibo", align=pymupdf.TEXT_ALIGN_CENTER, color=PRETO)
            inserir_texto_alinhado(page, (bx + 4.0, y + 24.0, bx + box_w - 4.0, y + 33.5), sub_b, fontsize=6.6, fontname="tiro", align=pymupdf.TEXT_ALIGN_CENTER, color=CINZA_ESCURO)
        y += box_h + 7.0

        _escrever_bloco_serif(f"Armadura: {ca['armadura_nome']} | Escudo: {ca['escudo_nome']} | Elmo: {ca['elmo_nome']}", bold_prefix="Proteções:")
        pv_lista_str = ", ".join(f"{p['nivel']}º: {p['pv']}" for p in pv.get("por_nivel", []))
        _escrever_bloco_serif(pv_lista_str, bold_prefix="PV por Nível:")
        if comb.get("ferimentos_e_condicoes"):
            _escrever_bloco_serif(comb["ferimentos_e_condicoes"], bold_prefix="Ferimentos/Condições:")
        if comb.get("ataques"):
            for atq in comb["ataques"]:
                _escrever_bloco_serif(
                    f"{atq['nome']} | Ataque: {fmt_mod(atq['total_ataque'])} (BpA {atq['bpa']} + Mod {fmt_mod(atq['mod_ataque'])}) | Dano: {atq['total_dano']} | Alcance: {atq['alcance']}",
                    bold_prefix="Arma:",
                )
        else:
            _escrever_bloco_serif("Nenhuma arma equipada.", bold_prefix="Armas:")
        y += 6.0

        # 3. EQUIPAMENTOS, SOBRECARGA & MOEDAS
        if y + 48.0 > y_max:
            _nova_pagina()
        y = desenhar_faixa_secao_bw(page, x0, x1, y, "Equipamentos, Sobrecarga & Moedas")
        _escrever_bloco_serif(
            f"SB {sc['sb_total']} / CS {sc['categoria_sobrecarga_cs']} -> {sc['categoria_nome']} ({sc['efeito']})",
            bold_prefix="Sobrecarga:",
        )
        _escrever_bloco_serif(
            f"Ouro: {moedas['ouro']} po | Prata: {moedas['prata']} pp | Cobre: {moedas['cobre']} pc",
            bold_prefix="Moedas:",
        )
        if eq.get("todos_itens_resumo"):
            for it in eq["todos_itens_resumo"]:
                guard = f" [em {it['guardado_em']}]" if it.get("guardado_em") else ""
                _escrever_bloco_serif(f"- {it['nome']} (SB {it['sb']}, {it['custo']}){guard}", indent=8.0)
        else:
            _escrever_bloco_serif("- Nenhum item comprado.", indent=8.0)
        if notas.get("itens_magicos"):
            _escrever_bloco_serif(", ".join(str(x) for x in notas["itens_magicos"]), bold_prefix="Itens Mágicos:")
        if notas.get("pocoes"):
            _escrever_bloco_serif(", ".join(str(x) for x in notas["pocoes"]), bold_prefix="Poções:")
        if notas.get("anotacoes"):
            _escrever_bloco_serif(str(notas["anotacoes"]), bold_prefix="Anotações:")
        y += 6.0

        # 4. MAGIAS (LISTA RÁPIDA)
        if magias.get("conjurador"):
            if y + 44.0 > y_max:
                _nova_pagina()
            y = desenhar_faixa_secao_bw(page, x0, x1, y, "Magias & Espaços Diários")
            _escrever_bloco_serif(
                f"Tradição: {str(magias['tradicao']).capitalize()} | Atributo: {str(magias['atributo_conjuracao']).upper()} ({magias.get('valor_atributo_conjuracao')})",
                bold_prefix="Conjuração:",
            )
            espacos = magias.get("espacos_por_circulo", {})
            lista_feit = magias.get("feiticos_por_circulo", {})
            for circ in sorted(espacos.keys(), key=int):
                info = espacos[circ]
                bonus_txt = f" (+{info['bonus_atributo']} bônus)" if info["bonus_atributo"] else ""
                nomes_f = ", ".join(f"{f['nome'].title()}{'*' if f.get('reversivel') else ''}" for f in lista_feit.get(circ, [])) or "(Nenhum)"
                _escrever_bloco_serif(nomes_f, bold_prefix=f"Nível {circ} ({info['total']}/dia{bonus_txt}):")
            y += 6.0

        if avisos:
            if y + 36.0 > y_max:
                _nova_pagina()
            y = desenhar_faixa_secao_bw(page, x0, x1, y, "Avisos")
            for av in avisos:
                _escrever_bloco_serif(f"! {av}")
            y += 4.0

        # 5. REFERÊNCIA COMPLETA (RAÇA -> CLASSE -> MAGIAS -> PARTICULARIDADES)
        renderizar_secoes_referencia_bw(
            doc=doc,
            ficha=ficha,
            nova_pagina_fn=_nova_pagina,
            y_inicial=y,
            x0=x0,
            x1=x1,
            y_max=y_max,
            page_atual=page,
            num_pag_inicial=num_pag,
        )

        return salvar_pdf_somente_leitura(doc, pymupdf)
    finally:
        doc.close()
