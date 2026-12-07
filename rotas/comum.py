"""Utilitários HTTP compartilhados pelos Blueprints do Portal de Fichas RPG."""

from __future__ import annotations

from typing import Any

from flask import Response, request


def extrair_payload() -> dict[str, Any] | None:
    """Extrai objeto JSON da requisição com fallback para formulário."""
    if request.is_json:
        bruto = request.get_data(cache=True)
        if not bruto or not bruto.strip():
            return {}
        payload = request.get_json(silent=True)
        return payload if isinstance(payload, dict) else None
    if request.form:
        return request.form.to_dict()
    payload = request.get_json(silent=True)
    if payload is not None:
        return payload if isinstance(payload, dict) else None
    return {}


def criar_resposta_download(
    conteudo: str | bytes,
    mimetype: str,
    nome_arquivo: str,
) -> Response:
    """Cria uma resposta HTTP de download com Content-Disposition em anexo."""
    resp = Response(conteudo, mimetype=mimetype)
    resp.headers["Content-Disposition"] = f'attachment; filename="{nome_arquivo}"'
    return resp
