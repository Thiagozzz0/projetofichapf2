"""Carregamento e cache em memória dos dados JSON de Castles & Crusades (1ª Ed. Brasileira)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
DIR_DADOS_CC = RAIZ_PROJETO / "dados" / "cc"
TEMPLATE_PDF_CC = DIR_DADOS_CC / "templates" / "ficha_oficial_cc.pdf"

CATEGORIAS_EQUIPAMENTOS = (
    "elmos",
    "armaduras",
    "escudos",
    "armas_corpo_a_corpo",
    "armas_projeteis",
    "transporte_e_arreios",
    "equipamento_geral",
    "roupas",
    "provisoes_e_alojamento",
)


@lru_cache(maxsize=32)
def _ler_json(nome_arquivo: str) -> dict[str, Any]:
    caminho = DIR_DADOS_CC / nome_arquivo
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo de dados C&C não encontrado: {caminho}")
    return json.loads(caminho.read_text(encoding="utf-8"))


def carregar_introducao() -> dict[str, Any]:
    return _ler_json("introducao.json")


def carregar_racas_tendencias() -> dict[str, Any]:
    return _ler_json("racas_tendencias.json")


def carregar_equipamentos() -> dict[str, Any]:
    return _ler_json("equipamentos.json")


def carregar_estrutura_ficha() -> dict[str, Any]:
    return _ler_json("estrutura_ficha.json")


def carregar_nomes_titulos() -> dict[str, Any]:
    return _ler_json("nomes_titulos.json")


def carregar_nomes() -> dict[str, Any]:
    return _ler_json("nomes.json")


@lru_cache(maxsize=1)
def pool_nomes_cc() -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Retorna `(primeiros, sobrenomes)` deduplicados a partir de `dados/cc/nomes.json`."""
    dados = carregar_nomes()
    racas = dados.get("racas", {})

    def _coletar(chaves: tuple[str, ...]) -> tuple[str, ...]:
        vistos: set[str] = set()
        saida: list[str] = []
        for info in racas.values():
            for chave in chaves:
                for item in info.get(chave, []):
                    limpo = str(item).strip()
                    norm = limpo.casefold()
                    if limpo and norm not in vistos:
                        vistos.add(norm)
                        saida.append(limpo)
        return tuple(saida)

    return _coletar(("masculino", "feminino")), _coletar(("masculino", "feminino", "crianca"))


@lru_cache(maxsize=1)
def pool_alcunhas_cc() -> tuple[str, ...]:
    """Retorna apenas as alcunhas neutras deduplicadas de `dados/cc/nomes.json` (ignora `racas`)."""
    alcunhas_raw = carregar_nomes().get("alcunhas", {}).get("neutro", [])
    vistos: set[str] = set()
    saida: list[str] = []
    for item in alcunhas_raw:
        limpo = str(item).strip()
        norm = limpo.casefold()
        if limpo and norm not in vistos:
            vistos.add(norm)
            saida.append(limpo)
    return tuple(saida)


@lru_cache(maxsize=1)
def listar_classes() -> tuple[dict[str, Any], ...]:
    classes: list[dict[str, Any]] = []
    for arq in ("classes01.json", "classes02.json", "classes03.json"):
        dados = _ler_json(arq)
        classes.extend(dados.get("classes", []))
    return tuple(classes)


@lru_cache(maxsize=1)
def mapa_classes() -> dict[str, dict[str, Any]]:
    return {c["id"]: c for c in listar_classes()}


def carregar_multiclasse() -> dict[str, Any]:
    return _ler_json("classes03.json").get("multiclasse_e_classe_e_meia", {})


@lru_cache(maxsize=1)
def listar_racas() -> tuple[dict[str, Any], ...]:
    return tuple(carregar_racas_tendencias().get("racas", []))


@lru_cache(maxsize=1)
def mapa_racas() -> dict[str, dict[str, Any]]:
    return {r["id"]: r for r in listar_racas()}


