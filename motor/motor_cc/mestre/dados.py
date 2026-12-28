"""Carregamento e validação dos dados JSON exclusivos da Área do Mestre (Castle Keeper) de C&C."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent.parent
DIR_DADOS_MESTRE = RAIZ_PROJETO / "dados" / "cc" / "mestre"

STATUS_FERRAMENTA = ("em_breve", "ativo")


@lru_cache(maxsize=32)
def _ler_json(nome_arquivo: str) -> dict[str, Any]:
    caminho = DIR_DADOS_MESTRE / nome_arquivo
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo de dados do Mestre C&C não encontrado: {caminho}")
    return json.loads(caminho.read_text(encoding="utf-8"))


def _validar_registro(registro: dict[str, Any]) -> None:
    secoes = registro.get("secoes")
    ferramentas = registro.get("ferramentas")
    if not isinstance(secoes, list) or not secoes:
        raise ValueError("ferramentas.json: 'secoes' deve ser uma lista não vazia.")
    if not isinstance(ferramentas, list):
        raise ValueError("ferramentas.json: 'ferramentas' deve ser uma lista.")

    ids_secoes = [str(s.get("id") or "") for s in secoes]
    if len(set(ids_secoes)) != len(ids_secoes) or "" in ids_secoes:
        raise ValueError("ferramentas.json: IDs de seções vazios ou duplicados.")

    ids_ferramentas: set[str] = set()
    for ferramenta in ferramentas:
        fid = str(ferramenta.get("id") or "")
        if not fid or fid in ids_ferramentas:
            raise ValueError(f"ferramentas.json: ID de ferramenta vazio ou duplicado ({fid!r}).")
        ids_ferramentas.add(fid)
        if ferramenta.get("secao") not in ids_secoes:
            raise ValueError(f"ferramentas.json: seção inválida na ferramenta {fid!r}.")
        if ferramenta.get("status") not in STATUS_FERRAMENTA:
            raise ValueError(f"ferramentas.json: status inválido na ferramenta {fid!r}.")
        if not str(ferramenta.get("titulo") or "").strip():
            raise ValueError(f"ferramentas.json: título vazio na ferramenta {fid!r}.")


@lru_cache(maxsize=1)
def carregar_registro_ferramentas() -> dict[str, Any]:
    """Lê e valida o registro único dos cards (`dados/cc/mestre/ferramentas.json`)."""
    registro = _ler_json("ferramentas.json")
    _validar_registro(registro)
    return registro


def listar_secoes_com_ferramentas() -> list[dict[str, Any]]:
    """Retorna as seções ordenadas, cada uma com suas ferramentas ordenadas (pronto para a grade de cards)."""
    registro = carregar_registro_ferramentas()
    secoes = sorted(registro["secoes"], key=lambda s: int(s.get("ordem") or 0))
    resultado: list[dict[str, Any]] = []
    for secao in secoes:
        itens = [dict(f) for f in registro["ferramentas"] if f.get("secao") == secao["id"]]
        itens.sort(key=lambda f: int(f.get("ordem") or 0))
        resultado.append({"id": secao["id"], "titulo": secao["titulo"], "ferramentas": itens})
    return resultado
