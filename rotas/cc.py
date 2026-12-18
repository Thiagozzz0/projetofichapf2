"""Blueprint das rotas Web e API REST de Castles & Crusades (/cc e /api/cc/*)."""

from __future__ import annotations

from typing import Any

from flask import Blueprint, Response, jsonify, render_template, request

from motor.motor_cc import (
    exportar_ficha_cc_docx,
    exportar_ficha_cc_pdf,
    exportar_ficha_cc_txt,
    exportar_ficha_cc_txt_pdf,
    gerar_ficha_cc,
    gerar_personagem_procedural_cc,
    nome_arquivo_seguro_cc,
    obter_opcoes_criacao,
    rolar_atributos,
    rolar_ouro_inicial_combinado,
    subir_nivel_ficha_cc,
)
from motor.motor_cc.dados import (
    CATEGORIAS_EQUIPAMENTOS,
    carregar_equipamentos,
    listar_classes,
    listar_magias,
    listar_racas,
)
from .comum import criar_resposta_download, extrair_payload

bp_cc = Blueprint("cc", __name__)


def _resolver_ficha_cc_para_exportacao(payload: dict[str, Any]) -> dict[str, Any]:
    candidato = payload.get("ficha") if isinstance(payload.get("ficha"), dict) else payload
    if isinstance(candidato, dict) and isinstance(candidato.get("cabecalho"), dict) and isinstance(candidato.get("atributos"), dict):
        return candidato
    return gerar_ficha_cc(payload)


def _resposta_download_cc(
    conteudo: str | bytes,
    mimetype: str,
    extensao: str,
    ficha: dict[str, Any],
) -> Response:
    cab = ficha["cabecalho"]
    nome_arq = nome_arquivo_seguro_cc(
        cab.get("nome"),
        cab.get("classe_nome") or cab.get("classe_id"),
        int(cab.get("nivel") or 1),
        extensao,
    )
    return criar_resposta_download(conteudo, mimetype, nome_arq)


@bp_cc.get("/cc")
@bp_cc.get("/castle-and-crusades")
def cc_index():
    """Interface do sistema Castle and Crusades."""
    return render_template("cc.html")


@bp_cc.get("/api/cc/opcoes")
def api_cc_opcoes():
    """Retorna todas as opções de criação de personagens de Castles & Crusades."""
    return jsonify(obter_opcoes_criacao())


@bp_cc.get("/api/cc/classes")
def api_cc_classes():
    """Retorna o catálogo completo das 13 classes de C&C (descrição, proficiências, habilidades e progressão)."""
    ouro_mapa = carregar_equipamentos().get("moedas", {}).get("ouro_inicial_por_classe", {})
    classes_lista: list[dict[str, Any]] = []
    for cls in listar_classes():
        copia = dict(cls)
        copia["ouro_inicial"] = ouro_mapa.get(cls["id"])
        classes_lista.append(copia)
    classes_lista.sort(key=lambda c: str(c.get("nome") or "").lower())
    return jsonify({"total": len(classes_lista), "classes": classes_lista}), 200


@bp_cc.get("/api/cc/racas")
def api_cc_racas():
    """Retorna o catálogo completo das 7 raças oficiais de C&C (ignorando disposições)."""
    racas_lista = [dict(r) for r in listar_racas()]
    racas_lista.sort(key=lambda r: str(r.get("nome") or "").lower())
    return jsonify({"total": len(racas_lista), "racas": racas_lista}), 200


_ROTULOS_CATEGORIAS_EQUIP_CC: dict[str, str] = {
    "armas_corpo_a_corpo": "Armas Corpo a Corpo",
    "armas_projeteis": "Armas de Projéteis",
    "armaduras": "Armaduras",
    "escudos": "Escudos",
    "elmos": "Elmos",
    "equipamento_geral": "Equipamento Geral",
    "roupas": "Roupas",
    "provisoes_e_alojamento": "Provisões & Alojamento",
    "transporte_e_arreios": "Transporte & Arreios",
}

_ORDEM_CATEGORIAS_EQUIP_INDICE: tuple[str, ...] = (
    "armas_corpo_a_corpo",
    "armas_projeteis",
    "armaduras",
    "escudos",
    "elmos",
    "equipamento_geral",
    "roupas",
    "provisoes_e_alojamento",
    "transporte_e_arreios",
)


