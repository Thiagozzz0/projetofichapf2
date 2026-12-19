"""Blueprint das rotas Web e API REST de Dungeons & Dragons 3.5 (/dnd35 e /api/dnd35/*)."""

from __future__ import annotations

from typing import Any

from flask import Blueprint, Response, jsonify, render_template, request

from motor.motor_dnd35 import (
    aumentos_permitidos_por_nivel,
    calcular_atributos_finais,
    calcular_nivel_conjurador,
    calcular_pontos_pericia,
    exportar_ficha_dnd35_docx,
    exportar_ficha_dnd35_pdf,
    exportar_ficha_dnd35_txt,
    gerar_ficha_dnd35,
    gerar_personagem_procedural_dnd35,
    listar_magias,
    listar_magias_classe,
    nome_arquivo_seguro_dnd35,
    obter_classe,
    obter_opcoes_criacao_dnd35,
    obter_raca,
    resumo_catalogo_dnd35,
    rolar_atributos_dnd35,
    sugerir_alocacao_atributos,
    sugerir_distribuicao_pericias,
    sugerir_magias,
    sugerir_point_buy,
    sugerir_talentos,
)
from motor.motor_dnd35.procedural import _PERFIS_CLASSE_NV1, _serializar_modificadores
from .comum import criar_resposta_download, extrair_payload

bp_dnd35 = Blueprint("dnd35", __name__)


def _validar_ficha_gerada_dnd35(ficha: dict[str, Any]) -> tuple[str, Any] | None:
    tend_val = ficha["classe"].get("tendencia_validacao") or {}
    if not tend_val.get("valido", True):
        return (
            f"Tendência '{tend_val.get('tendencia')}' inválida para a classe. Regra: {tend_val.get('regra')}",
            tend_val,
        )
    if not ficha["talentos"]["valido"]:
        return (
            "; ".join(ficha["talentos"]["erros"]) or "Seleção de talentos inválida.",
            ficha["talentos"]["erros"],
        )
    if not ficha["pericias"]["validacao"]["valido"]:
        return (
            "; ".join(ficha["pericias"]["validacao"]["erros"]) or "Distribuição de perícias inválida.",
            ficha["pericias"]["validacao"]["erros"],
        )
    return None


def _resolver_ficha_dnd35_para_exportacao(payload: dict[str, Any]) -> dict[str, Any]:
    candidato = payload.get("ficha") if isinstance(payload.get("ficha"), dict) else payload
    if (
        isinstance(candidato, dict)
        and isinstance(candidato.get("cabecalho"), dict)
        and isinstance(candidato.get("atributos"), dict)
        and isinstance(candidato.get("combate"), dict)
    ):
        return candidato
    ficha = gerar_ficha_dnd35(payload)
    erro = _validar_ficha_gerada_dnd35(ficha)
    if erro is not None:
        raise ValueError(erro[0])
    return ficha


def _resposta_download_dnd35(
    conteudo: str | bytes,
    mimetype: str,
    extensao: str,
    ficha: dict[str, Any],
) -> Response:
    cab = ficha["cabecalho"]
    nome_arq = nome_arquivo_seguro_dnd35(
        cab.get("nome"),
        cab.get("classe_nome") or cab.get("classe_id"),
        int(cab.get("nivel") or 1),
        extensao,
    )
    return criar_resposta_download(conteudo, mimetype, nome_arq)


@bp_dnd35.get("/dnd35")
@bp_dnd35.get("/dnd-3-5")
def dnd35_index():
    """Interface do sistema Dungeons & Dragons 3.5."""
    return render_template("dnd35.html")


@bp_dnd35.get("/api/dnd35/status")
def api_dnd35_status():
    """Retorna o status e o resumo do catálogo carregado de D&D 3.5."""
    resumo = resumo_catalogo_dnd35()
    return jsonify(
        {
            **resumo,
            "marco_atual": "nivel_5_completo",
            "marcos": [1, 5, 10, 15, 20],
        }
    )


@bp_dnd35.get("/api/dnd35/opcoes")
def api_dnd35_opcoes():
    """Retorna todos os catálogos compactos para criação de personagens D&D 3.5."""
    return jsonify(obter_opcoes_criacao_dnd35()), 200


@bp_dnd35.get("/api/dnd35/magias")
def api_dnd35_magias():
    """Retorna o catálogo de magias de D&D 3.5 com filtros (`classe`, `circulo`, `q`)."""
    classe = str(request.args.get("classe") or "").strip().lower()
    circ_raw = str(request.args.get("circulo") or "").strip()
    busca = str(request.args.get("q") or "").strip().lower()

    circulo: int | None = None
    if circ_raw != "":
        try:
            circulo = int(circ_raw)
        except ValueError:
            return jsonify({"erro": f"Círculo inválido: {circ_raw!r}"}), 400

    if classe:
        base_lista = listar_magias_classe(classe, circulo=circulo)
        filtradas = []
        for mag in base_lista:
            if busca:
                texto = " ".join(
                    [
                        str(mag.get("nome") or ""),
                        str(mag.get("resumo") or ""),
                        str(mag.get("escola") or ""),
                    ]
                ).lower()
                if busca not in texto:
                    continue
            filtradas.append({"circulo": circulo if circulo is not None else mag.get("circulo"), **mag})
    else:
        filtradas = []
        for mag in listar_magias():
            niveis_por_cls = mag.get("niveis_por_classe") or {}
            if circulo is not None and circulo not in niveis_por_cls.values():
                continue
            if busca:
                texto = " ".join(
                    [
                        str(mag.get("nome") or ""),
                        str(mag.get("descricao") or ""),
                        str(mag.get("escola") or ""),
                    ]
                ).lower()
                if busca not in texto:
                    continue
            filtradas.append(mag)

    filtradas.sort(key=lambda m: str(m.get("nome") or "").lower())
    return jsonify({"total": len(filtradas), "magias": filtradas}), 200


