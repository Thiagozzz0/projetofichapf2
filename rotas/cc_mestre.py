"""Blueprint isolado da Área do Mestre (Castle Keeper) de Castles & Crusades (/cc/mestre e /api/cc/mestre/*)."""

from __future__ import annotations

import hmac
import json
from typing import Any, Callable, Iterable

from flask import Blueprint, jsonify, render_template, request, session

from motor.motor_cc.mestre import (
    DIR_DADOS_MESTRE,
    LIMITE_QUANTIDADE,
    TIPOS_BLOCO,
    VERSAO_CONTRATO,
    ContratoInvalido,
    carregar_registro_ferramentas,
    catalogo_ambientes,
    catalogo_lugares,
    catalogo_masmorra,
    catalogo_npcs_civis,
    catalogo_oraculo,
    gerar_ambientes,
    gerar_lugares,
    gerar_masmorra,
    gerar_nomes,
    gerar_npcs_civis,
    gerar_oraculo,
    listar_secoes_com_ferramentas,
    montar_resposta,
    opcoes_nomes,
    referencia_escudo,
    resultado_exemplo,
    rolar_dados_mestre,
)

bp_cc_mestre = Blueprint("cc_mestre", __name__)

ARQUIVO_SENHA_MESTRE = DIR_DADOS_MESTRE / "senha.json"
CHAVE_SESSAO_MESTRE = "cc_mestre_ok"
_ENDPOINTS_PIN_PUBLICOS = {
    "cc_mestre.api_cc_mestre_pin",
    "cc_mestre.api_cc_mestre_pin_status",
    "cc_mestre.api_cc_mestre_pin_sair",
}


@bp_cc_mestre.before_request
def _exigir_pin_api():
    """Exige sessão autenticada pelo PIN em todas as APIs do Mestre (exceto rotas de PIN)."""
    if (
        request.path.startswith("/api/cc/mestre/")
        and request.endpoint not in _ENDPOINTS_PIN_PUBLICOS
    ):
        if not session.get(CHAVE_SESSAO_MESTRE):
            return (
                jsonify(
                    {
                        "erro": "Acesso restrito ao Mestre. Informe o PIN primeiro.",
                        "autorizado": False,
                    }
                ),
                401,
            )
    return None


def _ler_pin_mestre() -> str:
    """Lê o PIN atual diretamente de `dados/cc/mestre/senha.json` (sem cache para troca imediata)."""
    dados = json.loads(ARQUIVO_SENHA_MESTRE.read_text(encoding="utf-8"))
    pin = str(dados.get("pin") or "").strip()
    if len(pin) != 4 or not pin.isdigit():
        raise ValueError("PIN configurado em dados/cc/mestre/senha.json deve ter exatamente 4 números.")
    return pin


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
    return render_template(
        "cc_mestre.html",
        secoes=listar_secoes_com_ferramentas(),
        pin_autorizado=bool(session.get(CHAVE_SESSAO_MESTRE)),
    )


@bp_cc_mestre.post("/api/cc/mestre/pin")
def api_cc_mestre_pin():
    """Valida o PIN de 4 números e libera a sessão do servidor para o Escudo do Mestre."""
    raw = request.get_json(silent=True)
    if not isinstance(raw, dict):
        return responder_erro("Corpo JSON inválido.", 400)
    pin = str(raw.get("pin") or "").strip()
    if len(pin) != 4 or not pin.isdigit():
        return responder_erro("Informe um PIN de 4 números.", 400)
    try:
        pin_esperado = _ler_pin_mestre()
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return responder_erro(f"Erro ao ler senha do Mestre: {exc}", 500)
    if hmac.compare_digest(pin, pin_esperado):
        session[CHAVE_SESSAO_MESTRE] = True
        return jsonify({"autorizado": True}), 200
    session.pop(CHAVE_SESSAO_MESTRE, None)
    return jsonify({"autorizado": False, "erro": "PIN incorreto. Tente novamente."}), 403


@bp_cc_mestre.get("/api/cc/mestre/pin/status")
def api_cc_mestre_pin_status():
    """Informa se a sessão atual está autenticada com o PIN do Mestre."""
    return jsonify({"autorizado": bool(session.get(CHAVE_SESSAO_MESTRE))}), 200


@bp_cc_mestre.post("/api/cc/mestre/pin/sair")
def api_cc_mestre_pin_sair():
    """Encerra a sessão autenticada do Escudo do Mestre."""
    session.pop(CHAVE_SESSAO_MESTRE, None)
    return jsonify({"autorizado": False}), 200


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


