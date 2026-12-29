"""Escudo do CK: Rolador de Dados (d4–d100) e Referência SIEGE da Área do Mestre de C&C."""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.dados import carregar_introducao
from motor.motor_cc.mestre.contrato import criar_resultado

DADOS_VALIDOS = (4, 6, 8, 10, 12, 20, 100)
MODOS_ROLAGEM = ("soma", "vantagem", "desvantagem")
ROTULOS_MODO_ROLAGEM = {
    "soma": "Soma",
    "vantagem": "Vantagem",
    "desvantagem": "Desvantagem",
}
MAX_QUANTIDADE_DADOS = 20
MAX_MODIFICADOR = 100


def _validar_inteiro(valor: Any, nome: str, minimo: int, maximo: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError(f"{nome} deve ser um número inteiro entre {minimo} e {maximo}.")
    if valor < minimo or valor > maximo:
        raise ValueError(f"{nome} deve ser um número inteiro entre {minimo} e {maximo}.")
    return valor


def referencia_escudo() -> dict[str, Any]:
    """Retorna os dados oficiais de `dados/cc/introducao.json` para o Escudo SIEGE."""
    intro = carregar_introducao()
    return {
        "dados_validos": list(DADOS_VALIDOS),
        "modos_rolagem": [
            {"id": m, "rotulo": ROTULOS_MODO_ROLAGEM[m]}
            for m in MODOS_ROLAGEM
        ],
        "sistema_siege": intro.get("sistema_siege", {}),
        "tabela_modificadores": intro.get("atributos", {}).get("tabela_modificadores", []),
        "classes_introducao": intro.get("classes_introducao", {}),
    }


def _formatar_mod(mod: int) -> str:
    if mod > 0:
        return f" + {mod}"
    if mod < 0:
        return f" - {abs(mod)}"
    return ""


def rolar_dados_mestre(
    lados: int = 20,
    quantidade: int = 1,
    modificador: int = 0,
    modo: str = "soma",
    rng: random.Random | None = None,
) -> list[dict[str, Any]]:
    """Rola dados d4–d100 com modificador e modo (soma/vantagem/desvantagem) no contrato único."""
    lados_int = _validar_inteiro(lados, "Dado", 1, 100)
    if lados_int not in DADOS_VALIDOS:
        raise ValueError(f"Dado inválido: d{lados_int}. Use um de {DADOS_VALIDOS}.")

    qtd_int = _validar_inteiro(quantidade, "Quantidade", 1, MAX_QUANTIDADE_DADOS)
    mod_int = _validar_inteiro(modificador, "Modificador", -MAX_MODIFICADOR, MAX_MODIFICADOR)

    modo_norm = str(modo or "soma").strip().lower()
    if modo_norm not in MODOS_ROLAGEM:
        raise ValueError(f"Modo inválido: {modo!r}. Use soma, vantagem ou desvantagem.")

    gerador = rng if rng is not None else random.Random()
    qtd_rolada = 2 if (modo_norm != "soma" and qtd_int == 1) else qtd_int
    rolagens = [gerador.randint(1, lados_int) for _ in range(qtd_rolada)]

    if modo_norm == "vantagem":
        base = max(rolagens)
    elif modo_norm == "desvantagem":
        base = min(rolagens)
    else:
        base = sum(rolagens)

    total = base + mod_int
    formula = f"{qtd_rolada}d{lados_int}{_formatar_mod(mod_int)} ({ROTULOS_MODO_ROLAGEM[modo_norm]})"

    sufixo_crit = ""
    if lados_int == 20 and (modo_norm != "soma" or qtd_int == 1):
        if base == 20:
            sufixo_crit = " — Crítico!"
        elif base == 1:
            sufixo_crit = " — Falha Crítica!"

    titulo = f"Resultado: {total}{sufixo_crit}"
    blocos: list[dict[str, Any]] = [
        {"rotulo": "Dados", "valor": ", ".join(str(v) for v in rolagens)},
        {"rotulo": "Base", "valor": str(base)},
    ]
    if mod_int != 0:
        blocos.append({"rotulo": "Modificador", "valor": f"+{mod_int}" if mod_int > 0 else str(mod_int)})

    return [
        criar_resultado(
            ferramenta="escudo",
            titulo=titulo,
            subtitulo=formula,
            blocos=blocos,
            parametros={
                "lados": lados_int,
                "quantidade": qtd_int,
                "modificador": mod_int,
                "modo": modo_norm,
            },
        )
    ]
