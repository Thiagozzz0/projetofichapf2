"""Gerador procedural de personagens para Castles & Crusades (1ª Edição Brasileira).

Suporta os 4 estilos de geração de atributos + seleção "aleatorio" em qualquer campo:
- old_school_3d6_ordem: rola 3d6 puro na ordem FOR -> DES -> CON -> INT -> SAB -> CAR e escolhe classe/raça compatíveis
- classico_3d6_livre: rola 3d6 puro x6 e aloca os resultados segundo a prioridade da classe
- heroico_4d6: rola 4d6 (descarta menor) puro x6 e aloca segundo a prioridade da classe
- distribuido_62: distribui exatamente 62 pontos (entre 3 e 18) com foco na classe e variação aleatória

Garantia de aleatoriedade: nas rolagens de dados e sorteios "aleatorio" não há reroll oculto,
piso artificial nem preferência por números.
"""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.atributos import (
    METODOS_GERACAO,
    ORDEM_ATRIBUTOS,
    SIGLAS_ATRIBUTOS,
    VALOR_MAXIMO_BASE,
    VALOR_MINIMO_BASE,
    rolar_atributos,
)
from motor.motor_cc.combate import REGRAS_PV
from motor.motor_cc.dados import (
    carregar_listas_magias,
    listar_disposicoes,
    listar_racas,
    mapa_classes,
    mapa_racas,
    mapa_todos_equipamentos,
)
from motor.motor_cc.equipamentos import (
    calcular_categoria_sobrecarga,
    calcular_sb_com_capacidade,
    obter_ouro_inicial,
)
from motor.motor_cc.multiclasse import (
    MODOS_CLASSE,
    calcular_nivel_apoio,
    eh_modo_classe_e_meia,
    obter_ouro_inicial_combinado,
    validar_combinacao_classes,
)
from motor.motor_cc.proficiencias import obter_proficiencias_combinadas_cc

_VALORES_ALEATORIO = {"aleatorio", "aleatoria"}

_ARMAS_GRANDES_IDS_PEQUENO: frozenset[str] = frozenset(
    {
        "arco_longo",
        "arco_longo_composto",
        "besta_pesada",
        "lanca_pesada",
        "lanca_longa",
        "espada_bastarda",
    }
)


def _eh_arma_grande_para_pequeno(it: dict[str, Any]) -> bool:
    """Indica se uma arma é grande demais (duas mãos, haste ou arco/lança longa) para raças pequenas."""
    return bool(
        it.get("duas_maos")
        or it.get("arma_de_haste")
        or str(it.get("id") or "") in _ARMAS_GRANDES_IDS_PEQUENO
    )

PAPEIS_PROCEDURAIS: dict[str, dict[str, Any]] = {
    "qualquer": {
        "id": "qualquer",
        "nome": "Qualquer Papel (Aleatório)",
        "classes": [
            "barbaro",
            "bardo",
            "cavaleiro",
            "clerigo",
            "combatente",
            "druida",
            "explorador",
            "ilusionista",
            "lutador",
            "mago",
            "paladino",
            "trapaceiro",
            "assassino",
        ],
    },
    "linha_frente": {
        "id": "linha_frente",
        "nome": "Linha de Frente (Marcial)",
        "classes": ["combatente", "barbaro", "cavaleiro", "paladino", "lutador"],
    },
    "furtivo_explorador": {
        "id": "furtivo_explorador",
        "nome": "Furtivo & Explorador",
        "classes": ["trapaceiro", "assassino", "explorador", "bardo"],
    },
    "social_carisma": {
        "id": "social_carisma",
        "nome": "Social & Carisma (Líder / Diplomata)",
        "classes": ["bardo", "cavaleiro", "paladino"],
    },
    "arcano": {
        "id": "arcano",
        "nome": "Conjurador Arcano",
        "classes": ["mago", "ilusionista"],
    },
    "divino": {
        "id": "divino",
        "nome": "Conjurador Divino",
        "classes": ["clerigo", "druida"],
    },
}

PRIORIDADE_ATRIBUTOS_CLASSE: dict[str, tuple[str, ...]] = {
    "combatente": ("forca", "constituicao", "destreza", "sabedoria", "carisma", "inteligencia"),
    "barbaro": ("constituicao", "forca", "destreza", "sabedoria", "carisma", "inteligencia"),
    "cavaleiro": ("carisma", "forca", "constituicao", "destreza", "sabedoria", "inteligencia"),
    "paladino": ("carisma", "forca", "constituicao", "sabedoria", "destreza", "inteligencia"),
    "lutador": ("constituicao", "destreza", "forca", "sabedoria", "inteligencia", "carisma"),
    "explorador": ("forca", "destreza", "constituicao", "sabedoria", "inteligencia", "carisma"),
    "trapaceiro": ("destreza", "inteligencia", "carisma", "constituicao", "sabedoria", "forca"),
    "assassino": ("destreza", "forca", "inteligencia", "constituicao", "sabedoria", "carisma"),
    "bardo": ("carisma", "inteligencia", "destreza", "constituicao", "sabedoria", "forca"),
    "clerigo": ("sabedoria", "constituicao", "forca", "carisma", "destreza", "inteligencia"),
    "druida": ("sabedoria", "constituicao", "destreza", "inteligencia", "carisma", "forca"),
    "mago": ("inteligencia", "destreza", "constituicao", "sabedoria", "carisma", "forca"),
    "ilusionista": ("inteligencia", "destreza", "carisma", "constituicao", "sabedoria", "forca"),
}

