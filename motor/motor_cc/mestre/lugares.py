"""Gerador extensível de Estabelecimentos e Construções da Área do Mestre (Castle Keeper) de C&C."""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.mestre.contrato import criar_resultado
from motor.motor_cc.mestre.dados import _ler_json
from motor.motor_cc.mestre.nomes import LIMITE_QUANTIDADE

CATEGORIA_PADRAO_LUGARES = "estalagens"
TIPOS_ESTABELECIMENTO = ("aleatorio", "estalagem", "taverna", "taberna", "casa")
FORMATOS_ESTALAGEM = ("aleatorio", "1", "2", "3", "4")

_FEMININOS_EXCECAO = {
    "árvore",
    "arvore",
    "fonte",
    "chave",
    "flor",
    "lótus",
    "lotus",
    "orbe",
    "mão",
    "mao",
    "noite",
    "morte",
    "serpente",
    "mulher",
    "imperatriz",
    "bruxa",
    "rainha",
    "dama",
    "fênix",
    "fenix",
    "hárpia",
    "harpia",
    "sereia",
    "loba",
    "coruja",
    "águia",
    "aguia",
}
_PLURAIS_FEMININOS = {
    "sandálias",
    "braçadeiras",
    "luvas",
    "manoplas",
    "botas",
    "estátuas",
    "garras",
    "presas",
    "runas",
    "moedas",
    "flechas",
    "adagas",
    "esmeraldas",
    "pérolas",
    "sombras",
}


def carregar_dados_lugares() -> dict[str, Any]:
    """Lê e mantém em cache o banco `dados/cc/mestre/lugares.json`."""
    return _ler_json("lugares.json")


def _validar_quantidade(quantidade: Any) -> int:
    if isinstance(quantidade, bool) or not isinstance(quantidade, int):
        raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")
    if quantidade < 1 or quantidade > LIMITE_QUANTIDADE:
        raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")
    return quantidade


def _preposicao_pt(termo: str) -> str:
    """Retorna 'do', 'da', 'dos' ou 'das' conforme o gênero/número aproximado do termo."""
    limpo = str(termo or "").strip()
    if not limpo:
        return "do"
    primeira = limpo.split()[0].casefold()
    if primeira in _PLURAIS_FEMININOS:
        return "das"
    if primeira in _FEMININOS_EXCECAO:
        return "da"
    if primeira.endswith("as") and len(primeira) > 3:
        return "das"
    if primeira.endswith("os") and len(primeira) > 3:
        return "dos"
    if primeira.endswith("a") and not primeira.endswith(("ista", "arca", "mapa")):
        return "da"
    return "do"


def _obter_categoria(dados: dict[str, Any], categoria_id: str) -> dict[str, Any]:
    cat_norm = str(categoria_id or CATEGORIA_PADRAO_LUGARES).strip().lower()
    estabelecimentos = dados.get("estabelecimentos", {})
    cat = estabelecimentos.get(cat_norm)
    if not isinstance(cat, dict) or cat.get("status") != "ativo":
        disponiveis = [k for k, v in estabelecimentos.items() if isinstance(v, dict) and v.get("status") == "ativo"]
        raise ValueError(f"Categoria inválida: {categoria_id!r}. Ativas: {disponiveis}.")
    return cat


def listar_categorias_lugares() -> list[dict[str, Any]]:
    """Lista as categorias ativas de `estabelecimentos` em `lugares.json`."""
    dados = carregar_dados_lugares()
    saida: list[dict[str, Any]] = []
    for cid, cat in dados.get("estabelecimentos", {}).items():
        if isinstance(cat, dict) and cat.get("status") == "ativo":
            saida.append(
                {
                    "id": str(cat.get("id") or cid),
                    "rotulo": str(cat.get("rotulo") or cid),
                    "titulo": str(cat.get("titulo") or cat.get("rotulo") or cid),
                    "prefixos": list(cat.get("prefixos") or []),
                    "formatos": cat.get("formatos") or {},
                    "tabelas": cat.get("tabelas") or {},
                    "instrucoes": str(cat.get("instrucoes") or ""),
                    "exemplos": list(cat.get("exemplos") or []),
                    "dica": str(cat.get("dica") or ""),
                }
            )
    return saida


