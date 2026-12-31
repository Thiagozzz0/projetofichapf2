"""Gerador e catálogo de NPCs Civis / PdMs da Área do Mestre (Castle Keeper) de C&C."""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.dados import carregar_nomes, pool_alcunhas_cc
from motor.motor_cc.mestre.contrato import criar_resultado
from motor.motor_cc.mestre.dados import _ler_json
from motor.motor_cc.mestre.util import deduplicar_textos, validar_quantidade

GENEROS_NPC = ("aleatorio", "masculino", "feminino")
ROTULOS_GENERO = {
    "aleatorio": "Aleatório",
    "masculino": "Masculino",
    "feminino": "Feminino",
}


def carregar_dados_npcs_civis() -> dict[str, Any]:
    """Lê e mantém em cache o banco `dados/cc/mestre/npcs_civis.json`."""
    return _ler_json("npcs_civis.json")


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

    primeiros = deduplicar_textos(primeiros_raw)
    sobrenomes = deduplicar_textos(sobrenomes_raw)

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


def _texto_classe_trabalho(prof: dict[str, Any], classes: dict[str, dict[str, Any]]) -> str:
    """Classe de trabalhador e faixa média cobrada, ex.: `Artesão (diária: 1–2 po)`.

    O `valor` da própria profissão, quando existe, prevalece sobre o da classe.
    """
    classe = classes[prof["classe"]]
    valor = prof.get("valor") or classe["valor"]
    prefixo = "diária: " if classe["cobranca"] == "diaria" else ""
    return f"{classe['nome']} ({prefixo}{valor})"


def _sortear_profissao(
    profissoes: list[dict[str, Any]],
    classes: dict[str, dict[str, Any]],
    classe: str,
    rng: random.Random,
) -> dict[str, Any]:
    """Sorteia a classe pelo `peso` (quando `aleatorio`) e depois uma profissão dela."""
    if classe == "aleatorio":
        classe = rng.choices(list(classes), weights=[c["peso"] for c in classes.values()])[0]
    return rng.choice([p for p in profissoes if p["classe"] == classe])


def _sortear_moedas_bolso(classe: dict[str, Any], rng: random.Random) -> str:
    """Sorteia as moedas nos bolsos conforme as faixas `bolso_moedas` da classe."""
    partes: list[str] = []
    for faixa in classe.get("bolso_moedas", []):
        qtd = rng.randint(int(faixa["min"]), int(faixa["max"]))
        if qtd > 0:
            partes.append(f"{qtd} {faixa['moeda']}")
    return " e ".join(partes) if partes else "Nenhuma moeda"


def _sortear_bolsos(classe: dict[str, Any], objetos: list[str], rng: random.Random) -> str:
    """Combina moedas compatíveis com a classe e um objeto curioso de bolso."""
    moedas = _sortear_moedas_bolso(classe, rng)
    if not objetos:
        return moedas
    objeto = str(rng.choice(objetos)).strip()
    return f"{moedas}; {objeto}" if objeto else moedas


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
        "ganchos": dados["ganchos"],
        "objetos_bolso": dados["objetos_bolso"],
    }


def gerar_npcs_civis(
    genero: str = "aleatorio",
    quantidade: int = 1,
    profissao: str = "",
    incluir_alcunha: bool = False,
    rng: random.Random | None = None,
    classe: str = "aleatorio",
) -> list[dict[str, Any]]:
    """Gera de 1 a 20 NPCs civis no contrato único da Área do Mestre.

    `classe` limita o sorteio a uma classe de trabalhador; uma `profissao` fixa prevalece sobre ela.
    """
    dados = carregar_dados_npcs_civis()

    genero_norm = str(genero or "aleatorio").strip().lower()
    if genero_norm not in GENEROS_NPC:
        raise ValueError(f"Gênero inválido: {genero!r}. Use aleatorio, masculino ou feminino.")

    qtd = validar_quantidade(quantidade)
    lista_profissoes: list[dict[str, Any]] = dados["profissoes"]["itens"]
    if not lista_profissoes:
        raise ValueError("Nenhuma profissão disponível em npcs_civis.json.")

    classes = {c["id"]: c for c in dados["profissoes"]["classes_trabalho"]}
    classe_norm = str(classe or "aleatorio").strip().lower()
    if classe_norm != "aleatorio" and classe_norm not in classes:
        raise ValueError(f"Classe inválida: {classe!r}. Use aleatorio ou uma destas: {', '.join(classes)}.")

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
        classe_norm = "aleatorio"

    alcunha_flag = bool(incluir_alcunha)
    gerador = rng if rng is not None else random.Random()
    parametros = {
        "genero": genero_norm,
        "quantidade": qtd,
        "profissao": str(prof_fixa["nome"]).strip() if prof_fixa else "",
        "classe": classe_norm,
        "incluir_alcunha": alcunha_flag,
    }

    ganchos: list[str] = dados.get("ganchos") or []
    objetos_bolso: list[str] = dados.get("objetos_bolso") or []
    if not ganchos:
        raise ValueError("Nenhum gancho disponível em npcs_civis.json.")
    if not objetos_bolso:
        raise ValueError("Nenhum objeto de bolso disponível em npcs_civis.json.")

    resultados: list[dict[str, Any]] = []
    for _ in range(qtd):
        nome, _genero_usado = _sortear_nome_npc(genero_norm, alcunha_flag, gerador)
        prof = prof_fixa or _sortear_profissao(lista_profissoes, classes, classe_norm, gerador)
        prof_nome = str(prof.get("nome") or "").strip()
        prof_desc = str(prof.get("descricao") or "").strip()

        fisicos = _sortear_tabela_4x20(dados["caracteristicas_fisicas"], gerador)
        personalidades = _sortear_tabela_4x20(dados["personalidades"], gerador)
        gancho = str(gerador.choice(ganchos)).strip()
        bolsos = _sortear_bolsos(classes[prof["classe"]], objetos_bolso, gerador)

        subtitulo = f"{prof_nome} — {prof_desc}" if prof_desc else prof_nome
        valor_prof = f"{prof_nome} ({prof_desc})" if prof_desc else prof_nome

        resultados.append(
            criar_resultado(
                ferramenta="npcs_civis",
                titulo=nome,
                subtitulo=subtitulo,
                blocos=[
                    {"rotulo": "Profissão", "valor": valor_prof},
                    {"rotulo": "Classe", "valor": _texto_classe_trabalho(prof, classes)},
                    {"rotulo": "Aparência", "valor": ", ".join(fisicos)},
                    {"rotulo": "Personalidade", "valor": ", ".join(personalidades)},
                    {"rotulo": "Quer ou esconde", "valor": gancho},
                    {"rotulo": "Nos bolsos", "valor": bolsos},
                ],
                parametros=parametros,
            )
        )

    return resultados