@bp_cc_mestre.get("/api/cc/mestre/nomes/opcoes")
def api_cc_mestre_nomes_opcoes():
    """Retorna os filtros disponíveis no Gerador de Nomes (raças, gêneros e quantidades)."""
    return jsonify(opcoes_nomes()), 200


def _ler_inteiro_quantidade(bruto: Any) -> int:
    if bruto is None:
        return 1
    if isinstance(bruto, bool):
        raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")
    if isinstance(bruto, int):
        return bruto
    if isinstance(bruto, str) and bruto.strip().isdigit():
        return int(bruto.strip())
    raise ValueError(f"Quantidade deve ser um número inteiro entre 1 e {LIMITE_QUANTIDADE}.")


@bp_cc_mestre.post("/api/cc/mestre/nomes")
def api_cc_mestre_nomes():
    """Gera nomes no contrato único da Área do Mestre."""
    raw = request.get_json(silent=True)
    if raw is None:
        payload: dict[str, Any] = {}
    elif isinstance(raw, dict):
        payload = raw
    else:
        return responder_erro("Corpo JSON inválido.", 400)

    def _executar():
        qtd = _ler_inteiro_quantidade(payload.get("quantidade", 1))
        return gerar_nomes(
            tipo=payload.get("tipo", "masculino"),
            quantidade=qtd,
        )

    return responder_resultados("nomes", _executar)


@bp_cc_mestre.get("/api/cc/mestre/npcs_civis/catalogo")
def api_cc_mestre_npcs_civis_catalogo():
    """Retorna as tabelas completas de NPCs civis para consulta e geração."""
    return jsonify(catalogo_npcs_civis()), 200


@bp_cc_mestre.post("/api/cc/mestre/npcs_civis")
def api_cc_mestre_npcs_civis():
    """Gera NPCs civis aleatórios no contrato único da Área do Mestre."""
    raw = request.get_json(silent=True)
    if raw is None:
        payload: dict[str, Any] = {}
    elif isinstance(raw, dict):
        payload = raw
    else:
        return responder_erro("Corpo JSON inválido.", 400)

    def _executar():
        qtd = _ler_inteiro_quantidade(payload.get("quantidade", 1))
        incluir_alcunha = payload.get("incluir_alcunha", False)
        if not isinstance(incluir_alcunha, bool):
            raise ValueError("Campo 'incluir_alcunha' deve ser booleano (true/false).")
        return gerar_npcs_civis(
            genero=payload.get("genero", "aleatorio"),
            quantidade=qtd,
            profissao=payload.get("profissao", ""),
            incluir_alcunha=incluir_alcunha,
            classe=payload.get("classe", "aleatorio"),
        )

    return responder_resultados("npcs_civis", _executar)


@bp_cc_mestre.get("/api/cc/mestre/masmorra/catalogo")
def api_cc_mestre_masmorra_catalogo():
    """Retorna modos, temas e as 40 tabelas oficiais de masmorra para consulta."""
    return jsonify(catalogo_masmorra()), 200


@bp_cc_mestre.post("/api/cc/mestre/masmorra")
def api_cc_mestre_masmorra():
    """Gera elementos de masmorra no contrato único da Área do Mestre."""
    raw = request.get_json(silent=True)
    if raw is None:
        payload: dict[str, Any] = {}
    elif isinstance(raw, dict):
        payload = raw
    else:
        return responder_erro("Corpo JSON inválido.", 400)

    def _executar():
        qtd = _ler_inteiro_quantidade(payload.get("quantidade", 1))
        incluir_detalhes = payload.get("incluir_detalhes", True)
        if not isinstance(incluir_detalhes, bool):
            raise ValueError("Campo 'incluir_detalhes' deve ser booleano (true/false).")
        return gerar_masmorra(
            modo=payload.get("modo", "sala"),
            tema=payload.get("tema", "geral"),
            quantidade=qtd,
            incluir_detalhes=incluir_detalhes,
        )

    return responder_resultados("masmorra", _executar)


@bp_cc_mestre.get("/api/cc/mestre/ambientes/catalogo")
def api_cc_mestre_ambientes_catalogo():
    """Retorna biomas, clima, viagem por hex, dano de queda e diagrama de subhex."""
    return jsonify(catalogo_ambientes()), 200


