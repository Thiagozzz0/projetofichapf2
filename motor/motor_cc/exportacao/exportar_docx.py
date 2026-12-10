"""Exportador da ficha de personagem Castles & Crusades em `.docx` (OOXML ECMA-376)."""

from __future__ import annotations

import base64
import hashlib
import io
import os
import re
import zipfile
from typing import Any
from xml.sax.saxutils import escape

from motor.motor_cc.atributos import ORDEM_ATRIBUTOS
from motor.motor_cc.exportacao.comum import (
    coletar_referencia_completa_cc,
    fmt_mod,
    fmt_movimento,
    fmt_parcela_des_ca,
    formatar_nivel_cabecalho_cc,
    formatar_registro_pv,
    formatar_resumo_espaco_recipientes,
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
    hash_b64 = base64.b64encode(hashlib.sha1(salt + b"cc-ficha-trava").digest()).decode("ascii")
    salt_b64 = base64.b64encode(salt).decode("ascii")
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:documentProtection w:edit="readOnly" w:enforcement="1" '
        f'w:cryptProviderType="rsaFull" w:cryptAlgorithmClass="hash" '
        f'w:cryptAlgorithmType="typeAny" w:cryptAlgorithmSid="4" '
        f'w:cryptSpinCount="100000" w:hash="{hash_b64}" w:salt="{salt_b64}"/>'
        '</w:settings>'
    )

_STYLES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>
        <w:sz w:val="20"/>
        <w:szCs w:val="20"/>
        <w:color w:val="1F242B"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:spacing w:after="60" w:line="240" w:lineRule="auto"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
  </w:style>
  <w:style w:type="paragraph" w:styleId="TituloPrincipal">
    <w:name w:val="TituloPrincipal"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:before="0" w:after="40"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="32"/><w:color w:val="1C3D5A"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="SubtituloFicha">
    <w:name w:val="SubtituloFicha"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:before="0" w:after="100"/></w:pPr>
    <w:rPr><w:i/><w:sz w:val="20"/><w:color w:val="4B5563"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="SecaoTitulo">
    <w:name w:val="SecaoTitulo"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:keepNext/>
      <w:spacing w:before="180" w:after="60"/>
      <w:pBdr><w:bottom w:val="single" w:sz="10" w:space="3" w:color="1C3D5A"/></w:pBdr>
    </w:pPr>
    <w:rPr><w:b/><w:sz w:val="24"/><w:color w:val="1C3D5A"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="SubsecaoTitulo">
    <w:name w:val="SubsecaoTitulo"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:keepNext/>
      <w:spacing w:before="120" w:after="40"/>
    </w:pPr>
    <w:rPr><w:b/><w:sz w:val="21"/><w:color w:val="374151"/></w:rPr>
  </w:style>
