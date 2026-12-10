"""Funções auxiliares compartilhadas pelos exportadores de Castles & Crusades."""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

from motor.motor_cc.atributos import ORDEM_ATRIBUTOS
from motor.motor_cc.dados import RAIZ_PROJETO, mapa_classes, mapa_magias, mapa_racas
from motor.motor_cc.multiclasse import calcular_nivel_apoio, eh_modo_classe_e_meia

CAMINHO_ICONE_MOCHILA_CC = RAIZ_PROJETO / "static" / "img" / "icone-mochila-cc.png"


@lru_cache(maxsize=1)
def carregar_bytes_icone_mochila_cc() -> bytes | None:
    """Lê e mantém em cache os bytes do ícone PNG da mochila (ou None se ausente)."""
    if not CAMINHO_ICONE_MOCHILA_CC.exists():
        return None
    return CAMINHO_ICONE_MOCHILA_CC.read_bytes()


def formatar_resumo_espaco_recipientes(eq: dict[str, Any]) -> str:
    """Formata o espaço usado/livre dos recipientes (ex.: 'Mochila: 5 usados • 3 livres (Cap. 8)')."""
    recs = (eq.get("sobrecarga") or {}).get("gestao_recipientes", {}).get("recipientes") or []
    if not recs:
        return ""
    partes = [
        f"{r['nome']}: {r['usados']} usados • {r['livres']} livres (Cap. {r['capacidade']})"
        for r in recs
    ]
    return " | ".join(partes)


def nome_arquivo_seguro_cc(nome: str | None, classe: str | None, nivel: int, extensao: str) -> str:
    """Gera nome de arquivo seguro (ASCII/slug) para download da ficha C&C."""
    base = f"{nome or 'personagem'}_{classe or 'classe'}_nv{int(nivel)}"
    sem_acento = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", sem_acento.lower()).strip("_")
    ext = extensao.lstrip(".").lower()
    return f"ficha_cc_{slug}.{ext}"


def fmt_mod(valor: int | float) -> str:
    """Formata modificador com sinal (+N, 0, -N)."""
    iv = int(valor)
    if iv > 0:
        return f"+{iv}"
    return str(iv)


def fmt_movimento(metros: float | int) -> str:
    """Formata deslocamento em metros sem .0 desnecessário."""
    f = float(metros)
    if f.is_integer():
        return f"{int(f)} m"
    return f"{str(round(f, 1)).replace('.', ',')} m"


def fmt_parcela_des_ca(mod_des: int) -> str:
    """Formata a parcela do Modificador de Destreza na fórmula de CA (+ N (DES) ou - N (DES))."""
    iv = int(mod_des)
    if iv < 0:
        return f"- {abs(iv)} (DES)"
    return f"+ {iv} (DES)"


def formatar_nivel_cabecalho_cc(cab: dict[str, Any], compacto: bool = False) -> str:
    """Formata o nível exibido no topo da ficha considerando Multiclasse e Classe-e-Meia."""
    nivel = int(cab.get("nivel") or 1)
    modo = str(cab.get("modo_classe") or "simples").strip().lower()

    if modo == "multiclasse":
        qtd = max(2, len(cab.get("classes_ids") or []))
        niveis_str = " / ".join([str(nivel)] * qtd)
        return niveis_str if compacto else f"{niveis_str} (Multiclasse)"

    if eh_modo_classe_e_meia(modo):
        nv_apoio = cab.get("nivel_apoio")
        if nv_apoio is None:
            nv_apoio = calcular_nivel_apoio(nivel, modo, cab.get("nivel_entrada_apoio"))
        nv_apoio_int = int(nv_apoio)
        entrada = cab.get("nivel_entrada_apoio")
        if modo == "classe_e_meia_tardia" and entrada is not None:
            if compacto:
                return f"{nivel} / {nv_apoio_int} (Apoio, Nv. {int(entrada)}+)"
            return f"{nivel} / Apoio {nv_apoio_int} (Classe-e-Meia Tardia, desde Nv. {int(entrada)})"
        if compacto:
            return f"{nivel} / {nv_apoio_int} (Apoio)"
        return f"{nivel} / Apoio {nv_apoio_int} (Classe-e-Meia)"

    return str(nivel)


