"""Catálogos estáticos de conceitos, papéis procedurais, nomes e magias favoritas de C&C."""

from __future__ import annotations

import random
from typing import Any

from motor.motor_cc.atributos import SIGLAS_ATRIBUTOS
from motor.motor_cc.dados import carregar_nomes_titulos, pool_alcunhas_cc, pool_nomes_cc

_VALORES_ALEATORIO = {"aleatorio", "aleatoria"}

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

CONCEITOS_MULTICLASSE: list[dict[str, Any]] = [
    {
        "id": "guerreiro_arcano",
        "nome": "Guerreiro Arcano (Combatente + Mago)",
        "classe_id": "combatente",
        "secs": ["mago"],
        "descricao": "Combina linha de frente marcial completa com arsenal de magias arcanas ofensivas e defensivas.",
        "atributos_destaque": ["FOR", "INT", "CON"],
        "equipamentos_resumo": "Armadura média/leve (ou sem armadura para evitar bônus na JP dos alvos), espada longa/curta e adaga",
        "foco": "Versatilidade em combate corporal e conjuração arcana",
    },
    {
        "id": "sacerdote_guerra",
        "nome": "Sacerdote de Guerra (Clérigo + Combatente)",
        "classe_id": "clerigo",
        "secs": ["combatente"],
        "descricao": "Templário completo que une BpA e proficiência total em armas de Combatente à magia divina e cura do Clérigo.",
        "atributos_destaque": ["SAB", "FOR", "CON"],
        "equipamentos_resumo": "Armadura pesada, escudo de aço, símbolo sagrado e espada longa, maça pesada ou martelo de guerra",
        "foco": "Vanguarda blindada com bênçãos, cura e expulsão de mortos-vivos",
    },
    {
        "id": "ladrao_arcano",
        "nome": "Ladrão Arcano (Trapaceiro + Mago)",
        "classe_id": "trapaceiro",
        "secs": ["mago"],
        "descricao": "Especialista furtivo que potencializa infiltração, armadilhas e ataque furtivo com ilusões, invisibilidade e utilidades arcanas.",
        "atributos_destaque": ["DES", "INT", "CON"],
        "equipamentos_resumo": "Sem armadura ou couro leve, ferramentas de chaveiro, espada curta/adaga e arco curto",
        "foco": "Infiltração furtiva reforçada por magia arcana",
    },
    {
        "id": "patrulheiro_druidico",
        "nome": "Patrulheiro Druídico (Explorador + Druida)",
        "classe_id": "explorador",
        "secs": ["druida"],
        "descricao": "Guardião dos ermos que soma rastreamento, combate de fronteira e inimigo predileto à magia divina natural.",
        "atributos_destaque": ["FOR", "SAB", "DES"],
        "equipamentos_resumo": "Couro cozido ou peles, cimitarra ou espada longa e arco longo/curto",
        "foco": "Exploração selvagem, rastreamento e magia natural",
    },
    {
        "id": "lamina_sombria",
        "nome": "Lâmina Sombria (Assassino + Ilusionista)",
        "classe_id": "assassino",
        "secs": ["ilusionista"],
        "descricao": "Executor oculto que une ataque mortal, venenos e disfarces a ilusões sensoriais e invisibilidade.",
        "atributos_destaque": ["DES", "INT", "CAR"],
        "equipamentos_resumo": "Sem armadura ou couro discreto, adaga/espada curta e besta leve",
        "foco": "Emboscadas letais apoiadas por ilusões e ocultação",
    },
    {
        "id": "aventureiro_completo",
        "nome": "Aventureiro Completo — Humano (Combatente + Trapaceiro + Mago)",
        "classe_id": "combatente",
        "secs": ["trapaceiro", "mago"],
        "requer_humano": True,
        "descricao": "Arquétipo clássico humano cobrindo combate marcial, perícias de masmorra e magia arcana no mesmo personagem.",
        "atributos_destaque": ["FOR", "DES", "INT"],
        "equipamentos_resumo": "Armadura leve ou nenhuma, espada longa/curta, arco curto e ferramentas de chaveiro",
        "foco": "Cobertura completa de combate, exploração e magia",
    },
]

