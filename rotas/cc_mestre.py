"""Blueprint isolado da Área do Mestre (Castle Keeper) de Castles & Crusades (/cc/mestre e /api/cc/mestre/*)."""

from __future__ import annotations

from typing import Any, Callable, Iterable

from flask import Blueprint, jsonify, render_template

from motor.motor_cc.mestre import (
    TIPOS_BLOCO,
    VERSAO_CONTRATO,
    ContratoInvalido,
    carregar_registro_ferramentas,
    listar_secoes_com_ferramentas,
    montar_resposta,
    resultado_exemplo,
)

bp_cc_mestre = Blueprint("cc_mestre", __name__)


def responder_erro(mensagem: str, status: int = 400):
    """Envelope de erro padrão da Área do Mestre: `{"erro": "..."}`."""
    return jsonify({"erro": mensagem}), status


def responder_resultados(
    ferramenta: str, gerar: Callable[[], Iterable[dict[str, Any]]]
):
    """Executa um gerador e devolve o envelope padrão do contrato único.

    - `ValueError` lançado pelo gerador (parâmetro inválido) → HTTP 400 com a mensagem.
    - `ContratoInvalido` (bug do gerador, resultado fora do contrato) → HTTP 500.
    """
    try:
        resultados = list(gerar())
    except ContratoInvalido as exc:
        return responder_erro(f"Resultado fora do contrato: {exc}", 500)
    except ValueError as exc:
        return responder_erro(str(exc), 400)
    try:
        return jsonify(montar_resposta(ferramenta, resultados)), 200
    except ContratoInvalido as exc:
        return responder_erro(f"Resultado fora do contrato: {exc}", 500)


@bp_cc_mestre.get("/cc/mestre")
def cc_mestre_index():
    """Tela inicial da Área do Mestre com a grade de cards agrupada por seção."""
    return render_template("cc_mestre.html", secoes=listar_secoes_com_ferramentas())


@bp_cc_mestre.get("/api/cc/mestre/ferramentas")
def api_cc_mestre_ferramentas():
    """Retorna o registro de seções e ferramentas (cards) da Área do Mestre."""
    registro = carregar_registro_ferramentas()
    return jsonify(
        {
            "versao_registro": registro.get("versao_registro", 1),
            "secoes": listar_secoes_com_ferramentas(),
        }
    ), 200


@bp_cc_mestre.get("/api/cc/mestre/contrato")
def api_cc_mestre_contrato():
    """Documentação viva do contrato único de resultado (versão, tipos de bloco e exemplo)."""
    return jsonify(
        {
            "versao_contrato": VERSAO_CONTRATO,
            "tipos_bloco": list(TIPOS_BLOCO),
            "exemplo": montar_resposta("npcs_civis", [resultado_exemplo()]),
        }
    ), 200