def formatar_entrada_pv(p: dict[str, Any]) -> str:
    """Formata um item de PV por nível detalhando dado rolado, modificador de CON e resultado."""
    nv = int(p.get("nivel") or 1)
    pv_val = int(p.get("pv") or 0)
    origem = str(p.get("origem") or "padrao")

    if origem == "fixo_pos_10":
        return f"{nv}º: +{pv_val} (fixo pós-10)"
    if origem == "manual":
        return f"{nv}º: {pv_val} (manual)"

    rol = int(p.get("rolagem") or 0)
    mod_con = int(p.get("mod_con") or 0)
    rolagens = p.get("rolagens")

    if origem == "maximo_cheio" and nv == 1:
        parte_dado = f"{rol} (máx.)"
    elif origem == "rolar_2x_maior" and isinstance(rolagens, list) and len(rolagens) >= 2:
        parte_dado = f"[{rolagens[0]},{rolagens[1]}]->{rol}"
    else:
        parte_dado = f"{rol}"

    mod_str = f" +{mod_con}" if mod_con > 0 else (f" -{abs(mod_con)}" if mod_con < 0 else " +0")
    nota_min = " (mín.)" if (rol + mod_con) < 1 and pv_val == 1 else ""
    return f"{nv}º: {parte_dado}{mod_str} = {pv_val}{nota_min}"


def formatar_registro_pv(pv: dict[str, Any], separador: str = " | ") -> str:
    """Formata a lista completa de rolagens de PV por nível para exibição e auditoria."""
    itens = [formatar_entrada_pv(p) for p in pv.get("por_nivel", [])]
    return separador.join(itens)


def salvar_pdf_somente_leitura(doc: Any, pymupdf_mod: Any) -> bytes:
    """Grava o PDF com trava de edição (somente leitura AES-256), permitindo abrir, copiar e imprimir."""
    perm = int(
        pymupdf_mod.PDF_PERM_PRINT
        | pymupdf_mod.PDF_PERM_COPY
        | pymupdf_mod.PDF_PERM_ACCESSIBILITY
    )
    return doc.tobytes(
        garbage=3,
        deflate=True,
        encryption=pymupdf_mod.PDF_ENCRYPT_AES_256,
        owner_pw="cc-ficha-trava-edicao",
        user_pw="",
        permissions=perm,
    )


def _formatar_texto_reverso(reverso: Any) -> str:
    if isinstance(reverso, dict):
        nome_rev = str(reverso.get("nome") or "Reverso").strip()
        desc_rev = str(reverso.get("descricao") or "").strip()
        return f"Reverso ({nome_rev}): {desc_rev}".strip()
    if isinstance(reverso, str) and reverso.strip():
        return f"Reverso: {reverso.strip()}"
    return ""


def _rotulo_papel_classe_grimorio(
    cid: str,
    classes_ids: list[str],
    modo_classe: str,
    nivel_apoio: int | None,
    nivel_entrada_apoio: int | None,
) -> str:
    """Retorna o rótulo do papel da classe (Principal, Secundária, Terciária ou Apoio) para o Grimório."""
    try:
        idx = classes_ids.index(cid)
    except ValueError:
        idx = 0

    if idx == 0:
        return "Classe Principal"
    if eh_modo_classe_e_meia(modo_classe):
        nv_ap = int(nivel_apoio) if nivel_apoio is not None else 0
        if modo_classe == "classe_e_meia_tardia" and nivel_entrada_apoio is not None:
            return f"Classe de Apoio • Nv. {nv_ap} (desde Nv. {int(nivel_entrada_apoio)})"
        return f"Classe de Apoio • Nv. {nv_ap}"
    if idx == 1:
        return "Classe Secundária"
    if idx == 2:
        return "Classe Terciária"
    return f"{idx + 1}ª Classe"


