"""Exportador de ficha oficial de Dungeons & Dragons 3.5 em PDF vetorial preenchido."""

from __future__ import annotations

from typing import Any

import pymupdf

from motor.motor_dnd35.dados import TEMPLATE_PDF_DND35, carregar_estrutura_ficha
from motor.motor_dnd35.exportacao.comum import (
    coletar_condicionais_resistencias,
    coletar_habilidades_classe,
    coletar_idiomas,
    coletar_talentos_detalhados,
    coletar_tracos_raciais,
    extrair_parcelas_ca,
    fmt_graduacao,
    fmt_mod,
    fmt_movimento,
    fmt_peso,
    formatar_magias_resumo,
    formatar_metodo_atributos,
    formatar_regra_pv,
    salvar_pdf_somente_leitura,
)

_COR_TINTA = (0.08, 0.11, 0.17)
_COR_SUBTITULO = (0.35, 0.14, 0.12)

_ABREV_TIPOS_DANO = {
    "perfurante": "Perf.",
    "cortante": "Cort.",
    "concussao": "Conc.",
    "concussão": "Conc.",
    "contusao": "Conc.",
    "contusão": "Conc.",
}


def _formatar_tipos_dano_pdf(tipos: list[str] | tuple[str, ...] | None) -> str:
    """Formata tipos de dano de arma sem truncamento abrupto na caixa estreita do PDF."""
    lista = [str(t).strip() for t in (tipos or ()) if str(t).strip()]
    if not lista:
        return ""
    if len(lista) == 1:
        return lista[0]
    return "/".join(_ABREV_TIPOS_DANO.get(t.lower(), t[:4].capitalize() + ".") for t in lista)


def _escrever_caixa(
    page: pymupdf.Page,
    rect_coords: list[float],
    texto: str,
    fontsize: float = 8.5,
    min_fontsize: float = 3.5,
    fontname: str = "helv",
    align: int = pymupdf.TEXT_ALIGN_LEFT,
    color: tuple[float, float, float] = _COR_TINTA,
) -> None:
    """Insere texto dentro de `rect_coords`, reduzindo a fonte e, se necessário, truncando sem descartar."""
    if not texto:
        return
    rect = pymupdf.Rect(rect_coords)

    scratch_doc = pymupdf.open()
    texto_final = texto
    try:
        scratch_page = scratch_doc.new_page(width=page.rect.width, height=page.rect.height)
        tam = fontsize
        escolhido = min_fontsize
        coube = False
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
                coube = True
                break
            tam = round(tam - 0.5, 2)

        if not coube:
            escolhido = min_fontsize
            while len(texto_final) > 4:
                candidato = texto_final[:-1].rstrip() + "..."
                if (
                    scratch_page.insert_textbox(
                        rect,
                        candidato,
                        fontsize=escolhido,
                        fontname=fontname,
                        align=align,
                        color=color,
                    )
                    >= 0
                ):
                    texto_final = candidato
                    break
                texto_final = texto_final[:-1]
    finally:
        scratch_doc.close()

    page.insert_textbox(
        rect,
        texto_final,
        fontsize=escolhido,
        fontname=fontname,
        align=align,
        color=color,
    )


def _marcar_checkbox(page: pymupdf.Page, rect_coords: list[float]) -> None:
    r = pymupdf.Rect(rect_coords)
    cx = (r.x0 + r.x1) / 2.0
    cy = (r.y0 + r.y1) / 2.0
    dx = max(1.3, r.width * 0.28)
    dy = max(1.3, r.height * 0.28)
    pontos = [
        pymupdf.Point(cx, cy - dy),
        pymupdf.Point(cx + dx, cy),
        pymupdf.Point(cx, cy + dy),
        pymupdf.Point(cx - dx, cy),
    ]
    page.draw_polyline(pontos, color=_COR_TINTA, fill=_COR_TINTA, closePath=True, width=0.5)


