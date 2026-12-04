"""Blueprint das rotas Web e API REST de Dungeons & Dragons 3.5 (/dnd35 e /api/dnd35/*)."""

from __future__ import annotations

from flask import Blueprint, jsonify, render_template

from motor.motor_dnd35.dados import resumo_catalogo_dnd35

bp_dnd35 = Blueprint("dnd35", __name__)


@bp_dnd35.get("/dnd35")
@bp_dnd35.get("/dnd-3-5")
def dnd35_index():
    """Interface inicial do sistema Dungeons & Dragons 3.5."""
    return render_template("dnd35.html")


@bp_dnd35.get("/api/dnd35/status")
def api_dnd35_status():
    """Retorna o status e o resumo do catálogo carregado de D&D 3.5."""
    resumo = resumo_catalogo_dnd35()
    return jsonify(
        {
            **resumo,
            "marco_atual": "nivel_1_em_preparacao",
            "marcos": [1, 5, 10, 15, 20],
        }
    )
