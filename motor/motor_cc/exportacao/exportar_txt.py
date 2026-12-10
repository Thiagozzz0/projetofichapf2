"""Exportador de ficha de Castles & Crusades em texto plano (.txt UTF-8)."""

from __future__ import annotations

from typing import Any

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
        f"Raça: {raca_txt} | Classe: {cab['classe_nome']} | Nível: {formatar_nivel_cabecalho_cc(cab, compacto=False)} | Disposição: {cab['disposicao_nome']}"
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
    linhas.append(f"PV Total: {pv['total']} ({pv['dado_vida']}) | BpA: {fmt_mod(comb['bpa'])}")
    linhas.append(f"Registro de HP (PV por Nível): {formatar_registro_pv(pv)}")
    esp_armas = comb.get("especializacao_armas")
    if isinstance(esp_armas, dict) and esp_armas.get("resumo"):
        linhas.append(f"Especialização em Armas: {esp_armas['resumo']}")
    lut_info = comb.get("lutador")
    if isinstance(lut_info, dict) and lut_info.get("resumo"):
        linhas.append(f"Artes Marciais (Lutador): {lut_info['resumo']}")
    for q in comb.get("habilidades_calculadas") or []:
        if isinstance(q, dict) and q.get("resumo"):
            linhas.append(f"Habilidades Calculadas ({q.get('rotulo') or q.get('classe_nome')}): {q['resumo']}")
    if comb.get("ferimentos_e_condicoes"):
        linhas.append(f"Ferimentos e Condições: {comb['ferimentos_e_condicoes']}")

    if comb.get("ataques"):
        linhas.append("Armas:")
        for atq in comb["ataques"]:
            esp_b = int(atq.get("especializacao_bonus") or 0)
            esp_tag = f" [Esp. +{esp_b}/+{esp_b}]" if esp_b > 0 else ""
            linhas.append(
                f"  - {atq['nome']}{esp_tag} | Ataque: {fmt_mod(atq['total_ataque'])} "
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
        orig_str = f" [{h['classe_origem']}]" if h.get("classe_origem") else ""
        linhas.append(f"  * Nv.{h['nivel']} {h['nome']}{orig_str}{teste_str}: {h['resumo']}")

    linhas.append("")
    linhas.append("[ EQUIPAMENTOS, SOBRECARGA E MOEDAS ]")
    linhas.append(subsep)
    sc = eq["sobrecarga"]
    linhas.append(
        f"Sobrecarga: SB {sc['sb_total']} / CS {sc['categoria_sobrecarga_cs']} -> {sc['categoria_nome']} ({sc['efeito']})"
    )
    moedas = eq["moedas_restantes"]
    linhas.append(f"Moedas: Ouro: {moedas['ouro']} po | Prata: {moedas['prata']} pp | Cobre: {moedas['cobre']} pc")
    espaco_rec = formatar_resumo_espaco_recipientes(eq)
    if espaco_rec:
        linhas.append(f"Espaço da Mochila: {espaco_rec}")
    if eq.get("todos_itens_resumo"):
        for it in eq["todos_itens_resumo"]:
            na_mochila = bool(it.get("na_mochila") or it.get("guardado_em"))
            pref = "🎒 " if na_mochila else ""
            loc = f" [em {it['guardado_em']}]" if it.get("guardado_em") else ""
            linhas.append(f"  - {pref}{it['nome']} (SB {it['sb']}, {it['custo']}){loc}")
    else:
        linhas.append("  - Nenhum item comprado.")

    if notas.get("itens_magicos"):
        linhas.append("Itens Mágicos: " + ", ".join(str(x) for x in notas["itens_magicos"]))
    if notas.get("pocoes"):
        linhas.append("Poções: " + ", ".join(str(x) for x in notas["pocoes"]))
    if notas.get("anotacoes"):
        linhas.append("Anotações: " + notas["anotacoes"])

    inatos_raciais = list(magias.get("feiticos_inatos_raciais") or [])
    if magias.get("conjurador") or inatos_raciais:
        linhas.append("")
        linhas.append("[ MAGIAS E FEITIÇOS ]")
        linhas.append(subsep)
        if magias.get("conjurador"):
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
        if inatos_raciais:
            nomes_inatos = ", ".join(str(f.get("nome") or f.get("id")) for f in inatos_raciais)
            linhas.append(f"  Feitiços Inatos (Gnomo — 1x/dia, Nv. 1): {nomes_inatos}")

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
                    subgrupos = gr.get("subgrupos") or []
                    if subgrupos:
                        for idx_sg, sg in enumerate(subgrupos):
                            if idx_sg > 0:
                                linhas.append("     " + ("-" * 56))
                            linhas.append(f"     [{sg['titulo']}]")
                            for it in sg.get("itens", []):
                                comp_t = f" [Comp: {it['componentes']}]" if it.get("componentes") else ""
                                linhas.append(f"     * {it['titulo']}{comp_t}: {it['descricao']}")
                    else:
                        for it in gr.get("itens", []):
                            comp_t = f" [Comp: {it['componentes']}]" if it.get("componentes") else ""
                            linhas.append(f"     * {it['titulo']}{comp_t}: {it['descricao']}")
            else:
                for it in sec.get("itens", []):
                    linhas.append(f"  * {it['titulo']}: {it['descricao']}")

    linhas.append(sep)
    return "\n".join(linhas) + "\n"


