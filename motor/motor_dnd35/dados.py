"""Carregamento e cache em memória dos dados JSON de Dungeons & Dragons 3.5."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
DIR_DADOS_DND35 = RAIZ_PROJETO / "dados" / "dnd35"
TEMPLATE_PDF_DND35 = DIR_DADOS_DND35 / "templates" / "ficha_oficial_dnd35.pdf"


@lru_cache(maxsize=32)
def _ler_json(nome_arquivo: str) -> dict[str, Any]:
    """Lê e faz cache de um arquivo JSON dentro de ``dados/dnd35``."""
    caminho = DIR_DADOS_DND35 / nome_arquivo
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo de dados D&D 3.5 não encontrado: {caminho}")
    return json.loads(caminho.read_text(encoding="utf-8"))


def carregar_atributos() -> dict[str, Any]:
    """Retorna o conteúdo completo de ``atributos.json``."""
    return _ler_json("atributos.json")


def carregar_classes() -> dict[str, Any]:
    """Retorna o conteúdo completo de ``classes.json``."""
    return _ler_json("classes.json")


def carregar_descricao() -> dict[str, Any]:
    """Retorna o conteúdo completo de ``descricao.json``."""
    return _ler_json("descricao.json")


def carregar_equipamentos() -> dict[str, Any]:
    """Retorna o conteúdo completo de ``equipamentos.json``."""
    return _ler_json("equipamentos.json")


def carregar_estrutura_ficha() -> dict[str, Any]:
    """Retorna o conteúdo completo de ``estrutura_ficha.json``."""
    return _ler_json("estrutura_ficha.json")


def carregar_magias() -> dict[str, Any]:
    """Retorna o conteúdo completo de ``magias.json``."""
    return _ler_json("magias.json")


def carregar_pericias() -> dict[str, Any]:
    """Retorna o conteúdo completo de ``pericias.json``."""
    return _ler_json("pericias.json")


def carregar_racas() -> dict[str, Any]:
    """Retorna o conteúdo completo de ``racas.json``."""
    return _ler_json("racas.json")


def carregar_talentos() -> dict[str, Any]:
    """Retorna o conteúdo completo de ``talentos.json``."""
    return _ler_json("talentos.json")


def _indexar_por_id(itens: tuple[dict[str, Any], ...]) -> dict[str, dict[str, Any]]:
    """Indexa itens pelo campo ``id`` com fallback seguro."""
    return {
        str(item.get("id") or item.get("nome") or idx): item
        for idx, item in enumerate(itens)
    }


@lru_cache(maxsize=1)
def listar_racas() -> tuple[dict[str, Any], ...]:
    """Lista todas as raças básicas do Livro do Jogador 3.5."""
    return tuple(carregar_racas().get("racas", []))


@lru_cache(maxsize=1)
def mapa_racas() -> dict[str, dict[str, Any]]:
    """Mapeia ``id`` -> dicionário da raça."""
    return _indexar_por_id(listar_racas())


@lru_cache(maxsize=1)
def listar_classes() -> tuple[dict[str, Any], ...]:
    """Lista todas as classes básicas do Livro do Jogador 3.5."""
    return tuple(carregar_classes().get("classes", []))


@lru_cache(maxsize=1)
def mapa_classes() -> dict[str, dict[str, Any]]:
    """Mapeia ``id`` -> dicionário da classe."""
    return _indexar_por_id(listar_classes())


@lru_cache(maxsize=1)
def listar_pericias() -> tuple[dict[str, Any], ...]:
    """Lista todas as perícias de ``pericias.json``."""
    return tuple(carregar_pericias().get("pericias", []))


@lru_cache(maxsize=1)
def mapa_pericias() -> dict[str, dict[str, Any]]:
    """Mapeia ``id`` -> dicionário da perícia."""
    return _indexar_por_id(listar_pericias())


@lru_cache(maxsize=1)
def listar_talentos() -> tuple[dict[str, Any], ...]:
    """Lista todos os talentos de ``talentos.json``."""
    return tuple(carregar_talentos().get("talentos", []))


@lru_cache(maxsize=1)
def mapa_talentos() -> dict[str, dict[str, Any]]:
    """Mapeia ``id`` -> dicionário do talento."""
    return _indexar_por_id(listar_talentos())


@lru_cache(maxsize=1)
def listar_magias() -> tuple[dict[str, Any], ...]:
    """Lista todas as magias de ``magias.json``."""
    return tuple(carregar_magias().get("magias", []))


@lru_cache(maxsize=1)
def mapa_magias() -> dict[str, dict[str, Any]]:
    """Mapeia ``id`` -> dicionário da magia."""
    return _indexar_por_id(listar_magias())


@lru_cache(maxsize=1)
def listar_dominios() -> tuple[dict[str, Any], ...]:
    """Lista todos os domínios de clérigo de ``magias.json``."""
    return tuple(carregar_magias().get("dominios", []))


@lru_cache(maxsize=1)
def mapa_dominios() -> dict[str, dict[str, Any]]:
    """Mapeia ``id`` -> dicionário do domínio."""
    return _indexar_por_id(listar_dominios())


@lru_cache(maxsize=1)
def listar_metodos_atributos() -> tuple[dict[str, Any], ...]:
    """Lista os métodos de geração de atributos de ``atributos.json``."""
    return tuple(carregar_atributos().get("metodos", []))


@lru_cache(maxsize=1)
def mapa_metodos_atributos() -> dict[str, dict[str, Any]]:
    """Mapeia ``id`` -> dicionário do método de atributos."""
    return _indexar_por_id(listar_metodos_atributos())


def resumo_catalogo_dnd35() -> dict[str, Any]:
    """Retorna um resumo consolidado das quantidades carregadas do módulo D&D 3.5."""
    equip = carregar_equipamentos()
    return {
        "status": "ok",
        "racas": len(listar_racas()),
        "classes": len(listar_classes()),
        "pericias": len(listar_pericias()),
        "talentos": len(listar_talentos()),
        "magias": len(listar_magias()),
        "dominios": len(listar_dominios()),
        "metodos_atributos": len(listar_metodos_atributos()),
        "armas": len(equip.get("armas", [])),
        "armaduras": len(equip.get("armaduras", [])),
        "escudos": len(equip.get("escudos", [])),
        "template_pdf_disponivel": TEMPLATE_PDF_DND35.exists(),
    }
