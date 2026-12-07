"""Blueprint das rotas Web e API REST de Pathfinder 2E (/pf2 e /api/*)."""

from __future__ import annotations

from typing import Any

from flask import Blueprint, Response, jsonify, render_template

from motor.motor_pf2 import (
    CLASSES_DIVINDADE_OBRIGATORIA,
    ErroValidacao,
    carregar_dados,
    divindades_compativeis_conceito,
    exportar_ficha_docx,
    exportar_ficha_pdf,
    exportar_ficha_txt,
    gerar_personagem,
    listar_opcoes_criacao,
    listar_opcoes_regras_casa,
    nome_arquivo_seguro,
    validar_senha_regras_casa,
)
from .comum import criar_resposta_download, extrair_payload

bp_pf2 = Blueprint("pf2", __name__)


def _gerar_a_partir_payload(payload: dict[str, Any]) -> dict[str, Any]:
    campos_obrigatorios = ("ancestralidade_id", "heranca_id", "classe_id", "conceito_id")
    faltantes = [c for c in campos_obrigatorios if not str(payload.get(c, "")).strip()]
    if faltantes:
        raise ErroValidacao(f"Campos obrigatórios ausentes: {', '.join(faltantes)}.")

    nivel_raw = payload.get("nivel", 1)
    if str(nivel_raw or "").strip().lower() in {"aleatorio", "aleatoria", "procedural", "random"}:
        nivel: int | str = str(nivel_raw).strip()
    else:
        try:
            nivel = int(nivel_raw)
        except (TypeError, ValueError) as exc:
            raise ErroValidacao(f"Valor inválido para 'nivel': {nivel_raw!r}.") from exc

    escolhas_atributos: dict[str, Any] = {}
    bruto_escolhas = payload.get("escolhas_atributos")
    if bruto_escolhas is not None:
        if not isinstance(bruto_escolhas, dict):
            raise ErroValidacao("Campo 'escolhas_atributos' deve ser um objeto JSON.")
        escolhas_atributos.update(bruto_escolhas)
    for campo_atb in ("ancestralidade_livres", "biografia_restrito", "biografia_livre", "classe_chave", "livres_nivel_1"):
        if campo_atb in payload and campo_atb not in escolhas_atributos:
            escolhas_atributos[campo_atb] = payload[campo_atb]

    def _ler_dict_opcional(chave: str) -> dict[str, Any] | None:
        bruto = payload.get(chave)
        if bruto is not None and not isinstance(bruto, dict):
            raise ErroValidacao(f"Campo '{chave}' deve ser um objeto JSON.")
        return bruto

    escolhas_pericias = _ler_dict_opcional("escolhas_pericias")
    escolhas_talentos = _ler_dict_opcional("escolhas_talentos")
    escolhas_magias = _ler_dict_opcional("escolhas_magias")
    escolhas_equipamentos = _ler_dict_opcional("escolhas_equipamentos")
    escolhas_perfil = _ler_dict_opcional("escolhas_perfil")
    escolhas_companheiro = _ler_dict_opcional("escolhas_companheiro")

    escolhas_regras_casa: dict[str, Any] | str | None = None
    bruto_rc = (
        payload.get("escolhas_regras_casa")
        if "escolhas_regras_casa" in payload
        else payload.get("regras_casa")
    )
    if bruto_rc is not None:
        if not isinstance(bruto_rc, (dict, str)):
            raise ErroValidacao("Campo 'escolhas_regras_casa' deve ser um objeto JSON ou string.")
        escolhas_regras_casa = bruto_rc

    return gerar_personagem(
        ancestralidade_id=str(payload["ancestralidade_id"]).strip(),
        heranca_id=str(payload["heranca_id"]).strip(),
        classe_id=str(payload["classe_id"]).strip(),
        conceito_id=str(payload["conceito_id"]).strip(),
        biografia_id=payload.get("biografia_id"),
        divindade_id=payload.get("divindade_id"),
        nome_personagem=payload.get("nome_personagem"),
        nome_jogador=str(payload.get("nome_jogador") or ""),
        nivel=nivel,
        seed=payload.get("seed"),
        escolhas_atributos=escolhas_atributos or None,
        escolhas_pericias=escolhas_pericias,
        escolhas_talentos=escolhas_talentos,
        escolhas_magias=escolhas_magias,
        escolhas_equipamentos=escolhas_equipamentos,
        escolhas_perfil=escolhas_perfil,
        escolhas_companheiro=escolhas_companheiro,
        escolhas_regras_casa=escolhas_regras_casa,
    )