</w:styles>
"""


def _xml_p(
    texto: str,
    estilo: str | None = None,
    negrito: bool = False,
    cor: str | None = None,
    tam_half_pt: int | None = None,
) -> str:
    ppr = f'<w:pPr><w:pStyle w:val="{estilo}"/></w:pPr>' if estilo else ""
    rpr_parts = []
    if negrito:
        rpr_parts.append("<w:b/>")
    if cor:
        rpr_parts.append(f'<w:color w:val="{cor}"/>')
    if tam_half_pt:
        rpr_parts.append(f'<w:sz w:val="{tam_half_pt}"/><w:szCs w:val="{tam_half_pt}"/>')
    rpr = f"<w:rPr>{''.join(rpr_parts)}</w:rPr>" if rpr_parts else ""
    return f'<w:p>{ppr}<w:r>{rpr}<w:t xml:space="preserve">{_limpar_xml(texto)}</w:t></w:r></w:p>'


def _xml_tabela(cabecalhos: list[str], linhas: list[list[Any]], larguras: list[int]) -> str:
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in larguras)
    tbl_pr = (
        "<w:tblPr>"
        f'<w:tblW w:w="{sum(larguras)}" w:type="dxa"/>'
        "<w:tblBorders>"
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="B8C4D0"/>'
        '<w:left w:val="single" w:sz="6" w:space="0" w:color="B8C4D0"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="B8C4D0"/>'
        '<w:right w:val="single" w:sz="6" w:space="0" w:color="B8C4D0"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="DCE3EA"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="DCE3EA"/>'
        "</w:tblBorders>"
        "<w:tblCellMar>"
        '<w:top w:w="60" w:type="dxa"/><w:left w:w="90" w:type="dxa"/>'
        '<w:bottom w:w="60" w:type="dxa"/><w:right w:w="90" w:type="dxa"/>'
        "</w:tblCellMar>"
        "</w:tblPr>"
    )

    def _celula(texto: Any, largura: int, fundo: str | None = None, eh_header: bool = False) -> str:
        shd = f'<w:shd w:val="clear" w:color="auto" w:fill="{fundo}"/>' if fundo else ""
        tcpr = f'<w:tcPr><w:tcW w:w="{largura}" w:type="dxa"/>{shd}</w:tcPr>'
        valor_str = "" if texto is None else str(texto)
        if eh_header:
            par = _xml_p(valor_str, negrito=True, cor="1C3D5A", tam_half_pt=18)
        else:
            par = _xml_p(valor_str, tam_half_pt=18)
        return f"<w:tc>{tcpr}{par}</w:tc>"

    trs = []
    hdr_cells = "".join(_celula(h, larguras[i], fundo="EDF2F7", eh_header=True) for i, h in enumerate(cabecalhos))
    trs.append(f"<w:tr><w:trPr><w:tblHeader/></w:trPr>{hdr_cells}</w:tr>")

    for idx_row, linha in enumerate(linhas):
        fundo_row = "F8FAFC" if idx_row % 2 == 1 else None
        cells = "".join(_celula(linha[i], larguras[i], fundo=fundo_row) for i in range(len(cabecalhos)))
        trs.append(f"<w:tr>{cells}</w:tr>")

    return f"<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid>{''.join(trs)}</w:tbl>"


def _montar_document_xml(ficha: dict[str, Any]) -> str:
    cab = ficha["cabecalho"]
    attrs = ficha["atributos"]["atributos"]
    comb = ficha["combate"]
    ca = comb["ca"]
    pv = comb["pv"]
    habs = ficha["habilidades"]
    eq = ficha["equipamentos"]
    magias = ficha["magias"]
    notas = ficha.get("notas", {})
    avisos = ficha.get("avisos", [])

    partes: list[str] = []

    raca_txt = cab["raca_nome"]
    if cab.get("linhagem_meio_elfo"):
        raca_txt += f" ({cab['linhagem_meio_elfo'].capitalize()})"

    nivel_comp = formatar_nivel_cabecalho_cc(cab, compacto=False)
    partes.append(_xml_p(cab["nome"], estilo="TituloPrincipal"))
    partes.append(
        _xml_p(
            f"Castles & Crusades (1ª Ed. Brasileira) • Nível {nivel_comp} • {raca_txt} • {cab['classe_nome']}",
            estilo="SubtituloFicha",
        )
    )
    partes.append(_xml_p(f"Método de Atributos: {cab['rotulo_metodo']} • {cab.get('rotulo_pv') or '—'}", negrito=True, cor="1C3D5A"))

    prox = cab["prox_exp"] if cab.get("prox_exp") is not None else "Máx."
    mov_txt = fmt_movimento(cab["movimento_m"])
    if cab.get("movimento_base_m") and float(cab["movimento_m"]) < float(cab["movimento_base_m"]):
        mov_txt += f" (base {fmt_movimento(cab['movimento_base_m'])} — {eq['sobrecarga']['categoria_nome']})"
    info_geral = [
        ["Método de Atributos", cab["rotulo_metodo"], "Títulos", cab.get("titulos") or "—"],
        ["Estilo de HP", cab.get("rotulo_pv") or "—", "Classe / Nível", f"{cab['classe_nome']} — Nv. {nivel_comp}"],
        ["Disposição", cab["disposicao_nome"], "Idiomas", ", ".join(cab.get("idiomas", [])) or "Comum"],
        ["Movimento", mov_txt, "Exp / Próx", f"{cab['exp']} / {prox}"],
        ["Jogador", cab.get("jogador") or "—", "BpA", fmt_mod(comb["bpa"])],
    ]
    partes.append(_xml_tabela(["Campo", "Valor", "Campo", "Valor"], info_geral, [1900, 3333, 1900, 3333]))

    # Atributos & SIEGE
    partes.append(_xml_p("Atributos e Sistema SIEGE", estilo="SecaoTitulo"))
    linhas_attr = []
    for key in ORDEM_ATRIBUTOS:
        a = attrs[key]
        tipo_siege = "Primário (CB 12)" if a["primario"] else "Secundário (CB 18)"
        if a.get("bonus_extra_teste"):
            tipo_siege += f" (+{a['bonus_extra_teste']} teste)"
        linhas_attr.append(
            [
                f"{a['sigla']} — {a['nome']}",
                a["valor"],
                fmt_mod(a["modificador"]),
                tipo_siege,
                ", ".join(a.get("jogadas_protecao", [])),
            ]
        )
    partes.append(
        _xml_tabela(
            ["Atributo", "Valor", "Mod", "SIEGE", "Jogadas de Proteção"],
            linhas_attr,
            [2200, 800, 800, 2366, 4300],
        )
    )

    # Combate
    partes.append(_xml_p("Combate, Defesa e Pontos de Vida", estilo="SecaoTitulo"))
    pv_detalhe = formatar_registro_pv(pv)
    comb_rows = [
        [
            "Classe de Armadura (CA)",
            f"{ca['total']}  (= 10 + Armadura {ca['armadura']} + Escudo {ca['escudo']} {fmt_parcela_des_ca(ca['mod_destreza'])} + Magia {ca['magia']} + Var {ca['var']})",
        ],
        [
            "Proteções Equipadas",
            f"Armadura: {ca['armadura_nome']} | Escudo: {ca['escudo_nome']} | Elmo: {ca['elmo_nome']}",
        ],
        ["Pontos de Vida (PV)", f"{pv['total']} ({pv['dado_vida']}) — {cab.get('rotulo_pv') or pv['regra_pv']}"],
        ["Registro de HP (por Nível)", pv_detalhe],
        ["Ferimentos e Condições", comb.get("ferimentos_e_condicoes") or "—"],
    ]
    esp_armas = comb.get("especializacao_armas")
    if isinstance(esp_armas, dict) and esp_armas.get("resumo"):
        comb_rows.append(["Especialização em Armas", esp_armas["resumo"]])
    lut_info = comb.get("lutador")
    if isinstance(lut_info, dict) and lut_info.get("resumo"):
        comb_rows.append(["Artes Marciais (Lutador)", lut_info["resumo"]])
    for q in comb.get("habilidades_calculadas") or []:
        if isinstance(q, dict) and q.get("resumo"):
            comb_rows.append([f"Habilidades ({q.get('rotulo') or q.get('classe_nome')})", q["resumo"]])
    partes.append(_xml_tabela(["Estatística", "Detalhamento"], comb_rows, [2600, 7866]))

    if comb.get("ataques"):
        partes.append(_xml_p("Armas e Ataques", estilo="SubsecaoTitulo"))
        armas_rows = []
        for atq in comb["ataques"]:
            esp_b = int(atq.get("especializacao_bonus") or 0)
            esp_txt = f" + Esp. +{esp_b}" if esp_b > 0 else ""
            nome_arma = f"{atq['nome']} [Esp. +{esp_b}/+{esp_b}]" if esp_b > 0 else atq["nome"]
            armas_rows.append(
                [
                    nome_arma,
                    fmt_mod(atq["total_ataque"]),
                    f"BpA {atq['bpa']} + Mod {fmt_mod(atq['mod_ataque'])}{esp_txt}",
                    atq["total_dano"],
                    atq["alcance"],
                ]
            )
        partes.append(_xml_tabela(["Arma", "Total", "Cálculo", "Dano", "Alcance"], armas_rows, [2800, 1000, 2666, 1800, 2200]))

    # Habilidades
    partes.append(_xml_p("Habilidades da Raça e da Classe", estilo="SecaoTitulo"))
    if habs.get("raca"):
        partes.append(_xml_p("Habilidades da Raça", estilo="SubsecaoTitulo"))
        partes.append(
            _xml_tabela(
                ["Habilidade", "Descrição"],
                [[h["nome"], h["descricao"]] for h in habs["raca"]],
                [2600, 7866],
            )
        )
    if habs.get("classe"):
        partes.append(_xml_p("Habilidades da Classe", estilo="SubsecaoTitulo"))
        partes.append(
            _xml_tabela(
                ["Nível", "Habilidade", "Resumo"],
                [
                    [
                        f"{h['nivel']}º",
                        f"{h['nome']} [{h['classe_origem']}]" if h.get("classe_origem") else h["nome"],
                        h["resumo"],
                    ]
                    for h in habs["classe"]
                ],
                [900, 2500, 7066],
            )
        )

    # Equipamentos, Sobrecarga e Moedas
    partes.append(_xml_p("Equipamentos, Sobrecarga (SB) e Moedas", estilo="SecaoTitulo"))
    sc = eq["sobrecarga"]
    moedas = eq["moedas_restantes"]
    partes.append(
        _xml_p(
            f"Sobrecarga: SB {sc['sb_total']} / CS {sc['categoria_sobrecarga_cs']} ({sc['categoria_nome']}) — {sc['efeito']} | "
            f"Moedas: {moedas['ouro']} po, {moedas['prata']} pp, {moedas['cobre']} pc"
        )
    )
    espaco_rec = formatar_resumo_espaco_recipientes(eq)
    if espaco_rec:
        partes.append(_xml_p(f"Espaço da Mochila: {espaco_rec}"))
    if eq.get("todos_itens_resumo"):
        itens_rows = [
            [
                f"🎒 {it['nome']}" if (it.get("na_mochila") or it.get("guardado_em")) else it["nome"],
                it["categoria"],
                it["sb"],
                it["custo"],
            ]
            for it in eq["todos_itens_resumo"]
        ]
        partes.append(_xml_tabela(["Item", "Categoria", "SB", "Custo"], itens_rows, [4500, 2966, 1200, 1800]))

    if notas.get("itens_magicos") or notas.get("pocoes") or notas.get("anotacoes"):
        partes.append(_xml_p("Itens Mágicos, Poções e Anotações", estilo="SubsecaoTitulo"))
        if notas.get("itens_magicos"):
            partes.append(_xml_p("Itens Mágicos: " + ", ".join(str(x) for x in notas["itens_magicos"])))
        if notas.get("pocoes"):
            partes.append(_xml_p("Poções: " + ", ".join(str(x) for x in notas["pocoes"])))
        if notas.get("anotacoes"):
            partes.append(_xml_p("Anotações: " + notas["anotacoes"]))

    # Magias
    if magias.get("conjurador"):
        partes.append(_xml_p("Magias e Feitiços Conhecidos", estilo="SecaoTitulo"))
        partes.append(
            _xml_p(
                f"Tradição: {str(magias['tradicao']).capitalize()} | "
                f"Atributo de Conjuração: {str(magias['atributo_conjuracao']).upper()} ({magias.get('valor_atributo_conjuracao')})"
            )
        )
        espacos = magias.get("espacos_por_circulo", {})
        feiticos = magias.get("feiticos_por_circulo", {})
        mag_rows = []
        for circ in sorted(espacos.keys(), key=int):
            info = espacos[circ]
            esp_txt = f"{info['total']}/dia"
            if info["bonus_atributo"]:
                esp_txt += f" ({info['base']} + {info['bonus_atributo']} bônus)"
            nomes_f = ", ".join(f"{f['nome']}{'*' if f.get('reversivel') else ''}" for f in feiticos.get(circ, []))
            mag_rows.append([f"Nível {circ}", esp_txt, nomes_f or "(Nenhum selecionado)"])
        if mag_rows:
            partes.append(_xml_tabela(["Círculo", "Espaços/Dia", "Feitiços"], mag_rows, [1400, 2200, 6866]))

    if avisos:
        partes.append(_xml_p("Avisos", estilo="SecaoTitulo"))
        for av in avisos:
            partes.append(_xml_p(f"• {av}"))

    secoes_ref = ficha.get("referencia_completa") or coletar_referencia_completa_cc(ficha)
    if secoes_ref:
        partes.append(_xml_p("Referência Completa — Raça, Classe, Magias e Particularidades", estilo="SecaoTitulo"))
        for sec in secoes_ref:
            partes.append(_xml_p(sec["titulo"], estilo="SubsecaoTitulo"))
            if sec.get("grupos"):
                if sec.get("resumo_conjuracao"):
                    partes.append(
                        '<w:p><w:r><w:rPr><w:i/><w:color w:val="374151"/></w:rPr>'
                        f'<w:t xml:space="preserve">{_limpar_xml(sec["resumo_conjuracao"])}</w:t></w:r></w:p>'
                    )
                def _anexar_itens_grimorio_docx(itens_lista: list[dict[str, Any]]) -> None:
                    for it in itens_lista:
                        comp_xml = (
                            f'<w:r><w:rPr><w:i/><w:color w:val="4A5568"/></w:rPr>'
                            f'<w:t xml:space="preserve">(Comp: {_limpar_xml(it["componentes"])}) </w:t></w:r>'
                            if it.get("componentes")
                            else ""
                        )
                        partes.append(
                            "<w:p><w:r><w:rPr><w:b/><w:color w:val=\"1C3D5A\"/></w:rPr>"
                            f'<w:t xml:space="preserve">• {_limpar_xml(it["titulo"])}: </w:t></w:r>'
                            f"{comp_xml}"
                            f'<w:r><w:t xml:space="preserve">{_limpar_xml(it["descricao"])}</w:t></w:r></w:p>'
                        )

                for gr in sec["grupos"]:
                    partes.append(_xml_p(gr["titulo"], negrito=True, cor="1C3D5A"))
                    subgrupos = gr.get("subgrupos") or []
                    if subgrupos:
                        for idx_sg, sg in enumerate(subgrupos):
                            if idx_sg > 0:
                                partes.append(
                                    '<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:sz="4" w:space="1" w:color="94A3B8"/></w:pBdr>'
                                    '<w:spacing w:before="40" w:after="60"/></w:pPr></w:p>'
                                )
                            partes.append(_xml_p(f"▸ {sg['titulo']}", negrito=True, cor="374151", tam_half_pt=19))
                            _anexar_itens_grimorio_docx(sg.get("itens", []))
                    else:
                        _anexar_itens_grimorio_docx(gr.get("itens", []))
            else:
                for it in sec.get("itens", []):
                    partes.append(
                        "<w:p><w:r><w:rPr><w:b/><w:color w:val=\"1C3D5A\"/></w:rPr>"
                        f'<w:t xml:space="preserve">{_limpar_xml(it["titulo"])}: </w:t></w:r>'
                        f'<w:r><w:t xml:space="preserve">{_limpar_xml(it["descricao"])}</w:t></w:r></w:p>'
                    )

    sect_pr = (
        "<w:sectPr>"
        '<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="850" w:right="720" w:bottom="850" w:left="720" w:header="450" w:footer="450" w:gutter="0"/>'
        "</w:sectPr>"
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{''.join(partes)}{sect_pr}</w:body>"
        "</w:document>"
    )


def exportar_ficha_cc_docx(ficha: dict[str, Any]) -> bytes:
    """Gera o arquivo `.docx` completo em memória (bytes) com trava somente leitura."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", _CONTENT_TYPES_XML)
        zf.writestr("_rels/.rels", _ROOT_RELS_XML)
        zf.writestr("word/_rels/document.xml.rels", _DOC_RELS_XML)
        zf.writestr("word/styles.xml", _STYLES_XML)
        zf.writestr("word/settings.xml", _gerar_settings_somente_leitura_xml())
        zf.writestr("word/document.xml", _montar_document_xml(ficha))
    return buf.getvalue()
