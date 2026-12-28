"""Contrato único de resultado dos geradores da Área do Mestre (Castle Keeper) de C&C.

Todo gerador do Mestre (Nomes, NPCs Civis, Ambientes, Lacaios, Oráculo...) devolve **resultados**
no mesmo formato. Assim, o frontend tem um único renderizador e as ações **Copiar**, **Sortear outro**
e **Salvar** são escritas uma única vez para todas as ferramentas.

Formato de um resultado (`versao_contrato = 1`)::

    {
      "versao_contrato": 1,
      "ferramenta": "npcs_civis",            # ID do card em dados/cc/mestre/ferramentas.json
      "titulo": "Haldor, o Moleiro",          # obrigatório
      "subtitulo": "Desconfiado",             # opcional ("" quando ausente)
      "blocos": [                             # 0..N linhas rótulo/valor
        {"rotulo": "Aparência", "valor": "Mãos enfarinhadas", "tipo": "texto"},
        {"rotulo": "Bolsos", "valor": ["3 pc", "Chave torta"], "tipo": "lista"}
      ],
      "texto_copiavel": "Haldor, o Moleiro (Desconfiado)\\nAparência: ...",
      "parametros": {"genero": "masculino"}  # reenviados no "Sortear outro"
    }

Resposta HTTP de um gerador (`POST /api/cc/mestre/<ferramenta>`)::

    {"versao_contrato": 1, "ferramenta": "nomes", "resultados": [<resultado>, ...]}

Erro HTTP (status 400)::

    {"erro": "mensagem legível"}
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping

VERSAO_CONTRATO = 1
TIPOS_BLOCO = ("texto", "lista")
CAMPOS_RESULTADO = (
    "versao_contrato",
    "ferramenta",
    "titulo",
    "subtitulo",
    "blocos",
    "texto_copiavel",
    "parametros",
)
LIMITE_RESULTADOS_POR_RESPOSTA = 50

_TIPOS_PARAMETRO = (str, int, float, bool, type(None))


class ContratoInvalido(ValueError):
    """Resultado de gerador fora do contrato único da Área do Mestre."""


def _texto(valor: Any) -> str:
    return "" if valor is None else str(valor).strip()


def bloco(rotulo: str, valor: Any, tipo: str | None = None) -> dict[str, Any]:
    """Cria um bloco rótulo/valor. Listas viram `tipo = "lista"` automaticamente."""
    if tipo is None:
        tipo = "lista" if isinstance(valor, (list, tuple)) else "texto"
    if tipo == "lista":
        itens = [_texto(v) for v in (valor if isinstance(valor, (list, tuple)) else [valor])]
        valor_normalizado: Any = [v for v in itens if v]
    else:
        valor_normalizado = _texto(valor)
    return {"rotulo": _texto(rotulo), "valor": valor_normalizado, "tipo": tipo}


def gerar_texto_copiavel(
    titulo: str, subtitulo: str = "", blocos: Iterable[Mapping[str, Any]] = ()
) -> str:
    """Texto pronto para colar em anotações/WhatsApp: cabeçalho + uma linha por bloco."""
    cabecalho = _texto(titulo)
    sub = _texto(subtitulo)
    if sub:
        cabecalho = f"{cabecalho} ({sub})"
    linhas = [cabecalho]
    for b in blocos:
        valor = b.get("valor")
        valor_txt = "; ".join(valor) if isinstance(valor, list) else _texto(valor)
        if valor_txt:
            linhas.append(f"{_texto(b.get('rotulo'))}: {valor_txt}")
    return "\n".join(linhas)


def criar_resultado(
    ferramenta: str,
    titulo: str,
    subtitulo: str = "",
    blocos: Iterable[Mapping[str, Any]] = (),
    parametros: Mapping[str, Any] | None = None,
    texto_copiavel: str | None = None,
) -> dict[str, Any]:
    """Monta (e valida) um resultado no contrato único. Use sempre esta função nos geradores."""
    blocos_norm = [
        bloco(b.get("rotulo", ""), b.get("valor"), b.get("tipo")) for b in blocos
    ]
    titulo_txt = _texto(titulo)
    subtitulo_txt = _texto(subtitulo)
    resultado = {
        "versao_contrato": VERSAO_CONTRATO,
        "ferramenta": _texto(ferramenta),
        "titulo": titulo_txt,
        "subtitulo": subtitulo_txt,
        "blocos": blocos_norm,
        "texto_copiavel": _texto(texto_copiavel)
        or gerar_texto_copiavel(titulo_txt, subtitulo_txt, blocos_norm),
        "parametros": dict(parametros or {}),
    }
    validar_resultado(resultado)
    return resultado


def _ids_ferramentas_registradas() -> set[str]:
    from motor.motor_cc.mestre.dados import carregar_registro_ferramentas

    return {str(f["id"]) for f in carregar_registro_ferramentas()["ferramentas"]}


def validar_resultado(resultado: Any, verificar_registro: bool = True) -> None:
    """Valida um resultado contra o contrato. Lança `ContratoInvalido` com mensagem clara."""
    if not isinstance(resultado, dict):
        raise ContratoInvalido("O resultado deve ser um objeto (dict).")

    extras = set(resultado) - set(CAMPOS_RESULTADO)
    faltando = set(CAMPOS_RESULTADO) - set(resultado)
    if faltando:
        raise ContratoInvalido(f"Campos obrigatórios ausentes: {sorted(faltando)}.")
    if extras:
        raise ContratoInvalido(f"Campos fora do contrato: {sorted(extras)}.")

    if resultado["versao_contrato"] != VERSAO_CONTRATO:
        raise ContratoInvalido(
            f"versao_contrato {resultado['versao_contrato']!r} incompatível (esperado {VERSAO_CONTRATO})."
        )

    ferramenta = resultado["ferramenta"]
    if not isinstance(ferramenta, str) or not ferramenta.strip():
        raise ContratoInvalido("'ferramenta' deve ser um ID não vazio.")
    if verificar_registro and ferramenta not in _ids_ferramentas_registradas():
        raise ContratoInvalido(f"Ferramenta {ferramenta!r} não existe em ferramentas.json.")

    for campo in ("titulo", "subtitulo", "texto_copiavel"):
        if not isinstance(resultado[campo], str):
            raise ContratoInvalido(f"'{campo}' deve ser texto.")
    if not resultado["titulo"].strip():
        raise ContratoInvalido("'titulo' não pode ser vazio.")
    if not resultado["texto_copiavel"].strip():
        raise ContratoInvalido("'texto_copiavel' não pode ser vazio.")

    blocos = resultado["blocos"]
    if not isinstance(blocos, list):
        raise ContratoInvalido("'blocos' deve ser uma lista.")
    for i, b in enumerate(blocos):
        if not isinstance(b, dict) or set(b) != {"rotulo", "valor", "tipo"}:
            raise ContratoInvalido(f"Bloco {i} deve ter exatamente 'rotulo', 'valor' e 'tipo'.")
        if not isinstance(b["rotulo"], str) or not b["rotulo"].strip():
            raise ContratoInvalido(f"Bloco {i}: 'rotulo' vazio.")
        if b["tipo"] not in TIPOS_BLOCO:
            raise ContratoInvalido(f"Bloco {i}: tipo {b['tipo']!r} inválido (use {TIPOS_BLOCO}).")
        if b["tipo"] == "texto" and not isinstance(b["valor"], str):
            raise ContratoInvalido(f"Bloco {i}: bloco 'texto' exige valor em texto.")
        if b["tipo"] == "lista" and not (
            isinstance(b["valor"], list) and all(isinstance(v, str) for v in b["valor"])
        ):
            raise ContratoInvalido(f"Bloco {i}: bloco 'lista' exige lista de textos.")

    parametros = resultado["parametros"]
    if not isinstance(parametros, dict):
        raise ContratoInvalido("'parametros' deve ser um objeto (dict).")
    for chave, valor in parametros.items():
        if not isinstance(chave, str) or not isinstance(valor, _TIPOS_PARAMETRO):
            raise ContratoInvalido(
                f"Parâmetro {chave!r} inválido: use apenas texto, número, booleano ou nulo."
            )


def montar_resposta(ferramenta: str, resultados: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Envelope HTTP padrão de um gerador: valida cada resultado e garante a mesma ferramenta."""
    lista = list(resultados)
    if not lista:
        raise ContratoInvalido("A resposta deve conter ao menos 1 resultado.")
    if len(lista) > LIMITE_RESULTADOS_POR_RESPOSTA:
        raise ContratoInvalido(
            f"Máximo de {LIMITE_RESULTADOS_POR_RESPOSTA} resultados por resposta."
        )
    for r in lista:
        validar_resultado(r)
        if r["ferramenta"] != ferramenta:
            raise ContratoInvalido(
                f"Resultado da ferramenta {r['ferramenta']!r} na resposta de {ferramenta!r}."
            )
    return {"versao_contrato": VERSAO_CONTRATO, "ferramenta": ferramenta, "resultados": lista}


def resultado_exemplo() -> dict[str, Any]:
    """Resultado de referência (documentação viva do contrato e base dos testes)."""
    return criar_resultado(
        ferramenta="npcs_civis",
        titulo="Haldor, o Moleiro",
        subtitulo="Desconfiado",
        blocos=[
            {"rotulo": "Aparência", "valor": "Mãos enfarinhadas, barba grisalha"},
            {"rotulo": "Trejeito", "valor": "Fala baixo e olha para os lados"},
            {"rotulo": "Bolsos", "valor": ["3 pc", "Chave de ferro torta"]},
        ],
        parametros={"genero": "masculino"},
    )