def _resolver_resultado_para_exportacao(payload: dict[str, Any]) -> dict[str, Any]:
    candidato = payload.get("resultado") if isinstance(payload.get("resultado"), dict) else payload
    if isinstance(candidato, dict) and isinstance(candidato.get("ficha"), dict):
        ficha = candidato["ficha"]
        if isinstance(ficha.get("cabecalho"), dict) and isinstance(ficha.get("atributos"), dict):
            return candidato
        raise ErroValidacao("Estrutura de ficha inválida para exportação.")
    return _gerar_a_partir_payload(payload)


def _resposta_download_pf2(
    conteudo: str | bytes,
    mimetype: str,
    extensao: str,
    resultado: dict[str, Any],
) -> Response:
    cab = resultado["ficha"]["cabecalho"]
    nome_arq = nome_arquivo_seguro(
        cab.get("nome_personagem"),
        cab.get("classe"),
        int(cab.get("nivel") or 1),
        extensao,
    )
    return criar_resposta_download(conteudo, mimetype, nome_arq)


@bp_pf2.get("/pf2")
@bp_pf2.get("/pf2e")
def pf2_index():
    """Interface principal do Gerador Procedural de Fichas Pathfinder 2E."""
    return render_template("pf2.html")


@bp_pf2.get("/api/opcoes")
def api_opcoes():
    """Retorna todas as ancestralidades, biografias, classes e conceitos disponíveis."""
    return jsonify(listar_opcoes_criacao())


@bp_pf2.get("/api/regras-casa")
def api_regras_casa():
    """Retorna os perfis e opções de regras da casa disponíveis em `dados/pf2/houserules/`."""
    return jsonify(listar_opcoes_regras_casa())


