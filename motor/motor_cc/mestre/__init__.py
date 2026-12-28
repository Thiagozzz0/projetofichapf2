"""Área do Mestre (Castle Keeper) de Castles & Crusades — pacote isolado do gerador de fichas do jogador.

Regras de isolamento:
- Este pacote pode **ler** módulos de `motor.motor_cc` (ex.: dados de nomes, procedural), mas
  nenhum módulo do jogador deve importar `motor.motor_cc.mestre`.
- Cada gerador futuro ganha seu próprio módulo aqui (ex.: `nomes.py`, `npcs_civis.py`, `ambientes.py`)
  e **sempre** devolve resultados via `contrato.criar_resultado()` (ver `contrato.py`).
"""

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

__all__ = [
    "DIR_DADOS_MESTRE",
    "STATUS_FERRAMENTA",
    "TIPOS_BLOCO",
    "VERSAO_CONTRATO",
    "ContratoInvalido",
    "bloco",
    "carregar_registro_ferramentas",
    "criar_resultado",
    "gerar_texto_copiavel",
    "listar_secoes_com_ferramentas",
    "montar_resposta",
    "resultado_exemplo",
    "validar_resultado",
]