@bp_dnd35.post("/api/dnd35/rolar-atributos")
def api_dnd35_rolar_atributos():
    """Rola atributos conforme um dos 9 métodos oficiais de D&D 3.5."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    metodo = str(payload.get("metodo") or "padrao_4d6_descarta_menor").strip()
    seed = payload.get("seed")
    orcamento = payload.get("orcamento_pontos")
    try:
        resultado = rolar_atributos_dnd35(
            metodo=metodo,
            seed=seed,
            orcamento_pontos=int(orcamento) if orcamento not in (None, "") else None,
        )
    except (ValueError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400
    return jsonify(resultado), 200


@bp_dnd35.post("/api/dnd35/sugerir-atributos")
def api_dnd35_sugerir_atributos():
    """Sugere alocação de atributos (ou Point Buy) conforme as prioridades da classe."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    classe_id = str(payload.get("classe_id") or "guerreiro").strip().lower()
    metodo = str(payload.get("metodo") or "compra_por_pontos_padrao").strip()
    try:
        classe = obter_classe(classe_id)
        prioridades = _PERFIS_CLASSE_NV1[classe["id"]]["prioridades_atributos"]
        valores = payload.get("valores")
        if "compra_por_pontos" in metodo or (valores is None and payload.get("pontos_disponiveis") is not None):
            pts = int(payload.get("pontos_disponiveis") or 25)
            pb = sugerir_point_buy(prioridades, pontos_disponiveis=pts)
            return jsonify({"atributos": pb["atributos"], "detalhes": pb}), 200
        if not isinstance(valores, list) or len(valores) != 6:
            raise ValueError("Informe 6 valores em 'valores' para sugerir alocação.")
        alocados = sugerir_alocacao_atributos([int(v) for v in valores], prioridades)
        return jsonify({"atributos": alocados}), 200
    except (ValueError, TypeError, KeyError) as exc:
        return jsonify({"erro": str(exc)}), 400


@bp_dnd35.post("/api/dnd35/sugerir-etapa")
def api_dnd35_sugerir_etapa():
    """Assistente híbrido do Modo Manual para sugerir perícias, talentos, equipamentos ou magias."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    etapa = str(payload.get("etapa") or "").strip().lower()
    classe_id = str(payload.get("classe_id") or "guerreiro").strip().lower()
    raca_id = str(payload.get("raca_id") or "humano").strip().lower()

    try:
        niv = int(payload.get("nivel") or 1)
        if not (1 <= niv <= 5):
            raise ValueError(f"Nível inválido ({niv}); o marco atual suporta níveis de 1 a 5.")
        classe = obter_classe(classe_id)
        raca = obter_raca(raca_id)
        perfil = _PERFIS_CLASSE_NV1[classe["id"]]

        if etapa == "equipamentos":
            return (
                jsonify(
                    {
                        "etapa": "equipamentos",
                        "armadura_id": perfil["armadura"],
                        "escudo_id": perfil["escudo"],
                        "armas_ids": list(perfil["armas"]),
                    }
                ),
                200,
            )

        atributos_base = payload.get("atributos_base")
        if not isinstance(atributos_base, dict):
            atributos_base = sugerir_point_buy(perfil["prioridades_atributos"], pontos_disponiveis=25)["atributos"]

        aumentos_raw = payload.get("aumentos_nivel")
        aumento_nv4 = str(payload.get("aumento_atributo_nv4") or "").strip().lower()
        aumentos_uso: dict[str, int] | None = None
        max_aum = aumentos_permitidos_por_nivel(niv)
        if isinstance(aumentos_raw, dict) and sum(int(v or 0) for v in aumentos_raw.values()) > 0:
            aumentos_uso = {str(k): int(v) for k, v in aumentos_raw.items() if int(v or 0) > 0}
        elif max_aum > 0:
            aumentos_uso = {aumento_nv4 or perfil["prioridades_atributos"][0]: max_aum}

        atributos_finais = calcular_atributos_finais(
            atributos_base=atributos_base,
            raca_id=raca["id"],
            nivel=niv,
            aumentos_nivel=aumentos_uso,
        )

        if etapa == "pericias":
            mod_int = int(atributos_finais["atributos"]["inteligencia"]["modificador"])
            pontos = calcular_pontos_pericia(classe["id"], mod_inteligencia=mod_int, raca_id=raca["id"], nivel=niv)
            sug = sugerir_distribuicao_pericias(
                classe["id"],
                pontos_disponiveis=pontos["total"],
                prioridades=perfil["prioridades_pericias"],
                nivel=niv,
            )
            return jsonify({"etapa": "pericias", "pontos_pericia": pontos, **sug}), 200

        if etapa == "talentos":
            bba = int(classe["progressao"][niv - 1]["bba"])
            niv_conj = calcular_nivel_conjurador(classe["id"], nivel=niv)
            sug = sugerir_talentos(
                classe_id=classe["id"],
                atributos_finais=atributos_finais,
                bba=bba,
                raca_id=raca["id"],
                nivel=niv,
                nivel_conjurador=niv_conj,
                graduacoes_pericias=payload.get("graduacoes_pericias"),
            )
            return (
                jsonify(
                    {
                        "etapa": "talentos",
                        **{**sug, "modificadores": _serializar_modificadores(sug["modificadores"])},
                    }
                ),
                200,
            )

        if etapa == "magias":
            sug = sugerir_magias(
                classe_id=classe["id"],
                atributos_finais=atributos_finais,
                dominios_ids=payload.get("dominios_ids"),
                armadura_id=payload.get("armadura_id"),
                escudo_id=payload.get("escudo_id"),
                nivel=niv,
            )
            return jsonify({"etapa": "magias", **sug}), 200

        return jsonify({"erro": f"Etapa de sugestão desconhecida: {etapa!r}"}), 400
    except (ValueError, TypeError, KeyError) as exc:
        return jsonify({"erro": str(exc)}), 400


@bp_dnd35.post("/api/dnd35/gerar")
def api_dnd35_gerar():
    """Monta e valida a ficha completa de D&D 3.5 (níveis 1 a 5) em JSON."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        ficha = gerar_ficha_dnd35(payload)
    except (ValueError, TypeError, KeyError) as exc:
        return jsonify({"erro": str(exc)}), 400

    erro = _validar_ficha_gerada_dnd35(ficha)
    if erro is not None:
        return jsonify({"erro": erro[0], "detalhes": erro[1]}), 400
    return jsonify(ficha), 200


