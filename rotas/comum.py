"""Utilitários HTTP compartilhados pelos Blueprints do Portal de Fichas RPG."""

from __future__ import annotations

from typing import Any

from flask import Response, request


def extrair_payload() -> dict[str, Any] | None:
    """Extrai objeto JSON da requisição com fallback para formulário."""
    payload = request.get_json(silent=True)
    if payload is None:
        payload = request.form.to_dict() if request.form else {}
    return payload if isinstance(payload, dict) else None


def criar_resposta_download(
    conteudo: str | bytes,
    mimetype: str,
    nome_arquivo: str,
) -> Response:
    """Cria uma resposta HTTP de download com Content-Disposition em anexo."""
    resp = Response(conteudo, mimetype=mimetype)
    resp.headers["Content-Disposition"] = f'attachment; filename="{nome_arquivo}"'
    return resp