@bp_cc.get("/api/cc/equipamentos")
def api_cc_equipamentos():
    """Retorna o catálogo completo de armas, armaduras e equipamentos de C&C com notas resolvidas."""
    eq = carregar_equipamentos()
    notas_tabelas = eq.get("notas_tabelas") or {}
    categorias_resumo: list[dict[str, Any]] = []
    itens_saida: list[dict[str, Any]] = []

    for cat in _ORDEM_CATEGORIAS_EQUIP_INDICE:
        if cat not in CATEGORIAS_EQUIPAMENTOS:
            continue
        lista_cat = eq.get(cat) or []
        cat_nome = _ROTULOS_CATEGORIAS_EQUIP_CC.get(cat, cat)
        categorias_resumo.append({"id": cat, "nome": cat_nome, "total": len(lista_cat)})

        nt_cat = notas_tabelas.get(cat)
        for item in lista_cat:
            copia = dict(item)
            copia["categoria"] = cat
            copia["categoria_nome"] = cat_nome
            notas_res: list[str] = []

            if isinstance(nt_cat, dict):
                for codigo in (item.get("notas") or []):
                    txt_nota = nt_cat.get(str(codigo))
                    if txt_nota and txt_nota not in notas_res:
                        notas_res.append(str(txt_nota))
                if cat == "equipamento_geral" and item.get("sb_texto") == "*" and nt_cat.get("*"):
                    txt_star = str(nt_cat["*"])
                    if txt_star not in notas_res:
                        notas_res.append(txt_star)
            elif cat == "elmos" and isinstance(nt_cat, str) and nt_cat.strip():
                notas_res.append(nt_cat.strip())

            if cat == "transporte_e_arreios" and "cota" in str(item.get("id") or "") and notas_tabelas.get("cota_montaria_ponei"):
                notas_res.append(str(notas_tabelas["cota_montaria_ponei"]))

            copia["notas_resolvidas"] = notas_res
            itens_saida.append(copia)

    return jsonify(
        {
            "total": len(itens_saida),
            "categorias": categorias_resumo,
            "itens": itens_saida,
            "notas_tabelas": notas_tabelas,
        }
    ), 200


@bp_cc.get("/api/cc/magias")
def api_cc_magias():
    """Retorna o catálogo de feitiços de C&C com filtros opcionais (`classe`, `circulo`, `q`)."""
    classe = str(request.args.get("classe") or "").strip().lower()
    circ_raw = str(request.args.get("circulo") or "").strip()
    busca = str(request.args.get("q") or "").strip().lower()

    circulo: int | None = None
    if circ_raw != "":
        try:
            circulo = int(circ_raw)
        except ValueError:
            return jsonify({"erro": f"Círculo inválido: {circ_raw!r}"}), 400

    filtradas: list[dict[str, Any]] = []
    for mag in listar_magias():
        cls_niveis = mag.get("classes_niveis") or {}
        if classe:
            if classe not in cls_niveis:
                continue
            if circulo is not None and cls_niveis.get(classe) != circulo:
                continue
        elif circulo is not None:
            if circulo not in cls_niveis.values():
                continue

        if busca:
            reverso = mag.get("reverso") or {}
            texto_busca = " ".join(
                [
                    str(mag.get("nome") or ""),
                    str(mag.get("descricao") or ""),
                    str(mag.get("componentes") or ""),
                    str(reverso.get("nome") or ""),
                ]
            ).lower()
            if busca not in texto_busca:
                continue

        filtradas.append(mag)

    filtradas.sort(key=lambda m: str(m.get("nome") or "").lower())
    return jsonify({"total": len(filtradas), "magias": filtradas}), 200


