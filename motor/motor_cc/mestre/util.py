"""Utilitários e validações compartilhadas entre os geradores da Área do Mestre (C&C)."""

from __future__ import annotations

from typing import Any, Iterable

LIMITE_QUANTIDADE = 20


def validar_inteiro(valor: Any, nome: str, minimo: int, maximo: int) -> int:
    """Garante que `valor` seja `int` (excluindo `bool`) dentro de `[minimo, maximo]`."""
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError(f"{nome} deve ser um número inteiro entre {minimo} e {maximo}.")
    if valor < minimo or valor > maximo:
        raise ValueError(f"{nome} deve ser um número inteiro entre {minimo} e {maximo}.")
    return valor


def validar_quantidade(quantidade: Any, limite: int = LIMITE_QUANTIDADE) -> int:
    """Valida a quantidade de itens sorteados por requisição (`1..limite`)."""
    return validar_inteiro(quantidade, "Quantidade", 1, limite)


def deduplicar_textos(itens: Iterable[Any]) -> list[str]:
    """Remove strings vazias e duplicadas (case-insensitive), preservando a ordem original."""
    vistos: set[str] = set()
    saida: list[str] = []
    for item in itens:
        limpo = str(item).strip()
        chave = limpo.casefold()
        if limpo and chave not in vistos:
            vistos.add(chave)
            saida.append(limpo)
    return saida