def catalogo_lugares(categoria: str = CATEGORIA_PADRAO_LUGARES) -> dict[str, Any]:
    """Retorna categorias ativas, opções e tabelas completas de `lugares.json`."""
    dados = carregar_dados_lugares()
    cat = _obter_categoria(dados, categoria)
    prefixos = list(cat.get("prefixos") or [])
    formatos_itens = (cat.get("formatos") or {}).get("itens") or []
    dado_fmt = (cat.get("formatos") or {}).get("dado") or "1d4"

    formatos_opcoes = [{"id": "aleatorio", "rotulo": f"Qualquer Formato ({dado_fmt})"}]
    for item in formatos_itens:
        rid = str(item["rolagem"])
        formatos_opcoes.append({"id": rid, "rotulo": f"{rid}. {item['modelo']}"})

    return {
        "categoria_padrao": CATEGORIA_PADRAO_LUGARES,
        "categorias": listar_categorias_lugares(),
        "categorias_planejadas": list(dados.get("categorias_planejadas") or []),
        "tipos_estabelecimento": [{"id": "aleatorio", "rotulo": "Aleatório"}] + prefixos,
        "formatos_opcoes": formatos_opcoes,
        "quantidades": [1, 3, 5],
        "tavernas": dados["estabelecimentos"].get("estalagens", cat),
    }


def gerar_lugares(
    tipo: str = "aleatorio",
    formato: str = "aleatorio",
    quantidade: int = 1,
    categoria: str = CATEGORIA_PADRAO_LUGARES,
    rng: random.Random | None = None,
) -> list[dict[str, Any]]:
    """Gera de 1 a 20 nomes de estabelecimentos no contrato único da Área do Mestre."""
    dados = carregar_dados_lugares()
    cat_norm = str(categoria or CATEGORIA_PADRAO_LUGARES).strip().lower()
    cat = _obter_categoria(dados, cat_norm)

    prefixos_lista = list(cat.get("prefixos") or [])
    mapa_prefixos = {str(p["id"]).strip().lower(): str(p["rotulo"]).strip() for p in prefixos_lista}
    if not mapa_prefixos:
        raise ValueError(f"Categoria {cat_norm!r} não possui prefixos configurados.")

    tipo_norm = str(tipo or "aleatorio").strip().lower()
    if tipo_norm != "aleatorio" and tipo_norm not in mapa_prefixos:
        raise ValueError(f"Tipo inválido: {tipo!r}. Use aleatorio ou um de {sorted(mapa_prefixos)}.")

    formatos_itens = (cat.get("formatos") or {}).get("itens") or []
    mapa_formatos = {str(item["rolagem"]): item for item in formatos_itens}
    formato_norm = str(formato or "aleatorio").strip().lower()
    if formato_norm != "aleatorio" and formato_norm not in mapa_formatos:
        raise ValueError(f"Formato inválido: {formato!r}. Use aleatorio ou um de {sorted(mapa_formatos)}.")

    qtd = _validar_quantidade(quantidade)
    gerador = rng if rng is not None else random.Random()
    parametros = {
        "categoria": cat_norm,
        "tipo": tipo_norm,
        "formato": formato_norm,
        "quantidade": qtd,
    }

    tabelas = cat.get("tabelas") or {}
    ids_prefixos = list(mapa_prefixos.keys())
    resultados: list[dict[str, Any]] = []
    titulos_vistos: set[str] = set()

    for _ in range(qtd):
        tipo_efetivo = gerador.choice(ids_prefixos) if tipo_norm == "aleatorio" else tipo_norm
        prefixo = mapa_prefixos[tipo_efetivo]
        fmt_obj = (
            gerador.choice(formatos_itens)
            if formato_norm == "aleatorio"
            else mapa_formatos[formato_norm]
        )
        num_fmt = str(fmt_obj["rolagem"])
        modelo = str(fmt_obj["modelo"])
        chaves_el = list(fmt_obj["elementos"])
        col1 = tabelas[chaves_el[0]]
        col2 = tabelas[chaves_el[1]]

        el1 = str(gerador.choice(col1)).strip()
        el2 = str(gerador.choice(col2)).strip()
        mesma_tabela = chaves_el[0] == chaves_el[1]
        if mesma_tabela and len(col2) > 1:
            while el2.casefold() == el1.casefold():
                el2 = str(gerador.choice(col2)).strip()

        if mesma_tabela:
            nome = f"{prefixo} {_preposicao_pt(el1)} {el1} e {_preposicao_pt(el2)} {el2}"
        else:
            nome = f"{prefixo} {_preposicao_pt(el1)} {el1} {el2}"

        if nome in titulos_vistos and len(col1) > 1:
            el1_alt = str(gerador.choice(col1)).strip()
            if mesma_tabela:
                nome = f"{prefixo} {_preposicao_pt(el1_alt)} {el1_alt} e {_preposicao_pt(el2)} {el2}"
            else:
                nome = f"{prefixo} {_preposicao_pt(el1_alt)} {el1_alt} {el2}"
            el1 = el1_alt

        titulos_vistos.add(nome)
        resultados.append(
            criar_resultado(
                ferramenta="lugares",
                titulo=nome,
                subtitulo=f"Formato {num_fmt} • {modelo}",
                blocos=[
                    {"rotulo": "Estabelecimento", "valor": prefixo},
                    {"rotulo": "Elementos", "valor": f"{el1} + {el2}"},
                ],
                parametros=parametros,
            )
        )

    return resultados