def _montar_item_magia_grimorio(
    f: dict[str, Any],
    circ: str,
    descricoes_mapa: dict[str, Any],
) -> tuple[dict[str, str], dict[str, str]]:
    """Formata um feitiço para os grupos do Grimório e para a lista plana de itens."""
    fid = f.get("id")
    desc_obj = descricoes_mapa.get(fid, {}) if fid else {}
    rev_mark = "*" if f.get("reversivel") else ""
    pg_m = f" [p. {f['pagina_livro']}]" if f.get("pagina_livro") else ""
    comp = str(f.get("componentes") or desc_obj.get("componentes") or "").strip()
    comp_txt = f"Componentes: {comp} " if comp else ""
    corpo = str(f.get("descricao") or desc_obj.get("descricao") or f.get("resumo") or "").strip()
    rev_txt = _formatar_texto_reverso(f.get("reverso") or desc_obj.get("reverso"))
    partes_corpo = [p for p in (corpo, rev_txt) if p]
    desc_sem_comp = " ".join(partes_corpo)
    desc_completa = f"{comp_txt}{desc_sem_comp}".strip()

    item_grupo = {
        "titulo": f"{str(f['nome']).title()}{rev_mark}{pg_m}",
        "componentes": comp,
        "descricao": desc_sem_comp,
    }
    item_plano = {
        "titulo": f"{str(f['nome']).title()}{rev_mark} ({'Truque' if str(circ) == '0' else f'{circ}º Círculo'}){pg_m}",
        "descricao": desc_completa,
    }
    return item_grupo, item_plano


