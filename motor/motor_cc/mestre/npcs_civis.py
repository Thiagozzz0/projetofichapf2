"""Gerador e catálogo de NPCs Civis / PdMs da Área do Mestre (Castle Keeper) de C&C."""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.dados import carregar_nomes, pool_alcunhas_cc
from motor.motor_cc.mestre.contrato import criar_resultado
from motor.motor_cc.mestre.dados import _ler_json
from motor.motor_cc.mestre.nomes import LIMITE_QUANTIDADE

GENEROS_NPC = ("aleatorio", "masculino", "feminino")
ROTULOS_GENERO = {
    "aleatorio": "Aleatório",
    "masculino": "Masculino",
    "feminino": "Feminino",
}


def carregar_dados_npcs_civis() -> dict[str, Any]:
    """Lê e mantém em cache o banco `dados/cc/mestre/npcs_civis.json`."""
    return _ler_json("npcs_civis.json")


def _deduplicar(itens: list[str]) -> list[str]:
    vistos: set[str] = set()
    saida: list[str] = []
    for item in itens:
        limpo = str(item).strip()
        chave = limpo.casefold()
        if limpo and chave not in vistos:
            vistos.add(chave)
            saida.append(limpo)
    return saida


def _sortear_tabela_4x20(tabela: dict[str, Any], rng: random.Random) -> list[str]:
    """Sorteia 1 entrada (1d4 coluna, 1d20 linha). No 20, joga mais duas vezes sem repetir coluna."""
    colunas: dict[str, list[str]] = tabela["colunas"]
    chaves_disponiveis = [str(k) for k in colunas.keys() if colunas.get(k)]
    rng.shuffle(chaves_disponiveis)
    max_itens = len(chaves_disponiveis)

    escolhidos: list[str] = []
    pendentes = 1
    while pendentes > 0 and len(escolhidos) < max_itens:
        pendentes -= 1
        rolagem = rng.randint(1, 20)
        if rolagem == 20:
            pendentes = min(pendentes + 2, max_itens - len(escolhidos))
            continue
        col_key = chaves_disponiveis[len(escolhidos)]
        itens_col = colunas[col_key]
        idx = min(rolagem - 1, len(itens_col) - 1)
        escolhidos.append(str(itens_col[idx]).strip())

    if not escolhidos and chaves_disponiveis:
        col_key = chaves_disponiveis[0]
        escolhidos.append(str(rng.choice(colunas[col_key])).strip())

    return escolhidos


def _sortear_nome_npc(
    genero: str,
    incluir_alcunha: bool,
    rng: random.Random,
) -> tuple[str, str]:
    """Sorteia nome completo do pool compartilhado `dados/cc/nomes.json`."""
    dados_nomes = carregar_nomes()
    genero_efetivo = rng.choice(("masculino", "feminino")) if genero == "aleatorio" else genero

    primeiros_raw: list[str] = []
    sobrenomes_raw: list[str] = []
    for info in dados_nomes.get("racas", {}).values():
        primeiros_raw.extend(info.get(genero_efetivo, []))
        sobrenomes_raw.extend(info.get("masculino", []))
        sobrenomes_raw.extend(info.get("feminino", []))
        sobrenomes_raw.extend(info.get("crianca", []))

    primeiros = _deduplicar(primeiros_raw)
    sobrenomes = _deduplicar(sobrenomes_raw)

    primeiro = rng.choice(primeiros) if primeiros else "Haldor"
    if not sobrenomes:
        nome = primeiro
    else:
        sobrenome = rng.choice(sobrenomes)
        if len(sobrenomes) > 1:
            while sobrenome.casefold() == primeiro.casefold():
                sobrenome = rng.choice(sobrenomes)
        nome = f"{primeiro} {sobrenome}"

    if incluir_alcunha:
        alcunhas = pool_alcunhas_cc()
        if alcunhas:
            nome = f"{nome} {rng.choice(alcunhas)}"

    return nome, genero_efetivo


def _validar_quantidade(quantidade: Any) -> int:
    if isinstance(quantidade, bool) or not isinstance(quantidade, int):
        raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")
    if quantidade < 1 or quantidade > LIMITE_QUANTIDADE:
        raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")
    return quantidade


def catalogo_npcs_civis() -> dict[str, Any]:
    """Retorna as tabelas completas e opções de filtro para consulta em `/cc/mestre#npcs_civis`."""
    dados = carregar_dados_npcs_civis()
    return {
        "generos": [
            {"id": gid, "rotulo": ROTULOS_GENERO[gid]}
            for gid in GENEROS_NPC
        ],
        "quantidades": [1, 3, 5],
        "profissoes": dados["profissoes"],
        "caracteristicas_fisicas": dados["caracteristicas_fisicas"],
        "personalidades": dados["personalidades"],
    }


def gerar_npcs_civis(
    genero: str = "aleatorio",
    quantidade: int = 1,
    profissao: str = "",
    incluir_alcunha: bool = False,
    rng: random.Random | None = None,
) -> list[dict[str, Any]]:
    """Gera de 1 a 20 NPCs civis no contrato único da Área do Mestre."""
    dados = carregar_dados_npcs_civis()

    genero_norm = str(genero or "aleatorio").strip().lower()
    if genero_norm not in GENEROS_NPC:
        raise ValueError(f"Gênero inválido: {genero!r}. Use aleatorio, masculino ou feminino.")

    qtd = _validar_quantidade(quantidade)
    lista_profissoes: list[dict[str, Any]] = dados["profissoes"]["itens"]
    if not lista_profissoes:
        raise ValueError("Nenhuma profissão disponível em npcs_civis.json.")

    prof_texto = str(profissao or "").strip()
    prof_fixa: dict[str, Any] | None = None
    if prof_texto:
        alvo = prof_texto.casefold()
        for item in lista_profissoes:
            if str(item.get("nome") or "").strip().casefold() == alvo:
                prof_fixa = item
                break
        if prof_fixa is None:
            raise ValueError(f"Profissão não encontrada: {profissao!r}.")

    alcunha_flag = bool(incluir_alcunha)
    gerador = rng if rng is not None else random.Random()
    parametros = {
        "genero": genero_norm,
        "quantidade": qtd,
        "profissao": str(prof_fixa["nome"]).strip() if prof_fixa else "",
        "incluir_alcunha": alcunha_flag,
    }

    resultados: list[dict[str, Any]] = []
    for _ in range(qtd):
        nome, _genero_usado = _sortear_nome_npc(genero_norm, alcunha_flag, gerador)
        prof = prof_fixa if prof_fixa is not None else gerador.choice(lista_profissoes)
        prof_nome = str(prof.get("nome") or "").strip()
        prof_desc = str(prof.get("descricao") or "").strip()

        fisicos = _sortear_tabela_4x20(dados["caracteristicas_fisicas"], gerador)
        personalidades = _sortear_tabela_4x20(dados["personalidades"], gerador)

        subtitulo = f"{prof_nome} — {prof_desc}" if prof_desc else prof_nome
        valor_prof = f"{prof_nome} ({prof_desc})" if prof_desc else prof_nome

        resultados.append(
            criar_resultado(
                ferramenta="npcs_civis",
                titulo=nome,
                subtitulo=subtitulo,
                blocos=[
                    {"rotulo": "Profissão", "valor": valor_prof},
                    {"rotulo": "Aparência", "valor": ", ".join(fisicos)},
                    {"rotulo": "Personalidade", "valor": ", ".join(personalidades)},
                ],
                parametros=parametros,
            )
        )

    return resultados
