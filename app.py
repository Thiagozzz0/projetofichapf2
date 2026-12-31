"""Aplicação Flask e fábrica de rotas do Portal Multi-Sistema de Fichas RPG (Pathfinder 2e, Castles & Crusades e D&D 3.5)."""

from __future__ import annotations

import os
import secrets
from typing import Any

from flask import Flask

from rotas import registrar_rotas

_DEBUG_ATIVO = os.environ.get("FLASK_DEBUG", "0").strip().lower() in {"1", "true", "yes"}
ASSET_VERSION = "171"


def criar_app() -> Flask:
    """Cria e configura a aplicação Flask com os Blueprints dos sistemas."""
    flask_app = Flask(__name__, static_folder="static", static_url_path="/static")
    flask_app.json.ensure_ascii = False
    flask_app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)
    flask_app.config["SESSION_COOKIE_HTTPONLY"] = True
    flask_app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    if _DEBUG_ATIVO:
        flask_app.config["TEMPLATES_AUTO_RELOAD"] = True
        flask_app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

    @flask_app.context_processor
    def _injetar_variaveis_template() -> dict[str, Any]:
        return {"asset_v": ASSET_VERSION}

    registrar_rotas(flask_app)
    return flask_app


app = criar_app()

if __name__ == "__main__":
    app.run(debug=_DEBUG_ATIVO, use_reloader=_DEBUG_ATIVO, host="127.0.0.1", port=5000)
