"""Área do Mestre (Castle Keeper) de Castles & Crusades — pacote isolado do gerador de fichas do jogador.

Regras de isolamento:
- Este pacote pode **ler** módulos de `motor.motor_cc` (ex.: dados de nomes, procedural), mas
  nenhum módulo do jogador deve importar `motor.motor_cc.mestre`.
- Cada gerador futuro ganha seu próprio módulo aqui (ex.: `nomes.py`, `npcs_civis.py`, `ambientes.py`)
  e **sempre** devolve resultados via `contrato.criar_resultado()` (ver `contrato.py`).
"""

from motor.motor_cc.mestre.ambientes import (
    BIOMAS_AMBIENTE,
    carregar_dados_ambientes,
    catalogo_ambientes,
    gerar_ambientes,
)
from motor.motor_cc.mestre.contrato import (
    TIPOS_BLOCO,
    VERSAO_CONTRATO,
    ContratoInvalido,
    bloco,
    criar_resultado,
    gerar_texto_copiavel,
    montar_resposta,
    resultado_exemplo,
    validar_resultado,
)
from motor.motor_cc.mestre.dados import (
    DIR_DADOS_MESTRE,
    STATUS_FERRAMENTA,
    carregar_registro_ferramentas,
    listar_secoes_com_ferramentas,
)
from motor.motor_cc.mestre.escudo import (
    DADOS_VALIDOS,
    MODOS_ROLAGEM,
    referencia_escudo,
    rolar_dados_mestre,
)
from motor.motor_cc.mestre.lugares import (
    FORMATOS_ESTALAGEM,
    TIPOS_ESTABELECIMENTO,
    carregar_dados_lugares,
    catalogo_lugares,
    gerar_lugares,
)
from motor.motor_cc.mestre.masmorra import (
    MODOS_MASMORRA,
    TEMAS_MASMORRA,
    carregar_dados_masmorra,
    catalogo_masmorra,
    gerar_masmorra,
)
from motor.motor_cc.mestre.nomes import (
    TIPOS_GERACAO_NOMES,
    carregar_dados_nomes,
    gerar_nomes,
    opcoes_nomes,
)
from motor.motor_cc.mestre.util import (
    LIMITE_QUANTIDADE,
    deduplicar_textos,
    validar_inteiro,
    validar_quantidade,
)
from motor.motor_cc.mestre.npcs_civis import (
    GENEROS_NPC,
    carregar_dados_npcs_civis,
    catalogo_npcs_civis,
    gerar_npcs_civis,
)
from motor.motor_cc.mestre.oraculo import (
    MODOS_ORACULO,
    PROBABILIDADES_ORACULO,
    carregar_dados_oraculo,
    catalogo_oraculo,
    gerar_oraculo,
)

__all__ = [
    "BIOMAS_AMBIENTE",
    "DADOS_VALIDOS",
    "DIR_DADOS_MESTRE",
    "FORMATOS_ESTALAGEM",
    "GENEROS_NPC",
    "LIMITE_QUANTIDADE",
    "MODOS_MASMORRA",
    "MODOS_ORACULO",
    "MODOS_ROLAGEM",
    "PROBABILIDADES_ORACULO",
    "STATUS_FERRAMENTA",
    "TEMAS_MASMORRA",
    "TIPOS_BLOCO",
    "TIPOS_ESTABELECIMENTO",
    "TIPOS_GERACAO_NOMES",
    "VERSAO_CONTRATO",
    "ContratoInvalido",
    "bloco",
    "carregar_dados_ambientes",
    "carregar_dados_lugares",
    "carregar_dados_masmorra",
    "carregar_dados_nomes",
    "carregar_dados_npcs_civis",
    "carregar_dados_oraculo",
    "carregar_registro_ferramentas",
    "catalogo_ambientes",
    "catalogo_lugares",
    "catalogo_masmorra",
    "catalogo_npcs_civis",
    "catalogo_oraculo",
    "criar_resultado",
    "deduplicar_textos",
    "gerar_ambientes",
    "gerar_lugares",
    "gerar_masmorra",
    "gerar_nomes",
    "gerar_npcs_civis",
    "gerar_oraculo",
    "gerar_texto_copiavel",
    "listar_secoes_com_ferramentas",
    "montar_resposta",
    "opcoes_nomes",
    "referencia_escudo",
    "resultado_exemplo",
    "rolar_dados_mestre",
    "validar_inteiro",
    "validar_quantidade",
    "validar_resultado",
]
