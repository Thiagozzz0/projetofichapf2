"""Motor de regras e exportadores de Castles & Crusades (1ª Edição Brasileira)."""

from motor.motor_cc.atributos import METODOS_GERACAO, rolar_atributos
from motor.motor_cc.combate import REGRAS_PV
from motor.motor_cc.conceitos import (
    sortear_alcunha_cc,
    sortear_identidade_cc,
    sortear_nome_cc,
    sortear_titulo_cc,
)
from motor.motor_cc.exportacao import (
    exportar_ficha_cc_docx,
    exportar_ficha_cc_pdf,
    exportar_ficha_cc_txt,
    exportar_ficha_cc_txt_pdf,
    nome_arquivo_seguro_cc,
)
from motor.motor_cc.gerador import gerar_ficha_cc, obter_opcoes_criacao
from motor.motor_cc.multiclasse import MODOS_CLASSE, rolar_ouro_inicial_combinado
from motor.motor_cc.procedural import (
    PAPEIS_POR_CLASSE,
    PAPEIS_PROCEDURAIS,
    formatar_resumo_conceito_cc,
    gerar_personagem_procedural_cc,
)
from motor.motor_cc.proficiencias import obter_proficiencias_classe_cc, obter_proficiencias_combinadas_cc
from motor.motor_cc.progressao import subir_nivel_ficha_cc

__all__ = [
    "METODOS_GERACAO",
    "MODOS_CLASSE",
    "PAPEIS_POR_CLASSE",
    "PAPEIS_PROCEDURAIS",
    "REGRAS_PV",
    "exportar_ficha_cc_docx",
    "exportar_ficha_cc_pdf",
    "exportar_ficha_cc_txt",
    "exportar_ficha_cc_txt_pdf",
    "gerar_ficha_cc",
    "gerar_personagem_procedural_cc",
    "nome_arquivo_seguro_cc",
    "obter_opcoes_criacao",
    "obter_proficiencias_classe_cc",
    "obter_proficiencias_combinadas_cc",
    "rolar_atributos",
    "rolar_ouro_inicial_combinado",
    "sortear_alcunha_cc",
    "sortear_identidade_cc",
    "sortear_nome_cc",
    "sortear_titulo_cc",
    "subir_nivel_ficha_cc",
]
