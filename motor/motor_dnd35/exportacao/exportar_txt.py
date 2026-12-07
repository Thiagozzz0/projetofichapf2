"""Exportador de ficha de Dungeons & Dragons 3.5 em texto plano (.txt UTF-8)."""

from __future__ import annotations

from typing import Any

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


def exportar_ficha_dnd35_txt(ficha: dict[str, Any]) -> str:
    """Formata uma ficha gerada pelo motor_dnd35 em texto estruturado UTF-8."""
    cab = ficha["cabecalho"]
    attrs = ficha["atributos"]["atributos"]
    cls = ficha["classe"]
    comb = ficha["combate"]
    eq = comb["equipamento_carga"]
    carga = eq["carga"]
    limites = carga["limites"]
    ca = extrair_parcelas_ca(ficha)
    pericias_bloco = ficha["pericias"]

    linhas: list[str] = []
    sep = "=" * 74
    subsep = "-" * 74

    linhas.append(sep)
    linhas.append("DUNGEONS & DRAGONS 3.5 (Edição Revisada) — FICHA DE PERSONAGEM")
    linhas.append(sep)
    linhas.append(f"Método de Atributos: {formatar_metodo_atributos(cab)}")
    regra_pv_txt = formatar_regra_pv(ficha).removeprefix("PV:").strip()
    if regra_pv_txt:
        linhas.append(f"Regra de PV: {regra_pv_txt}")
    linhas.append(f"Nome: {cab['nome']} | Jogador: {cab.get('jogador') or '—'}")
    linhas.append(
        f"Raça: {cab['raca_nome']} ({cab['tamanho'].capitalize()}) | Classe: {cab['classe_nome']} Nv. {cab['nivel']} | "
        f"Tendência: {cab['tendencia']} | Deus: {cab.get('deus') or '—'}"
    )
    det_fisicos = [
        f"Idade: {cab.get('idade') or '—'}",
        f"Sexo: {cab.get('sexo') or '—'}",
        f"Altura: {cab.get('altura') or '—'}",
        f"Peso: {cab.get('peso') or '—'}",
    ]
    linhas.append(" | ".join(det_fisicos))
    linhas.append(
        f"Deslocamento: {fmt_movimento(eq['deslocamento']['deslocamento_efetivo_m'])} | "
        f"Ouro Inicial: {cls['ouro_inicial']['total_po']:g} PO | "
        f"Idiomas: {', '.join(coletar_idiomas(ficha))}"
    )

    linhas.append("")
    linhas.append("[ ATRIBUTOS ]")
    linhas.append(subsep)
    for key in ORDEM_ATRIBUTOS:
        sigla, nome_atr = NOMES_ATRIBUTOS_COMPLETOS[key]
        a = attrs[key]
        linhas.append(
            f"  {sigla:<3} ({nome_atr:<12})  Valor: {a['total']:>2}  Mod: {fmt_mod(a['modificador']):>3}"
        )

    linhas.append("")
    linhas.append("[ COMBATE & TESTES DE RESISTÊNCIA ]")
    linhas.append(subsep)
    pv_bloco = cls["pv"]
    por_niv = pv_bloco.get("por_nivel") or []
    if int(cab.get("nivel") or 1) > 1 and por_niv:
        detalhe_pv = ", ".join(f"Nv{x['nivel']}:{x['pv']}" for x in por_niv)
        linhas.append(f"Pontos de Vida (PV): {pv_bloco['total']} (DV d{pv_bloco['dado_vida_lados']} | {detalhe_pv})")
    else:
        sufixo_pv = f" | {regra_pv_txt}" if regra_pv_txt else " cheio"
        linhas.append(f"Pontos de Vida (PV): {pv_bloco['total']} (DV d{pv_bloco['dado_vida_lados']}{sufixo_pv})")
    linhas.append(
        f"CA Normal: {ca['normal']}  (= 10 + Arm {ca['armadura']} + Esc {ca['escudo']} + "
        f"Des {ca['destreza']} + Tam {ca['tamanho']} + Nat {ca['armadura_natural']} + Def {ca['deflexao']} + Out {ca['outros']})"
    )
    linhas.append(f"CA Toque: {ca['toque']} | CA Surpreso: {ca['surpreso']}")
    linhas.append(
        f"Iniciativa: {fmt_mod(comb['iniciativa']['total'])} | "
        f"BBA: {fmt_mod(cls['bba'])} | Agarrar: {fmt_mod(comb['agarrar']['total'])}"
    )
    res_map = cls["resistencias"]
    linhas.append(
        f"Testes de Resistência:  "
        f"Fortitude {fmt_mod(res_map['fortitude']['total'])} (Base {res_map['fortitude']['base_classe']} + CON {fmt_mod(res_map['fortitude']['mod_atributo'])})  |  "
        f"Reflexos {fmt_mod(res_map['reflexos']['total'])} (Base {res_map['reflexos']['base_classe']} + DES {fmt_mod(res_map['reflexos']['mod_atributo'])})  |  "
        f"Vontade {fmt_mod(res_map['vontade']['total'])} (Base {res_map['vontade']['base_classe']} + SAB {fmt_mod(res_map['vontade']['mod_atributo'])})"
    )
    conds_tr = coletar_condicionais_resistencias(ficha)
    if conds_tr:
        linhas.append(f"Modificadores Condicionais em TR: {'; '.join(conds_tr)}")

    if comb.get("ataques"):
        linhas.append("Ataques:")
        for atq in comb["ataques"]:
            atq_arr = atq.get("bonus_ataque_arremesso")
            if atq_arr is not None and atq.get("incremento_distancia_m"):
                alc = f"Corpo a corpo / {atq['incremento_distancia_m']} m (Arremesso: {fmt_mod(atq_arr)})"
            elif atq.get("incremento_distancia_m"):
                alc = f"{atq['incremento_distancia_m']} m"
            else:
                alc = "Corpo a corpo"
            tipos = ", ".join(atq.get("tipos_dano") or [])
            linhas.append(
                f"  - {atq['nome']} | Ataque: {fmt_mod(atq['bonus_ataque'])} | "
                f"Dano: {atq['dano_texto']} ({atq['decisivo']}) | Tipo: {tipos} | Alcance: {alc}"
            )
    else:
        linhas.append("Ataques: Nenhuma arma equipada.")

    linhas.append("")
    linhas.append("[ EQUIPAMENTO & CARGA ]")
    linhas.append(subsep)
    arm_nome = eq["armadura"]["nome"] if eq.get("armadura") else "Nenhuma"
    esc_nome = eq["escudo"]["nome"] if eq.get("escudo") else "Nenhum"
    falha_efetiva, falha_nota = obter_falha_arcana_efetiva(ficha)
    falha_txt = f"{falha_efetiva}% ({falha_nota})" if falha_nota else f"{falha_efetiva}%"
    linhas.append(
        f"Armadura: {arm_nome} | Escudo: {esc_nome} | "
        f"Penalidade Efetiva: {eq['penalidade_armadura_efetiva']} | "
        f"DES Máx.: {eq['bonus_max_destreza_efetivo'] if eq['bonus_max_destreza_efetivo'] is not None else '—'} | "
        f"Falha Arcana: {falha_txt}"
    )
    linhas.append(
        f"Peso Total: {fmt_peso(carga['peso_total_kg'])} (Carga: {carga['categoria'].capitalize()}) | "
        f"Limites: Leve <= {fmt_peso(limites['leve_max_kg'])}, Média <= {fmt_peso(limites['media_max_kg'])}, "
        f"Pesada <= {fmt_peso(limites['pesada_max_kg'])}"
    )

    linhas.append("")
    linhas.append(
        f"[ PERÍCIAS ] (Pontos Totais: {pericias_bloco['validacao'].get('pontos_disponiveis', cls['pontos_pericia']['total'])} | "
        f"Gastos: {pericias_bloco['validacao']['pontos_gastos']})"
    )
    linhas.append(subsep)
    todas_per = list((pericias_bloco.get("pericias") or {}).values())
    treinadas_ou_classe = [
        p for p in todas_per if float(p.get("graduacao") or 0) > 0 or p.get("de_classe")
    ]
    for p in sorted(treinadas_ou_classe, key=lambda x: str(x["nome"])):
        tag = "[C]" if p.get("de_classe") else "[X]"
        atr_chave = p.get("atributo_chave")
        if not atr_chave or atr_chave not in attrs:
            qtd_idiomas = int(p.get("graduacao_efetiva") or p.get("graduacao") or 0)
            linhas.append(
                f"  {tag} {p['nome']:<32} Total: {'—':>4}  (Sem atributo, {qtd_idiomas} idioma(s))"
            )
            continue
        tot_str = fmt_mod(p["total"]) if p.get("total") is not None else "N/T"
        mod_atr = int(attrs[atr_chave]["modificador"])
        grad = fmt_graduacao(p["graduacao"])
        sigla_atr = NOMES_ATRIBUTOS_COMPLETOS[atr_chave][0]
        linhas.append(
            f"  {tag} {p['nome']:<32} Total: {tot_str:>4}  ({sigla_atr} {fmt_mod(mod_atr):>3}, Grad {grad})"
        )

    linhas.append("")
    linhas.append("[ TALENTOS ]")
    linhas.append(subsep)
    for t in coletar_talentos_detalhados(ficha):
        res_txt = f" — {t['resumo']}" if t.get("resumo") else ""
        linhas.append(f"  * {t['nome']}{res_txt}")

    linhas.append("")
    linhas.append("[ TRAÇOS RACIAIS & HABILIDADES DE CLASSE ]")
    linhas.append(subsep)
    for tr in coletar_tracos_raciais(ficha):
        linhas.append(f"  * [Raça] {tr['nome']}: {tr['descricao']}")
    for hab in coletar_habilidades_classe(ficha):
        tipo_tag = f" ({hab['tipo']})" if hab.get("tipo") else ""
        niv_aq = int(hab.get("nivel_aquisicao") or 1)
        niv_tag = f" (Nv. {niv_aq})" if niv_aq > 1 else ""
        linhas.append(f"  * [Classe] {hab['nome']}{niv_tag}{tipo_tag}: {hab['descricao']}")

    mag = formatar_magias_resumo(ficha)
    linhas.append("")
    linhas.append("[ MAGIAS ]")
    linhas.append(subsep)
    if not mag["conjura"]:
        linhas.append(f"  {mag['motivo']}")
    else:
        sigla_conj = NOMES_ATRIBUTOS_COMPLETOS.get(mag["atributo_chave"], ("ATR", ""))[0]
        linhas.append(
            f"Conjuração {mag['tipo'].capitalize()} ({mag['estilo']}) | "
            f"Atributo-Chave: {sigla_conj} {mag['valor_atributo']} ({fmt_mod(mag['mod_atributo'])}) | "
            f"Falha Arcana: {mag['falha_arcana_pct']}%"
        )
        if mag["dominios"]:
            dom_str = ", ".join(d["nome"] for d in mag["dominios"])
            linhas.append(f"Domínios: {dom_str}")
        dom_prep = mag.get("magias_dominio_preparadas") or {}
        for c in mag["circulos"]:
            if c["bloqueado"]:
                linhas.append(f"  Círculo {c['circulo']}: Bloqueado (requer atributo >= {c['atributo_minimo']})")
                continue
            if c.get("sem_espacos_bonus"):
                linhas.append(f"  Círculo {c['circulo']}: 0 espaço(s)/dia (requer bônus de atributo)")
                if c["conhecidas"]:
                    nomes_conh = ", ".join(m["nome"] for m in c["conhecidas"])
                    linhas.append(f"    Conhecidas: {nomes_conh}")
                continue
            dom_extra = f" + {c['espacos_dominio']} dom." if c["espacos_dominio"] else ""
            linhas.append(
                f"  Círculo {c['circulo']}: {c['espacos_total']} espaço(s)/dia{dom_extra} | CD {c['cd']}"
            )
            if c["preparadas"]:
                nomes_prep = ", ".join(m["nome"] for m in c["preparadas"])
                linhas.append(f"    Preparadas: {nomes_prep}")
            elif c["conhecidas"] and mag["estilo"] != "preparada_divina":
                nomes_conh = ", ".join(m["nome"] for m in c["conhecidas"])
                linhas.append(f"    Conhecidas: {nomes_conh}")
            mag_dom = dom_prep.get(str(c["circulo"]))
            if mag_dom:
                linhas.append(f"    Domínio (preparada): {mag_dom['nome']}")

    avisos = ficha.get("avisos") or []
    if avisos:
        linhas.append("")
        linhas.append("[ AVISOS DE REGRAS ]")
        linhas.append(subsep)
        for av in avisos:
            nivel_tag = "[CRÍTICO]" if av.get("nivel") == "critico" else "[AVISO]"
            linhas.append(f"  ! {nivel_tag} {av.get('mensagem')}")

    linhas.append(sep)
    return "\n".join(linhas) + "\n"
