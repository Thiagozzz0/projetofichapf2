"""Registro central dos Blueprints Flask do Portal de Fichas RPG."""

from __future__ import annotations

from flask import Flask

from .cc import bp_cc
from .cc_mestre import bp_cc_mestre
from .dnd35 import bp_dnd35
from .hub import bp_hub
from .pf2 import bp_pf2


def registrar_rotas(app: Flask) -> None:
    """Registra todos os blueprints de interface e API na aplicação Flask."""
    app.register_blueprint(bp_hub)
    app.register_blueprint(bp_pf2)
    app.register_blueprint(bp_cc)
    app.register_blueprint(bp_cc_mestre)
    app.register_blueprint(bp_dnd35)


__all__ = ["bp_hub", "bp_pf2", "bp_cc", "bp_cc_mestre", "bp_dnd35", "registrar_rotas"]
