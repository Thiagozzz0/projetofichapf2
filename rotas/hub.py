"""Blueprint do Portal inicial (/) e verificação de saúde multi-sistema (/api/saude)."""

from __future__ import annotations

from flask import Blueprint, jsonify, render_template

from motor.motor_cc.dados import (
    listar_classes as listar_classes_cc,
    listar_magias as listar_magias_cc,
    listar_racas as listar_racas_cc,
    mapa_todos_equipamentos as mapa_equipamentos_cc,
)
from motor.motor_dnd35.dados import resumo_catalogo_dnd35
from motor.motor_pf2 import carregar_dados as carregar_dados_pf2

bp_hub = Blueprint("hub", __name__)


@bp_hub.get("/")
def index():
    """Portal inicial de seleção do sistema de RPG (Pathfinder 2e, Castles & Crusades e D&D 3.5)."""
    return render_template("hub.html")


@bp_hub.get("/api/saude")
def api_saude():
    """Verifica disponibilidade do serviço e integridade dos dados carregados (PF2e, C&C e D&D 3.5)."""
    dados_pf2 = carregar_dados_pf2()
    racas_cc = listar_racas_cc()
    classes_cc = listar_classes_cc()
    magias_cc = listar_magias_cc()
    equipamentos_cc = mapa_equipamentos_cc()
    resumo_dnd35 = resumo_catalogo_dnd35()

    resumo_pf2 = {
        "status": "ok",
        "ancestralidades": len(dados_pf2.ancestralidades),
        "biografias": len(dados_pf2.biografias),
        "classes": len(dados_pf2.classes),
        "conceitos": len(dados_pf2.conceitos),
        "pericias": len(dados_pf2.pericias),
        "magias": len(dados_pf2.magias),
        "divindades": len(dados_pf2.divindades),
    }
    resumo_cc = {
        "status": "ok",
        "racas": len(racas_cc),
        "classes": len(classes_cc),
        "magias": len(magias_cc),
        "equipamentos": len(equipamentos_cc),
    }

    return jsonify(
        {
            **resumo_pf2,
            "sistemas": {
                "pf2": resumo_pf2,
                "cc": resumo_cc,
                "dnd35": resumo_dnd35,
            },
        }
    )
