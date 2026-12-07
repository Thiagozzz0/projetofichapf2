"""Exportador da ficha de personagem Dungeons & Dragons 3.5 em `.docx` (OOXML ECMA-376)."""

from __future__ import annotations

import base64
import hashlib
import io
import os
import re
import zipfile
from typing import Any
from xml.sax.saxutils import escape

from motor.motor_dnd35.atributos import ORDEM_ATRIBUTOS
from motor.motor_dnd35.exportacao.comum import (
    NOMES_ATRIBUTOS_COMPLETOS,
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
    obter_falha_arcana_efetiva,
)

_RE_XML_INVALIDO = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _limpar_xml(texto: Any) -> str:
    bruto = "" if texto is None else str(texto)
    return escape(_RE_XML_INVALIDO.sub("", bruto))


_CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
</Types>
"""

_ROOT_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
"""

_DOC_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>
</Relationships>
"""


def _gerar_settings_somente_leitura_xml() -> str:
    salt = os.urandom(16)
    hash_b64 = base64.b64encode(hashlib.sha1(salt + b"dnd35-ficha-trava").digest()).decode("ascii")
    salt_b64 = base64.b64encode(salt).decode("ascii")
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:documentProtection w:edit="readOnly" w:enforcement="1" '
        f'w:cryptProviderType="rsaFull" w:cryptAlgorithmClass="hash" '
        f'w:cryptAlgorithmType="typeAny" w:cryptAlgorithmSid="4" '
        f'w:cryptSpinCount="100000" w:hash="{hash_b64}" w:salt="{salt_b64}"/>'
        "</w:settings>"
    )


_STYLES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Georgia" w:hAnsi="Georgia" w:cs="Georgia"/>
        <w:sz w:val="20"/>
        <w:szCs w:val="20"/>
        <w:color w:val="231912"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:spacing w:after="60" w:line="260" w:lineRule="auto"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>
</w:styles>
"""


def _p(texto: str, negrito: bool = False, cor: str = "231912", tam: int = 20, space_after: int = 60) -> str:
    rpr = (
        f"<w:rPr><w:color w:val=\"{cor}\"/><w:sz w:val=\"{tam}\"/><w:szCs w:val=\"{tam}\"/>"
        + ("<w:b/>" if negrito else "")
        + "</w:rPr>"
    )
    return (
        f"<w:p><w:pPr><w:spacing w:after=\"{space_after}\" w:line=\"250\" w:lineRule=\"auto\"/></w:pPr>"
        f"<w:r>{rpr}<w:t xml:space=\"preserve\">{_limpar_xml(texto)}</w:t></w:r></w:p>"
    )


def _titulo_secao(texto: str) -> str:
    return (
        "<w:p><w:pPr>"
        "<w:pBdr><w:bottom w:val=\"single\" w:sz=\"12\" w:space=\"4\" w:color=\"A5792E\"/></w:pBdr>"
        "<w:spacing w:before=\"160\" w:after=\"80\"/>"
        "</w:pPr>"
        f"<w:r><w:rPr><w:b/><w:color w:val=\"7A1C17\"/><w:sz w:val=\"24\"/><w:szCs w:val=\"24\"/></w:rPr>"
        f"<w:t>{_limpar_xml(texto)}</w:t></w:r></w:p>"
    )


def _tabela(cabecalhos: list[str], linhas: list[list[str]], widths: list[int] | None = None) -> str:
    def _celula(txt: str, header: bool = False, width: int | None = None) -> str:
        shd = '<w:shd w:val="clear" w:color="auto" w:fill="7A1C17"/>' if header else '<w:shd w:val="clear" w:color="auto" w:fill="FCF7EB"/>'
        w_xml = f'<w:tcW w:w="{width}" w:type="dxa"/>' if width else '<w:tcW w:w="0" w:type="auto"/>'
        cor = "FDF7EB" if header else "231912"
        b = "<w:b/>" if header else ""
        return (
            f"<w:tc><w:tcPr>{w_xml}{shd}"
            "<w:tcMar><w:top w:w=\"60\" w:type=\"dxa\"/><w:bottom w:w=\"60\" w:type=\"dxa\"/>"
            "<w:left w:w=\"90\" w:type=\"dxa\"/><w:right w:w=\"90\" w:type=\"dxa\"/></w:tcMar>"
            "</w:tcPr>"
            f"<w:p><w:pPr><w:spacing w:after=\"20\"/></w:pPr>"
            f"<w:r><w:rPr>{b}<w:color w:val=\"{cor}\"/><w:sz w:val=\"18\"/><w:szCs w:val=\"18\"/></w:rPr>"
            f"<w:t xml:space=\"preserve\">{_limpar_xml(txt)}</w:t></w:r></w:p></w:tc>"
        )

    rows_xml: list[str] = []
    rows_xml.append(
        "<w:tr>"
        + "".join(_celula(h, header=True, width=(widths[i] if widths else None)) for i, h in enumerate(cabecalhos))
        + "</w:tr>"
    )
    for row in linhas:
        rows_xml.append(
            "<w:tr>"
            + "".join(_celula(c, header=False, width=(widths[i] if widths else None)) for i, c in enumerate(row))
            + "</w:tr>"
        )

    return (
        "<w:tbl><w:tblPr>"
        "<w:tblW w:w=\"9600\" w:type=\"dxa\"/>"
        "<w:tblBorders>"
        "<w:top w:val=\"single\" w:sz=\"6\" w:space=\"0\" w:color=\"C5AE86\"/>"
        "<w:bottom w:val=\"single\" w:sz=\"6\" w:space=\"0\" w:color=\"C5AE86\"/>"
        "<w:left w:val=\"single\" w:sz=\"6\" w:space=\"0\" w:color=\"C5AE86\"/>"
        "<w:right w:val=\"single\" w:sz=\"6\" w:space=\"0\" w:color=\"C5AE86\"/>"
        "<w:insideH w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"DFD0B2\"/>"
        "<w:insideV w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"DFD0B2\"/>"
        "</w:tblBorders>"
        "</w:tblPr>"
        + "".join(rows_xml)
        + "</w:tbl>"
    )


