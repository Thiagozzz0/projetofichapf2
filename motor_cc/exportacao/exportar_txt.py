"""Exportador de ficha de Castles & Crusades em texto plano (.txt UTF-8)."""

from __future__ import annotations

from typing import Any
import textwrap

import pymupdf

from motor_cc.atributos import ORDEM_ATRIBUTOS
from motor_cc.exportacao.comum import (
    coletar_referencia_completa_cc,
    fmt_mod,
    fmt_movimento,
    salvar_pdf_somente_leitura,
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
        f"CA: {ca['total']}  (= 10 + Armadura {ca['armadura']} + Escudo {ca['escudo']} + "
        f"DES {fmt_mod(ca['mod_destreza'])} + Magia {ca['magia']} + Var {ca['var']})"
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
            for it in sec.get("itens", []):
                linhas.append(f"  * {it['titulo']}: {it['descricao']}")

    linhas.append(sep)
    return "\n".join(linhas) + "\n"


def exportar_ficha_cc_txt_pdf(ficha: dict[str, Any]) -> bytes:
    """Renderiza a ficha em texto limpo estruturado + Referência Completa em PDF A4 somente leitura."""
    cab = ficha["cabecalho"]
    txt = exportar_ficha_cc_txt(ficha)
    rep = {"—": "-", "–": "-", "•": "*", "“": '"', "”": '"', "‘": "'", "’": "'", "…": "..."}
    for k, v in rep.items():
        txt = txt.replace(k, v)

    doc = pymupdf.open()
    try:
        w, h = 595.0, 842.0  # A4
        m_x = 34.0
        largura = w - 2 * m_x
        y_max = h - 32.0
        fontsize = 8.2
        line_h = 11.2
        borda = (0.48, 0.12, 0.12)
        fundo = (0.95, 0.92, 0.85)
        tinta = (0.10, 0.12, 0.16)

        num_pag = 0
        page: pymupdf.Page | None = None
        y = 0.0

        def _nova_pagina() -> None:
            nonlocal page, y, num_pag
            num_pag += 1
            page = doc.new_page(width=w, height=h)
            topo_h = 54.0 if num_pag == 1 else 36.0
            page.draw_rect(pymupdf.Rect(m_x, 22.0, w - m_x, 22.0 + topo_h), color=borda, fill=fundo, width=1.0)
            if num_pag == 1:
                page.insert_textbox(
                    pymupdf.Rect(m_x + 8.0, 26.0, w - m_x - 8.0, 44.0),
                    f"CASTLES & CRUSADES - FICHA TEXTO SOMENTE LEITURA | {cab['nome']}",
                    fontsize=10.5,
                    fontname="hebo",
                    align=pymupdf.TEXT_ALIGN_CENTER,
                    color=borda,
                )
                page.insert_textbox(
                    pymupdf.Rect(m_x + 8.0, 44.0, w - m_x - 8.0, 72.0),
                    f"{cab['rotulo_metodo']} | {cab.get('rotulo_pv') or '-'} | Movimento: {fmt_movimento(cab['movimento_m'])}",
                    fontsize=8.2,
                    fontname="helv",
                    align=pymupdf.TEXT_ALIGN_CENTER,
                    color=tinta,
                )
                y = 86.0
            else:
                page.insert_textbox(
                    pymupdf.Rect(m_x + 8.0, 28.0, w - m_x - 8.0, 52.0),
                    f"{cab['nome']} ({cab['raca_nome']} {cab['classe_nome']} Nv. {cab['nivel']}) - Página {num_pag}",
                    fontsize=8.8,
                    fontname="hebo",
                    align=pymupdf.TEXT_ALIGN_CENTER,
                    color=borda,
                )
                y = 68.0

        _nova_pagina()

        for raw_ln in txt.splitlines():
            if not raw_ln.strip():
                y += 5.0
                continue
            if raw_ln.startswith("===") or raw_ln.startswith("---"):
                if raw_ln.startswith("--- "):
                    if y + line_h * 2 > y_max:
                        _nova_pagina()
                    y += 3.0
                    page.insert_text(
                        pymupdf.Point(m_x, y + fontsize * 0.85),
                        raw_ln.strip("- ").strip(),
                        fontsize=8.8,
                        fontname="hebo",
                        color=borda,
                    )
                    y += line_h + 2.0
                continue
            eh_secao = raw_ln.startswith("[ ") and raw_ln.endswith(" ]")
            font_usar = "hebo" if eh_secao else "helv"
            tam_usar = 9.0 if eh_secao else fontsize
            cor_usar = borda if eh_secao else tinta

            indent_espacos = len(raw_ln) - len(raw_ln.lstrip(" "))
            px = m_x + min(indent_espacos * 3.5, 24.0)
            disp_w = largura - (px - m_x)

            palavras = raw_ln.strip().split()
            if not palavras:
                continue
            font_obj = pymupdf.Font(font_usar)
            linhas_wrap: list[str] = []
            atual = palavras[0]
            for pal in palavras[1:]:
                cand = f"{atual} {pal}"
                if font_obj.text_length(cand, fontsize=tam_usar) <= (disp_w - 4.0):
                    atual = cand
                else:
                    linhas_wrap.append(atual)
                    atual = pal
            linhas_wrap.append(atual)

            if eh_secao:
                y += 4.0
            for idx_w, ln_w in enumerate(linhas_wrap):
                if y + line_h > y_max:
                    _nova_pagina()
                px_line = px if idx_w == 0 else min(px + 8.0, m_x + 28.0)
                page.insert_text(
                    pymupdf.Point(px_line, y + tam_usar * 0.85),
                    ln_w,
                    fontsize=tam_usar,
                    fontname=font_usar,
                    color=cor_usar,
                )
                y += line_h
            if eh_secao:
                page.draw_line(pymupdf.Point(m_x, y - 1.5), pymupdf.Point(w - m_x, y - 1.5), color=borda, width=0.5)
                y += 3.0

        return salvar_pdf_somente_leitura(doc, pymupdf)
    finally:
        doc.close()