@lru_cache(maxsize=1)
def listar_disposicoes() -> tuple[dict[str, Any], ...]:
    disp = carregar_racas_tendencias().get("disposicoes", {})
    combinacoes = disp.get("combinacoes", [])
    if isinstance(combinacoes, dict):
        return tuple(combinacoes.values())
    return tuple(combinacoes)


@lru_cache(maxsize=1)
def mapa_disposicoes() -> dict[str, dict[str, Any]]:
    return {d["id"]: d for d in listar_disposicoes()}


def carregar_regras_magia() -> dict[str, Any]:
    return _ler_json("magias01.json").get("regras_gerais_magia", {})


_ALIASES_MAGIAS: dict[str, str] = {
    "abencoar_agua": "abencoar_a_agua",
    "circulo_magico_contra_bem_mal_caos_ou_lei": "circulo_magico",
    "caminhar_no_ar_agua": "caminhar_no_ar_ou_na_agua",
    "criar_mortos_vivos_comuns_e_ext": "criar_mortos_vivos_comuns_e_extraordinario",
    "remover_enfermidade": "remover_enfermidades",
    "convocar_bestas_e_plantas": "convocar_bestas_ou_plantas",
    "transporte_atraves_de_plantas": "transporte_atraves_das_plantas",
    "muralha_elemental_de_terra": "muralha_elemental_da_terra",
    "marca_do_dragao": "marca_de_dragao",
    "armadura_do_dragao": "armadura_de_dragao",
    "sombra_do_dragao": "sombra_de_dragao",
}


def normalizar_id_magia(fid: str) -> str:
    """Converte slugs legados de listas_por_classe para o ID canônico de listar_magias()."""
    chave = str(fid or "").strip()
    return _ALIASES_MAGIAS.get(chave, chave)


@lru_cache(maxsize=1)
def carregar_listas_magias() -> dict[str, dict[str, list[dict[str, Any]]]]:
    brutas = _ler_json("magias01.json").get("listas_por_classe", {})
    normalizadas: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for cid, circs in brutas.items():
        circs_norm: dict[str, list[dict[str, Any]]] = {}
        for circ, lst in (circs or {}).items():
            itens_norm: list[dict[str, Any]] = []
            for ent in (lst or []):
                copia = dict(ent)
                copia["id"] = normalizar_id_magia(ent.get("id", ""))
                itens_norm.append(copia)
            circs_norm[str(circ)] = itens_norm
        normalizadas[str(cid)] = circs_norm
    return normalizadas


@lru_cache(maxsize=1)
def listar_magias() -> tuple[dict[str, Any], ...]:
    magias: list[dict[str, Any]] = []
    for arq in ("magias01.json", "magias02.json", "magias03.json"):
        magias.extend(_ler_json(arq).get("magias", []))
    return tuple(magias)


@lru_cache(maxsize=1)
def mapa_magias() -> dict[str, dict[str, Any]]:
    mapa = {m["id"]: m for m in listar_magias()}
    for alias_id, destino_id in _ALIASES_MAGIAS.items():
        if alias_id not in mapa and destino_id in mapa:
            mapa[alias_id] = mapa[destino_id]
    return mapa


@lru_cache(maxsize=1)
def mapa_todos_equipamentos() -> dict[str, dict[str, Any]]:
    eq = carregar_equipamentos()
    resultado: dict[str, dict[str, Any]] = {}
    for cat in CATEGORIAS_EQUIPAMENTOS:
        for item in eq.get(cat, []):
            copia = dict(item)
            copia["categoria"] = cat
            resultado[item["id"]] = copia
    return resultado


def limpar_cache() -> None:
    _ler_json.cache_clear()
    listar_classes.cache_clear()
    mapa_classes.cache_clear()
    listar_racas.cache_clear()
    mapa_racas.cache_clear()
    listar_disposicoes.cache_clear()
    mapa_disposicoes.cache_clear()
    carregar_listas_magias.cache_clear()
    listar_magias.cache_clear()
    mapa_magias.cache_clear()
    mapa_todos_equipamentos.cache_clear()
    pool_nomes_cc.cache_clear()
    pool_alcunhas_cc.cache_clear()