def exportar_ficha_dnd35_docx(ficha: dict[str, Any]) -> bytes:
    """Gera o arquivo `.docx` (OOXML) protegido contra edição para a ficha D&D 3.5."""
    cab = ficha["cabecalho"]
    attrs = ficha["atributos"]["atributos"]
    cls = ficha["classe"]
    comb = ficha["combate"]
    eq = comb["equipamento_carga"]
    carga = eq["carga"]
    limites = carga["limites"]
    ca = extrair_parcelas_ca(ficha)
    pericias_bloco = ficha["pericias"]
    mag = formatar_magias_resumo(ficha)

    partes: list[str] = []
    partes.append(_p("DUNGEONS & DRAGONS 3.5 — FICHA DE PERSONAGEM", negrito=True, cor="7A1C17", tam=30, space_after=40))
    regra_pv_txt = formatar_regra_pv(ficha).removeprefix("PV:").strip()
    sub_hdr = f"Método de Atributos: {formatar_metodo_atributos(cab)}"
    if regra_pv_txt:
        sub_hdr += f" | Regra de PV: {regra_pv_txt}"
    partes.append(_p(sub_hdr, negrito=True, cor="A5792E", tam=18, space_after=100))

    partes.append(
        _tabela(
            ["Personagem", "Raça / Classe", "Tendência / Deus", "Jogador"],
            [
                [
                    cab["nome"],
                    f"{cab['raca_nome']} ({cab['tamanho'].capitalize()}) — {cab['classe_nome']} Nv. {cab['nivel']}",
                    f"{cab['tendencia']} | {cab.get('deus') or '—'}",
                    cab.get("jogador") or "—",
                ]
            ],
            widths=[2400, 3200, 2200, 1800],
        )
    )

    partes.append(_titulo_secao("ATRIBUTOS"))
    partes.append(
        _tabela(
            ["Sigla", "Atributo", "Valor", "Modificador"],
            [
                [
                    NOMES_ATRIBUTOS_COMPLETOS[k][0],
                    NOMES_ATRIBUTOS_COMPLETOS[k][1],
                    str(attrs[k]["total"]),
                    fmt_mod(attrs[k]["modificador"]),
                ]
                for k in ORDEM_ATRIBUTOS
            ],
            widths=[1400, 3600, 2300, 2300],
        )
    )

    partes.append(_titulo_secao("COMBATE & TESTES DE RESISTÊNCIA"))
    res_map = cls["resistencias"]
    pv_bloco = cls["pv"]
    por_niv = pv_bloco.get("por_nivel") or []
    pv_celula = f"{pv_bloco['total']} (d{pv_bloco['dado_vida_lados']})"
    partes.append(
        _tabela(
            ["PV Total", "CA Normal / Toque / Surpreso", "Iniciativa / BBA / Agarrar", "Deslocamento & Ouro"],
            [
                [
                    pv_celula,
                    f"{ca['normal']} / {ca['toque']} / {ca['surpreso']}",
                    f"{fmt_mod(comb['iniciativa']['total'])} / {fmt_mod(cls['bba'])} / {fmt_mod(comb['agarrar']['total'])}",
                    f"{fmt_movimento(eq['deslocamento']['deslocamento_efetivo_m'])} | {cls['ouro_inicial']['total_po']:g} PO",
                ]
            ],
            widths=[1900, 2700, 2600, 2400],
        )
    )
    if int(cab.get("nivel") or 1) > 1 and por_niv:
        det_pv = ", ".join(f"Nv {x['nivel']}: {x['pv']}" for x in por_niv)
        partes.append(_p(f"Progressão de PV ({regra_pv_txt or 'Padrão'}): {det_pv}", tam=18, cor="5F4E40", space_after=40))
    partes.append(_p("", space_after=40))
    partes.append(
        _tabela(
            ["Teste de Resistência", "Total", "Base", "Mod. Atributo", "Outros"],
            [
                [
                    rotulo,
                    fmt_mod(res_map[chave]["total"]),
                    fmt_mod(res_map[chave]["base_classe"]),
                    fmt_mod(res_map[chave]["mod_atributo"]),
                    fmt_mod(
                        int(res_map[chave]["total"])
                        - int(res_map[chave]["base_classe"])
                        - int(res_map[chave]["mod_atributo"])
                    ),
                ]
                for chave, rotulo in (("fortitude", "Fortitude (CON)"), ("reflexos", "Reflexos (DES)"), ("vontade", "Vontade (SAB)"))
            ],
            widths=[3200, 1600, 1600, 1600, 1600],
        )
    )
    conds_tr = coletar_condicionais_resistencias(ficha)
    if conds_tr:
        partes.append(_p(f"Modificadores condicionais em TR: {'; '.join(conds_tr)}", tam=18, cor="5F4E40"))

    if comb.get("ataques"):
        partes.append(_titulo_secao("ATAQUES"))
        partes.append(
            _tabela(
                ["Arma", "Ataque", "Dano", "Decisivo", "Alcance / Tipo"],
                [
                    [
                        a["nome"],
                        (
                            f"{fmt_mod(a['bonus_ataque'])} (Arrem.: {fmt_mod(a['bonus_ataque_arremesso'])})"
                            if a.get("bonus_ataque_arremesso") is not None
                            else fmt_mod(a["bonus_ataque"])
                        ),
                        a["dano_texto"],
                        a["decisivo"],
                        f"{('C.a.C. / ' + str(a['incremento_distancia_m']) + ' m') if (a.get('bonus_ataque_arremesso') is not None and a.get('incremento_distancia_m')) else ((str(a['incremento_distancia_m']) + ' m') if a.get('incremento_distancia_m') else 'Corpo a corpo')} | {', '.join(a.get('tipos_dano') or [])}",
                    ]
                    for a in comb["ataques"]
                ],
                widths=[2500, 1200, 1500, 1400, 3000],
            )
        )

    partes.append(_titulo_secao("EQUIPAMENTO & CAPACIDADE DE CARGA"))
    arm_nome = eq["armadura"]["nome"] if eq.get("armadura") else "Nenhuma"
    esc_nome = eq["escudo"]["nome"] if eq.get("escudo") else "Nenhum"
    falha_efetiva, falha_nota = obter_falha_arcana_efetiva(ficha)
    falha_txt = f"{falha_efetiva}% ({falha_nota})" if falha_nota else f"{falha_efetiva}%"
    partes.append(
        _p(
            f"Armadura: {arm_nome} | Escudo: {esc_nome} | Penalidade efetiva: {eq['penalidade_armadura_efetiva']} | "
            f"Falha arcana: {falha_txt} | Carga: {fmt_peso(carga['peso_total_kg'])} ({carga['categoria'].capitalize()}) "
            f"[Leve {fmt_peso(limites['leve_max_kg'])}, Média {fmt_peso(limites['media_max_kg'])}, Pesada {fmt_peso(limites['pesada_max_kg'])}]"
        )
    )

    partes.append(
        _titulo_secao(
            f"PERÍCIAS (Pontos Totais: {pericias_bloco['validacao'].get('pontos_disponiveis', cls['pontos_pericia']['total'])} | Gastos: {pericias_bloco['validacao']['pontos_gastos']})"
        )
    )
    todas_per = list((pericias_bloco.get("pericias") or {}).values())
    linhas_per = []
    for p in sorted(todas_per, key=lambda x: str(x["nome"])):
        if float(p.get("graduacao") or 0) <= 0 and not p.get("de_classe"):
            continue
        atr_chave = p.get("atributo_chave")
        if not atr_chave or atr_chave not in attrs:
            qtd_idiomas = int(p.get("graduacao_efetiva") or p.get("graduacao") or 0)
            linhas_per.append(
                [
                    f"{p['nome']} ({'Classe' if p.get('de_classe') else 'Cruzada'})",
                    f"{qtd_idiomas} idioma(s)" if qtd_idiomas > 0 else "—",
                    "—",
                    fmt_graduacao(p["graduacao"]),
                ]
            )
            continue
        tot_str = fmt_mod(p["total"]) if p.get("total") is not None else "N/T"
        sigla_atr = NOMES_ATRIBUTOS_COMPLETOS[atr_chave][0]
        mod_atr = int(attrs[atr_chave]["modificador"])
        linhas_per.append(
            [
                f"{p['nome']} ({'Classe' if p.get('de_classe') else 'Cruzada'})",
                tot_str,
                f"{sigla_atr} ({fmt_mod(mod_atr)})",
                fmt_graduacao(p["graduacao"]),
            ]
        )
    partes.append(_tabela(["Perícia", "Total", "Atributo", "Graduações"], linhas_per, widths=[4200, 1600, 2000, 1800]))

    partes.append(_titulo_secao("TALENTOS"))
    for t in coletar_talentos_detalhados(ficha):
        desc_t = f": {t['resumo']}" if t.get("resumo") else ""
        partes.append(_p(f"• {t['nome']}{desc_t}", tam=19))

    partes.append(_titulo_secao("TRAÇOS RACIAIS & HABILIDADES DE CLASSE"))
    partes.append(_p(f"Idiomas: {', '.join(coletar_idiomas(ficha))}", negrito=True, tam=19))
    for tr in coletar_tracos_raciais(ficha):
        partes.append(_p(f"• [Raça] {tr['nome']}: {tr['descricao']}", tam=19))
    for hab in coletar_habilidades_classe(ficha):
        tipo_tag = f" ({hab['tipo']})" if hab.get("tipo") else ""
        niv_aq = int(hab.get("nivel_aquisicao") or 1)
        niv_tag = f" (Nv. {niv_aq})" if niv_aq > 1 else ""
        partes.append(_p(f"• [Classe] {hab['nome']}{niv_tag}{tipo_tag}: {hab['descricao']}", tam=19))

    if mag["conjura"]:
        partes.append(_titulo_secao("MAGIAS"))
        sigla_conj = NOMES_ATRIBUTOS_COMPLETOS.get(mag["atributo_chave"], ("ATR", ""))[0]
        partes.append(
            _p(
                f"Tipo: {mag['tipo'].capitalize()} ({mag['estilo']}) | Atributo-Chave: {sigla_conj} {mag['valor_atributo']} ({fmt_mod(mag['mod_atributo'])}) | Falha Arcana: {mag['falha_arcana_pct']}%"
            )
        )
        if mag["dominios"]:
            dom_str = ", ".join(d["nome"] for d in mag["dominios"])
            partes.append(_p(f"Domínios: {dom_str}", negrito=True))
        dom_prep = mag.get("magias_dominio_preparadas") or {}
        linhas_mag = []
        for c in mag["circulos"]:
            if c["bloqueado"]:
                linhas_mag.append([f"{c['circulo']}º", "Bloqueado", "—", f"Requer atributo >= {c['atributo_minimo']}"])
            elif c.get("sem_espacos_bonus"):
                lista_exibir = c["conhecidas"]
                nomes_m = ", ".join(m["nome"] for m in lista_exibir) or "Requer bônus de atributo"
                linhas_mag.append([f"{c['circulo']}º", "0 (bônus)", str(c["cd"]), nomes_m])
            else:
                lista_exibir = c["preparadas"] or (c["conhecidas"] if mag["estilo"] != "preparada_divina" else [])
                nomes_m = ", ".join(m["nome"] for m in lista_exibir) or "Lista completa da classe"
                mag_dom = dom_prep.get(str(c["circulo"]))
                if mag_dom:
                    nomes_m = f"{nomes_m} [Domínio: {mag_dom['nome']}]"
                linhas_mag.append([f"{c['circulo']}º", str(c["espacos_total"]), str(c["cd"]), nomes_m])
        partes.append(_tabela(["Círculo", "Espaços/Dia", "CD", "Magias"], linhas_mag, widths=[1200, 1600, 1200, 5600]))

    avisos = ficha.get("avisos") or []
    if avisos:
        partes.append(_titulo_secao("AVISOS DE REGRAS"))
        for av in avisos:
            cor_av = "7A1C17" if av.get("nivel") == "critico" else "231912"
            negrito_av = av.get("nivel") == "critico"
            partes.append(_p(f"• {av.get('mensagem')}", negrito=negrito_av, cor=cor_av, tam=19))

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body>"
        + "".join(partes)
        + "<w:sectPr>"
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="720" w:right="720" w:bottom="720" w:left="720" w:header="450" w:footer="450" w:gutter="0"/>'
        "</w:sectPr>"
        "</w:body></w:document>"
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", _CONTENT_TYPES_XML)
        zf.writestr("_rels/.rels", _ROOT_RELS_XML)
        zf.writestr("word/_rels/document.xml.rels", _DOC_RELS_XML)
        zf.writestr("word/styles.xml", _STYLES_XML)
        zf.writestr("word/settings.xml", _gerar_settings_somente_leitura_xml())
        zf.writestr("word/document.xml", document_xml)
    return buf.getvalue()