def _mapa_campos(campos: list[dict[str, Any]]) -> dict[str, list[float]]:
    return {str(c["id"]): c["rect"] for c in campos}


def _preencher_pagina_1(page: pymupdf.Page, bloco_p1: dict[str, Any], ficha: dict[str, Any]) -> None:
    cab = ficha["cabecalho"]
    attrs = ficha["atributos"]["atributos"]
    cls = ficha["classe"]
    comb = ficha["combate"]
    eq = comb["equipamento_carga"]
    ca = extrair_parcelas_ca(ficha)

    # Estampa discreta do método de atributos (e regra de PV acima do nível 1) no topo da ficha oficial
    estampa_topo = f"Método de Atributos: {formatar_metodo_atributos(cab)}"
    regra_pv_txt = formatar_regra_pv(ficha)
    if (int(cab.get("nivel") or 1) > 1 or cab.get("regra_pv") != "dado_cheio") and regra_pv_txt:
        estampa_topo += f" | {regra_pv_txt}"
    _escrever_caixa(
        page,
        [41.0, 20.0, 460.0, 31.0],
        estampa_topo,
        fontsize=7.0,
        fontname="helv",
        color=_COR_SUBTITULO,
    )

    # Cabeçalho
    cab_rects = _mapa_campos(bloco_p1["cabecalho"]["campos"])
    valores_cab = {
        "nome_personagem": cab["nome"],
        "jogador": cab.get("jogador") or "",
        "classe_e_nivel": f"{cab['classe_nome']} {cab['nivel']}",
        "raca": cab["raca_nome"],
        "tendencia": cab["tendencia"],
        "deus": cab.get("deus") or "",
        "tamanho": cab["tamanho"].capitalize(),
        "idade": str(cab.get("idade") or ""),
        "sexo": cab.get("sexo") or "",
        "altura": cab.get("altura") or "",
        "peso": cab.get("peso") or "",
        "olhos": cab.get("olhos") or "",
        "cabelo": cab.get("cabelo") or "",
        "pele": cab.get("pele") or "",
    }
    for cid, texto in valores_cab.items():
        if cid in cab_rects and texto:
            _escrever_caixa(page, cab_rects[cid], texto, fontsize=8.5)

    # Atributos
    for item in bloco_p1["atributos"]["lista"]:
        aid = str(item["id"])
        dado = attrs[aid]
        campos = item["campos"]
        _escrever_caixa(
            page,
            campos["valor"],
            str(dado["total"]),
            fontsize=9.5,
            align=pymupdf.TEXT_ALIGN_CENTER,
        )
        _escrever_caixa(
            page,
            campos["modificador"],
            fmt_mod(dado["modificador"]),
            fontsize=9.5,
            align=pymupdf.TEXT_ALIGN_CENTER,
        )

    # Saúde e Movimento
    saude_rects = _mapa_campos(bloco_p1["saude_e_movimento"]["campos"])
    _escrever_caixa(
        page,
        saude_rects["pv_total"],
        str(cls["pv"]["total"]),
        fontsize=9.5,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )
    _escrever_caixa(
        page,
        saude_rects["deslocamento"],
        fmt_movimento(eq["deslocamento"]["deslocamento_efetivo_m"]),
        fontsize=8.5,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )

    # Classe de Armadura
    ca_rects = _mapa_campos(bloco_p1["classe_de_armadura"]["campos"])
    mapa_ca = {
        "ca_total": str(ca["normal"]),
        "bonus_armadura": str(ca["armadura"]),
        "bonus_escudo": str(ca["escudo"]),
        "mod_destreza": str(ca["destreza"]),
        "mod_tamanho": str(ca["tamanho"]),
        "armadura_natural": str(ca["armadura_natural"]),
        "mod_deflexao": str(ca["deflexao"]),
        "outros_mod": str(ca["outros"]),
        "ca_toque": str(ca["toque"]),
        "ca_surpresa": str(ca["surpreso"]),
    }
    for cid, texto in mapa_ca.items():
        if cid in ca_rects:
            _escrever_caixa(page, ca_rects[cid], texto, fontsize=9.0, align=pymupdf.TEXT_ALIGN_CENTER)

    # Iniciativa
    ini_rects = _mapa_campos(bloco_p1["iniciativa"]["campos"])
    ini_tot = int(comb["iniciativa"]["total"])
    ini_des = int(attrs["destreza"]["modificador"])
    ini_out = ini_tot - ini_des
    _escrever_caixa(page, ini_rects["iniciativa_total"], fmt_mod(ini_tot), fontsize=9.5, align=pymupdf.TEXT_ALIGN_CENTER)
    _escrever_caixa(page, ini_rects["iniciativa_mod_destreza"], fmt_mod(ini_des), fontsize=9.0, align=pymupdf.TEXT_ALIGN_CENTER)
    _escrever_caixa(page, ini_rects["iniciativa_outros"], fmt_mod(ini_out), fontsize=9.0, align=pymupdf.TEXT_ALIGN_CENTER)

    # Testes de Resistência
    res_map = cls["resistencias"]
    for item in bloco_p1["testes_de_resistencia"]["lista"]:
        rid = str(item["id"])
        r = res_map[rid]
        outros = int(r["total"]) - int(r["base_classe"]) - int(r["mod_atributo"])
        campos = item["campos"]
        _escrever_caixa(page, campos["total"], fmt_mod(r["total"]), fontsize=9.0, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, campos["base"], str(r["base_classe"]), fontsize=9.0, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, campos["mod_habilidade"], fmt_mod(r["mod_atributo"]), fontsize=9.0, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, campos["outros"], fmt_mod(outros), fontsize=9.0, align=pymupdf.TEXT_ALIGN_CENTER)

    conds_tr = coletar_condicionais_resistencias(ficha)
    if conds_tr and "mod_condicionais" in bloco_p1["testes_de_resistencia"]:
        r_cond = bloco_p1["testes_de_resistencia"]["mod_condicionais"]["rect"]
        _escrever_caixa(
            page,
            [r_cond[0], r_cond[1] + 9.0, r_cond[2], r_cond[3]],
            "; ".join(conds_tr),
            fontsize=6.5,
        )

    # Combate base (BBA e Agarrar)
    cb_rects = _mapa_campos(bloco_p1["combate_base"]["campos"])
    _escrever_caixa(page, cb_rects["bba"], fmt_mod(cls["bba"]), fontsize=9.5, align=pymupdf.TEXT_ALIGN_CENTER)
    agarrar_rects = bloco_p1["combate_base"]["agarrar"]
    ag_tot = int(comb["agarrar"]["total"])
    mod_for = int(attrs["forca"]["modificador"])
    mod_tam_ag = -4 if str(cab.get("tamanho") or "").strip().lower() == "pequeno" else 0
    ag_out = ag_tot - int(cls["bba"]) - mod_for - mod_tam_ag
    _escrever_caixa(page, agarrar_rects["total"], fmt_mod(ag_tot), fontsize=9.0, align=pymupdf.TEXT_ALIGN_CENTER)
    _escrever_caixa(page, agarrar_rects["bba"], fmt_mod(cls["bba"]), fontsize=9.0, align=pymupdf.TEXT_ALIGN_CENTER)
    _escrever_caixa(page, agarrar_rects["mod_forca"], fmt_mod(mod_for), fontsize=9.0, align=pymupdf.TEXT_ALIGN_CENTER)
    _escrever_caixa(page, agarrar_rects["mod_tamanho"], fmt_mod(mod_tam_ag), fontsize=9.0, align=pymupdf.TEXT_ALIGN_CENTER)
    _escrever_caixa(page, agarrar_rects["outros"], fmt_mod(ag_out), fontsize=9.0, align=pymupdf.TEXT_ALIGN_CENTER)

    # Ataques (até 6 blocos)
    blocos_atq = bloco_p1["ataques"]["blocos"]
    for idx, atq in enumerate(comb.get("ataques") or []):
        if idx >= len(blocos_atq):
            break
        b = blocos_atq[idx]
        _escrever_caixa(page, b["arma"], atq["nome"], fontsize=8.0)
        _escrever_caixa(page, b["bonus_ataque"], fmt_mod(atq["bonus_ataque"]), fontsize=8.5, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, b["dano"], atq["dano_texto"], fontsize=8.0, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, b["sucesso_decisivo"], atq["decisivo"], fontsize=7.5, align=pymupdf.TEXT_ALIGN_CENTER)
        atq_arr = atq.get("bonus_ataque_arremesso")
        if atq_arr is not None and atq.get("incremento_distancia_m"):
            alc = f"C.a.C. / {atq['incremento_distancia_m']} m"
        elif atq.get("incremento_distancia_m"):
            alc = f"{atq['incremento_distancia_m']} m"
        else:
            alc = "C.a.C."
        _escrever_caixa(page, b["alcance"], alc, fontsize=7.0, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(
            page,
            b["tipo"],
            _formatar_tipos_dano_pdf(atq.get("tipos_dano")),
            fontsize=7.0,
            align=pymupdf.TEXT_ALIGN_CENTER,
        )

        notas_atq: list[str] = []
        if atq_arr is not None:
            notas_atq.append(f"Arremesso: {fmt_mod(atq_arr)}")
        for c in (atq.get("calculo_ataque") or {}).get("condicionais") or []:
            cond = str(c.get("condicao") or "").strip()
            if cond and cond != "quando arremessada":
                notas_atq.append(f"{fmt_mod(c['valor'])} {cond}")
        if notas_atq and "notas" in b:
            _escrever_caixa(page, b["notas"], " | ".join(notas_atq), fontsize=6.5)

    # Perícias — Graduação Máxima (Classe / Outra Classe) + linhas
    niv_pj = int(cab.get("nivel") or 1)
    bloco_per = bloco_p1["pericias"]
    if "graduacao_maxima_classe" in bloco_per:
        _escrever_caixa(
            page,
            bloco_per["graduacao_maxima_classe"],
            fmt_graduacao(niv_pj + 3),
            fontsize=7.0,
            align=pymupdf.TEXT_ALIGN_CENTER,
        )
    if "graduacao_maxima_cruzada" in bloco_per:
        _escrever_caixa(
            page,
            bloco_per["graduacao_maxima_cruzada"],
            fmt_graduacao((niv_pj + 3) / 2),
            fontsize=7.0,
            align=pymupdf.TEXT_ALIGN_CENTER,
        )

    per_map = ficha["pericias"]["pericias"]
    conhecimentos = [
        p
        for pid, p in per_map.items()
        if pid.startswith("conhecimento_")
    ]
    conhecimentos.sort(key=lambda p: (-(float(p.get("graduacao") or 0)), 0 if p.get("de_classe") else 1, str(p["nome"])))
    idx_conh = 0
    pericias_multiplas_preenchidas: set[str] = set()

    for linha in bloco_p1["pericias"]["linhas"]:
        pid_ficha = linha.get("pericia_id")
        if not pid_ficha:
            continue

        dado_per = None
        subtipo_txt = ""
        if pid_ficha == "conhecimento":
            if idx_conh < len(conhecimentos):
                dado_per = conhecimentos[idx_conh]
                idx_conh += 1
                nome_p = str(dado_per["nome"])
                if "(" in nome_p and ")" in nome_p:
                    subtipo_txt = nome_p[nome_p.find("(") + 1 : nome_p.rfind(")")]
        elif pid_ficha in {"atuacao", "oficios", "profissao"}:
            if pid_ficha in pericias_multiplas_preenchidas:
                continue
            pericias_multiplas_preenchidas.add(pid_ficha)
            dado_per = per_map.get(pid_ficha)
        elif pid_ficha in per_map:
            dado_per = per_map[pid_ficha]

        if not dado_per:
            continue

        if dado_per.get("de_classe"):
            _marcar_checkbox(page, linha["rect_classe_checkbox"])

        if subtipo_txt:
            r_nome = linha["rect_nome"]
            _escrever_caixa(
                page,
                [r_nome[0] + 52.5, r_nome[1] + 2.5, r_nome[2] - 2.0, r_nome[3] + 1.5],
                subtipo_txt,
                fontsize=6.0,
            )

        atr_chave = dado_per.get("atributo_chave")
        grad = float(dado_per.get("graduacao") or 0.0)
        if not atr_chave or atr_chave not in attrs:
            _escrever_caixa(page, linha["rect_total"], "-", fontsize=7.5, align=pymupdf.TEXT_ALIGN_CENTER)
            _escrever_caixa(page, linha["rect_graduacao"], fmt_graduacao(grad) if grad > 0 else "0", fontsize=7.0, align=pymupdf.TEXT_ALIGN_CENTER)
            continue

        mod_atr = int(attrs[atr_chave]["modificador"])
        tot = dado_per.get("total")
        outros_val = (int(tot) - int(grad) - mod_atr) if tot is not None else 0

        tot_str = fmt_mod(tot) if tot is not None else "N/T"
        _escrever_caixa(page, linha["rect_total"], tot_str, fontsize=7.5, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, linha["rect_mod_habilidade"], fmt_mod(mod_atr), fontsize=7.0, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, linha["rect_graduacao"], fmt_graduacao(grad) if grad > 0 else "0", fontsize=7.0, align=pymupdf.TEXT_ALIGN_CENTER)
        if outros_val != 0:
            _escrever_caixa(page, linha["rect_outros"], fmt_mod(outros_val), fontsize=7.0, align=pymupdf.TEXT_ALIGN_CENTER)


def _preencher_pagina_2(page: pymupdf.Page, bloco_p2: dict[str, Any], ficha: dict[str, Any]) -> None:
    cab = ficha["cabecalho"]
    cls = ficha["classe"]
    comb = ficha["combate"]
    eq = comb["equipamento_carga"]
    carga = eq["carga"]
    limites = carga["limites"]

    # Equipamento de Proteção (aplica fator de tamanho ao peso individual de armadura/escudo)
    fator_peso = float(eq.get("fator_peso_tamanho") or 1.0)
    prot = bloco_p2["equipamento_protecao"]
    arm = eq.get("armadura")
    if arm:
        a_rects = prot["armadura"]
        _escrever_caixa(page, a_rects["nome"], arm["nome"], fontsize=8.0)
        _escrever_caixa(page, a_rects["tipo"], str(arm.get("categoria") or "").capitalize(), fontsize=7.5, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, a_rects["bonus_ca"], f"+{arm['bonus_ca']}", fontsize=8.0, align=pymupdf.TEXT_ALIGN_CENTER)
        des_max = arm.get("bonus_max_destreza")
        _escrever_caixa(page, a_rects["des_max"], str(des_max) if des_max is not None else "-", fontsize=8.0, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, a_rects["penalidade_armadura"], str(arm["penalidade_armadura"]), fontsize=8.0, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, a_rects["falha_magia_arcana"], f"{arm['falha_magia_arcana_pct']}%", fontsize=8.0, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, a_rects["deslocamento"], fmt_movimento(eq["deslocamento"]["deslocamento_efetivo_m"]), fontsize=7.5, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, a_rects["peso"], fmt_peso(float(arm["peso_kg"]) * fator_peso), fontsize=7.5, align=pymupdf.TEXT_ALIGN_CENTER)

    esc = eq.get("escudo")
    if esc:
        e_rects = prot["escudo"]
        _escrever_caixa(page, e_rects["nome"], esc["nome"], fontsize=8.0)
        _escrever_caixa(page, e_rects["bonus_ca"], f"+{esc['bonus_ca']}", fontsize=8.0, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, e_rects["peso"], fmt_peso(float(esc["peso_kg"]) * fator_peso), fontsize=7.5, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, e_rects["penalidade_armadura"], str(esc["penalidade_armadura"]), fontsize=8.0, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, e_rects["falha_magia_arcana"], f"{esc['falha_magia_arcana_pct']}%", fontsize=8.0, align=pymupdf.TEXT_ALIGN_CENTER)

    # Peso total carregado + Capacidade de carga
    _escrever_caixa(
        page,
        bloco_p2["outros_itens"]["peso_total_carregado"],
        fmt_peso(carga["peso_total_kg"]),
        fontsize=8.0,
        align=pymupdf.TEXT_ALIGN_CENTER,
    )
    carga_rects = _mapa_campos(bloco_p2["carga"]["campos"])
    mapa_carga = {
        "carga_leve": fmt_peso(limites["leve_max_kg"]),
        "carga_media": fmt_peso(limites["media_max_kg"]),
        "carga_pesada": fmt_peso(limites["pesada_max_kg"]),
        "erguer_sobre_cabeca": fmt_peso(limites["levantar_acima_cabeca_kg"]),
        "erguer_do_chao": fmt_peso(limites["erguer_do_chao_kg"]),
        "empurrar_ou_arrastar": fmt_peso(limites["empurrar_arrastar_kg"]),
    }
    for cid, txt in mapa_carga.items():
        if cid in carga_rects:
            _escrever_caixa(page, carga_rects[cid], txt, fontsize=7.5, align=pymupdf.TEXT_ALIGN_CENTER)

    # Dinheiro (PO inicial)
    din_rects = _mapa_campos(bloco_p2["dinheiro"]["campos"])
    if "po" in din_rects:
        _escrever_caixa(page, din_rects["po"], f"{cls['ouro_inicial']['total_po']:g} PO", fontsize=8.5)

    # Talentos
    tal_linhas = bloco_p2["talentos"]["linhas"]
    for idx, t in enumerate(coletar_talentos_detalhados(ficha)):
        if idx >= len(tal_linhas):
            break
        _escrever_caixa(page, tal_linhas[idx]["nome"], t["nome"], fontsize=7.5)
        if t.get("paginas_livro"):
            rp = tal_linhas[idx]["pagina"]
            rect_pg = [rp[0], rp[1] + 2.0, rp[2], rp[3] + 1.0] if idx == 0 else rp
            _escrever_caixa(page, rect_pg, str(t["paginas_livro"]), fontsize=7.0, align=pymupdf.TEXT_ALIGN_RIGHT)

    # Habilidades Especiais (Traços Raciais + Habilidades de Classe)
    hab_linhas = bloco_p2["habilidades_especiais"]["linhas"]
    itens_hab: list[str] = []
    for tr in coletar_tracos_raciais(ficha):
        itens_hab.append(f"[Raça] {tr['nome']}")
    for h in coletar_habilidades_classe(ficha):
        niv_aq = int(h.get("nivel_aquisicao") or 1)
        niv_tag = f" (Nv.{niv_aq})" if niv_aq > 1 else ""
        itens_hab.append(f"[Classe] {h['nome']}{niv_tag}")
    for idx, txt in enumerate(itens_hab):
        if idx >= len(hab_linhas):
            break
        _escrever_caixa(page, hab_linhas[idx]["nome"], txt, fontsize=7.0)

    # Idiomas
    idi_linhas = bloco_p2["idiomas"]["linhas"]
    idiomas = coletar_idiomas(ficha)
    for idx, idioma in enumerate(idiomas):
        if idx >= len(idi_linhas):
            break
        _escrever_caixa(page, idi_linhas[idx], idioma, fontsize=7.5)

    # Magias
    mag = formatar_magias_resumo(ficha)
    if mag["conjura"]:
        mag_bloco = bloco_p2["magias"]
        if mag["dominios"]:
            dom_txt = ", ".join(d["nome"] for d in mag["dominios"])
            _escrever_caixa(page, mag_bloco["dominios_especializacao"], f"Domínios: {dom_txt}", fontsize=7.0)
        _escrever_caixa(page, mag_bloco["mod_cd_tr"], fmt_mod(mag["mod_atributo"]), fontsize=8.5, align=pymupdf.TEXT_ALIGN_CENTER)
        _escrever_caixa(page, mag_bloco["chance_falha_arcana"], f"{mag['falha_arcana_pct']}%", fontsize=8.0, align=pymupdf.TEXT_ALIGN_CENTER)

        slots_por_circ = {int(s["circulo"]): s for s in mag_bloco["tabela_slots"]}
        linhas_circ = mag_bloco["linhas_por_circulo"]
        for c in mag["circulos"]:
            circ = int(c["circulo"])
            if circ in slots_por_circ and not c["bloqueado"]:
                slot_rects = slots_por_circ[circ]
                if slot_rects.get("magias_conhecidas") and mag["estilo"] != "preparada_divina":
                    _escrever_caixa(page, slot_rects["magias_conhecidas"], str(len(c["conhecidas"])), fontsize=8.0, align=pymupdf.TEXT_ALIGN_CENTER)
                if slot_rects.get("cd_trm") and c["cd"] is not None:
                    _escrever_caixa(page, slot_rects["cd_trm"], str(c["cd"]), fontsize=8.0, align=pymupdf.TEXT_ALIGN_CENTER)
                if slot_rects.get("magias_por_dia"):
                    base_bonus = 0 if c.get("sem_espacos_bonus") else (int(c["espacos_base"]) + int(c["espacos_bonus"]))
                    _escrever_caixa(page, slot_rects["magias_por_dia"], str(base_bonus), fontsize=8.0, align=pymupdf.TEXT_ALIGN_CENTER)
                if slot_rects.get("magias_adicionais") and c["espacos_dominio"]:
                    _escrever_caixa(page, slot_rects["magias_adicionais"], f"+{c['espacos_dominio']}", fontsize=8.0, align=pymupdf.TEXT_ALIGN_CENTER)

            rects_linhas = linhas_circ.get(str(circ)) or []
            lista_exibir = (
                []
                if c.get("sem_espacos_bonus") and mag["estilo"].startswith("preparada")
                else (c["preparadas"] or (c["conhecidas"] if mag["estilo"] != "preparada_divina" else []))
            )
            for idx, m in enumerate(lista_exibir):
                if idx >= len(rects_linhas):
                    break
                _escrever_caixa(page, rects_linhas[idx], m["nome"], fontsize=7.0)


def exportar_ficha_dnd35_pdf(ficha: dict[str, Any]) -> bytes:
    """Preenche o template PDF oficial de D&D 3.5 e grava com trava somente leitura AES-256."""
    if not TEMPLATE_PDF_DND35.exists():
        raise FileNotFoundError(f"Template PDF oficial não encontrado: {TEMPLATE_PDF_DND35}")

    estrutura = carregar_estrutura_ficha()
    paginas_est = estrutura["paginas"]
    doc = pymupdf.open(str(TEMPLATE_PDF_DND35))
    try:
        if len(doc) < 2:
            raise ValueError("Template PDF oficial de D&D 3.5 deve possuir ao menos 2 páginas.")
        _preencher_pagina_1(doc[0], paginas_est[0]["blocos"], ficha)
        _preencher_pagina_2(doc[1], paginas_est[1]["blocos"], ficha)
        return salvar_pdf_somente_leitura(doc, pymupdf)
    finally:
        doc.close()