@bp_cc.post("/api/cc/rolar-atributos")
def api_cc_rolar_atributos():
    """Rola atributos conforme o método C&C selecionado (old_school_3d6_ordem, classico_3d6_livre, heroico_4d6, distribuido_62)."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    metodo = str(payload.get("metodo") or "classico_3d6_livre").strip()
    seed = payload.get("seed")
    try:
        resultado = rolar_atributos(metodo=metodo, seed=seed)
    except (ValueError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400
    return jsonify(resultado), 200


@bp_cc.post("/api/cc/rolar-ouro")
def api_cc_rolar_ouro():
    """Rola ou calcula o ouro inicial oficial da classe (ou classes em Multiclasse)."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    classe_id = str(payload.get("classe_id") or "").strip()
    if not classe_id:
        return jsonify({"erro": "Informe classe_id para rolar o ouro inicial."}), 400

    modo_classe = str(payload.get("modo_classe") or "simples").strip().lower()
    if modo_classe not in {"simples", "multiclasse", "classe_e_meia", "classe_e_meia_tardia"}:
        return jsonify({"erro": f"Modo de classe inválido: {modo_classe!r}"}), 400

    raw_secs = payload.get("classes_secundarias_ids")
    if raw_secs is not None and not isinstance(raw_secs, list):
        return jsonify({"erro": "Campo 'classes_secundarias_ids' deve ser uma lista."}), 400
    secs = [str(cid).strip() for cid in (raw_secs or []) if str(cid).strip()]
    classes_ids = [classe_id] + secs if modo_classe == "multiclasse" else [classe_id]
    modo = str(payload.get("modo") or "rolar").strip().lower()
    seed = payload.get("seed")

    try:
        resultado = rolar_ouro_inicial_combinado(
            modo_classe=modo_classe,
            classes_ids=classes_ids,
            modo=modo,
            seed=seed,
        )
    except (ValueError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400
    return jsonify(resultado), 200


@bp_cc.post("/api/cc/gerar")
def api_cc_gerar():
    """Gera a ficha completa de Castles & Crusades em JSON."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        ficha = gerar_ficha_cc(payload)
    except (ValueError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400
    return jsonify(ficha), 200


@bp_cc.post("/api/cc/procedural")
def api_cc_procedural():
    """Gera uma ficha procedural completa de C&C em qualquer um dos 4 métodos de atributos."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        ficha = gerar_personagem_procedural_cc(payload)
    except (ValueError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400
    return jsonify(ficha), 200


@bp_cc.post("/api/cc/subir-nivel")
def api_cc_subir_nivel():
    """Evolui uma ficha existente de C&C para o próximo nível (ou `novo_nivel` informado) até o 24º nível."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    ficha_in = payload.get("ficha") if isinstance(payload.get("ficha"), dict) else payload
    novo_nivel = payload.get("novo_nivel")
    seed = payload.get("seed")
    auto_completar = payload.get("auto_completar_novos_feiticos", True)
    adotar_classe_apoio_id = payload.get("adotar_classe_apoio_id")
    esp_arma_id = payload.get("especializacao_arma_id")
    esp_avancada_id = payload.get("especializacao_arma_avancada_id")
    maestria_arma_id = payload.get("maestria_arma_id")
    bonus_nv19 = payload.get("bonus_atributo_nv19_combatente")
    bonus_nv15 = payload.get("bonus_atributo_nv15")
    try:
        ficha_evoluida = subir_nivel_ficha_cc(
            ficha_in,
            novo_nivel=novo_nivel,
            seed=seed,
            auto_completar_novos_feiticos=bool(auto_completar),
            adotar_classe_apoio_id=adotar_classe_apoio_id,
            especializacao_arma_id=esp_arma_id,
            especializacao_arma_avancada_id=esp_avancada_id,
            maestria_arma_id=maestria_arma_id,
            bonus_atributo_nv19_combatente=bonus_nv19,
            bonus_atributo_nv15=bonus_nv15,
        )
    except (ValueError, KeyError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400
    return jsonify(ficha_evoluida), 200


@bp_cc.post("/api/cc/exportar/txt-pdf")
def api_cc_exportar_txt_pdf():
    """Exporta a ficha C&C em texto limpo estruturado no formato `.pdf` somente leitura (travado contra edição)."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        ficha = _resolver_ficha_cc_para_exportacao(payload)
        conteudo_pdf = exportar_ficha_cc_txt_pdf(ficha)
        cab = ficha["cabecalho"]
        nome_padrao = nome_arquivo_seguro_cc(cab.get("nome"), cab.get("classe_nome"), int(cab.get("nivel") or 1), "pdf")
        nome_texto = nome_padrao[:-4] + "_texto.pdf"
        return criar_resposta_download(conteudo_pdf, "application/pdf", nome_texto)
    except (ValueError, KeyError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400


@bp_cc.post("/api/cc/exportar/txt")
def api_cc_exportar_txt():
    """Exporta a ficha C&C em texto plano `.txt` UTF-8."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        ficha = _resolver_ficha_cc_para_exportacao(payload)
        conteudo_txt = exportar_ficha_cc_txt(ficha)
        return _resposta_download_cc(conteudo_txt, "text/plain; charset=utf-8", "txt", ficha)
    except (ValueError, KeyError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400


@bp_cc.post("/api/cc/exportar/docx")
def api_cc_exportar_docx():
    """Exporta a ficha C&C em documento `.docx` (OOXML)."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        ficha = _resolver_ficha_cc_para_exportacao(payload)
        conteudo_docx = exportar_ficha_cc_docx(ficha)
        return _resposta_download_cc(
            conteudo_docx,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "docx",
            ficha,
        )
    except (ValueError, KeyError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400


@bp_cc.post("/api/cc/exportar/pdf")
def api_cc_exportar_pdf():
    """Exporta a ficha C&C preenchida no template PDF oficial do livro."""
    payload = extrair_payload()
    if payload is None:
        return jsonify({"erro": "Corpo da requisição inválido; esperado objeto JSON."}), 400

    try:
        ficha = _resolver_ficha_cc_para_exportacao(payload)
        conteudo_pdf = exportar_ficha_cc_pdf(ficha)
        return _resposta_download_cc(conteudo_pdf, "application/pdf", "pdf", ficha)
    except (ValueError, FileNotFoundError, KeyError, TypeError) as exc:
        return jsonify({"erro": str(exc)}), 400