def coletar_referencia_completa_cc(ficha: dict[str, Any]) -> list[dict[str, Any]]:
    """Monta o guia ordenado de referência completa para consulta rápida na mesa:
    1. Habilidades da Raça
    2. Habilidades e Poderes da Classe
    3. Magias e Feitiços (se conjurador)
    4. Outras Particularidades (proficiências, SIEGE/JPs, sobrecarga, idiomas e notas)
    """
    cab = ficha.get("cabecalho", {})
    raca_id = cab.get("raca_id")
    classe_id = cab.get("classe_id")
    classes_ids = list(cab.get("classes_ids") or ([classe_id] if classe_id else []))
    modo_classe = str(cab.get("modo_classe") or "simples")
    classe_apoio_id = cab.get("classe_apoio_id")
    nivel_apoio = cab.get("nivel_apoio")
    nivel_entrada_apoio = cab.get("nivel_entrada_apoio")
    nivel = int(cab.get("nivel") or 1)

    raca = mapa_racas().get(raca_id, {}) if raca_id else {}
    todas_classes = mapa_classes()
    classes_objs = [todas_classes[cid] for cid in classes_ids if cid in todas_classes]
    classe = classes_objs[0] if classes_objs else {}
    habs = ficha.get("habilidades", {})
    attrs_det = (ficha.get("atributos") or {}).get("atributos", {})
    eq = ficha.get("equipamentos", {})
    magias = ficha.get("magias", {})
    notas = ficha.get("notas", {})

    secoes: list[dict[str, Any]] = []

    # 1. Habilidades da Raça
    itens_raca: list[dict[str, str]] = []
    if raca.get("descricao"):
        pg = f" (p. {raca['paginas_livro']})" if raca.get("paginas_livro") else ""
        itens_raca.append(
            {
                "titulo": f"{raca.get('nome', cab.get('raca_nome', 'Raça'))} — Visão Geral{pg}",
                "descricao": str(raca["descricao"]).strip(),
            }
        )
    for h in habs.get("raca", []):
        teste_tag = f" [Teste: {str(h['atributo_teste']).upper()}]" if h.get("atributo_teste") else ""
        origem_tag = f" [{h['origem']}]" if h.get("origem") and "Meio-Elfo" in str(h["origem"]) else ""
        itens_raca.append(
            {
                "titulo": f"{h['nome']}{teste_tag}{origem_tag}",
                "descricao": str(h.get("descricao") or "").strip(),
            }
        )
    mods_classe = raca.get("modificadores_classe") or {}
    if mods_classe:
        partes_mc = [
            f"{k.replace('_', ' ').capitalize()}: {fmt_mod(v)}"
            for k, v in mods_classe.items()
        ]
        itens_raca.append(
            {
                "titulo": "Modificadores Raciais em Habilidades",
                "descricao": "; ".join(partes_mc) + ".",
            }
        )
    if itens_raca:
        secoes.append({"id": "raca", "titulo": "Habilidades da Raça", "itens": itens_raca})

    # 2. Habilidades e Poderes da Classe
    itens_classe: list[dict[str, str]] = []
    for idx_c, cls_obj in enumerate(classes_objs):
        if cls_obj.get("descricao"):
            pg_c = f" (pp. {cls_obj['paginas_livro']})" if cls_obj.get("paginas_livro") else ""
            sufixo_papel = ""
            if modo_classe in {"classe_e_meia", "classe_e_meia_tardia"} and idx_c == 1:
                if modo_classe == "classe_e_meia_tardia" and nivel_entrada_apoio is not None:
                    sufixo_papel = f" [Apoio Nv. {nivel_apoio if nivel_apoio is not None else 0} • desde Nv. {nivel_entrada_apoio}]"
                else:
                    sufixo_papel = f" [Apoio Nv. {nivel_apoio if nivel_apoio is not None else 0}]"
            itens_classe.append(
                {
                    "titulo": f"{cls_obj.get('nome', 'Classe')}{sufixo_papel} — Visão Geral{pg_c}",
                    "descricao": str(cls_obj["descricao"]).strip(),
                }
            )

    vistos_cls: set[str] = set()
    if modo_classe == "simples":
        for h in classe.get("habilidades", []):
            nv_aq = int(h.get("nivel_aquisicao") or 1)
            if nv_aq > nivel:
                continue
            nome_h = str(h["nome"]).strip()
            vistos_cls.add(nome_h.lower())
            teste_tag = f" [Teste: {str(h['atributo_teste']).upper()}]" if h.get("atributo_teste") else ""
            itens_classe.append(
                {
                    "titulo": f"{nome_h} (Nv. {nv_aq}){teste_tag}",
                    "descricao": str(h.get("descricao") or "").strip(),
                }
            )

    for h in habs.get("classe", []):
        nome_p = str(h["nome"]).strip()
        orig_id = str(h.get("classe_origem_id") or classe_id or "")
        orig_tag = f" [{h['classe_origem']}]" if h.get("classe_origem") and modo_classe != "simples" else ""
        chave_p = f"{orig_id}:{nome_p.lower()}" if modo_classe != "simples" else nome_p.lower()
        resumo_p = str(h.get("resumo") or "").strip()
        teste_tag = f" [Teste: {str(h['teste']).upper()}]" if h.get("teste") else ""
        if chave_p not in vistos_cls:
            vistos_cls.add(chave_p)
            desc_p = str(h.get("descricao") or resumo_p).strip()
            itens_classe.append(
                {
                    "titulo": f"{nome_p} (Nv. {h['nivel']}){orig_tag}{teste_tag}",
                    "descricao": desc_p,
                }
            )
        elif resumo_p and int(h.get("nivel") or 1) > 1:
            itens_classe.append(
                {
                    "titulo": f"{nome_p} — Escala Nv. {h['nivel']}{orig_tag}",
                    "descricao": resumo_p,
                }
            )

    if itens_classe:
        secoes.append({"id": "classe", "titulo": "Habilidades e Poderes da Classe", "itens": itens_classe})

    # 3. Grimório — Magias e Feitiços (agrupados: Truques Nível 0 -> 1º Círculo -> 2º Círculo... + Inatos Raciais)
    inatos_raciais = list(magias.get("feiticos_inatos_raciais") or [])
    if magias.get("conjurador") or inatos_raciais:
        itens_magias: list[dict[str, str]] = []
        grupos_grimorio: list[dict[str, Any]] = []
        descricoes_mapa = mapa_magias()
        resumo_conjuracao = ""

        if magias.get("conjurador"):
            espacos = magias.get("espacos_por_circulo", {})
            resumo_esp = ", ".join(
                ("Truques (N0)" if str(c) == "0" else f"{c}º círc.") + f": {espacos[c]['total']}/dia"
                for c in sorted(espacos.keys(), key=int)
            )
            prep = magias.get("preparacao")
            mapa_prep = {
                "grimorio": "Preparação: Grimório",
                "oracao": "Preparação: Oração/Prece",
                "meditacao": "Preparação: Meditação",
            }
            if isinstance(prep, dict):
                prep_txt = str(prep.get("descricao") or prep.get("resumo") or "").strip()
            elif isinstance(prep, str) and prep.strip():
                prep_txt = mapa_prep.get(prep.strip().lower(), f"Preparação: {prep.strip()}")
            else:
                prep_txt = ""

            partes_resumo = [
                f"Tradição: {str(magias.get('tradicao') or '').capitalize()}",
                f"Atributo-chave: {str(magias.get('atributo_conjuracao') or '').upper()} ({magias.get('valor_atributo_conjuracao', '')})",
            ]
            if prep_txt:
                partes_resumo.append(prep_txt.rstrip("."))
            if resumo_esp:
                partes_resumo.append(f"Espaços diários: {resumo_esp}")
            resumo_conjuracao = " | ".join(partes_resumo)

            itens_magias.append({"titulo": "Regras de Conjuração da Classe", "descricao": resumo_conjuracao + "."})

            por_circ = magias.get("feiticos_por_circulo", {})

            fontes_conj: list[dict[str, Any]] = []
            if modo_classe != "simples":
                sub_conjs = magias.get("conjuracoes_por_classe")
                if isinstance(sub_conjs, list) and sub_conjs:
                    fontes_conj = sub_conjs
                else:
                    cid_unica = str(magias.get("classe_conjuradora_id") or "")
                    cnome_unica = str(magias.get("classe_conjuradora_nome") or "")
                    if not cid_unica:
                        for c_obj in classes_objs:
                            if c_obj.get("conjurador"):
                                cid_unica = str(c_obj.get("id") or "")
                                cnome_unica = str(c_obj.get("nome") or "")
                                break
                    if cid_unica:
                        fontes_conj = [
                            {
                                "classe_conjuradora_id": cid_unica,
                                "classe_conjuradora_nome": cnome_unica or todas_classes.get(cid_unica, {}).get("nome", cid_unica),
                                "espacos_por_circulo": espacos,
                                "feiticos_por_circulo": por_circ,
                            }
                        ]

            for circ in sorted(por_circ.keys(), key=int):
                lista_circ = por_circ.get(circ, [])
                if not lista_circ:
                    continue
                info_esp = espacos.get(str(circ))
                esp_tag = ""
                if info_esp:
                    bonus_tag = f" (+{info_esp['bonus_atributo']} bônus)" if info_esp.get("bonus_atributo") else ""
                    esp_tag = f" — {info_esp['total']} espaços/dia{bonus_tag}"
                titulo_grupo = (
                    f"Truques (Nível 0){esp_tag}"
                    if str(circ) == "0"
                    else f"{circ}º Círculo{esp_tag}"
                )

                itens_grupo: list[dict[str, str]] = []
                for f in lista_circ:
                    item_g, item_p = _montar_item_magia_grimorio(f, str(circ), descricoes_mapa)
                    itens_grupo.append(item_g)
                    itens_magias.append(item_p)

                subgrupos_circ: list[dict[str, Any]] = []
                if fontes_conj:
                    for fonte in fontes_conj:
                        lista_sub = (fonte.get("feiticos_por_circulo") or {}).get(str(circ)) or []
                        if not lista_sub:
                            continue
                        cid_f = str(fonte.get("classe_conjuradora_id") or "")
                        cnome_f = str(
                            fonte.get("classe_conjuradora_nome")
                            or todas_classes.get(cid_f, {}).get("nome", cid_f)
                        )
                        info_esp_sub = (fonte.get("espacos_por_circulo") or {}).get(str(circ))
                        esp_sub_tag = ""
                        if info_esp_sub:
                            bonus_sub = (
                                f" (+{info_esp_sub['bonus_atributo']} bônus)"
                                if info_esp_sub.get("bonus_atributo")
                                else ""
                            )
                            esp_sub_tag = f" — {info_esp_sub['total']} espaços/dia{bonus_sub}"
                        papel = _rotulo_papel_classe_grimorio(
                            cid=cid_f,
                            classes_ids=classes_ids,
                            modo_classe=modo_classe,
                            nivel_apoio=nivel_apoio,
                            nivel_entrada_apoio=nivel_entrada_apoio,
                        )
                        itens_sub = [
                            _montar_item_magia_grimorio(f, str(circ), descricoes_mapa)[0]
                            for f in lista_sub
                        ]
                        subgrupos_circ.append(
                            {
                                "classe_id": cid_f,
                                "classe_nome": cnome_f,
                                "papel": papel,
                                "titulo": f"{cnome_f} ({papel}){esp_sub_tag}",
                                "itens": itens_sub,
                            }
                        )

                grupo_entry: dict[str, Any] = {
                    "circulo": str(circ),
                    "titulo": titulo_grupo,
                    "itens": itens_grupo,
                }
                if subgrupos_circ:
                    grupo_entry["subgrupos"] = subgrupos_circ
                grupos_grimorio.append(grupo_entry)

        if inatos_raciais:
            itens_inatos_g: list[dict[str, str]] = []
            for f in inatos_raciais:
                item_g, item_p = _montar_item_magia_grimorio(f, "0", descricoes_mapa)
                itens_inatos_g.append(item_g)
                itens_magias.append(item_p)
            grupos_grimorio.append(
                {
                    "circulo": "inatos",
                    "titulo": "Feitiços Inatos (Gnomo — 1x/dia, Nv. Conjurador 1)",
                    "itens": itens_inatos_g,
                }
            )
            if not resumo_conjuracao:
                resumo_conjuracao = "Feitiços Inatos (Gnomo): conjurados 1x/dia como conjurador de nível 1."

        if itens_magias:
            secoes.append(
                {
                    "id": "magias",
                    "titulo": "Grimório — Magias e Feitiços",
                    "resumo_conjuracao": resumo_conjuracao,
                    "grupos": grupos_grimorio,
                    "itens": itens_magias,
                }
            )

    # 4. Outras Particularidades
    itens_part: list[dict[str, str]] = []
    conceito = cab.get("conceito") if isinstance(cab.get("conceito"), dict) else None
    if conceito:
        atrs_txt = ", ".join(conceito.get("atributos_destaque") or [])
        partes_conc = [str(conceito.get("descricao") or "").strip()]
        if atrs_txt:
            partes_conc.append(f"Atributos priorizados: {atrs_txt}.")
        if conceito.get("equipamentos_resumo"):
            partes_conc.append(f"Equipamentos: {conceito['equipamentos_resumo']}.")
        if conceito.get("foco"):
            partes_conc.append(f"Foco: {conceito['foco']}.")
        itens_part.append(
            {
                "titulo": f"Conceito & Papel na Mesa — {conceito.get('nome', '')}",
                "descricao": " ".join(p for p in partes_conc if p),
            }
        )

    if classes_objs:
        if modo_classe == "simples" or len(classes_objs) == 1:
            armas_c = classe.get("armas") or {}
            armad_c = classe.get("armaduras") or {}
            armas_lista = ", ".join(armas_c.get("lista") or ["Conforme classe"])
            if armas_c.get("observacao"):
                armas_lista += f" ({armas_c['observacao']})"
            armad_lista = ", ".join(armad_c.get("lista") or ["Conforme classe"])
            if armad_c.get("observacao"):
                armad_lista += f" ({armad_c['observacao']})"
            disp_perm = classe.get("disposicao") or "Qualquer"
            itens_part.append(
                {
                    "titulo": "Proficiências e Disposição da Classe",
                    "descricao": f"Armas: {armas_lista}. Armaduras: {armad_lista}. Disposição permitida: {disp_perm}.",
                }
            )
        else:
            partes_prof = []
            for cls_o in classes_objs:
                ac = ", ".join((cls_o.get("armas") or {}).get("lista") or ["Conforme classe"])
                am = ", ".join((cls_o.get("armaduras") or {}).get("lista") or ["Nenhuma"])
                partes_prof.append(f"{cls_o['nome']}: Armas ({ac}) / Armaduras ({am})")
            if modo_classe == "classe_e_meia_tardia":
                ent_txt = f"Nv. {nivel_entrada_apoio}" if nivel_entrada_apoio is not None else "pós-Nv. 1"
                regra_extra = (
                    f"Em Classe-e-Meia Tardia (apoio adotado no {ent_txt}, atualmente Nv. {nivel_apoio if nivel_apoio is not None else 0}), "
                    "preserva o PV/DV até a entrada, usa o melhor BpA e armas de ambas, escudos apenas da principal, e soma +50% do XP da apoio apenas nos níveis posteriores à entrada."
                )
            elif modo_classe == "classe_e_meia":
                regra_extra = "Em Classe-e-Meia, usa o melhor BpA e armas de ambas, mas escudos apenas se permitidos pela classe principal."
            else:
                regra_extra = "Em Multiclasse, pode usar armas e armaduras de qualquer uma das classes combinadas; Magos/Ilusionistas de armadura concedem bônus na JP dos alvos igual à CA base da armadura."
            itens_part.append(
                {
                    "titulo": f"Regras de {cab.get('rotulo_modo_classe', 'Combinação de Classes')}",
                    "descricao": f"{regra_extra} Proficiências: " + " | ".join(partes_prof) + ".",
                }
            )

    if attrs_det:
        prims = []
        secs = []
        extras_me = []
        for k in ORDEM_ATRIBUTOS:
            a = attrs_det.get(k)
            if not a:
                continue
            jps = ", ".join(a.get("jogadas_protecao", []))
            bl = f"{a['sigla']} {a['valor']} ({fmt_mod(a['modificador'])}; JP: {jps})"
            if a.get("primario"):
                prims.append(bl)
            else:
                secs.append(bl)
            if a.get("bonus_extra_teste"):
                extras_me.append(f"+{a['bonus_extra_teste']} em testes de {a['sigla']} (Linhagem Humana)")
        txt_siege = f"Primários (CB 12): {'; '.join(prims) or '—'}. Secundários (CB 18): {'; '.join(secs) or '—'}."
        if extras_me:
            txt_siege += " " + "; ".join(extras_me) + "."
        itens_part.append({"titulo": "Sistema SIEGE & Jogadas de Proteção", "descricao": txt_siege})

    comb = ficha.get("combate") or {}
    ca = comb.get("ca") or {}
    if ca:
        mod_des_ca = int(ca.get("mod_destreza", 0))
        txt_ca = (
            f"CA {ca.get('total', 10)} = 10 + Armadura {ca.get('armadura', 0)} + Escudo {ca.get('escudo', 0)} "
            f"{fmt_parcela_des_ca(mod_des_ca)} + Magia {ca.get('magia', 0)} + Var {ca.get('var', 0)}. "
            "Em C&C, o modificador de Destreza positivo soma na CA e o modificador negativo subtrai da CA (DES 9–12 = 0)."
        )
        if ca.get("perdeu_des_por_sobrecarga") or mod_des_ca < 0:
            txt_ca += " Sobrecarga remove apenas bônus positivo de DES; penalidades negativas continuam subtraindo."
        itens_part.append({"titulo": "Classe de Armadura (CA) & Destreza", "descricao": txt_ca})

    sc = eq.get("sobrecarga") or {}
    if sc:
        guardados = [
            f"{it['nome']} -> {it['guardado_em']}"
            for it in eq.get("todos_itens_resumo", [])
            if it.get("guardado_em")
        ]
        txt_mov = (
            f"Movimento base: {fmt_movimento(cab.get('movimento_base_m', cab.get('movimento_m', 9)))} | "
            f"Movimento atual: {fmt_movimento(cab.get('movimento_m', 9))}. "
            f"CS {sc.get('categoria_sobrecarga_cs')} (Carregado até {sc.get('limite_carregado')}) | "
            f"SB efetiva: {sc.get('sb_total')} (bruta {sc.get('sb_bruta', sc.get('sb_total'))}) -> "
            f"{sc.get('categoria_nome')} ({sc.get('efeito')})"
        )
        if guardados:
            txt_mov += " Itens acomodados em recipientes (não somam SB): " + "; ".join(guardados) + "."
        itens_part.append({"titulo": "Movimento & Regras de Sobrecarga (SB)", "descricao": txt_mov})

    extras_notas: list[str] = []
    if cab.get("idiomas"):
        extras_notas.append("Idiomas conhecidos: " + ", ".join(cab["idiomas"]) + ".")
    if notas.get("itens_magicos"):
        extras_notas.append("Itens Mágicos: " + ", ".join(str(x) for x in notas["itens_magicos"]) + ".")
    if notas.get("pocoes"):
        extras_notas.append("Poções: " + ", ".join(str(x) for x in notas["pocoes"]) + ".")
    if notas.get("anotacoes"):
        extras_notas.append("Anotações: " + str(notas["anotacoes"]) + ".")
    if extras_notas:
        itens_part.append({"titulo": "Idiomas, Itens Especiais & Anotações", "descricao": " ".join(extras_notas)})

    if itens_part:
        secoes.append({"id": "particularidades", "titulo": "Outras Particularidades", "itens": itens_part})

    return secoes