@bp_pf2.post("/api/regras-casa/validar-senha")
def api_validar_senha_regras_casa():
    """Valida a senha do mestre para liberar uma alteração do Sistema de Regras na UI."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    senha = str(payload.get("senha") or "").strip()
    if validar_senha_regras_casa(senha):
        return jsonify({"autorizado": True}), 200
    return jsonify({"autorizado": False, "erro": "Senha incorreta."}), 403


@bp_pf2.get("/api/ancestralidades/<ancestralidade_id>/herancas")
def api_herancas_por_ancestralidade(ancestralidade_id: str):
    """Lista as heranças válidas para a ancestralidade informada."""
    dados = carregar_dados()
    anc = dados.ancestralidades.get(ancestralidade_id)
    if not anc:
        return jsonify({"erro": f"Ancestralidade não encontrada: '{ancestralidade_id}'."}), 404
    herancas = [{"id": h["id"], "nome": h["nome"], "descricao": h["descricao"]} for h in anc["herancas"]]
    return jsonify({"ancestralidade_id": ancestralidade_id, "herancas": herancas})


@bp_pf2.get("/api/classes/<classe_id>/conceitos")
def api_conceitos_por_classe(classe_id: str):
    """Lista os conceitos/subclasses procedurais válidos para a classe informada."""
    dados = carregar_dados()
    classe = dados.classes.get(classe_id)
    if not classe:
        return jsonify({"erro": f"Classe não encontrada: '{classe_id}'."}), 404
    opcoes_por_id = {
        c_info["id"]: c_info
        for cls_info in listar_opcoes_criacao(dados)["classes"]
        if cls_info["id"] == classe_id
        for c_info in cls_info["conceitos"]
    }
    conceitos = [
        {
            "id": c["id"],
            "nome": c["nome"],
            "titulo_completo": c["titulo_completo"],
            "subclasse_oficial_id": c["subclasse_oficial_id"],
            "subclasse_oficial_nome": c["subclasse_oficial_nome"],
            "subclasses_oficiais_candidatas": c.get(
                "subclasses_oficiais_candidatas", [c["subclasse_oficial_id"]]
            ),
            "subclasses_oficiais_nomes": c.get(
                "subclasses_oficiais_nomes", [c["subclasse_oficial_nome"]]
            ),
            "tese_arcana_id": c.get("tese_arcana_id"),
            "mago_universalista": opcoes_por_id.get(c["id"], {}).get("mago_universalista", False),
            "desbloqueia_talento_classe_n1_extra": opcoes_por_id.get(c["id"], {}).get(
                "desbloqueia_talento_classe_n1_extra", False
            ),
            "atributo_chave_opcoes": opcoes_por_id.get(c["id"], {}).get("atributo_chave_opcoes", []),
            "prioridade_atributos": list(c.get("prioridade_atributos", [])),
            "estilo_empunhadura": opcoes_por_id.get(c["id"], {}).get("estilo_empunhadura", ""),
            "saber_sugerido": opcoes_por_id.get(c["id"], {}).get("saber_sugerido", ""),
            "resumo_proposta": c["resumo_proposta"],
            "sinergia_mecanica": c.get("sinergia_mecanica", ""),
            "divindades_compativeis_ids": divindades_compativeis_conceito(dados, classe_id, c),
        }
        for c in dados.conceitos_da_classe(classe_id)
    ]
    return jsonify(
        {
            "classe_id": classe_id,
            "divindade_obrigatoria": classe_id in CLASSES_DIVINDADE_OBRIGATORIA,
            "conceitos": conceitos,
        }
    )


@bp_pf2.post("/api/gerar")
def api_gerar():
    """Gera uma ficha de personagem (níveis 1 a 5) em JSON a partir das escolhas do usuário."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        resultado = _gerar_a_partir_payload(payload)
    except ErroValidacao as exc:
        return jsonify({"erro": str(exc)}), 400

    return jsonify(resultado), 200


@bp_pf2.post("/api/exportar/txt")
def api_exportar_txt():
    """Exporta a ficha (já gerada ou gerada sob demanda) em texto plano `.txt` UTF-8."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        resultado = _resolver_resultado_para_exportacao(payload)
        conteudo_txt = exportar_ficha_txt(resultado)
        return _resposta_download_pf2(conteudo_txt, "text/plain; charset=utf-8", "txt", resultado)
    except (ErroValidacao, ValueError, KeyError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400


@bp_pf2.post("/api/exportar/docx")
def api_exportar_docx():
    """Exporta a ficha (já gerada ou gerada sob demanda) em documento `.docx` (OOXML)."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        resultado = _resolver_resultado_para_exportacao(payload)
        conteudo_docx = exportar_ficha_docx(resultado)
        return _resposta_download_pf2(
            conteudo_docx,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "docx",
            resultado,
        )
    except (ErroValidacao, ValueError, KeyError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400


@bp_pf2.post("/api/exportar/pdf")
def api_exportar_pdf():
    """Exporta a ficha (já gerada ou gerada sob demanda) em PDF oficial do livro (4 páginas + extras)."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        resultado = _resolver_resultado_para_exportacao(payload)
        conteudo_pdf = exportar_ficha_pdf(resultado)
        return _resposta_download_pf2(conteudo_pdf, "application/pdf", "pdf", resultado)
    except (ErroValidacao, ValueError, FileNotFoundError, KeyError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400