@bp_cc_mestre.post("/api/cc/mestre/ambientes")
def api_cc_mestre_ambientes():
    """Gera ambientes de viagem no contrato único da Área do Mestre."""
    raw = request.get_json(silent=True)
    if raw is None:
        payload: dict[str, Any] = {}
    elif isinstance(raw, dict):
        payload = raw
    else:
        return responder_erro("Corpo JSON inválido.", 400)

    def _executar():
        qtd = _ler_inteiro_quantidade(payload.get("quantidade", 1))
        incluir_subhex = payload.get("incluir_subhex", False)
        if not isinstance(incluir_subhex, bool):
            raise ValueError("Campo 'incluir_subhex' deve ser booleano (true/false).")
        return gerar_ambientes(
            bioma=payload.get("bioma", "aleatorio"),
            quantidade=qtd,
            incluir_subhex=incluir_subhex,
        )

    return responder_resultados("ambientes", _executar)


@bp_cc_mestre.get("/api/cc/mestre/lugares/catalogo")
def api_cc_mestre_lugares_catalogo():
    """Retorna opções e tabelas completas do Gerador de Estalagem para consulta."""
    return jsonify(catalogo_lugares()), 200


@bp_cc_mestre.post("/api/cc/mestre/lugares")
def api_cc_mestre_lugares():
    """Gera nomes de estalagens e tavernas no contrato único da Área do Mestre."""
    raw = request.get_json(silent=True)
    if raw is None:
        payload: dict[str, Any] = {}
    elif isinstance(raw, dict):
        payload = raw
    else:
        return responder_erro("Corpo JSON inválido.", 400)

    def _executar():
        qtd = _ler_inteiro_quantidade(payload.get("quantidade", 1))
        return gerar_lugares(
            categoria=payload.get("categoria", "estalagens"),
            tipo=payload.get("tipo", "aleatorio"),
            formato=payload.get("formato", "aleatorio"),
            quantidade=qtd,
        )

    return responder_resultados("lugares", _executar)


def _ler_inteiro_opcional(bruto: Any, padrao: int, nome: str) -> int:
    if bruto is None:
        return padrao
    if isinstance(bruto, bool):
        raise ValueError(f"{nome} deve ser um número inteiro.")
    if isinstance(bruto, int):
        return bruto
    if isinstance(bruto, str):
        texto = bruto.strip()
        if texto:
            corpo = texto[1:] if texto[0] in "+-" else texto
            if corpo.isdigit():
                return int(texto)
    raise ValueError(f"{nome} deve ser um número inteiro.")


@bp_cc_mestre.get("/api/cc/mestre/escudo/referencia")
def api_cc_mestre_escudo_referencia():
    """Retorna as regras oficiais do Sistema SIEGE e tabela de modificadores para o Escudo do CK."""
    return jsonify(referencia_escudo()), 200


@bp_cc_mestre.post("/api/cc/mestre/escudo")
def api_cc_mestre_escudo():
    """Rola dados d4–d100 no contrato único da Área do Mestre."""
    raw = request.get_json(silent=True)
    if raw is None:
        payload: dict[str, Any] = {}
    elif isinstance(raw, dict):
        payload = raw
    else:
        return responder_erro("Corpo JSON inválido.", 400)

    def _executar():
        lados = _ler_inteiro_opcional(payload.get("lados"), 20, "Dado")
        qtd = _ler_inteiro_opcional(payload.get("quantidade"), 1, "Quantidade")
        mod = _ler_inteiro_opcional(payload.get("modificador"), 0, "Modificador")
        return rolar_dados_mestre(
            lados=lados,
            quantidade=qtd,
            modificador=mod,
            modo=payload.get("modo", "soma"),
        )

    return responder_resultados("escudo", _executar)


@bp_cc_mestre.get("/api/cc/mestre/oraculo/catalogo")
def api_cc_mestre_oraculo_catalogo():
    """Retorna as tabelas de Reação (1d10), Moral (2d6), Oráculo Sim/Não e opções de bioma."""
    return jsonify(catalogo_oraculo()), 200


@bp_cc_mestre.post("/api/cc/mestre/oraculo")
def api_cc_mestre_oraculo():
    """Executa Reação (1d10), Moral (2d6), Oráculo Sim/Não, Complicação ou Cena Completa."""
    raw = request.get_json(silent=True)
    if raw is None:
        payload: dict[str, Any] = {}
    elif isinstance(raw, dict):
        payload = raw
    else:
        return responder_erro("Corpo JSON inválido.", 400)

    def _executar():
        modificador = _ler_inteiro_opcional(payload.get("modificador"), 0, "Modificador")
        valor_moral = _ler_inteiro_opcional(payload.get("valor_moral"), 7, "Moral")
        return gerar_oraculo(
            modo=payload.get("modo", "reacao"),
            modificador=modificador,
            valor_moral=valor_moral,
            probabilidade=payload.get("probabilidade", "equilibrado"),
            bioma=payload.get("bioma", "aleatorio"),
        )

    return responder_resultados("oraculo", _executar)