@bp_dnd35.post("/api/dnd35/procedural")
def api_dnd35_procedural():
    """Gera uma ficha procedural completa de D&D 3.5 (níveis 1 a 5) em JSON."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    classe_id = payload.get("classe_id") or None
    raca_id = payload.get("raca_id") or None
    metodo_atributos = str(payload.get("metodo_atributos") or "padrao_4d6_descarta_menor").strip()
    orcamento_raw = payload.get("orcamento_pontos")
    seed = payload.get("seed") if payload.get("seed") not in (None, "") else None
    nome = str(payload.get("nome") or "").strip() or None
    regra_pv = str(payload.get("regra_pv") or "dado_cheio").strip().lower()

    try:
        niv = int(payload.get("nivel") or 1)
        orcamento_pontos = int(orcamento_raw) if orcamento_raw not in (None, "") else None
        ficha = gerar_personagem_procedural_dnd35(
            classe_id=classe_id,
            raca_id=raca_id,
            metodo_atributos=metodo_atributos,
            orcamento_pontos=orcamento_pontos,
            seed=seed,
            nome=nome,
            nivel=niv,
            regra_pv=regra_pv,
            valores_rolados_forcados=payload.get("valores_rolados"),
            atributos_em_ordem_forcados=payload.get("atributos_em_ordem"),
        )
    except (ValueError, TypeError, KeyError) as exc:
        return jsonify({"erro": str(exc)}), 400
    return jsonify(ficha), 200


@bp_dnd35.post("/api/dnd35/exportar/txt")
def api_dnd35_exportar_txt():
    """Exporta a ficha D&D 3.5 em texto plano `.txt` UTF-8."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        ficha = _resolver_ficha_dnd35_para_exportacao(payload)
        conteudo_txt = exportar_ficha_dnd35_txt(ficha)
        return _resposta_download_dnd35(conteudo_txt, "text/plain; charset=utf-8", "txt", ficha)
    except (ValueError, KeyError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400


@bp_dnd35.post("/api/dnd35/exportar/docx")
def api_dnd35_exportar_docx():
    """Exporta a ficha D&D 3.5 em documento `.docx` (OOXML) protegido contra edição."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        ficha = _resolver_ficha_dnd35_para_exportacao(payload)
        conteudo_docx = exportar_ficha_dnd35_docx(ficha)
        return _resposta_download_dnd35(
            conteudo_docx,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "docx",
            ficha,
        )
    except (ValueError, KeyError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400


@bp_dnd35.post("/api/dnd35/exportar/pdf")
def api_dnd35_exportar_pdf():
    """Exporta a ficha D&D 3.5 preenchida no template PDF oficial do livro."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        ficha = _resolver_ficha_dnd35_para_exportacao(payload)
        conteudo_pdf = exportar_ficha_dnd35_pdf(ficha)
        return _resposta_download_dnd35(conteudo_pdf, "application/pdf", "pdf", ficha)
    except (ValueError, FileNotFoundError, KeyError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400
