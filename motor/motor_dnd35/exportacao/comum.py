"""Funções auxiliares compartilhadas pelos exportadores de Dungeons & Dragons 3.5."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from motor.motor_dnd35.dados import mapa_pericias, mapa_talentos
from motor.motor_dnd35.equipamentos import mapa_armas

NOMES_ATRIBUTOS_COMPLETOS = {
    "forca": ("FOR", "Força"),
    "destreza": ("DES", "Destreza"),
    "constituicao": ("CON", "Constituição"),
    "inteligencia": ("INT", "Inteligência"),
    "sabedoria": ("SAB", "Sabedoria"),
    "carisma": ("CAR", "Carisma"),
}


def nome_arquivo_seguro_dnd35(
    nome: str | None,
    classe: str | None,
    nivel: int,
    extensao: str,
) -> str:
    """Gera nome de arquivo seguro (ASCII/slug) para download da ficha D&D 3.5."""
    base = f"{nome or 'personagem'}_{classe or 'classe'}_nv{int(nivel)}"
    sem_acento = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", sem_acento.lower()).strip("_")
    ext = extensao.lstrip(".").lower()
    return f"ficha_dnd35_{slug}.{ext}"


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


def fmt_peso(kg: float | int) -> str:
    """Formata peso em kg para exibição limpa (preservando até 2 casas decimais)."""
    f = float(kg)
    if f.is_integer():
        return f"{int(f)} kg"
    texto = f"{round(f, 2):.2f}".rstrip("0").rstrip(".")
    return f"{texto.replace('.', ',')} kg"


def fmt_graduacao(valor: float | int) -> str:
    """Formata graduações (inteiro ou .5)."""
    f = float(valor)
    if f.is_integer():
        return str(int(f))
    return f"{f:.1f}".rstrip("0").rstrip(".")


def formatar_metodo_atributos(cabecalho: dict[str, Any]) -> str:
    """Retorna rótulo legível do método de atributos estampado no cabeçalho."""
    nome = str(cabecalho.get("metodo_atributos_nome") or "").strip()
    if nome:
        return nome
    return str(cabecalho.get("metodo_atributos") or "Manual")


def salvar_pdf_somente_leitura(doc: Any, pymupdf_mod: Any) -> bytes:
    """Grava o PDF com trava de edição (somente leitura AES-256), permitindo imprimir e copiar."""
    perm = int(
        pymupdf_mod.PDF_PERM_PRINT
        | pymupdf_mod.PDF_PERM_COPY
        | pymupdf_mod.PDF_PERM_ACCESSIBILITY
    )
    return doc.tobytes(
        garbage=3,
        deflate=True,
        encryption=pymupdf_mod.PDF_ENCRYPT_AES_256,
        owner_pw="dnd35-ficha-trava-edicao",
        user_pw="",
        permissions=perm,
    )


def extrair_parcelas_ca(ficha: dict[str, Any]) -> dict[str, int]:
    """Extrai as parcelas numéricas oficiais da Classe de Armadura para exibição e PDF."""
    ca = ficha["combate"]["ca"]
    eq = ficha["combate"]["equipamento_carga"]
    ativos = (ca.get("detalhes") or {}).get("normal", {}).get("ativos") or []

    armadura = int((eq.get("armadura") or {}).get("bonus_ca") or 0)
    escudo = int((eq.get("escudo") or {}).get("bonus_ca") or 0)
    destreza = int(ca.get("destreza_aplicada") or 0)
    tamanho = 0
    arm_nat = 0
    deflexao = 0
    outros = 0

    for item in ativos:
        tipo = str(item.get("tipo") or "")
        fonte = str(item.get("fonte") or "")
        val = int(item.get("valor") or 0)
        if fonte == "Destreza" or tipo in {"armadura", "escudo"}:
            continue
        if tipo == "tamanho":
            tamanho += val
        elif tipo == "armadura_natural":
            arm_nat += val
        elif tipo == "deflexao":
            deflexao += val
        else:
            outros += val

    return {
        "normal": int(ca["normal"]),
        "toque": int(ca["toque"]),
        "surpreso": int(ca["surpreso"]),
        "armadura": armadura,
        "escudo": escudo,
        "destreza": destreza,
        "tamanho": tamanho,
        "armadura_natural": arm_nat,
        "deflexao": deflexao,
        "outros": outros,
    }


def _resolver_alvo_talento(tid: str, alvo_id: str, arm_map: dict[str, Any], per_map: dict[str, Any]) -> str:
    chave = str(alvo_id or "").strip().lower()
    if not chave:
        return ""
    if tid in {"foco_em_arma", "especializacao_em_arma"}:
        if chave == "ataque_desarmado":
            return "Ataque Desarmado"
        return str((arm_map.get(chave) or {}).get("nome") or chave)
    if tid == "foco_em_pericia":
        return str((per_map.get(chave) or {}).get("nome") or chave)
    return chave


def coletar_talentos_detalhados(ficha: dict[str, Any]) -> list[dict[str, Any]]:
    """Resolve os IDs de talentos da ficha com nome, especialização, resumo e página do livro."""
    cat = mapa_talentos()
    tal_bloco = ficha.get("talentos") or {}
    esp = tal_bloco.get("talentos_especializacoes") or {}
    arm_map = mapa_armas() if (esp.get("foco_em_arma") or esp.get("especializacao_em_arma")) else {}
    per_map = mapa_pericias() if esp.get("foco_em_pericia") else {}
    idx_por_tid: dict[str, int] = {}

    saida: list[dict[str, Any]] = []
    for tid in tal_bloco.get("talentos_finais") or []:
        tal = cat.get(tid)
        nome_base = tal["nome"] if tal else tid
        lista_alvos = esp.get(tid)
        alvo_nome = ""
        if isinstance(lista_alvos, list) and lista_alvos:
            idx = idx_por_tid.get(tid, 0)
            idx_por_tid[tid] = idx + 1
            if idx < len(lista_alvos):
                alvo_nome = _resolver_alvo_talento(tid, lista_alvos[idx], arm_map, per_map)
        elif isinstance(lista_alvos, str) and lista_alvos.strip():
            alvo_nome = _resolver_alvo_talento(tid, lista_alvos, arm_map, per_map)

        nome_exib = f"{nome_base} ({alvo_nome})" if alvo_nome else nome_base
        if tal:
            saida.append(
                {
                    "id": tal["id"],
                    "nome": nome_exib,
                    "tipo": tal.get("tipo") or "geral",
                    "resumo": tal.get("resumo") or "",
                    "paginas_livro": tal.get("paginas_livro"),
                }
            )
        else:
            saida.append({"id": tid, "nome": nome_exib, "tipo": "geral", "resumo": "", "paginas_livro": None})
    return saida


def coletar_habilidades_classe(ficha: dict[str, Any]) -> list[dict[str, Any]]:
    """Extrai as habilidades de classe acumuladas até o nível atual da ficha."""
    cls = ficha.get("classe") or {}
    return list(cls.get("habilidades_classe") or cls.get("habilidades_nivel_1") or [])


def formatar_regra_pv(ficha: dict[str, Any]) -> str:
    """Retorna rótulo legível da regra de Pontos de Vida usada na ficha."""
    pv = (ficha.get("classe") or {}).get("pv") or {}
    cab = ficha.get("cabecalho") or {}
    return str(pv.get("rotulo_pv") or cab.get("rotulo_pv") or pv.get("regra_pv") or "").strip()


def coletar_tracos_raciais(ficha: dict[str, Any]) -> list[dict[str, Any]]:
    """Extrai a lista de traços raciais da ficha com segurança."""
    bloco = ficha.get("classe", {}).get("tracos_raciais")
    if isinstance(bloco, dict):
        return list(bloco.get("tracos_raciais") or [])
    if isinstance(bloco, list):
        return list(bloco)
    return []


def coletar_idiomas(ficha: dict[str, Any]) -> list[str]:
    """Extrai os idiomas iniciais e saldos adicionais por Inteligência / Falar Idioma."""
    bloco = ficha.get("classe", {}).get("tracos_raciais")
    idiomas: list[str] = []
    escolhidos: list[str] = []
    extras_int = 0
    if isinstance(bloco, dict):
        idiomas = [str(i) for i in (bloco.get("idiomas_basicos") or []) if str(i).strip()]
        escolhidos = [str(i) for i in (bloco.get("idiomas_escolhidos") or []) if str(i).strip()]
        extras_int = int(bloco.get("idiomas_adicionais_qtd") or 0)
    if not idiomas:
        idiomas = ["Comum"]

    for item in escolhidos:
        if item not in idiomas:
            idiomas.append(item)

    falar_per = (ficha.get("pericias", {}).get("pericias") or {}).get("falar_idioma") or {}
    extras_per = int(falar_per.get("graduacao_efetiva") or 0)

    cobertos = len(escolhidos)
    rest_int = max(0, extras_int - cobertos)
    sobra_cobertos = max(0, cobertos - extras_int)
    rest_per = max(0, extras_per - sobra_cobertos)

    if rest_int > 0:
        idiomas.append(f"+{rest_int} adicional(is) por INT")
    if rest_per > 0:
        idiomas.append(f"+{rest_per} por Falar Idioma")
    return idiomas


def obter_falha_arcana_efetiva(ficha: dict[str, Any]) -> tuple[int, str]:
    """Retorna (percentual_efetivo, nota_explicativa) alinhado entre Equipamentos e Magias."""
    mag = ficha.get("magia") or {}
    eq = (ficha.get("combate") or {}).get("equipamento_carga") or {}
    bruta = int(eq.get("falha_magia_arcana_pct") or 0)

    if not mag.get("conjura"):
        return (0, "não conjurador") if bruta > 0 else (0, "")
    if str(mag.get("tipo") or "").lower() != "arcana":
        return (0, "conjuração divina") if bruta > 0 else (0, "")

    efetiva = int(mag.get("falha_magia_arcana_pct") or 0)
    if efetiva == 0 and bruta > 0:
        return (0, "isento: Bardo em armadura leve")
    return (efetiva, "")


def coletar_condicionais_resistencias(ficha: dict[str, Any]) -> list[str]:
    """Agrupa textos únicos de bônus condicionais em Testes de Resistência."""
    vistos: set[str] = set()
    itens: list[str] = []
    res_map = ficha.get("classe", {}).get("resistencias") or {}
    for nome_tr, rotulo in (("fortitude", "Fort"), ("reflexos", "Ref"), ("vontade", "Von")):
        conds = (res_map.get(nome_tr) or {}).get("calculo", {}).get("condicionais") or []
        for c in conds:
            txt = f"{fmt_mod(c['valor'])} {c.get('condicao') or ''} ({c.get('fonte') or rotulo})".strip()
            if txt not in vistos:
                vistos.add(txt)
                itens.append(txt)
    return itens


def formatar_magias_resumo(ficha: dict[str, Any]) -> dict[str, Any]:
    """Consolida o bloco de magias da ficha para os exportadores."""
    mag = ficha.get("magia") or {}
    if not mag.get("conjura"):
        return {"conjura": False, "motivo": mag.get("motivo") or "Sem conjuração neste nível."}

    estilo = str(mag.get("estilo") or "")
    espacos = mag.get("espacos_por_circulo") or {}
    conhecidas = mag.get("conhecidas_sugeridas") or {}
    preparadas = mag.get("preparadas_sugeridas") or {}

    circulos: list[dict[str, Any]] = []
    for circ_str in sorted(espacos.keys(), key=lambda x: int(x)):
        dados = espacos[circ_str]
        conh_lista = conhecidas.get(circ_str) or []
        prep_lista = preparadas.get(circ_str) or []
        circulos.append(
            {
                "circulo": int(circ_str),
                "espacos_total": int(dados.get("espacos_total") or 0),
                "espacos_base": int(dados.get("espacos_base") or 0),
                "espacos_bonus": int(dados.get("espacos_bonus") or 0),
                "espacos_dominio": int(dados.get("espacos_dominio") or 0),
                "cd": dados.get("cd"),
                "bloqueado": bool(dados.get("bloqueado_por_atributo")),
                "sem_espacos_bonus": bool(dados.get("sem_espacos_bonus")),
                "atributo_minimo": int(dados.get("atributo_minimo") or 10),
                "conhecidas": conh_lista,
                "preparadas": prep_lista,
            }
        )

    return {
        "conjura": True,
        "tipo": mag.get("tipo") or "",
        "estilo": estilo,
        "atributo_chave": mag.get("atributo_chave") or "",
        "valor_atributo": int(mag.get("valor_atributo") or 10),
        "mod_atributo": int(mag.get("mod_atributo") or 0),
        "falha_arcana_pct": int(mag.get("falha_magia_arcana_pct") or 0),
        "dominios": mag.get("dominios") or [],
        "magias_dominio_preparadas": mag.get("magias_dominio_preparadas") or {},
        "circulos": circulos,
        "magias_conhecidas_max": mag.get("magias_conhecidas_max"),
    }