CONCEITOS_CLASSE_MEIA: list[dict[str, Any]] = [
    {
        "id": "espada_feitico",
        "nome": "Espada & Feitiço (Combatente / ½ Mago)",
        "classe_id": "combatente",
        "apoio_id": "mago",
        "descricao": "Combatente principal com evolução cheia de PV e BpA que acrescenta truques e feitiços arcanos de apoio sem exigir INT como Primário.",
        "atributos_destaque": ["FOR", "CON", "DES"],
        "equipamentos_resumo": "Armadura de Combatente (ciente do bônus na JP se conjurar), escudo e espada longa ou duas mãos",
        "foco": "Linha de frente marcial com suporte arcano tático",
    },
    {
        "id": "templario_devoto",
        "nome": "Templário Devoto (Clérigo / ½ Cavaleiro)",
        "classe_id": "clerigo",
        "apoio_id": "cavaleiro",
        "descricao": "Clérigo principal com todas as magias divinas que adota Equitação e armas nobres da tradição de cavalaria.",
        "atributos_destaque": ["SAB", "FOR", "CON"],
        "equipamentos_resumo": "Armadura pesada, escudo de aço, símbolo sagrado, lança/espada longa ou maça pesada",
        "foco": "Conjuração divina blindada e combate montado",
    },
    {
        "id": "batedor_furtivo",
        "nome": "Batedor Furtivo (Explorador / ½ Trapaceiro)",
        "classe_id": "explorador",
        "apoio_id": "trapaceiro",
        "descricao": "Explorador que soma abrir fechaduras, desarmar armadilhas e ataque furtivo às suas perícias de rastreamento.",
        "atributos_destaque": ["DES", "FOR", "SAB"],
        "equipamentos_resumo": "Armadura de couro, ferramentas de chaveiro, arco longo/curto e espada curta/adaga",
        "foco": "Reconhecimento avançado, armadilhas e emboscadas",
    },
    {
        "id": "menestrel_ilusionista",
        "nome": "Menestrel Ilusionista (Bardo / ½ Ilusionista)",
        "classe_id": "bardo",
        "apoio_id": "ilusionista",
        "descricao": "Bardo principal que amplia suas apresentações e lendas com truques e ilusões sensoriais sem atrasar seu BpA.",
        "atributos_destaque": ["CAR", "INT", "DES"],
        "equipamentos_resumo": "Armadura leve ou sem armadura ao conjurar, instrumento musical, rapieira e adaga",
        "foco": "Interação social, inspiração e ilusões cênicas",
    },
    {
        "id": "vigilante_sagrado",
        "nome": "Vigilante Sagrado (Paladino / ½ Clérigo)",
        "classe_id": "paladino",
        "apoio_id": "clerigo",
        "descricao": "Paladino principal que reforça sua devoção com acesso direto a magias divinas de cura e bênção em metade do nível.",
        "atributos_destaque": ["FOR", "CON", "CAR"],
        "equipamentos_resumo": "Armadura pesada, escudo de aço, símbolo sagrado e espada longa ou maça pesada",
        "foco": "Proteção sagrada, cura divina e combate corporal",
    },
]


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


def _filtrar_entradas_classe(chave: str, classe_id: str) -> list[str]:
    """Filtra textos do catálogo `nomes_titulos.json` vinculados à classe (com fallback geral)."""
    dados = carregar_nomes_titulos()
    entradas = dados.get(chave) or []
    cid = str(classe_id or "").strip().lower()
    filtrados = [
        str(item.get("texto") or "").strip()
        for item in entradas
        if isinstance(item, dict)
        and str(item.get("texto") or "").strip()
        and cid in {str(c).strip().lower() for c in (item.get("classes") or [])}
    ]
    if filtrados:
        return filtrados
    return [
        str(item.get("texto") or "").strip()
        for item in entradas
        if isinstance(item, dict) and str(item.get("texto") or "").strip()
    ]


def listar_nomes_por_classe(classe_id: str) -> list[str]:
    """Retorna os primeiros nomes vinculados à classe informada."""
    return _filtrar_entradas_classe("nomes", classe_id)


def listar_sobrenomes_por_classe(classe_id: str) -> list[str]:
    """Retorna os sobrenomes vinculados à classe informada."""
    return _filtrar_entradas_classe("sobrenomes", classe_id)


def listar_titulos_por_classe(classe_id: str) -> list[str]:
    """Retorna os títulos vinculados à classe informada."""
    return _filtrar_entradas_classe("titulos", classe_id)


def sortear_nome_cc(classe_id: str = "", rng: random.Random | None = None) -> str:
    """Sorteia nome + sobrenome aleatórios do pool completo `dados/cc/nomes.json`."""
    _ = classe_id
    r = rng or random.SystemRandom()
    primeiros, sobrenomes = pool_nomes_cc()
    primeiro = r.choice(primeiros) if primeiros else "Aldric"
    if not sobrenomes:
        return f"{primeiro} da Fronteira"
    sobrenome = r.choice(sobrenomes)
    if len(sobrenomes) > 1:
        while sobrenome.casefold() == primeiro.casefold():
            sobrenome = r.choice(sobrenomes)
    return f"{primeiro} {sobrenome}"


def sortear_alcunha_cc(rng: random.Random | None = None) -> str:
    """Sorteia uma alcunha exclusivamente de `alcunhas.neutro` em `dados/cc/nomes.json`."""
    r = rng or random.SystemRandom()
    alcunhas = pool_alcunhas_cc()
    return r.choice(alcunhas) if alcunhas else "da Fronteira"


def sortear_titulo_cc(classe_id: str, rng: random.Random | None = None) -> str:
    """Sorteia um título temático para a classe informada."""
    r = rng or random.SystemRandom()
    titulos = listar_titulos_por_classe(classe_id)
    return r.choice(titulos) if titulos else "Aventureiro da Fronteira"


def sortear_identidade_cc(classe_id: str, rng: random.Random | None = None) -> tuple[str, str]:
    """Sorteia `(nome_completo, titulo)` temáticos para a classe informada."""
    r = rng or random.SystemRandom()
    return sortear_nome_cc(classe_id, r), sortear_titulo_cc(classe_id, r)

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