PAPEIS_POR_CLASSE: dict[str, list[dict[str, Any]]] = {
    "combatente": [
        {
            "id": "baluarte",
            "nome": "Baluarte (Escudo & Linha de Frente)",
            "descricao": "Combatente de linha de frente focado em defesa sólida, retenção de inimigos e uso de escudo e armadura para proteger aliados.",
            "foco": "Combate corporal, proteção de aliados e CA alta",
            "equipamentos_resumo": "Armadura média/pesada, escudo de aço e espada longa, maça pesada ou martelo de guerra",
            "prioridade_atributos": ("forca", "constituicao", "destreza", "sabedoria", "carisma", "inteligencia"),
            "usar_escudo": True,
            "armaduras_preferidas": ["cota_de_malha_completa", "loriga_de_cota_de_malha", "cota_de_escamas", "camisa_de_cota_de_malha", "armadura_de_couro"],
            "escudos_preferidos": ["escudo_grande_de_aco", "escudo_medio_de_aco", "escudo_medio_de_madeira", "broquel"],
            "armas_primarias": ["espada_longa", "maca_pesada", "machado_de_batalha", "espada_curta"],
            "armas_secundarias": ["adaga", "lanca"],
        },
        {
            "id": "duas_maos",
            "nome": "Destruidor (Armas de Duas Mãos)",
            "descricao": "Guerreiro ofensivo especializado em Especialização em Arma com montantes e machados pesados, trocando o escudo por máximo dano por golpe.",
            "foco": "Dano bruto corpo a corpo com armas de duas mãos",
            "equipamentos_resumo": "Armadura média/pesada (sem escudo) e espada de duas mãos, machado de duas mãos ou alabarda",
            "prioridade_atributos": ("forca", "constituicao", "destreza", "sabedoria", "carisma", "inteligencia"),
            "usar_escudo": False,
            "armaduras_preferidas": ["cota_de_malha_completa", "cota_de_placas", "cota_de_escamas", "camisa_de_cota_de_malha", "armadura_de_couro"],
            "escudos_preferidos": [],
            "armas_primarias": ["espada_duas_maos", "machado_duas_maos", "espada_bastarda", "alabarda"],
            "armas_secundarias": ["espada_curta", "adaga"],
        },
        {
            "id": "arqueiro",
            "nome": "Arqueiro de Elite (Longo Alcance)",
            "descricao": "Combatente ágil voltado ao domínio de arcos e ataques à distância precisos, mantendo mobilidade leve para punir alvos antes do corpo a corpo.",
            "foco": "Precisão à distância, mobilidade e controle de alcance",
            "equipamentos_resumo": "Armadura leve ou média flexível (sem escudo), arco longo/curto com aljava de flechas e lâmina curta reserva",
            "prioridade_atributos": ("destreza", "forca", "constituicao", "sabedoria", "inteligencia", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": ["couro_tachado", "armadura_de_couro", "camisa_de_cota_de_malha", "armadura_acolchoada"],
            "escudos_preferidos": [],
            "armas_primarias": ["arco_longo", "arco_curto"],
            "armas_secundarias": ["espada_curta", "adaga"],
        },
        {
            "id": "esgrimista",
            "nome": "Duelista Ágil (Esgrima)",
            "descricao": "Combatente veloz que combina Força e alta Destreza na CA para duelos individuais, usando armadura média leve sem sacrificar agilidade.",
            "foco": "Duelos corpo a corpo, esquiva e versatilidade ofensiva",
            "equipamentos_resumo": "Armadura leve/média (couro tachado ou camisa de malha), rapieira ou espada longa e adaga",
            "prioridade_atributos": ("forca", "destreza", "constituicao", "carisma", "sabedoria", "inteligencia"),
            "usar_escudo": False,
            "armaduras_preferidas": ["camisa_de_cota_de_malha", "couro_tachado", "armadura_de_couro", "casaco_de_couro"],
            "escudos_preferidos": [],
            "armas_primarias": ["espada_rapieira", "espada_longa", "espada_curta"],
            "armas_secundarias": ["adaga", "arco_curto"],
        },
    ],
    "barbaro": [
        {
            "id": "berserker",
            "nome": "Berserker Selvagem (Duas Mãos)",
            "descricao": "Guerreiro tribal movido por Instinto Primitivo e golpes devastadores com armas pesadas, absorvendo impacto com Constituição e dado de vida d12.",
            "foco": "Impacto máximo corpo a corpo e alta reserva de PV",
            "equipamentos_resumo": "Peles ou cota leve (sem escudo) e machado ou espada de duas mãos com machadinha reserva",
            "prioridade_atributos": ("forca", "constituicao", "destreza", "sabedoria", "carisma", "inteligencia"),
            "usar_escudo": False,
            "armaduras_preferidas": ["cota_de_escamas", "peles", "couro_tachado", "armadura_de_couro"],
            "escudos_preferidos": [],
            "armas_primarias": ["machado_duas_maos", "espada_duas_maos", "espada_bastarda"],
            "armas_secundarias": ["machado_mao_arremesso", "adaga"],
        },
        {
            "id": "saqueador",
            "nome": "Saqueador Tribal (Machado & Escudo)",
            "descricao": "Incursor resistente que combina Senso de Combate e escudo para segurar flancos em batalha, com armas de arremesso para abrir engajamentos.",
            "foco": "Resistência na linha de frente e combate versátil",
            "equipamentos_resumo": "Peles ou cota de escamas, escudo de madeira ou aço, machado de batalha e lança/machadinha",
            "prioridade_atributos": ("constituicao", "forca", "destreza", "sabedoria", "carisma", "inteligencia"),
            "usar_escudo": True,
            "armaduras_preferidas": ["cota_de_escamas", "peles", "couro_tachado", "armadura_de_couro"],
            "escudos_preferidos": ["escudo_medio_de_madeira", "escudo_medio_de_aco", "escudo_pequeno_de_madeira", "broquel"],
            "armas_primarias": ["machado_de_batalha", "espada_longa", "martelo_guerra"],
            "armas_secundarias": ["lanca", "machado_mao_arremesso"],
        },
        {
            "id": "cacador_ermo",
            "nome": "Caçador dos Ermos (Arco & Lança)",
            "descricao": "Batedor rústico que aproveita Caçador de Cervos e alta Destreza para emboscar presas nos ermos e recuar sem perder proteção.",
            "foco": "Emboscadas, mobilidade em terreno selvagem e tiro com arco",
            "equipamentos_resumo": "Armadura de couro ou peles (sem escudo), arco curto com flechas e lança ou adaga",
            "prioridade_atributos": ("destreza", "constituicao", "forca", "sabedoria", "inteligencia", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": ["armadura_de_couro", "peles", "casaco_de_couro", "armadura_acolchoada"],
            "escudos_preferidos": [],
            "armas_primarias": ["arco_curto", "lanca"],
            "armas_secundarias": ["machado_de_batalha", "adaga"],
        },
        {
            "id": "chefe_guerra",
            "nome": "Chefe de Guerra (Líder Imponente)",
            "descricao": "Líder bárbaro de presença intimidadora e vigor implacável, preparado para comandar clãs, resistir a emboscadas e liderar cargas frontais.",
            "foco": "Liderança tribal, resistência física e presença social",
            "equipamentos_resumo": "Cota de escamas ou peles (sem escudo) e espada bastarda ou machado de batalha",
            "prioridade_atributos": ("constituicao", "forca", "carisma", "destreza", "sabedoria", "inteligencia"),
            "usar_escudo": False,
            "armaduras_preferidas": ["cota_de_escamas", "camisa_de_cota_de_malha", "peles", "armadura_de_couro"],
            "escudos_preferidos": [],
            "armas_primarias": ["espada_bastarda", "machado_de_batalha", "clava"],
            "armas_secundarias": ["lanca", "adaga"],
        },
    ],
    "cavaleiro": [
        {
            "id": "lanceiro",
            "nome": "Cavaleiro de Lança (Investida)",
            "descricao": "Especialista em Equitação e cargas montadas de alto impacto, combinando armadura pesada, escudo e lança para romper formações inimigas.",
            "foco": "Investida montada, impacto de lança e proteção blindada",
            "equipamentos_resumo": "Armadura média/pesada, escudo de aço, lança de cavalaria e espada longa",
            "prioridade_atributos": ("forca", "carisma", "constituicao", "destreza", "sabedoria", "inteligencia"),
            "usar_escudo": True,
            "armaduras_preferidas": ["cota_de_malha_completa", "cota_de_placas", "cota_de_escamas", "camisa_de_cota_de_malha", "armadura_de_couro"],
            "escudos_preferidos": ["escudo_grande_de_aco", "escudo_medio_de_aco", "escudo_medio_de_madeira", "broquel"],
            "armas_primarias": ["lanca_pesada", "lanca", "espada_longa"],
            "armas_secundarias": ["espada_longa", "adaga"],
        },
        {
            "id": "comandante",
            "nome": "Comandante Nobre (Liderança)",
            "descricao": "Cavaleiro focado em Inspirar Aliados e comando tático pelo Carisma, sustentando a moral do grupo na vanguarda com espada e escudo.",
            "foco": "Liderança em campo, inspiração de aliados e combate frontal",
            "equipamentos_resumo": "Armadura de malha ou escamas, escudo de aço e espada longa ou bastarda",
            "prioridade_atributos": ("carisma", "forca", "constituicao", "sabedoria", "destreza", "inteligencia"),
            "usar_escudo": True,
            "armaduras_preferidas": ["cota_de_malha_completa", "loriga_de_cota_de_malha", "camisa_de_cota_de_malha", "cota_de_escamas", "armadura_de_couro"],
            "escudos_preferidos": ["escudo_medio_de_aco", "escudo_grande_de_aco", "escudo_medio_de_madeira", "broquel"],
            "armas_primarias": ["espada_longa", "espada_bastarda"],
            "armas_secundarias": ["lanca", "adaga"],
        },
        {
            "id": "campeao_justa",
            "nome": "Campeão de Torneio (Duelo)",
            "descricao": "Duelista nobre com técnica refinada em armas marciais e agilidade defensiva, equilibrando precisão ofensiva com presença cortês.",
            "foco": "Duelos individuais, versatilidade de armas e CA equilibrada",
            "equipamentos_resumo": "Camisa ou cota de malha, escudo médio/pequeno e espada bastarda, rapieira ou espada longa",
            "prioridade_atributos": ("forca", "destreza", "carisma", "constituicao", "sabedoria", "inteligencia"),
            "usar_escudo": True,
            "armaduras_preferidas": ["camisa_de_cota_de_malha", "peitoral_de_bronze", "cota_de_escamas", "couro_tachado", "armadura_de_couro"],
            "escudos_preferidos": ["escudo_medio_de_aco", "escudo_pequeno_de_aco", "broquel", "escudo_medio_de_madeira"],
            "armas_primarias": ["espada_bastarda", "espada_rapieira", "espada_longa"],
            "armas_secundarias": ["adaga"],
        },
        {
            "id": "guardiao_muralha",
            "nome": "Guardião da Bastilha (Resistência)",
            "descricao": "Baluarte blindado dedicado a segurar portões e gargalos táticos, priorizando Constituição elevada, armadura robusta e escudo grande.",
            "foco": "Defesa de posição, absorção de dano e resistência a cercos",
            "equipamentos_resumo": "Cota de malha ou escamas, escudo grande/médio de aço e martelo de guerra ou espada longa",
            "prioridade_atributos": ("constituicao", "carisma", "forca", "sabedoria", "destreza", "inteligencia"),
            "usar_escudo": True,
            "armaduras_preferidas": ["cota_de_malha_completa", "cota_de_talas", "cota_de_escamas", "camisa_de_cota_de_malha", "armadura_de_couro"],
            "escudos_preferidos": ["escudo_grande_de_aco", "escudo_medio_de_aco", "escudo_medio_de_madeira", "broquel"],
            "armas_primarias": ["martelo_guerra", "espada_longa"],
            "armas_secundarias": ["lanca", "adaga"],
        },
    ],
    "paladino": [
        {
            "id": "cruzado_escudo",
            "nome": "Cruzado Protetor (Espada & Escudo)",
            "descricao": "Paladino focado em combate de escudo e espada, voltado para as habilidades de combate corporal, defesa elevada (CA alta) e proteção da linha de frente.",
            "foco": "Combate corporal, proteção de aliados e CA alta",
            "equipamentos_resumo": "Armadura média/pesada, escudo de aço e espada longa, maça pesada ou martelo de guerra",
            "prioridade_atributos": ("forca", "constituicao", "carisma", "destreza", "sabedoria", "inteligencia"),
            "usar_escudo": True,
            "armaduras_preferidas": ["cota_de_malha_completa", "loriga_de_cota_de_malha", "cota_de_escamas", "camisa_de_cota_de_malha", "armadura_de_couro"],
            "escudos_preferidos": ["escudo_grande_de_aco", "escudo_medio_de_aco", "escudo_medio_de_madeira", "broquel"],
            "armas_primarias": ["espada_longa", "maca_pesada", "martelo_guerra"],
            "armas_secundarias": ["lanca", "adaga"],
        },
        {
            "id": "vingador_sagrado",
            "nome": "Vingador Sagrado (Duas Mãos)",
            "descricao": "Campeão devoto focado em Destruir o Mal e golpes punitivos com armas de duas mãos, priorizando poder ofensivo sobre o uso de escudo.",
            "foco": "Dano sagrado corpo a corpo contra inimigos do bem",
            "equipamentos_resumo": "Armadura média/pesada (sem escudo), símbolo sagrado e espada de duas mãos ou bastarda",
            "prioridade_atributos": ("forca", "carisma", "constituicao", "sabedoria", "destreza", "inteligencia"),
            "usar_escudo": False,
            "armaduras_preferidas": ["cota_de_malha_completa", "cota_de_placas", "cota_de_escamas", "camisa_de_cota_de_malha", "armadura_de_couro"],
            "escudos_preferidos": [],
            "armas_primarias": ["espada_duas_maos", "espada_bastarda", "martelo_guerra"],
            "armas_secundarias": ["espada_longa", "adaga"],
        },
        {
            "id": "inquisidor",
            "nome": "Inquisidor Vigilante (Sabedoria)",
            "descricao": "Paladino atento que une Detectar o Mal a alta Sabedoria para perceber emboscadas, resistir a encantamentos e julgar corrupção.",
            "foco": "Percepção, resistência mental e combate com escudo",
            "equipamentos_resumo": "Cota de escamas ou camisa de malha, escudo de aço, símbolo sagrado e martelo de guerra ou maça",
            "prioridade_atributos": ("sabedoria", "carisma", "forca", "constituicao", "destreza", "inteligencia"),
            "usar_escudo": True,
            "armaduras_preferidas": ["cota_de_escamas", "camisa_de_cota_de_malha", "cota_de_aneis", "armadura_de_couro"],
            "escudos_preferidos": ["escudo_medio_de_aco", "escudo_medio_de_madeira", "escudo_pequeno_de_aco", "broquel"],
            "armas_primarias": ["martelo_guerra", "maca_pesada", "espada_longa"],
            "armas_secundarias": ["adaga"],
        },
        {
            "id": "hospitalario",
            "nome": "Cavaleiro Hospitalário (Suporte)",
            "descricao": "Protetor devoto voltado para Cura pela Imposição de Mãos, remoção de doenças e sustentação do grupo na linha de frente.",
            "foco": "Suporte divino, cura de aliados e resistência frontal",
            "equipamentos_resumo": "Armadura média/pesada, escudo, símbolo sagrado e maça pesada ou espada longa",
            "prioridade_atributos": ("carisma", "constituicao", "sabedoria", "forca", "destreza", "inteligencia"),
            "usar_escudo": True,
            "armaduras_preferidas": ["cota_de_malha_completa", "cota_de_escamas", "camisa_de_cota_de_malha", "armadura_de_couro"],
            "escudos_preferidos": ["escudo_grande_de_aco", "escudo_medio_de_aco", "escudo_medio_de_madeira", "broquel"],
            "armas_primarias": ["maca_pesada", "espada_longa"],
            "armas_secundarias": ["lanca", "adaga"],
        },
    ],
    "lutador": [
        {
            "id": "punho_ferro",
            "nome": "Punho de Ferro (Constituição & Força)",
            "descricao": "Lutador marcial que transforma o próprio corpo em arma letal com Punhos de Ferro e Ataque Atordoante, sem usar armaduras nem escudos.",
            "foco": "Combate desarmado contundente, atordoamento e vigor d12",
            "equipamentos_resumo": "Sem armadura nem escudo; cajado, clava ou adaga para alcance e funda reserva",
            "prioridade_atributos": ("constituicao", "forca", "destreza", "sabedoria", "inteligencia", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": [],
            "escudos_preferidos": [],
            "armas_primarias": ["cajado", "clava", "adaga"],
            "armas_secundarias": ["funda"],
        },
        {
            "id": "acrobata",
            "nome": "Mestre Acrobata (Destreza & Esquiva)",
            "descricao": "Artista marcial de alta mobilidade focado em bônus de Destreza na CA e ataques múltiplos ágeis para flanquear sem ser atingido.",
            "foco": "Esquiva natural alta, mobilidade e golpes rápidos",
            "equipamentos_resumo": "Sem armadura nem escudo; cajado leve, adaga e funda para distância",
            "prioridade_atributos": ("destreza", "constituicao", "forca", "sabedoria", "inteligencia", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": [],
            "escudos_preferidos": [],
            "armas_primarias": ["cajado", "adaga"],
            "armas_secundarias": ["funda"],
        },
        {
            "id": "asceta",
            "nome": "Monge Asceta (Disciplina & Sabedoria)",
            "descricao": "Lutador disciplinado com mente firme contra efeitos mentais e ilusões, equilibrando resistência física com atenção e defesa pessoal.",
            "foco": "Resistência mental, disciplina corporal e versatilidade",
            "equipamentos_resumo": "Sem armadura nem escudo; cajado ou lança de apoio e funda/adaga",
            "prioridade_atributos": ("sabedoria", "constituicao", "destreza", "forca", "inteligencia", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": [],
            "escudos_preferidos": [],
            "armas_primarias": ["cajado", "lanca"],
            "armas_secundarias": ["funda", "adaga"],
        },
        {
            "id": "brigao",
            "nome": "Brigão de Taverna (Força Bruta)",
            "descricao": "Combatente agressivo que entra direto no corpo a corpo confiando em Força elevada e na resistência natural da classe para derrubar oponentes.",
            "foco": "Dano físico direto no corpo a corpo e intimidação",
            "equipamentos_resumo": "Sem armadura nem escudo; clava, adaga ou cajado e funda simples",
            "prioridade_atributos": ("forca", "constituicao", "destreza", "carisma", "sabedoria", "inteligencia"),
            "usar_escudo": False,
            "armaduras_preferidas": [],
            "escudos_preferidos": [],
            "armas_primarias": ["clava", "adaga", "cajado"],
            "armas_secundarias": ["funda"],
        },
    ],
    "explorador": [
        {
            "id": "batedor_arco",
            "nome": "Batedor Arqueiro (Rastreador)",
            "descricao": "Patrulheiro especialista em Rastreamento, Sobrevivência e emboscadas à distância, mantendo carga leve para mover-se pelos ermos.",
            "foco": "Tiro com arco, rastreamento e exploração silenciosa",
            "equipamentos_resumo": "Armadura de couro ou couro tachado (sem escudo), arco longo/curto com flechas e espada curta",
            "prioridade_atributos": ("destreza", "forca", "sabedoria", "constituicao", "inteligencia", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": ["couro_tachado", "armadura_de_couro", "camisa_de_cota_de_malha", "casaco_de_couro"],
            "escudos_preferidos": [],
            "armas_primarias": ["arco_longo", "arco_curto"],
            "armas_secundarias": ["espada_curta", "adaga"],
        },
        {
            "id": "guerreiro_fronteira",
            "nome": "Guardião da Fronteira (Espada & Machado)",
            "descricao": "Explorador combativo voltado a Combate Devastador e Inimigo Predileto na linha de frente, unindo armadura média e armas versáteis.",
            "foco": "Combate corporal na fronteira e dano contra inimigo predileto",
            "equipamentos_resumo": "Cota de escamas ou camisa de malha (sem escudo), espada longa ou machado de batalha e arco curto",
            "prioridade_atributos": ("forca", "constituicao", "destreza", "sabedoria", "inteligencia", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": ["cota_de_escamas", "camisa_de_cota_de_malha", "cota_de_malha_completa", "armadura_de_couro"],
            "escudos_preferidos": [],
            "armas_primarias": ["espada_longa", "machado_de_batalha"],
            "armas_secundarias": ["arco_curto", "adaga"],
        },
        {
            "id": "mateiro_sabio",
            "nome": "Mateiro Sobrevivente (Sabedoria)",
            "descricao": "Guia experiente focado em Rastreamento, leitura de trilhas e perigos naturais, equilibrando resistência física com suporte em combate.",
            "foco": "Sobrevivência nos ermos, rastreamento e percepção",
            "equipamentos_resumo": "Couro cozido, peles ou camisa de malha (sem escudo), lança ou espada longa e arco longo",
            "prioridade_atributos": ("sabedoria", "forca", "destreza", "constituicao", "inteligencia", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": ["couro_cozido", "peles", "camisa_de_cota_de_malha", "armadura_de_couro"],
            "escudos_preferidos": [],
            "armas_primarias": ["lanca", "espada_longa"],
            "armas_secundarias": ["arco_longo", "adaga"],
        },
        {
            "id": "cacador_recompensas",
            "nome": "Caçador Urbano (Rápido & Furtivo)",
            "descricao": "Perseguidor ágil que combina Ocultação, armadilhas e combate leve para caçar alvos tanto em becos quanto em estradas.",
            "foco": "Perseguição ágil, furtividade e ataques oportunistas",
            "equipamentos_resumo": "Armadura de couro ou couro tachado (sem escudo), espada curta ou arco curto e adaga",
            "prioridade_atributos": ("destreza", "forca", "constituicao", "inteligencia", "sabedoria", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": ["armadura_de_couro", "couro_tachado", "casaco_de_couro", "peles"],
            "escudos_preferidos": [],
            "armas_primarias": ["espada_curta", "arco_curto"],
            "armas_secundarias": ["adaga"],
        },
    ],
    "trapaceiro": [
        {
            "id": "ladrao_masmorras",
            "nome": "Ladrão de Masmorras (Armadilhas & Fechaduras)",
            "descricao": "Especialista em Abrir Fechaduras, Desarmar Armadilhas e Escalar Muros, abrindo caminho seguro para o grupo em ruínas e calabouços.",
            "foco": "Exploração de masmorras, armadilhas, trancas e ataque furtivo",
            "equipamentos_resumo": "Armadura de couro ou acolchoada, ferramentas de chaveiro, espada curta/adaga e arco curto",
            "prioridade_atributos": ("destreza", "inteligencia", "constituicao", "carisma", "sabedoria", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": ["armadura_de_couro", "armadura_acolchoada", "casaco_de_couro", "peles"],
            "escudos_preferidos": [],
            "armas_primarias": ["espada_curta", "adaga"],
            "armas_secundarias": ["arco_curto", "funda"],
        },
        {
            "id": "vigarista",
            "nome": "Vigarista Social (Blefe & Carisma)",
            "descricao": "Infiltrador carismático voltado para Lábia, Furtar Bolsos e leitura de pergaminhos em guildas, tavernas e cortes nobres.",
            "foco": "Infiltração social, enganação e furtividade urbana",
            "equipamentos_resumo": "Armadura acolchoada ou casaco de couro, ferramentas de chaveiro, adaga/espada curta e besta leve",
            "prioridade_atributos": ("destreza", "carisma", "inteligencia", "sabedoria", "constituicao", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": ["armadura_acolchoada", "casaco_de_couro", "armadura_de_couro", "peles"],
            "escudos_preferidos": [],
            "armas_primarias": ["adaga", "espada_curta"],
            "armas_secundarias": ["besta_leve", "funda"],
        },
        {
            "id": "atirador_furtivo",
            "nome": "Atirador Furtivo (Emboscada à Distância)",
            "descricao": "Trapaceiro focado em Esconder-se nas sombras, Ouvir Ruídos e disparar ataques furtivos de posição segura com arco ou besta.",
            "foco": "Emboscadas à distância, ocultação e reconhecimento",
            "equipamentos_resumo": "Armadura de couro, arco curto ou besta leve com munição e espada curta/adaga reserva",
            "prioridade_atributos": ("destreza", "sabedoria", "inteligencia", "constituicao", "carisma", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": ["armadura_de_couro", "casaco_de_couro", "armadura_acolchoada", "peles"],
            "escudos_preferidos": [],
            "armas_primarias": ["arco_curto", "besta_leve"],
            "armas_secundarias": ["espada_curta", "adaga"],
        },
        {
            "id": "espadachim_rua",
            "nome": "Espadachim das Ruas (Furtivo Combativo)",
            "descricao": "Velhaco de beco com Força secundária para sustentar duelos após o Ataque Furtivo inicial usando espada longa e armadura de couro.",
            "foco": "Ataque furtivo pesado e combate ágil em curta distância",
            "equipamentos_resumo": "Armadura de couro ou peles, espada longa ou curta e adaga/arco curto",
            "prioridade_atributos": ("destreza", "forca", "constituicao", "carisma", "inteligencia", "sabedoria"),
            "usar_escudo": False,
            "armaduras_preferidas": ["armadura_de_couro", "peles", "casaco_de_couro", "armadura_acolchoada"],
            "escudos_preferidos": [],
            "armas_primarias": ["espada_longa", "espada_curta"],
            "armas_secundarias": ["adaga", "arco_curto"],
        },
    ],
    "assassino": [
        {
            "id": "sombra_lamina",
            "nome": "Lâmina das Sombras (Furtividade & Adaga)",
            "descricao": "Executor silencioso especialista em Ataque Mortal, Mover-se em Silêncio e aproximação furtiva para eliminar alvos no corpo a corpo.",
            "foco": "Eliminação silenciosa corpo a corpo e furtividade extrema",
            "equipamentos_resumo": "Armadura de couro ou acolchoada (sem escudo), adaga ou espada curta e arco curto",
            "prioridade_atributos": ("destreza", "forca", "inteligencia", "constituicao", "sabedoria", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": ["armadura_de_couro", "armadura_acolchoada", "casaco_de_couro", "peles"],
            "escudos_preferidos": [],
            "armas_primarias": ["adaga", "espada_curta"],
            "armas_secundarias": ["arco_curto"],
        },
        {
            "id": "atirador_besta",
            "nome": "Francoatirador de Besta (Alcance)",
            "descricao": "Matador meticuloso que estuda o alvo à distância, usando Ouvir Ruídos e Esconder-se para abater inimigos com disparos precisos de besta.",
            "foco": "Eliminação à distância, observação e emboscadas",
            "equipamentos_resumo": "Armadura de couro ou casaco de couro (sem escudo), besta leve ou arco curto e adaga",
            "prioridade_atributos": ("destreza", "inteligencia", "sabedoria", "constituicao", "forca", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": ["armadura_de_couro", "casaco_de_couro", "armadura_acolchoada", "peles"],
            "escudos_preferidos": [],
            "armas_primarias": ["besta_leve", "arco_curto"],
            "armas_secundarias": ["adaga", "espada_curta"],
        },
        {
            "id": "envenenador",
            "nome": "Alquimista / Envenenador (Inteligência)",
            "descricao": "Assassino tático focado em Venenos, Disfarce e preparo prévio, combinando lâminas discretas com planejamento frio.",
            "foco": "Preparo de venenos, planejamento tático e disfarces",
            "equipamentos_resumo": "Armadura de couro ou acolchoada, espada curta/adaga e besta leve de reserva",
            "prioridade_atributos": ("destreza", "inteligencia", "constituicao", "sabedoria", "forca", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": ["armadura_de_couro", "armadura_acolchoada", "casaco_de_couro", "peles"],
            "escudos_preferidos": [],
            "armas_primarias": ["espada_curta", "adaga"],
            "armas_secundarias": ["besta_leve"],
        },
        {
            "id": "infiltrador",
            "nome": "Infiltrador Social (Disfarce & Carisma)",
            "descricao": "Agente disfarçado que usa Carisma e atuação para infiltrar-se em círculos fechados antes de executar o golpe fatal.",
            "foco": "Disfarce, infiltração em cortes e ataque surpresa",
            "equipamentos_resumo": "Casaco de couro ou armadura acolchoada discreta, espada longa/curta e adaga oculta",
            "prioridade_atributos": ("destreza", "carisma", "inteligencia", "forca", "constituicao", "sabedoria"),
            "usar_escudo": False,
            "armaduras_preferidas": ["casaco_de_couro", "armadura_acolchoada", "armadura_de_couro", "peles"],
            "escudos_preferidos": [],
            "armas_primarias": ["espada_longa", "espada_curta"],
            "armas_secundarias": ["adaga"],
        },
    ],
    "bardo": [
        {
            "id": "menestrel",
            "nome": "Menestrel Diplomata (Carisma & Lenda)",
            "descricao": "Bardo clássico centrado em Exaltar Aliados, Fascinar e Conhecimento de Lendas, atuando como face do grupo e suporte versátil.",
            "foco": "Suporte social, inspiração de aliados e conhecimento histórico",
            "equipamentos_resumo": "Armadura leve (couro ou acolchoada), instrumento musical, rapieira ou adaga e arco curto",
            "prioridade_atributos": ("carisma", "inteligencia", "destreza", "sabedoria", "constituicao", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": ["armadura_de_couro", "couro_tachado", "armadura_acolchoada", "casaco_de_couro"],
            "escudos_preferidos": [],
            "armas_primarias": ["espada_rapieira", "adaga"],
            "armas_secundarias": ["arco_curto"],
        },
        {
            "id": "skald",
            "nome": "Skald Guerreiro (Canto de Batalha)",
            "descricao": "Bardo marcial que luta lado a lado com os guerreiros usando camisa de malha, escudo e espada enquanto entoa cantos de guerra.",
            "foco": "Combate na linha de frente com inspiração de batalha",
            "equipamentos_resumo": "Camisa de cota de malha ou cota de anéis, escudo médio/pequeno, instrumento e espada longa",
            "prioridade_atributos": ("carisma", "forca", "constituicao", "destreza", "inteligencia", "sabedoria"),
            "usar_escudo": True,
            "armaduras_preferidas": ["camisa_de_cota_de_malha", "peitoral_de_aco", "cota_de_aneis", "couro_tachado", "armadura_de_couro"],
            "escudos_preferidos": ["escudo_medio_de_aco", "escudo_medio_de_madeira", "escudo_pequeno_de_aco", "broquel"],
            "armas_primarias": ["espada_longa", "espada_curta"],
            "armas_secundarias": ["adaga", "arco_curto"],
        },
        {
            "id": "erudito_cronicas",
            "nome": "Cronista Erudito (Inteligência)",
            "descricao": "Pesquisador viajante especialista em Decifrar Escrita, idiomas raros e Conhecimento de Lendas, evitando a linha de choque direto.",
            "foco": "Erudição, investigação arcana/histórica e suporte tático",
            "equipamentos_resumo": "Armadura leve (couro ou acolchoada), instrumento musical, cajado ou espada curta",
            "prioridade_atributos": ("inteligencia", "carisma", "destreza", "sabedoria", "constituicao", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": ["armadura_de_couro", "casaco_de_couro", "armadura_acolchoada", "cota_de_aneis"],
            "escudos_preferidos": [],
            "armas_primarias": ["cajado", "espada_curta"],
            "armas_secundarias": ["adaga"],
        },
        {
            "id": "esgrimista_corte",
            "nome": "Bravache da Corte (Rapieira & Agilidade)",
            "descricao": "Duelista elegante com Destreza alta na CA e charme cortês, combinando esgrima ágil com manobras de persuasão.",
            "foco": "Esgrima ágil, alta esquiva e desenvoltura social",
            "equipamentos_resumo": "Couro tachado ou camisa de malha, instrumento musical, rapieira e adaga/arco curto",
            "prioridade_atributos": ("destreza", "carisma", "forca", "constituicao", "inteligencia", "sabedoria"),
            "usar_escudo": False,
            "armaduras_preferidas": ["couro_tachado", "camisa_de_cota_de_malha", "armadura_de_couro", "casaco_de_couro"],
            "escudos_preferidos": [],
            "armas_primarias": ["espada_rapieira", "espada_curta"],
            "armas_secundarias": ["adaga", "arco_curto"],
        },
    ],
    "clerigo": [
        {
            "id": "templario",
            "nome": "Clérigo Templário (Combate & Escudo)",
            "descricao": "Sacerdote guerreiro blindado que sustenta a vanguarda com maça ou martelo de guerra, escudo e magia divina de proteção.",
            "foco": "Linha de frente blindada, combate corporal e bênçãos divinas",
            "equipamentos_resumo": "Armadura média/pesada, escudo de aço, símbolo sagrado e maça pesada ou martelo de guerra",
            "prioridade_atributos": ("sabedoria", "forca", "constituicao", "carisma", "destreza", "inteligencia"),
            "usar_escudo": True,
            "armaduras_preferidas": ["cota_de_malha_completa", "cota_de_escamas", "camisa_de_cota_de_malha", "cota_de_aneis", "armadura_de_couro"],
            "escudos_preferidos": ["escudo_grande_de_aco", "escudo_medio_de_aco", "escudo_medio_de_madeira", "broquel"],
            "armas_primarias": ["maca_pesada", "martelo_guerra"],
            "armas_secundarias": ["clava"],
        },
        {
            "id": "curandeiro",
            "nome": "Sacerdote Curandeiro (Milagres & Vigor)",
            "descricao": "Clérigo voltado ao máximo de Sabedoria (feitiços bônus divinos) e Constituição para curar aliados e resistir em combates longos.",
            "foco": "Cura, magias divinas extras e resistência como suporte",
            "equipamentos_resumo": "Armadura média, escudo de apoio, símbolo sagrado e maça leve ou clava",
            "prioridade_atributos": ("sabedoria", "constituicao", "carisma", "forca", "destreza", "inteligencia"),
            "usar_escudo": True,
            "armaduras_preferidas": ["camisa_de_cota_de_malha", "cota_de_escamas", "cota_de_aneis", "armadura_de_couro"],
            "escudos_preferidos": ["escudo_medio_de_aco", "escudo_medio_de_madeira", "escudo_pequeno_de_aco", "broquel"],
            "armas_primarias": ["maca_leve", "clava"],
            "armas_secundarias": ["maca_pesada"],
        },
        {
            "id": "pregador",
            "nome": "Pregador Carismático (Expulsão & Fé)",
            "descricao": "Clérigo focado em Expulsar Mortos-Vivos com Carisma alto para aumentar a quantidade afetada, mantendo boa proteção de escudo.",
            "foco": "Expulsão de mortos-vivos, liderança religiosa e suporte",
            "equipamentos_resumo": "Cota de escamas ou camisa de malha, escudo, símbolo sagrado e maça leve/pesada",
            "prioridade_atributos": ("sabedoria", "carisma", "constituicao", "forca", "inteligencia", "destreza"),
            "usar_escudo": True,
            "armaduras_preferidas": ["cota_de_escamas", "camisa_de_cota_de_malha", "cota_de_aneis", "armadura_de_couro"],
            "escudos_preferidos": ["escudo_medio_de_aco", "escudo_medio_de_madeira", "broquel"],
            "armas_primarias": ["maca_leve", "maca_pesada"],
            "armas_secundarias": ["clava"],
        },
        {
            "id": "erudito_templo",
            "nome": "Teólogo do Templo (Sabedoria & Erudição)",
            "descricao": "Estudioso de escrituras sagradas e rituais arcanos/divinos, priorizando Sabedoria e Inteligência para interpretar mistérios e idiomas.",
            "foco": "Conhecimento sacro, preparação de magias e suporte tático",
            "equipamentos_resumo": "Armadura leve ou cota de anéis (sem escudo), símbolo sagrado e maça leve ou clava",
            "prioridade_atributos": ("sabedoria", "inteligencia", "constituicao", "carisma", "destreza", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": ["cota_de_aneis", "armadura_de_couro", "camisa_de_cota_de_malha", "armadura_acolchoada"],
            "escudos_preferidos": [],
            "armas_primarias": ["maca_leve", "clava"],
            "armas_secundarias": ["martelo_guerra"],
        },
    ],
    "druida": [
        {
            "id": "guardiao_bosque",
            "nome": "Guardião do Bosque (Cimitarra & Escudo)",
            "descricao": "Protetor da natureza combativo que une magias divinas naturais a armadura orgânica, escudo de madeira e cimitarra na linha média.",
            "foco": "Combate natural com escudo de madeira e magia de suporte",
            "equipamentos_resumo": "Couro cozido ou peles, escudo de madeira, cimitarra ou lança e funda",
            "prioridade_atributos": ("sabedoria", "constituicao", "forca", "destreza", "carisma", "inteligencia"),
            "usar_escudo": True,
            "armaduras_preferidas": ["couro_cozido", "laminar_de_couro", "peles", "armadura_de_couro", "casaco_de_couro"],
            "escudos_preferidos": ["escudo_medio_de_madeira", "escudo_pequeno_de_madeira", "escudo_grande_de_madeira"],
            "armas_primarias": ["espada_cimitarra", "lanca"],
            "armas_secundarias": ["funda", "adaga"],
        },
        {
            "id": "oraculo_natural",
            "nome": "Oráculo das Estações (Conjuração Pura)",
            "descricao": "Druida focado em Sabedoria máxima (feitiços bônus), resistência física e conjuração segura à retaguarda do grupo.",
            "foco": "Conjuração divina natural, controle de terreno e cura",
            "equipamentos_resumo": "Armadura orgânica leve (sem escudo), cajado ou clava e funda de reserva",
            "prioridade_atributos": ("sabedoria", "constituicao", "destreza", "inteligencia", "carisma", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": ["armadura_de_couro", "peles", "casaco_de_couro", "couro_cozido"],
            "escudos_preferidos": [],
            "armas_primarias": ["cajado", "clava"],
            "armas_secundarias": ["funda", "adaga"],
        },
        {
            "id": "senhor_feras",
            "nome": "Senhor das Feras (Empatia & Carisma)",
            "descricao": "Druida voltado para Empatia com Animais, Forma do Totem e interação com criaturas selvagens usando Carisma secundário elevado.",
            "foco": "Vínculo com animais, metamorfose e exploração selvagem",
            "equipamentos_resumo": "Peles ou couro cozido, escudo de madeira e lança ou cimitarra",
            "prioridade_atributos": ("sabedoria", "carisma", "constituicao", "destreza", "forca", "inteligencia"),
            "usar_escudo": True,
            "armaduras_preferidas": ["peles", "couro_cozido", "armadura_de_couro", "casaco_de_couro"],
            "escudos_preferidos": ["escudo_pequeno_de_madeira", "escudo_medio_de_madeira"],
            "armas_primarias": ["lanca", "espada_cimitarra"],
            "armas_secundarias": ["funda"],
        },
        {
            "id": "andarilho_ermos",
            "nome": "Andarilho dos Ermos (Agilidade)",
            "descricao": "Druida batedor rápido em florestas e trilhas, usando alta Destreza na CA e ataques móveis com cimitarra e funda.",
            "foco": "Mobilidade silvestre, esquiva e combate ágil",
            "equipamentos_resumo": "Armadura de couro ou laminar de couro (sem escudo), cimitarra ou cajado e funda",
            "prioridade_atributos": ("sabedoria", "destreza", "constituicao", "forca", "inteligencia", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": ["laminar_de_couro", "armadura_de_couro", "casaco_de_couro", "peles"],
            "escudos_preferidos": [],
            "armas_primarias": ["espada_cimitarra", "cajado"],
            "armas_secundarias": ["funda", "adaga"],
        },
    ],
    "mago": [
        {
            "id": "evocador",
            "nome": "Evocador de Combate (Destreza & Sobrevivência)",
            "descricao": "Arcanista focado em Inteligência máxima para espaços bônus e Destreza elevada na CA para compensar a falta total de armadura e o dado d4.",
            "foco": "Magia arcana ofensiva, proteção pessoal por Destreza e posicionamento",
            "equipamentos_resumo": "Sem armadura nem escudo; cinto de componentes, cajado e adaga",
            "prioridade_atributos": ("inteligencia", "destreza", "constituicao", "sabedoria", "carisma", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": [],
            "escudos_preferidos": [],
            "armas_primarias": ["cajado", "adaga"],
            "armas_secundarias": ["clava"],
        },
        {
            "id": "arquimago_erudito",
            "nome": "Arquimago Erudito (Sabedoria & Percepção)",
            "descricao": "Mente analítica que combina alta Inteligência com Sabedoria para resistir a magias mentais e identificar perigos arcanos ocultos.",
            "foco": "Conhecimento arcano, defesa mental e versatilidade de grimório",
            "equipamentos_resumo": "Sem armadura nem escudo; cinto de componentes, cajado e adaga",
            "prioridade_atributos": ("inteligencia", "sabedoria", "constituicao", "destreza", "carisma", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": [],
            "escudos_preferidos": [],
            "armas_primarias": ["cajado", "adaga"],
            "armas_secundarias": ["clava"],
        },
        {
            "id": "encantador_corte",
            "nome": "Conselheiro Arcano (Carisma & Influência)",
            "descricao": "Mago diplomata habituado a cortes reais e guildas arcanas, unindo feitiçaria de utilidade e encantamento a forte presença social.",
            "foco": "Influência política, magia utilitária e interação social",
            "equipamentos_resumo": "Sem armadura nem escudo; cinto de componentes, adaga discreta ou cajado",
            "prioridade_atributos": ("inteligencia", "carisma", "destreza", "constituicao", "sabedoria", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": [],
            "escudos_preferidos": [],
            "armas_primarias": ["adaga", "cajado"],
            "armas_secundarias": ["clava"],
        },
        {
            "id": "mago_batalha",
            "nome": "Mago de Campanha (Vigor)",
            "descricao": "Conjurador endurecido para expedições longas e masmorras hostis, priorizando Constituição para suportar venenos e ampliar seu PV d4.",
            "foco": "Sobrevivência em masmorras e resistência física de conjurador",
            "equipamentos_resumo": "Sem armadura nem escudo; cinto de componentes, cajado e clava/adaga",
            "prioridade_atributos": ("inteligencia", "constituicao", "destreza", "sabedoria", "forca", "carisma"),
            "usar_escudo": False,
            "armaduras_preferidas": [],
            "escudos_preferidos": [],
            "armas_primarias": ["cajado", "clava"],
            "armas_secundarias": ["adaga"],
        },
    ],
    "ilusionista": [
        {
            "id": "mestre_miragens",
            "nome": "Mestre das Miragens (Ilusão Clássica)",
            "descricao": "Conjurador ilusionista focado em enganar sentidos e controlar o campo de batalha com miragens, combinando Inteligência e Destreza.",
            "foco": "Ilusões táticas, controle sensorial e esquiva sem armadura",
            "equipamentos_resumo": "Sem armadura nem escudo; cinto de componentes, cajado e adaga",
            "prioridade_atributos": ("inteligencia", "destreza", "carisma", "constituicao", "sabedoria", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": [],
            "escudos_preferidos": [],
            "armas_primarias": ["cajado", "adaga"],
            "armas_secundarias": ["adaga"],
        },
        {
            "id": "charlatao_arcano",
            "nome": "Charlatão Arcano (Carisma & Enganação)",
            "descricao": "Ilusionista ardiloso que soma Carisma alto aos truques de glamour e disfarce para manipular adversários dentro e fora de combate.",
            "foco": "Enganação social, blefe e manipulação com ilusões",
            "equipamentos_resumo": "Sem armadura nem escudo; cinto de componentes, adaga oculta e cajado",
            "prioridade_atributos": ("inteligencia", "carisma", "destreza", "constituicao", "sabedoria", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": [],
            "escudos_preferidos": [],
            "armas_primarias": ["adaga", "cajado"],
            "armas_secundarias": ["adaga"],
        },
        {
            "id": "sombra_ilusoria",
            "nome": "Vulto Ilusório (Furtividade & Esquiva)",
            "descricao": "Ilusionista voltado para máxima Destreza na CA e Deslocamento/Invisibilidade, mantendo-se intocável enquanto confunde inimigos.",
            "foco": "Evasão extrema, ocultação mágica e mobilidade",
            "equipamentos_resumo": "Sem armadura nem escudo; cinto de componentes, adaga leve e cajado",
            "prioridade_atributos": ("destreza", "inteligencia", "constituicao", "carisma", "sabedoria", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": [],
            "escudos_preferidos": [],
            "armas_primarias": ["adaga"],
            "armas_secundarias": ["cajado"],
        },
        {
            "id": "curandeiro_sombrio",
            "nome": "Teurgo Ilusório (Vigor & Suporte)",
            "descricao": "Ilusionista de suporte que aproveita magias ilusórias de cura/proteção com boa Constituição e Sabedoria para sustentar o grupo.",
            "foco": "Suporte ao grupo, resistência física e versatilidade arcana",
            "equipamentos_resumo": "Sem armadura nem escudo; cinto de componentes, cajado e adaga",
            "prioridade_atributos": ("inteligencia", "constituicao", "sabedoria", "destreza", "carisma", "forca"),
            "usar_escudo": False,
            "armaduras_preferidas": [],
            "escudos_preferidos": [],
            "armas_primarias": ["cajado", "adaga"],
            "armas_secundarias": ["adaga"],
        },
    ],
}


def formatar_resumo_conceito_cc(
    classe_id: str,
    papel_classe_obj: dict[str, Any] | None,
) -> dict[str, Any] | None:
    """Retorna o resumo estruturado de um conceito de classe para UI, ficha e exportadores."""
    if not papel_classe_obj:
        return None
    prioridade = list(papel_classe_obj.get("prioridade_atributos") or ())
    return {
        "id": str(papel_classe_obj["id"]),
        "classe_id": str(classe_id),
        "nome": str(papel_classe_obj["nome"]),
        "descricao": str(papel_classe_obj.get("descricao") or ""),
        "foco": str(papel_classe_obj.get("foco") or ""),
        "prioridade_atributos": prioridade,
        "atributos_destaque": [SIGLAS_ATRIBUTOS[a] for a in prioridade[:3] if a in SIGLAS_ATRIBUTOS],
        "equipamentos_resumo": str(papel_classe_obj.get("equipamentos_resumo") or ""),
        "usar_escudo": bool(papel_classe_obj.get("usar_escudo", False)),
    }


def obter_papel_classe(
    classe_id: str,
    papel_classe_id: str | None,
    rng: random.Random,
) -> dict[str, Any] | None:
    """Resolve um papel específico da classe escolhida (ou sorteia quando 'aleatorio'/'procedural')."""
    if not papel_classe_id:
        return None
    lista = PAPEIS_POR_CLASSE.get(classe_id, [])
    if not lista:
        return None
    chave = str(papel_classe_id).strip().lower()
    if chave in _VALORES_ALEATORIO or chave == "procedural":
        return rng.choice(lista)
    for item in lista:
        if item["id"] == chave:
            return item
    validos = [p["id"] for p in lista]
    raise ValueError(f"Papel da classe {classe_id!r} inválido: {papel_classe_id!r}. Use um de {validos} ou 'aleatorio'.")

NOMES_POR_RACA: dict[str, list[str]] = {
    "anao": ["Thorin Punho-de-Ferro", "Bardin Barba-Rija", "Dain Martelo-Forte", "Kili Pedra-Funda", "Balin Escudo-Branco", "Hilda Forja-Viva"],
    "elfo": ["Thalion Folha-Prata", "Elenwe Arco-Claro", "Aelar Vento-Verde", "Lirael Luar-Eterno", "Caelum Estrela-Fria", "Sylvara Orvalho"],
    "gnomo": ["Boddynock Faísca", "Fonkin Engrenagem", "Nissa Cristal-Claro", "Alston Olho-Vivo", "Zook Sussurro", "Bimpnottin"],
    "meio_elfo": ["Kaelen Ponte-Longa", "Lyra Vento-Misto", "Soren Alvorada", "Mira Vale-Cinzento", "Corvin Passo-Leve", "Aerin"],
    "meio_orc": ["Grommash Presa-Rota", "Krag Lâmina-Bruta", "Shautha Ferro-Frio", "Thokk Quebra-Ossos", "Urzul Cinza", "Dench"],
    "pequenino": ["Milo Pé-Leve", "Rosie Chá-Quente", "Cade Bolso-Fundo", "Lidda Sombra-Curta", "Perrin Colina-Verde", "Garret"],
    "humano": ["Aldric de Castelhano", "Rowan da Fronteira", "Elena Lâmina-Cinza", "Gareth Escudo-Fiel", "Valeria Corvo-Negro", "Cedric do Forte"],
}

_CLASSES_TIPICAS_MAPA: dict[str, str] = {
    "bárbaro": "barbaro",
    "bardo": "bardo",
    "cavaleiro": "cavaleiro",
    "clérigo": "clerigo",
    "combatente": "combatente",
    "druida": "druida",
    "explorador": "explorador",
    "ilusionista": "ilusionista",
    "lutador": "lutador",
    "mago": "mago",
    "paladino": "paladino",
    "trapaceiro": "trapaceiro",
    "ladino": "trapaceiro",
    "assassino": "assassino",
}

_MAGIAS_FAVORITAS: dict[str, dict[str, list[str]]] = {
    "clerigo": {
        "0": ["luz", "primeiros_socorros", "discernir_magia", "criar_agua"],
        "1": ["curar_ferimentos_leves", "abencoar", "escudo_divino", "santuario", "comando"],
        "2": ["auxilio", "silencio", "retardar_toxina", "falar_com_os_mortos"],
        "3": ["curar_ferimentos_graves", "dissipar_magia", "oracao", "remover_maldicao"],
    },
    "druida": {
        "0": ["conhecer_o_caminho", "primeiros_socorros", "luz", "criar_agua"],
        "1": ["bom_fruto", "vegetacao_enredadora", "aura_das_fadas", "bordao_magico", "acalmar_animais"],
        "2": ["pele_arborea", "curar_ferimentos_leves", "aquecer_ligas", "lufada_de_vento"],
        "3": ["conjurar_relampago", "crescimento_vegetal", "dissipar_magia"],
    },
    "mago": {
        "0": ["luz", "discernir_magia", "abrir_fechar", "mensagem", "prestidigitacao"],
        "1": ["armadura_arcana", "misseis_arcanos", "sono", "decifrar_escrita_arcana", "escudo", "compreensao"],
        "2": ["invisibilidade", "teia", "destrancar", "imagem_espelhada", "dardo_acido"],
        "3": ["bola_de_fogo", "relampago", "voar", "dissipar_magia", "acelerar"],
    },
    "ilusionista": {
        "0": ["luz", "som_fantasma", "prestidigitacao", "discernir_ilusao", "glamour_arcano"],
        "1": ["armadura_arcana", "cores", "ilusao", "encantar_humanoide", "decifrar_escrita_arcana"],
        "2": ["invisibilidade", "imagem_espelhada", "borrao", "curar_ferimentos_leves"],
        "3": ["dissipar_ilusao", "ajuda_ilusoria", "deslocar", "ilusao"],
    },
}


def eh_aleatorio(valor: Any) -> bool:
    return str(valor or "").strip().lower() in _VALORES_ALEATORIO


def resolver_nivel_cc(nivel_raw: Any, rng: random.Random) -> int:
    s = str(nivel_raw if nivel_raw is not None else 1).strip().lower()
    if s in _VALORES_ALEATORIO:
        return rng.randint(1, 12)
    if s in {"aleatorio_24", "aleatorio_1_24"}:
        return rng.randint(1, 24)
    nv = int(nivel_raw)
    if nv < 1 or nv > 24:
        raise ValueError(f"Nível deve estar entre 1 e 24 (recebido: {nv}).")
    return nv


def _distribuir_62_aleatorio(prioridade: tuple[str, ...], rng: random.Random) -> dict[str, int]:
    """Gera 6 atributos somando exatamente 62 pontos, cada um entre 3 e 18, seguindo a prioridade da classe."""
    perfis_base = [15, 13, 11, 9, 8, 6]  # soma = 62
    valores = {attr: perfis_base[i] for i, attr in enumerate(prioridade)}

    for _ in range(14):
        origem, destino = rng.sample(ORDEM_ATRIBUTOS, 2)
        if valores[origem] > VALOR_MINIMO_BASE and valores[destino] < VALOR_MAXIMO_BASE:
            if origem == prioridade[0] and valores[origem] <= 13:
                continue
            valores[origem] -= 1
            valores[destino] += 1

    return valores


def _escolher_classe_e_atributos(
    metodo: str,
    papel: str,
    classe_forcada: str | None,
    rng: random.Random,
    seed_rolagem: int,
    papel_classe_id: str | None = None,
) -> tuple[str, dict[str, Any] | None, dict[str, int], list[dict[str, Any]]]:
    """Define a classe, o conceito/papel da classe e os 6 valores base respeitando a aleatoriedade pura."""
    if papel not in PAPEIS_PROCEDURAIS:
        raise ValueError(f"Papel procedural inválido: {papel!r}. Use um de {list(PAPEIS_PROCEDURAIS)}")

    candidatas = list(PAPEIS_PROCEDURAIS[papel]["classes"])
    classes_map = mapa_classes()

    if classe_forcada and not eh_aleatorio(classe_forcada):
        if classe_forcada not in classes_map:
            raise ValueError(f"Classe desconhecida: {classe_forcada!r}")
        candidatas = [classe_forcada]

    if metodo == "old_school_3d6_ordem":
        rol = rolar_atributos("old_school_3d6_ordem", seed=seed_rolagem)
        valores_base = dict(rol["valores"])

        if len(candidatas) == 1:
            classe_id = candidatas[0]
        elif eh_aleatorio(classe_forcada):
            # Sorteio puramente aleatório quando explicitamente pedido "aleatorio"
            classe_id = rng.choice(candidatas)
        else:
            melhor_val = max(valores_base[classes_map[c]["atributo_principal"]] for c in candidatas)
            top = [c for c in candidatas if valores_base[classes_map[c]["atributo_principal"]] == melhor_val]
            classe_id = rng.choice(top)
        papel_classe_obj = obter_papel_classe(classe_id, papel_classe_id, rng)
        return classe_id, papel_classe_obj, valores_base, rol.get("rolagens", [])

    classe_id = rng.choice(candidatas)
    papel_classe_obj = obter_papel_classe(classe_id, papel_classe_id, rng)
    prioridade = (
        tuple(papel_classe_obj["prioridade_atributos"])
        if papel_classe_obj and papel_classe_obj.get("prioridade_atributos")
        else PRIORIDADE_ATRIBUTOS_CLASSE[classe_id]
    )

    if metodo == "distribuido_62":
        valores_base = _distribuir_62_aleatorio(prioridade, rng)
        return classe_id, papel_classe_obj, valores_base, []

    rol = rolar_atributos(metodo, seed=seed_rolagem)
    totais_ordenados = sorted(rol["valores_lista"], reverse=True)
    valores_base = {attr: totais_ordenados[i] for i, attr in enumerate(prioridade)}
    return classe_id, papel_classe_obj, valores_base, rol.get("rolagens", [])


def escolher_raca_cc(
    classe_id: str,
    raca_forcada: str | None,
    rng: random.Random,
    uniforme: bool = False,
) -> str:
    racas_map = mapa_racas()
    if raca_forcada and not eh_aleatorio(raca_forcada):
        if raca_forcada not in racas_map:
            raise ValueError(f"Raça desconhecida: {raca_forcada!r}")
        return raca_forcada

    if uniforme or eh_aleatorio(raca_forcada):
        return rng.choice(sorted(racas_map.keys()))

    pesos: list[str] = []
    for r in listar_racas():
        tipicas = [_CLASSES_TIPICAS_MAPA.get(x.lower(), "") for x in r.get("classes_tipicas", [])]
        peso = 3 if (classe_id in tipicas or r["id"] == "humano") else 1
        pesos.extend([r["id"]] * peso)
    return rng.choice(pesos)


def escolher_disposicao_cc(classe_id: str, disposicao_forcada: str | None, rng: random.Random) -> str:
    validos = {d["id"] for d in listar_disposicoes()}
    if disposicao_forcada and not eh_aleatorio(disposicao_forcada):
        if disposicao_forcada not in validos:
            raise ValueError(f"Disposição inválida: {disposicao_forcada!r}")
        return disposicao_forcada

    if classe_id == "paladino":
        return "lei_bem"
    if classe_id == "druida":
        return rng.choice(["neutro", "lei_neutro", "neutro_bem", "neutro_mal", "caos_neutro"])
    if classe_id == "assassino":
        return rng.choice(["lei_neutro", "lei_mal", "neutro", "neutro_mal", "caos_neutro", "caos_mal"])
    return rng.choice(sorted(validos))


def montar_kit_equipamentos(
    classe_id: str,
    saldo_inicial_pc: int,
    rng: random.Random,
    modo: str = "procedural",
    cs_max: int | None = None,
    papel_classe_obj: dict[str, Any] | None = None,
    raca_id: str | None = None,
    modo_classe: str = "simples",
    classes_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Seleciona armadura, escudo, armas e itens dentro das proficiências, porte da raça, orçamento e sobrecarga."""
    catalogo = mapa_todos_equipamentos()
    restante = int(saldo_inicial_pc)
    aleatorio = modo.strip().lower() in _VALORES_ALEATORIO
    limite_sb = (float(cs_max) * 3.0) if cs_max is not None else None

    cids_efetivos = [c for c in (classes_ids or []) if c] or [classe_id]
    prof = obter_proficiencias_combinadas_cc(modo_classe, cids_efetivos)
    prof_armaduras = set(prof["armaduras"])
    prof_escudos = set(prof["escudos"])
    prof_armas = set(prof["armas"])

    # Anão é exceção de combate e usa equipamentos normalmente como raças médias
    eh_criatura_pequena = raca_id in {"pequenino", "gnomo"}

    def _custo(iid: str) -> int:
        return int(catalogo[iid].get("custo_pc") or 0) if iid in catalogo else 9999999

    def _cabe_no_orcamento_e_carga(
        cand_id: str,
        reserva_pc: int,
        eq_atuais: list[dict[str, Any]],
        outros_atuais: list[dict[str, Any]],
        eh_outro: bool = False,
    ) -> bool:
        if cand_id not in catalogo or _custo(cand_id) > (restante - reserva_pc):
            return False
        if limite_sb is None:
            return True
        obj = catalogo[cand_id]
        eq_sim = eq_atuais if eh_outro else [*eq_atuais, obj]
        out_sim = [*outros_atuais, obj] if eh_outro else outros_atuais
        sb_sim, _, _ = calcular_sb_com_capacidade(eq_sim, out_sim)
        return sb_sim <= limite_sb

    def _pegar_que_cabe(
        opcoes: list[str],
        reserva_pc: int = 0,
        eq_atuais: list[dict[str, Any]] | None = None,
        outros_atuais: list[dict[str, Any]] | None = None,
        eh_outro: bool = False,
    ) -> str | None:
        eq_l = eq_atuais or []
        out_l = outros_atuais or []
        viaveis = [
            iid
            for iid in opcoes
            if _cabe_no_orcamento_e_carga(iid, reserva_pc, eq_l, out_l, eh_outro=eh_outro)
        ]
        if not viaveis:
            return None
        return rng.choice(viaveis) if aleatorio else viaveis[0]

    itens_equipados_objs: list[dict[str, Any]] = []
    outros_objs: list[dict[str, Any]] = []

    # 1. Garante Mochila antes de outros itens gerais (ela acomoda os itens de aventura sem somar SB)
    itens_ids: list[str] = []
    if _cabe_no_orcamento_e_carga("mochila", 200, itens_equipados_objs, outros_objs, eh_outro=True):
        itens_ids.append("mochila")
        outros_objs.append(catalogo["mochila"])
        restante -= _custo("mochila")

    # 2. Armadura respeitando proficiência, preferências do conceito e mantendo margem de SB e ouro
    if not prof_armaduras:
        opcoes_arm: list[str] = []
    elif classe_id == "druida" and modo_classe == "simples":
        opcoes_arm = ["armadura_de_couro", "peles", "casaco_de_couro"]
    elif classe_id in {"trapaceiro", "assassino"} and modo_classe == "simples":
        opcoes_arm = ["armadura_de_couro", "armadura_acolchoada", "casaco_de_couro"]
    elif classe_id == "bardo" and modo_classe == "simples":
        opcoes_arm = ["camisa_de_cota_de_malha", "cota_de_aneis", "armadura_de_couro", "armadura_acolchoada"]
    elif classe_id == "explorador" and modo_classe == "simples":
        opcoes_arm = ["cota_de_escamas", "camisa_de_cota_de_malha", "armadura_de_couro"]
    else:
        opcoes_arm = ["camisa_de_cota_de_malha", "cota_de_escamas", "armadura_de_couro", "armadura_acolchoada"]

    if prof_armaduras and papel_classe_obj and papel_classe_obj.get("armaduras_preferidas"):
        opcoes_arm = list(dict.fromkeys([*papel_classe_obj["armaduras_preferidas"], *opcoes_arm]))

    opcoes_arm = [aid for aid in opcoes_arm if aid in prof_armaduras]
    if not opcoes_arm and prof_armaduras and modo_classe != "simples":
        opcoes_arm = [
            aid
            for aid in ("armadura_de_couro", "armadura_acolchoada", "peles", "casaco_de_couro")
            if aid in prof_armaduras
        ] or [sorted(prof_armaduras)[0]]

    permitir_escudo = bool(prof_escudos) and (
        True if not papel_classe_obj else bool(papel_classe_obj.get("usar_escudo", True))
    )
    reserva_arm = 1500 if permitir_escudo else 1000
    armadura_id = _pegar_que_cabe(
        opcoes_arm,
        reserva_pc=reserva_arm,
        eq_atuais=itens_equipados_objs,
        outros_atuais=outros_objs,
    )
    if armadura_id:
        itens_equipados_objs.append(catalogo[armadura_id])
        restante -= _custo(armadura_id)

    # 3. Escudo (quando aplicável ao papel/classe, porte da raça, proficiência e dentro da carga)
    escudo_id: str | None = None
    if permitir_escudo and (
        classe_id in {"combatente", "cavaleiro", "paladino", "clerigo", "druida"}
        or (papel_classe_obj and papel_classe_obj.get("usar_escudo"))
        or modo_classe != "simples"
    ):
        if eh_criatura_pequena:
            opcoes_esc = (
                ["escudo_pequeno_de_madeira"]
                if classe_id == "druida" and modo_classe == "simples"
                else ["escudo_pequeno_de_aco", "escudo_pequeno_de_madeira", "broquel"]
            )
        elif papel_classe_obj and papel_classe_obj.get("escudos_preferidos"):
            opcoes_esc = list(papel_classe_obj["escudos_preferidos"])
        elif classe_id == "druida" and modo_classe == "simples":
            opcoes_esc = ["escudo_pequeno_de_madeira", "escudo_medio_de_madeira"]
        else:
            opcoes_esc = ["escudo_medio_de_aco", "escudo_medio_de_madeira", "escudo_pequeno_de_aco", "broquel"]

        opcoes_esc = [eid for eid in opcoes_esc if eid in prof_escudos]
        reserva_esc = 500 if (classe_id == "druida" or eh_criatura_pequena) else 600
        if opcoes_esc:
            escudo_id = _pegar_que_cabe(
                opcoes_esc,
                reserva_pc=reserva_esc,
                eq_atuais=itens_equipados_objs,
                outros_atuais=outros_objs,
            )
    if escudo_id:
        itens_equipados_objs.append(catalogo[escudo_id])
        restante -= _custo(escudo_id)

    # 4. Armas coerentes (proficiência estrita + adequação a criaturas pequenas + fallback leve)
    armas_por_classe: dict[str, tuple[list[str], list[str]]] = {
        "combatente": (["espada_longa", "machado_de_batalha", "espada_curta", "lanca", "adaga"], ["arco_longo", "arco_curto", "adaga"]),
        "barbaro": (["machado_de_batalha", "espada_bastarda", "espada_longa", "clava", "adaga"], ["arco_curto", "lanca", "adaga"]),
        "cavaleiro": (["espada_longa", "espada_bastarda", "lanca", "adaga"], ["adaga"]),
        "paladino": (["espada_longa", "espada_bastarda", "martelo_guerra", "maca_pesada", "adaga"], ["adaga"]),
        "lutador": (["cajado", "clava", "adaga"], ["funda"]),
        "explorador": (["espada_longa", "espada_curta", "machado_de_batalha", "adaga"], ["arco_longo", "arco_curto", "adaga"]),
        "clerigo": (["maca_pesada", "maca_leve", "martelo_guerra", "clava"], ["adaga", "clava"]),
        "druida": (["cajado", "espada_cimitarra", "clava", "lanca", "adaga"], ["funda", "adaga"]),
        "bardo": (["espada_curta", "espada_rapieira", "adaga"], ["arco_curto", "funda"]),
        "trapaceiro": (["espada_curta", "adaga"], ["arco_curto", "besta_leve", "funda"]),
        "assassino": (["espada_curta", "espada_longa", "adaga"], ["besta_leve", "arco_curto", "adaga"]),
        "mago": (["cajado", "adaga"], ["adaga", "clava"]),
        "ilusionista": (["cajado", "adaga"], ["adaga", "clava"]),
    }
    prim_opcoes, sec_opcoes = armas_por_classe.get(classe_id, (["espada_curta", "adaga"], ["adaga", "clava"]))
    if papel_classe_obj:
        if papel_classe_obj.get("armas_primarias"):
            prim_opcoes = list(papel_classe_obj["armas_primarias"])
        if papel_classe_obj.get("armas_secundarias"):
            sec_opcoes = list(papel_classe_obj["armas_secundarias"])

    foco_distancia = any(
        a in {"arco_longo", "arco_curto", "besta_leve", "besta_de_mao", "funda"}
        for a in prim_opcoes
    )

    prim_opcoes = [a for a in prim_opcoes if a in prof_armas]
    sec_opcoes = [a for a in sec_opcoes if a in prof_armas]

    if eh_criatura_pequena:
        prim_nao_grandes = [
            a for a in prim_opcoes if a in catalogo and not _eh_arma_grande_para_pequeno(catalogo[a])
        ]
        sec_nao_grandes = [
            a for a in sec_opcoes if a in catalogo and not _eh_arma_grande_para_pequeno(catalogo[a])
        ]
        compactas_prim = (
            ["arco_curto", "besta_leve", "besta_de_mao", "funda", "espada_curta", "adaga"]
            if foco_distancia
            else [
                "espada_curta",
                "espada_rapieira",
                "espada_cimitarra",
                "machado_mao_arremesso",
                "maca_leve",
                "martelo_leve",
                "lanca_leve",
                "adaga",
                "clava",
                "cajado",
            ]
        )
        compactas_sec = ["arco_curto", "funda", "besta_leve", "dardo", "adaga", "clava"]
        compactas_prim_prof = [
            a for a in compactas_prim if a in prof_armas and a in catalogo and not _eh_arma_grande_para_pequeno(catalogo[a])
        ]
        compactas_sec_prof = [
            a for a in compactas_sec if a in prof_armas and a in catalogo and not _eh_arma_grande_para_pequeno(catalogo[a])
        ]
        prim_comp_orig = [a for a in prim_nao_grandes if a in compactas_prim_prof]
        prim_restantes = [a for a in prim_nao_grandes if a not in compactas_prim_prof]
        prim_opcoes = list(dict.fromkeys([*prim_comp_orig, *compactas_prim_prof, *prim_restantes]))
        sec_comp_orig = [a for a in sec_nao_grandes if a in compactas_sec_prof]
        sec_restantes = [a for a in sec_nao_grandes if a not in compactas_sec_prof]
        sec_opcoes = list(dict.fromkeys([*sec_comp_orig, *compactas_sec_prof, *sec_restantes]))

    armas_ids: list[str] = []
    fallback_armas = [a for a in ("adaga", "clava", "cajado") if a in prof_armas]

    arma1 = (
        _pegar_que_cabe(prim_opcoes, reserva_pc=200, eq_atuais=itens_equipados_objs, outros_atuais=outros_objs)
        or _pegar_que_cabe(prim_opcoes, reserva_pc=0, eq_atuais=itens_equipados_objs, outros_atuais=outros_objs)
        or _pegar_que_cabe(fallback_armas, reserva_pc=0, eq_atuais=itens_equipados_objs, outros_atuais=outros_objs)
    )
    if arma1:
        armas_ids.append(arma1)
        itens_equipados_objs.append(catalogo[arma1])
        restante -= _custo(arma1)

    arma2 = _pegar_que_cabe(
        [a for a in sec_opcoes if a not in armas_ids],
        reserva_pc=200,
        eq_atuais=itens_equipados_objs,
        outros_atuais=outros_objs,
    )
    if arma2:
        armas_ids.append(arma2)
        itens_equipados_objs.append(catalogo[arma2])
        restante -= _custo(arma2)

    # 5. Itens de classe + kit de aventura básico (respeitando orçamento e carga)
    especiais_classe: dict[str, list[str]] = {
        "clerigo": ["simbolo_sagrado_madeira"],
        "paladino": ["simbolo_sagrado_madeira"],
        "mago": ["cinto_para_componentes"],
        "ilusionista": ["cinto_para_componentes"],
        "trapaceiro": ["ferramentas_de_chaveiro"],
        "bardo": ["flauta", "bandolim"],
    }
    esp_opcoes = list(especiais_classe.get(classe_id, []))
    if aleatorio and len(esp_opcoes) > 1:
        rng.shuffle(esp_opcoes)
    for eid in esp_opcoes:
        if _cabe_no_orcamento_e_carga(eid, 0, itens_equipados_objs, outros_objs, eh_outro=True):
            itens_ids.append(eid)
            outros_objs.append(catalogo[eid])
            restante -= _custo(eid)
            if classe_id == "bardo":
                break

    def _adicionar_unidades(
        iid: str,
        qtd_desejada: int,
        destino_lista: list[str],
        eh_outro: bool = True,
    ) -> int:
        nonlocal restante
        adicionados = 0
        for _ in range(max(0, qtd_desejada)):
            if not _cabe_no_orcamento_e_carga(
                iid, 0, itens_equipados_objs, outros_objs, eh_outro=eh_outro
            ):
                break
            destino_lista.append(iid)
            if eh_outro:
                outros_objs.append(catalogo[iid])
            else:
                itens_equipados_objs.append(catalogo[iid])
            restante -= _custo(iid)
            adicionados += 1
        return adicionados

    if ("arco_longo" in armas_ids or "arco_curto" in armas_ids) and "flecha" in prof_armas:
        qtd_flechas = rng.randint(12, 20) if aleatorio else 20
        _adicionar_unidades("flecha", qtd_flechas, armas_ids, eh_outro=False)
    elif "besta_leve" in armas_ids and "virote" in prof_armas:
        qtd_virotes = rng.randint(8, 12) if aleatorio else 12
        _adicionar_unidades("virote", qtd_virotes, armas_ids, eh_outro=False)

    basicos_qtd: list[tuple[str, int]] = [
        ("cantil", 1),
        ("racoes_1_dia", rng.randint(3, 6) if aleatorio else 4),
        ("pederneira_e_isqueiro", 1),
        ("corda_de_canhamo_15_metros", 1),
        ("tocha", rng.randint(2, 4) if aleatorio else 3),
    ]
    if "mochila" not in itens_ids:
        basicos_qtd.insert(0, ("mochila", 1))
    if aleatorio:
        rng.shuffle(basicos_qtd)
    for bid, qtd_alvo in basicos_qtd:
        if bid not in itens_ids:
            _adicionar_unidades(bid, qtd_alvo, itens_ids, eh_outro=True)

    return {
        "armadura_id": armadura_id,
        "escudo_id": escudo_id,
        "elmo_id": None,
        "armas_ids": armas_ids,
        "itens_ids": itens_ids,
    }


def _escolher_feiticos_procedurais(
    classe_id: str,
    nivel: int,
    valores_base: dict[str, int],
    raca_id: str,
    linhagem_meio_elfo: str | None,
    rng: random.Random,
    modo_feiticos: str = "procedural",
    excluir_por_circulo: dict[str, set[str]] | None = None,
) -> dict[str, list[str]]:
    classes_map = mapa_classes()
    cls = classes_map[classe_id]
    if not cls.get("conjurador"):
        return {}

    conj = cls.get("conjuracao", {})
    if int(nivel) <= 0:
        base_circ = {"0": 2}
    else:
        tabela = conj.get("feiticos_diarios", {})
        chave_nv = str(nivel)
        if chave_nv not in tabela and tabela:
            disps = sorted(int(k) for k in tabela if int(k) <= nivel)
            chave_nv = str(disps[-1]) if disps else str(min(int(k) for k in tabela))
        base_circ = tabela.get(chave_nv, {})

    attr_conj = conj.get("atributo_conjuracao", cls["atributo_principal"])

    raca = mapa_racas()[raca_id]
    ajuste = int(raca.get("modificadores_atributos", {}).get(attr_conj, 0))
    if raca_id == "meio_elfo" and linhagem_meio_elfo == "elfica":
        ajuste += int(raca.get("linhagens", {}).get("elfica", {}).get("modificadores_atributos", {}).get(attr_conj, 0))
    val_attr = max(1, int(valores_base[attr_conj]) + ajuste)

    listas = carregar_listas_magias().get(classe_id, {})
    favs_cls = _MAGIAS_FAVORITAS.get(classe_id, {})
    escolhidos: dict[str, list[str]] = {}
    aleatorio_puro = modo_feiticos.strip().lower() in _VALORES_ALEATORIO

    for circ_str, qtd_base in base_circ.items():
        if int(qtd_base) <= 0:
            continue
        bonus = 0
        if int(nivel) > 0:
            for reg in conj.get("feiticos_bonus_por_atributo", []):
                if str(reg["circulo"]) == circ_str and val_attr >= int(reg["min"]):
                    bonus += int(reg["quantidade"])
        total_esp = int(qtd_base) + bonus

        todos_disp = [f["id"] for f in listas.get(circ_str, [])]
        if not todos_disp:
            continue

        excluidos = (excluir_por_circulo or {}).get(circ_str, set())
        disponiveis = [fid for fid in todos_disp if fid not in excluidos]
        if len(disponiveis) < total_esp:
            disponiveis = todos_disp

        if aleatorio_puro:
            qtd = min(len(disponiveis), total_esp)
            escolhidos[circ_str] = rng.sample(disponiveis, qtd) if qtd > 0 else []
            continue

        sels: list[str] = []
        favs = [fid for fid in favs_cls.get(circ_str, []) if fid in disponiveis]
        rng.shuffle(favs)
        for fid in favs[: max(1, total_esp // 2)]:
            if fid not in sels:
                sels.append(fid)

        restantes = [fid for fid in disponiveis if fid not in sels]
        rng.shuffle(restantes)
        for fid in restantes:
            if len(sels) >= total_esp:
                break
            sels.append(fid)

        escolhidos[circ_str] = sels[:total_esp]

    return escolhidos


def _escolher_feiticos_combinados_procedurais(
    modo_classe: str,
    classes_objs: list[dict[str, Any]],
    nivel: int,
    valores_base: dict[str, int],
    raca_id: str,
    linhagem_meio_elfo: str | None,
    rng: random.Random,
    modo_feiticos: str = "procedural",
    nivel_entrada_apoio: int | None = None,
) -> dict[str, list[str]]:
    """Seleciona feitiços procedurais para todas as classes conjuradoras da combinação."""
    combinados: dict[str, list[str]] = {}
    usados: dict[str, set[str]] = {}
    for idx, cls in enumerate(classes_objs):
        if not cls.get("conjurador"):
            continue
        nv_ef = (
            calcular_nivel_apoio(nivel, modo_classe, nivel_entrada_apoio)
            if (eh_modo_classe_e_meia(modo_classe) and idx == 1)
            else int(nivel)
        )
        parc = _escolher_feiticos_procedurais(
            classe_id=cls["id"],
            nivel=nv_ef,
            valores_base=valores_base,
            raca_id=raca_id,
            linhagem_meio_elfo=linhagem_meio_elfo,
            rng=rng,
            modo_feiticos=modo_feiticos,
            excluir_por_circulo=usados,
        )
        for circ_str, fids in parc.items():
            combinados.setdefault(circ_str, []).extend(fids)
            usados.setdefault(circ_str, set()).update(fids)
    return combinados


def _escolher_classes_combinadas_procedural(
    modo_classe: str,
    classe_id: str,
    raca_id: str,
    linhagem_meio_elfo: str | None,
    valores_base: dict[str, int],
    rng: random.Random,
    classes_secundarias_in: list[str] | None = None,
    classe_apoio_in: str | None = None,
    nivel: int = 1,
    nivel_entrada_apoio: int | None = None,
) -> tuple[list[str], str | None, list[dict[str, Any]]]:
    """Seleciona e valida as classes combinadas para Multiclasse ou Classe-e-Meia (padrão ou tardia)."""
    classes_map = mapa_classes()
    if modo_classe == "simples":
        return [], None, [classes_map[classe_id]]

    if modo_classe == "multiclasse":
        secs_limpas = [str(cid).strip() for cid in (classes_secundarias_in or []) if str(cid).strip()]
        if secs_limpas:
            combo = validar_combinacao_classes(
                modo_classe="multiclasse",
                classe_id=classe_id,
                raca_id=raca_id,
                classes_secundarias_ids=secs_limpas,
                linhagem_meio_elfo=linhagem_meio_elfo,
            )
            return secs_limpas, None, combo["classes_objs"]
    else:
        apoio_limpo = str(classe_apoio_in or "").strip()
        if apoio_limpo and not eh_aleatorio(apoio_limpo):
            combo = validar_combinacao_classes(
                modo_classe=modo_classe,
                classe_id=classe_id,
                raca_id=raca_id,
                classe_apoio_id=apoio_limpo,
                linhagem_meio_elfo=linhagem_meio_elfo,
                nivel=nivel,
                nivel_entrada_apoio=nivel_entrada_apoio,
            )
            return [], apoio_limpo, combo["classes_objs"]

    candidatas_sem_conflito: list[tuple[int, str, dict[str, Any]]] = []
    candidatas_todas: list[tuple[int, str, dict[str, Any]]] = []
    for cid, cls in classes_map.items():
        if cid == classe_id:
            continue
        kwargs_modo = (
            {"classes_secundarias_ids": [cid]}
            if modo_classe == "multiclasse"
            else {"classe_apoio_id": cid, "nivel": nivel, "nivel_entrada_apoio": nivel_entrada_apoio}
        )
        try:
            combo = validar_combinacao_classes(
                modo_classe=modo_classe,
                classe_id=classe_id,
                raca_id=raca_id,
                linhagem_meio_elfo=linhagem_meio_elfo,
                **kwargs_modo,
            )
        except ValueError:
            continue
        score = int(valores_base.get(cls["atributo_principal"], 10))
        item = (score, cid, combo)
        candidatas_todas.append(item)
        if not combo.get("avisos"):
            candidatas_sem_conflito.append(item)

    pool = candidatas_sem_conflito or candidatas_todas
    if not pool:
        raise ValueError(f"Nenhuma combinação {modo_classe!r} válida encontrada para {classe_id!r} ({raca_id!r}).")
    pool.sort(key=lambda x: (-x[0], x[1]))
    _, escolhida, combo_esc = rng.choice(pool[:3])
    if modo_classe == "multiclasse":
        return [escolhida], None, combo_esc["classes_objs"]
    return [], escolhida, combo_esc["classes_objs"]


def gerar_personagem_procedural_cc(payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Gera uma ficha procedural completa de Castles & Crusades em qualquer um dos 4 estilos de atributos."""
    from motor.motor_cc.gerador import gerar_ficha_cc

    dados_in = payload or {}

    seed_raw = dados_in.get("seed")
    if seed_raw is not None and str(seed_raw).strip() != "":
        seed = int(seed_raw)
    else:
        seed = random.SystemRandom().randint(1, 2_147_483_647)

    rng = random.Random(seed)

    metodo_raw = str(dados_in.get("metodo_geracao") or "classico_3d6_livre").strip()
    if eh_aleatorio(metodo_raw):
        metodo = rng.choice(sorted(METODOS_GERACAO.keys()))
    elif metodo_raw in METODOS_GERACAO:
        metodo = metodo_raw
    else:
        raise ValueError(f"Método de geração inválido: {metodo_raw!r}. Use um de {list(METODOS_GERACAO)} ou 'aleatorio'")

    papel = str(dados_in.get("papel") or "qualquer").strip()
    papel_classe_raw = str(dados_in.get("papel_classe") or "").strip().lower() or None
    nivel_raw_in = dados_in.get("nivel") if dados_in.get("nivel") is not None else 1
    nivel = resolver_nivel_cc(nivel_raw_in, rng)

    classe_forcada = str(dados_in.get("classe_id") or "").strip() or None
    raca_forcada = str(dados_in.get("raca_id") or "").strip() or None
    disp_forcada = str(dados_in.get("disposicao_id") or "").strip() or None

    modo_classe_raw = str(dados_in.get("modo_classe") or "simples").strip().lower()
    if eh_aleatorio(modo_classe_raw):
        modos_pool = ["simples", "multiclasse", "classe_e_meia"] + (["classe_e_meia_tardia"] if nivel >= 2 else [])
        modo_classe = rng.choice(modos_pool)
    elif modo_classe_raw in MODOS_CLASSE:
        modo_classe = modo_classe_raw
    else:
        raise ValueError(f"Modo de classe inválido: {modo_classe_raw!r}. Use um de {list(MODOS_CLASSE)} ou 'aleatorio'")

    nivel_entrada_apoio: int | None = None
    if modo_classe == "classe_e_meia_tardia":
        if nivel < 2:
            nivel_str = str(nivel_raw_in or "").strip().lower()
            if nivel_str in _VALORES_ALEATORIO or nivel_str in {"aleatorio_24", "aleatorio_1_24"}:
                nivel = rng.randint(2, 24 if "24" in nivel_str else 12)
            else:
                raise ValueError(
                    "Classe-e-Meia Tardia exige personagem de nível 2 ou superior "
                    "(no nível 1 use Classe-e-Meia padrão ou Multiclasse)."
                )
        ent_raw = dados_in.get("nivel_entrada_apoio")
        if ent_raw is not None and str(ent_raw).strip() != "":
            nivel_entrada_apoio = int(ent_raw)
        else:
            nivel_entrada_apoio = rng.randint(2, nivel)

    regra_pv_raw = str(dados_in.get("regra_pv") or "padrao").strip()
    regra_pv = rng.choice(sorted(REGRAS_PV.keys())) if eh_aleatorio(regra_pv_raw) else regra_pv_raw

    modo_equipamentos = str(dados_in.get("modo_equipamentos") or "procedural").strip().lower()
    modo_feiticos = str(dados_in.get("modo_feiticos") or "procedural").strip().lower()

    # 1. Atributos e Classe (+ conceito específico da classe, quando escolhido)
    classe_id, papel_classe_obj, valores_base, rolagens = _escolher_classe_e_atributos(
        metodo=metodo,
        papel=papel,
        classe_forcada=classe_forcada,
        rng=rng,
        seed_rolagem=seed ^ 0x5A5A5A,
        papel_classe_id=papel_classe_raw,
    )

    # 2. Raça, Linhagem, Classes Combinadas, Nome e Disposição
    raca_id = escolher_raca_cc(classe_id, raca_forcada, rng, uniforme=eh_aleatorio(raca_forcada))
    linhagem_meio_elfo = None
    atributo_secundario_meio_elfo = None
    if raca_id == "meio_elfo":
        lin_raw = str(dados_in.get("linhagem_meio_elfo") or "").strip()
        linhagem_meio_elfo = rng.choice(["elfica", "humana"]) if (not lin_raw or eh_aleatorio(lin_raw)) else lin_raw

    raw_secs = dados_in.get("classes_secundarias_ids")
    if raw_secs is not None and not isinstance(raw_secs, list):
        raise ValueError("Campo 'classes_secundarias_ids' deve ser uma lista.")
    classes_secundarias_ids, classe_apoio_id, classes_objs = _escolher_classes_combinadas_procedural(
        modo_classe=modo_classe,
        classe_id=classe_id,
        raca_id=raca_id,
        linhagem_meio_elfo=linhagem_meio_elfo,
        valores_base=valores_base,
        rng=rng,
        classes_secundarias_in=raw_secs,
        classe_apoio_in=dados_in.get("classe_apoio_id"),
        nivel=nivel,
        nivel_entrada_apoio=nivel_entrada_apoio,
    )
    classes_ids = [c["id"] for c in classes_objs]

    nome = str(dados_in.get("nome") or "").strip()
    if not nome:
        nome = rng.choice(NOMES_POR_RACA.get(raca_id, NOMES_POR_RACA["humano"]))

    cls_disp_ref = next((cid for cid in ("paladino", "druida", "assassino") if cid in classes_ids), classe_id)
    disposicao_id = escolher_disposicao_cc(cls_disp_ref, disp_forcada, rng)

    # 3. Primários livres coerentes com a prioridade da classe e obrigatórios do modo
    raca_obj = mapa_racas()[raca_id]
    cls_obj = classes_objs[0]
    qtd_livres = int(raca_obj.get("primarios_escolha_jogador", 1))
    total_primarios_raca = int(raca_obj.get("total_atributos_primarios", 1 + qtd_livres))

    primario_classe = cls_obj["atributo_principal"]
    primarios_obrig: list[str] = [primario_classe]
    if modo_classe == "multiclasse":
        for c in classes_objs[1:]:
            ap = c["atributo_principal"]
            if ap not in primarios_obrig:
                primarios_obrig.append(ap)

    vagas_livres = max(0, total_primarios_raca - len(primarios_obrig))
    prioridade = (
        tuple(papel_classe_obj["prioridade_atributos"])
        if papel_classe_obj and papel_classe_obj.get("prioridade_atributos")
        else PRIORIDADE_ATRIBUTOS_CLASSE[classe_id]
    )
    candidatos_prim = [a for a in prioridade if a not in primarios_obrig]
    primarios_escolhidos = candidatos_prim[:vagas_livres]
    prims_set = {*primarios_obrig, *primarios_escolhidos}

    if raca_id == "meio_elfo" and linhagem_meio_elfo == "humana":
        secs = [a for a in prioridade if a not in prims_set]
        atributo_secundario_meio_elfo = secs[0] if secs else None

    # 4. Ouro inicial rolado (combinado) e kit dentro do orçamento e da Categoria de Sobrecarga (CS)
    ajuste_for = int(raca_obj.get("modificadores_atributos", {}).get("forca", 0))
    for_final_est = max(1, int(valores_base["forca"]) + ajuste_for)
    cs_efetivo = calcular_categoria_sobrecarga(
        valor_forca=for_final_est,
        forca_primario=("forca" in prims_set),
        constituicao_primario=("constituicao" in prims_set),
    )
    ouro_rol = obter_ouro_inicial_combinado(
        modo_classe=modo_classe,
        classes_ids=classes_ids,
        modo="rolar",
        seed=seed ^ 0x13579,
    )
    kit = montar_kit_equipamentos(
        classe_id,
        ouro_rol["inicial_pc"],
        rng,
        modo=modo_equipamentos,
        cs_max=cs_efetivo,
        papel_classe_obj=papel_classe_obj,
        raca_id=raca_id,
        modo_classe=modo_classe,
        classes_ids=classes_ids,
    )

    # 5. Feitiços (para todas as conjuradoras da combinação)
    feiticos_escolhidos = _escolher_feiticos_combinados_procedurais(
        modo_classe=modo_classe,
        classes_objs=classes_objs,
        nivel=nivel,
        valores_base=valores_base,
        raca_id=raca_id,
        linhagem_meio_elfo=linhagem_meio_elfo,
        rng=rng,
        modo_feiticos=modo_feiticos,
        nivel_entrada_apoio=nivel_entrada_apoio,
    )

    payload_geracao: dict[str, Any] = {
        "nome": nome,
        "titulos": str(dados_in.get("titulos") or "").strip(),
        "jogador": str(dados_in.get("jogador") or "").strip(),
        "raca_id": raca_id,
        "linhagem_meio_elfo": linhagem_meio_elfo,
        "atributo_secundario_meio_elfo": atributo_secundario_meio_elfo,
        "classe_id": classe_id,
        "papel_classe": papel_classe_obj["id"] if papel_classe_obj else None,
        "modo_classe": modo_classe,
        "classes_secundarias_ids": classes_secundarias_ids,
        "classe_apoio_id": classe_apoio_id,
        "nivel_entrada_apoio": nivel_entrada_apoio,
        "nivel": nivel,
        "disposicao_id": disposicao_id,
        "metodo_geracao": metodo,
        "regra_pv": regra_pv,
        "atributos_base": valores_base,
        "primarios_escolhidos": primarios_escolhidos,
        "armadura_id": kit["armadura_id"],
        "escudo_id": kit["escudo_id"],
        "elmo_id": kit["elmo_id"],
        "armas_ids": kit["armas_ids"],
        "itens_ids": kit["itens_ids"],
        "modo_equipamentos": modo_equipamentos,
        "modo_feiticos": modo_feiticos,
        "modo_ouro": "manual",
        "ouro_manual_po": ouro_rol["inicial_po"],
        "auto_completar_feiticos": False,
        "feiticos_escolhidos": feiticos_escolhidos,
        "seed": seed ^ 0x24680,
    }

    ficha = gerar_ficha_cc(payload_geracao)
    ficha["meta_procedural"] = {
        "seed": seed,
        "papel": papel,
        "papel_classe": papel_classe_obj["id"] if papel_classe_obj else None,
        "papel_classe_nome": papel_classe_obj["nome"] if papel_classe_obj else None,
        "metodo_geracao": metodo,
        "rolagens": rolagens,
        "payload_gerado": payload_geracao,
    }
    return ficha
