"""Gerador e validador de dados/dnd35/racas.json a partir de ref/3.5/3.5 - raças básicas.pdf (pp. 11–20)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_SAIDA = RAIZ_PROJETO / "dados" / "dnd35" / "racas.json"
CAMINHO_CLASSES = RAIZ_PROJETO / "dados" / "dnd35" / "classes.json"


def _traco(id_traco: str, nome: str, descricao: str) -> dict[str, str]:
    """Cria uma entrada normalizada de traço racial."""
    return {"id": id_traco, "nome": nome, "descricao": descricao}


def _mod_tamanho(tamanho: str) -> dict[str, Any]:
    """Retorna os modificadores mecânicos padrão de tamanho (Médio ou Pequeno)."""
    if tamanho == "Pequeno":
        return {
            "ca": 1,
            "ataque": 1,
            "esconder_se": 4,
            "agarrar": -4,
            "multiplicador_carga": 0.75,
            "usa_armas_menores": True,
        }
    if tamanho == "Medio":
        return {
            "ca": 0,
            "ataque": 0,
            "esconder_se": 0,
            "agarrar": 0,
            "multiplicador_carga": 1.0,
            "usa_armas_menores": False,
        }
    raise ValueError(f"Tamanho inválido: {tamanho}")


def _regras_gerais() -> dict[str, Any]:
    """Constrói Tabela 2–1, regras de Personagens Pequenos, Idiomas e Classe Favorecida."""
    return {
        "tabela_ajustes_raciais": [
            {"raca_id": "humano", "nome": "Humano", "ajustes": {}, "classe_favorecida": "qualquer"},
            {"raca_id": "anao", "nome": "Anão", "ajustes": {"constituicao": 2, "carisma": -2}, "classe_favorecida": "guerreiro"},
            {"raca_id": "elfo", "nome": "Elfo", "ajustes": {"destreza": 2, "constituicao": -2}, "classe_favorecida": "mago"},
            {"raca_id": "gnomo", "nome": "Gnomo", "ajustes": {"constituicao": 2, "forca": -2}, "classe_favorecida": "bardo"},
            {"raca_id": "meio_elfo", "nome": "Meio-elfo", "ajustes": {}, "classe_favorecida": "qualquer"},
            {"raca_id": "meio_orc", "nome": "Meio-orc", "ajustes": {"forca": 2, "inteligencia": -2, "carisma": -2}, "classe_favorecida": "barbaro"},
            {"raca_id": "halfling", "nome": "Halfling", "ajustes": {"destreza": 2, "forca": -2}, "classe_favorecida": "ladino"},
        ],
        "regra_inteligencia_minima": {
            "valor_minimo": 3,
            "descricao": "Os ajustes raciais não têm limite acima de 18 ou abaixo de 3, exceto Inteligência, que nunca pode ser inferior a 3 (se um meio-orc ficar com 1 ou 2, ajusta-se para 3).",
        },
        "personagens_pequenos": {
            "bonus_ca": 1,
            "bonus_ataque": 1,
            "bonus_esconder_se": 4,
            "penalidade_agarrar": -4,
            "multiplicador_carga": 0.75,
            "deslocamento_tipico_m": 6,
            "armas_menores": True,
        },
        "regras_idiomas": {
            "todos_falam": "Comum",
            "idiomas_por_inteligencia": "1 idioma adicional da lista racial para cada ponto de bônus de Inteligência no 1º nível.",
            "alfabetizacao": "Todos os personagens, exceto bárbaros, sabem ler e escrever em todos os idiomas que conheçam.",
            "idiomas_extras_por_classe": {
                "clerigo": ["Abissal", "Celestial", "Infernal"],
                "druida": ["Silvestre"],
                "mago": ["Dracônico"],
            },
        },
        "regras_classe_favorecida": "A classe favorecida da raça é desconsiderada ao calcular penalidades de 20% de XP por multiclasse. Para humanos e meio-elfos, desconsidera-se a classe de nível mais elevado.",
    }


def _humano() -> dict[str, Any]:
    return {
        "id": "humano",
        "nome": "Humano",
        "nome_plural": "Humanos",
        "paginas_livro": "12–13",
        "descricao": "Os mais adaptáveis, flexíveis e ambiciosos entre as raças comuns.",
        "ajustes_atributos": {},
        "tamanho": "Medio",
        "modificadores_tamanho": _mod_tamanho("Medio"),
        "deslocamento_m": 9,
        "ignora_penalidade_deslocamento_armadura_carga": False,
        "visao": "normal",
        "classe_favorecida": "qualquer",
        "classe_favorecida_descricao": "Qualquer uma (a classe de nível mais elevado é ignorada para penalidade de XP multiclasse).",
        "talento_adicional_nivel_1": 1,
        "pontos_pericia_extras_nivel_1": 4,
        "pontos_pericia_extras_por_nivel": 1,
        "bonus_pericias": {},
        "bonus_resistencias": {},
        "bonus_ataque_especial": [],
        "bonus_ca_esquiva_especial": [],
        "proficiencias_armas_raciais": [],
        "familiaridade_armas": [],
        "imunidades": [],
        "habilidades_similares_magia": None,
        "sangue_racial": [],
        "idiomas_basicos": ["Comum"],
        "idiomas_adicionais_permitidos": "Qualquer um (exceto idiomas secretos, como Druídico)",
        "idade_adulta": 15,
        "expectativa_vida": "raramente mais de 100 anos",
        "altura_tipica_m": "1,60–1,90 m",
        "peso_tipico_kg": "60–80 kg",
        "tendencia_tipica": "Qualquer uma",
        "religiao_tipica": "Variada (Pelor é a mais adorada, sem divindade racial central)",
        "nomes_sugeridos": {"masculinos": [], "femininos": [], "familias_ou_clas": []},
        "tracos_raciais": [
            _traco("tamanho_medio", "Tamanho Médio", "Sem bônus ou penalidades de tamanho."),
            _traco("deslocamento_9m", "Deslocamento 9 m", "Deslocamento básico de 9 metros."),
            _traco("talento_adicional", "Talento Adicional", "Recebe 1 talento adicional no 1º nível."),
            _traco("pericias_extras", "Versatilidade em Perícias", "Recebe +4 pontos de perícia no 1º nível (não multiplicados) e +1 ponto de perícia adicional a cada nível subsequente."),
            _traco("idiomas", "Idiomas", "Básico: Comum. Adicionais: qualquer um (exceto idiomas secretos, como Druídico)."),
            _traco("classe_favorecida", "Classe Favorecida: Qualquer uma", "A classe de maior nível é ignorada ao calcular penalidades de XP por multiclasse."),
        ],
    }


def _anao() -> dict[str, Any]:
    return {
        "id": "anao",
        "nome": "Anão",
        "nome_plural": "Anões",
        "paginas_livro": "13–15",
        "descricao": "Povo vigoroso das montanhas, famoso pela eficiência militar, resistência física/mágica e maestria com pedra e metal.",
        "ajustes_atributos": {"constituicao": 2, "carisma": -2},
        "tamanho": "Medio",
        "modificadores_tamanho": _mod_tamanho("Medio"),
        "deslocamento_m": 6,
        "ignora_penalidade_deslocamento_armadura_carga": True,
        "visao": "visao_no_escuro_18m",
        "classe_favorecida": "guerreiro",
        "classe_favorecida_descricao": "Guerreiro.",
        "talento_adicional_nivel_1": 0,
        "pontos_pericia_extras_nivel_1": 0,
        "pontos_pericia_extras_por_nivel": 0,
        "bonus_pericias": {
            "procurar_alvenaria": 2,
            "avaliacao_metal_pedra": 2,
            "oficios_metal_pedra": 2,
        },
        "bonus_resistencias": {
            "veneno": 2,
            "magias_e_similares": 2,
        },
        "bonus_ataque_especial": [
            {"alvo": "orcs_e_goblinoide", "bonus": 1, "tipo": "racial"},
        ],
        "bonus_ca_esquiva_especial": [
            {"alvo": "gigante", "bonus": 4, "tipo": "esquiva"},
        ],
        "proficiencias_armas_raciais": [],
        "familiaridade_armas": ["Machado de guerra anão", "Urgrosh anão"],
        "imunidades": [],
        "habilidades_similares_magia": None,
        "sangue_racial": [],
        "idiomas_basicos": ["Comum", "Anão"],
        "idiomas_adicionais_permitidos": ["Gigante", "Gnomo", "Goblin", "Orc", "Terran", "Subterrâneo"],
        "idade_adulta": 40,
        "expectativa_vida": "mais de 400 anos",
        "altura_tipica_m": "1,30–1,50 m",
        "peso_tipico_kg": "semelhante ao humano",
        "tendencia_tipica": "Geralmente Leal e Bom",
        "religiao_tipica": "Moradin (Forjador da Alma)",
        "nomes_sugeridos": {
            "masculinos": ["Barendd", "Brottor", "Eberk", "Einkil", "Oskar", "Rurik", "Taklinn", "Tordek", "Trafnar", "Traubon", "Ulfgar", "Veit"],
            "femininos": ["Artin", "Audhild", "Dagnal", "Diesa", "Gunnloda", "Hlin", "Ilde", "Liftrasa", "Sannl", "Torgga"],
            "familias_ou_clas": ["Balderk", "Dankil", "Gorunn", "Holderhek", "Loderr", "Lutgehr", "Rumnaheim", "Strakeln", "Torunn", "Ungart"],
        },
        "tracos_raciais": [
            _traco("ajustes_atributos", "+2 Constituição, -2 Carisma", "Vigorosos e resistentes, porém reservados e rudes."),
            _traco("tamanho_medio", "Tamanho Médio", "Sem bônus ou penalidades de tamanho."),
            _traco("deslocamento_6m", "Deslocamento 6 m (Constante)", "Deslocamento básico de 6 metros, não reduzido por armaduras médias/pesadas ou carga média/pesada."),
            _traco("visao_no_escuro", "Visão no Escuro (18 m)", "Enxerga até 18 metros na escuridão total em preto e branco."),
            _traco("ligacao_com_pedras", "Ligação com Pedras", "+2 racial em Procurar trabalhos incomuns de alvenaria; teste automático ao passar a até 3 m; encontra armadilhas de pedra como um ladino; intui profundidade subterrânea."),
            _traco("familiaridade_armas", "Familiaridade com Armas", "Trata machado de guerra anão e urgrosh anão como armas comuns, não exóticas."),
            _traco("estabilidade", "Estabilidade", "+4 em testes de habilidade para resistir a encontrão ou imobilização quando em pé sobre chão firme."),
            _traco("resistencia_veneno", "+2 contra Venenos", "+2 de bônus racial nos testes de resistência contra veneno."),
            _traco("resistencia_magia", "+2 contra Magias", "+2 de bônus racial nos testes de resistência contra magias e efeitos similares à magia."),
            _traco("ataque_orcs_goblinoide", "+1 contra Orcs e Goblinoides", "+1 de bônus racial nas jogadas de ataque contra orcs e goblinoides (goblins, hobgoblins e bugbears)."),
            _traco("esquiva_gigantes", "+4 na CA contra Gigantes", "+4 de bônus de esquiva na CA contra monstros do tipo gigante (perdido se perder Destreza na CA)."),
            _traco("avaliacao_oficios", "+2 em Avaliação e Ofícios (Metal/Pedra)", "+2 racial em testes de Avaliação e Ofícios relacionados a objetos de metal ou pedra."),
            _traco("idiomas", "Idiomas", "Básicos: Comum e Anão. Adicionais: Gigante, Gnomo, Goblin, Orc, Terran e Subterrâneo."),
            _traco("classe_favorecida", "Classe Favorecida: Guerreiro", "A classe guerreiro é ignorada para penalidades de XP por multiclasse."),
        ],
    }


def _elfo() -> dict[str, Any]:
    return {
        "id": "elfo",
        "nome": "Elfo",
        "nome_plural": "Elfos",
        "paginas_livro": "15–16",
        "descricao": "Povo gracioso e longevo das florestas, famoso pela poesia, magia e perícia com espadas e arcos.",
        "ajustes_atributos": {"destreza": 2, "constituicao": -2},
        "tamanho": "Medio",
        "modificadores_tamanho": _mod_tamanho("Medio"),
        "deslocamento_m": 9,
        "ignora_penalidade_deslocamento_armadura_carga": False,
        "visao": "visao_na_penumbra",
        "classe_favorecida": "mago",
        "classe_favorecida_descricao": "Mago.",
        "talento_adicional_nivel_1": 0,
        "pontos_pericia_extras_nivel_1": 0,
        "pontos_pericia_extras_por_nivel": 0,
        "bonus_pericias": {
            "ouvir": 2,
            "procurar": 2,
            "observar": 2,
        },
        "bonus_resistencias": {
            "encantamento": 2,
        },
        "bonus_ataque_especial": [],
        "bonus_ca_esquiva_especial": [],
        "proficiencias_armas_raciais": [
            "Espada longa",
            "Sabre",
            "Arco longo (inclusive composto)",
            "Arco curto (inclusive composto)",
        ],
        "familiaridade_armas": [],
        "imunidades": ["sono_magico"],
        "habilidades_similares_magia": None,
        "sangue_racial": [],
        "idiomas_basicos": ["Comum", "Élfico"],
        "idiomas_adicionais_permitidos": ["Dracônico", "Gnoll", "Gnomo", "Goblin", "Orc", "Silvestre"],
        "idade_adulta": 110,
        "expectativa_vida": "mais de 700 anos",
        "altura_tipica_m": "1,40–1,70 m",
        "peso_tipico_kg": "40–65 kg",
        "tendencia_tipica": "Geralmente Caótico e Bom",
        "religiao_tipica": "Corellon Larethian",
        "nomes_sugeridos": {
            "masculinos": ["Aramil", "Alanian", "Aust", "Enialis", "Heian", "Himo", "Ivellios", "Laucian", "Quarion", "Soveliss", "Thamior", "Tharivol"],
            "femininos": ["Anastrianna", "Antinua", "Drusilia", "Felosial", "Ielenia", "Lia", "Mialee", "Qillthe", "Silaqui", "Vedania", "Valanthe", "Xanaphia"],
            "familias_ou_clas": [
                "Amastacia (Flor Estrela)", "Amakiir (Flor Gema)", "Galanodel (Sussurro da Lua)",
                "Galamion (Sussurro de Diamante)", "Holimion (Galho de Diamante)", "Liadon (Folhagem de Prata)",
                "Meliamne (Raiz de Carvalho)", "Náilo (Brisa da Noite)", "Siannodel (Riacho da Lua)",
                "Ilphukiir (Gema em Flor)", "Xiloscient (Pétala de Ouro)",
            ],
        },
        "tracos_raciais": [
            _traco("ajustes_atributos", "+2 Destreza, -2 Constituição", "Ágeis e precisos, porém de constituição frágil."),
            _traco("tamanho_medio", "Tamanho Médio", "Sem bônus ou penalidades de tamanho."),
            _traco("deslocamento_9m", "Deslocamento 9 m", "Deslocamento básico de 9 metros."),
            _traco("transe", "Transe (4 horas)", "Não dorme; medita em transe por 4 horas diárias com o mesmo benefício de 8 horas de sono."),
            _traco("imunidade_sono_encantamento", "Imunidade ao Sono e +2 contra Encantamento", "Imune a magias e efeitos de sono; +2 racial nos testes de resistência contra Encantamento."),
            _traco("visao_na_penumbra", "Visão na Penumbra", "Enxerga duas vezes mais longe que humanos sob iluminação precária, distinguindo cores e detalhes."),
            _traco("usar_armas", "Usar Armas Élficas", "Recebe Usar Arma Comum para espada longa, sabre, arco longo (inclusive composto) e arco curto (inclusive composto)."),
            _traco("sentidos_agucados", "+2 em Ouvir, Procurar e Observar", "+2 racial em Ouvir, Procurar e Observar; teste automático de Procurar ao passar a 1,5 m de porta secreta ou escondida."),
            _traco("idiomas", "Idiomas", "Básicos: Comum e Élfico. Adicionais: Dracônico, Gnoll, Gnomo, Goblin, Orc e Silvestre."),
            _traco("classe_favorecida", "Classe Favorecida: Mago", "A classe mago é ignorada para penalidades de XP por multiclasse."),
        ],
    }


def _gnomo() -> dict[str, Any]:
    return {
        "id": "gnomo",
        "nome": "Gnomo",
        "nome_plural": "Gnomos",
        "paginas_livro": "16–17",
        "descricao": "Inventores, alquimistas e ilusionistas curiosos que vivem em colinas arborizadas.",
        "ajustes_atributos": {"constituicao": 2, "forca": -2},
        "tamanho": "Pequeno",
        "modificadores_tamanho": _mod_tamanho("Pequeno"),
        "deslocamento_m": 6,
        "ignora_penalidade_deslocamento_armadura_carga": False,
        "visao": "visao_na_penumbra",
        "classe_favorecida": "bardo",
        "classe_favorecida_descricao": "Bardo.",
        "talento_adicional_nivel_1": 0,
        "pontos_pericia_extras_nivel_1": 0,
        "pontos_pericia_extras_por_nivel": 0,
        "bonus_pericias": {
            "esconder_se_tamanho": 4,
            "ouvir": 2,
            "oficios_alquimia": 2,
        },
        "bonus_resistencias": {
            "ilusoes": 2,
        },
        "bonus_ataque_especial": [
            {"alvo": "kobolds_e_goblinoide", "bonus": 1, "tipo": "racial"},
        ],
        "bonus_ca_esquiva_especial": [
            {"alvo": "gigante", "bonus": 4, "tipo": "esquiva"},
        ],
        "proficiencias_armas_raciais": [],
        "familiaridade_armas": ["Martelo gnomo com gancho"],
        "imunidades": [],
        "habilidades_similares_magia": {
            "nivel_conjurador": 1,
            "cd_base": "10 + modificador de Carisma + nível da magia",
            "inatas": [
                {"magia": "Falar com Animais", "frequencia": "1/dia", "requisito_carisma": None, "observacao": "Somente mamíferos terrestres (1 minuto de duração)."},
            ],
            "condicionais_carisma_10": [
                {"magia": "Globos de Luz", "frequencia": "1/dia", "requisito_carisma": 10},
                {"magia": "Som Fantasma", "frequencia": "1/dia", "requisito_carisma": 10},
                {"magia": "Prestidigitação", "frequencia": "1/dia", "requisito_carisma": 10},
            ],
        },
        "sangue_racial": [],
        "idiomas_basicos": ["Comum", "Gnomo"],
        "idiomas_adicionais_permitidos": ["Dracônico", "Anão", "Élfico", "Gigante", "Goblin", "Orc"],
        "idade_adulta": 40,
        "expectativa_vida": "350 a 500 anos",
        "altura_tipica_m": "1,00–1,20 m",
        "peso_tipico_kg": "20–23 kg",
        "tendencia_tipica": "Geralmente Bom (tende à Ordem em sábios/engenheiros ou Caos em menestréis/enganadores)",
        "religiao_tipica": "Garl Glittergold (Ouro-Líquido)",
        "nomes_sugeridos": {
            "masculinos": ["Boddynock", "Dimble", "Fonkin", "Gimble", "Glim", "Gerbo", "Jebeddo", "Namfoodle", "Roondar", "Seebo", "Zook"],
            "femininos": ["Bimpnottin", "Caramip", "Duvamil", "Ellywick", "Ellyjobell", "Loopmottin", "Mardnab", "Roywyn", "Shamil", "Waywocket"],
            "familias_ou_clas": ["Beren", "Daergel", "Folkor", "Garrick", "Nackle", "Murnig", "Ningel", "Raulnor", "Scheppen", "Turen"],
            "apelidos": ["Destilador", "Coração Cinza", "Texugo", "Manto", "Tranca Dupla", "Isca Roubada", "Tirador", "Um Sapato", "Gema Brilhante", "Pato Trôpego"],
        },
        "tracos_raciais": [
            _traco("ajustes_atributos", "+2 Constituição, -2 Força", "Resistentes como os anões, porém menos fortes pela baixa estatura."),
            _traco("tamanho_pequeno", "Tamanho Pequeno", "+1 na CA, +1 nas jogadas de ataque, +4 em Esconder-se, -4 em Agarrar, 3/4 da capacidade de carga e usa armas menores."),
            _traco("deslocamento_6m", "Deslocamento 6 m", "Deslocamento básico de 6 metros."),
            _traco("visao_na_penumbra", "Visão na Penumbra", "Enxerga duas vezes mais longe que humanos sob iluminação precária, distinguindo cores e detalhes."),
            _traco("familiaridade_armas", "Familiaridade com Armas", "Trata o martelo gnomo com gancho como arma comum, não exótica."),
            _traco("resistencia_ilusoes", "+2 contra Ilusões", "+2 de bônus racial nos testes de resistência contra ilusões."),
            _traco("cd_ilusoes", "+1 na CD de Ilusões", "+1 na Classe de Dificuldade contra ilusões conjuradas pelo gnomo (acumula com Foco em Magia)."),
            _traco("ataque_kobolds_goblinoide", "+1 contra Kobolds e Goblinoides", "+1 de bônus racial nas jogadas de ataque contra kobolds e goblinoides."),
            _traco("esquiva_gigantes", "+4 na CA contra Gigantes", "+4 de bônus de esquiva na CA contra monstros do tipo gigante (perdido se perder Destreza na CA)."),
            _traco("ouvir_alquimia", "+2 em Ouvir e Ofícios (Alquimia)", "+2 racial em Ouvir e +2 racial em Ofícios (alquimia)."),
            _traco("habilidades_magicas", "Habilidades Similares à Magia", "1/dia — falar com animais (mamíferos terrestres, 1 min). Com Carisma 10+: 1/dia — globos de luz, som fantasma, prestidigitação (NC 1º; CD 10 + mod. CAR + nível da magia)."),
            _traco("idiomas", "Idiomas", "Básicos: Comum e Gnomo. Adicionais: Dracônico, Anão, Élfico, Gigante, Goblin e Orc."),
            _traco("classe_favorecida", "Classe Favorecida: Bardo", "A classe bardo é ignorada para penalidades de XP por multiclasse."),
        ],
    }


def _meio_elfo() -> dict[str, Any]:
    return {
        "id": "meio_elfo",
        "nome": "Meio-elfo",
        "nome_plural": "Meio-elfos",
        "paginas_livro": "17–18",
        "descricao": "Híbridos de humanos e elfos, unindo curiosidade e ambição à graça e sentidos aguçados élficos.",
        "ajustes_atributos": {},
        "tamanho": "Medio",
        "modificadores_tamanho": _mod_tamanho("Medio"),
        "deslocamento_m": 9,
        "ignora_penalidade_deslocamento_armadura_carga": False,
        "visao": "visao_na_penumbra",
        "classe_favorecida": "qualquer",
        "classe_favorecida_descricao": "Qualquer uma (a classe de nível mais elevado é ignorada para penalidade de XP multiclasse).",
        "talento_adicional_nivel_1": 0,
        "pontos_pericia_extras_nivel_1": 0,
        "pontos_pericia_extras_por_nivel": 0,
        "bonus_pericias": {
            "ouvir": 1,
            "procurar": 1,
            "observar": 1,
            "diplomacia": 2,
            "obter_informacao": 2,
        },
        "bonus_resistencias": {
            "encantamento": 2,
        },
        "bonus_ataque_especial": [],
        "bonus_ca_esquiva_especial": [],
        "proficiencias_armas_raciais": [],
        "familiaridade_armas": [],
        "imunidades": ["sono_magico"],
        "habilidades_similares_magia": None,
        "sangue_racial": ["elfo"],
        "idiomas_basicos": ["Comum", "Élfico"],
        "idiomas_adicionais_permitidos": "Qualquer um (exceto idiomas secretos, como Druídico)",
        "idade_adulta": 20,
        "expectativa_vida": "mais de 180 anos",
        "altura_tipica_m": "1,50–1,80 m",
        "peso_tipico_kg": "45–90 kg",
        "tendencia_tipica": "Tende ao Caos (sem tendência fixa para Bem ou Mal)",
        "religiao_tipica": "Corellon Larethian (criados entre elfos) ou Ehlonna (criados entre humanos)",
        "nomes_sugeridos": {"masculinos": [], "femininos": [], "familias_ou_clas": []},
        "tracos_raciais": [
            _traco("tamanho_medio", "Tamanho Médio", "Sem bônus ou penalidades de tamanho."),
            _traco("deslocamento_9m", "Deslocamento 9 m", "Deslocamento básico de 9 metros."),
            _traco("imunidade_sono_encantamento", "Imunidade ao Sono e +2 contra Encantamento", "Imune a magias e efeitos de sono; +2 racial nos testes de resistência contra Encantamento."),
            _traco("visao_na_penumbra", "Visão na Penumbra", "Enxerga duas vezes mais longe que humanos sob iluminação precária, distinguindo cores e detalhes."),
            _traco("sentidos_parciais", "+1 em Ouvir, Procurar e Observar", "+1 racial em Ouvir, Procurar e Observar (não detecta portas secretas automaticamente)."),
            _traco("habilidade_social", "+2 em Diplomacia e Obter Informação", "+2 de bônus racial em Diplomacia e Obter Informação."),
            _traco("sangue_elfico", "Sangue Élfico", "Para todos os efeitos e habilidades especiais, um meio-elfo é considerado um elfo."),
            _traco("idiomas", "Idiomas", "Básicos: Comum e Élfico. Adicionais: qualquer um (exceto idiomas secretos, como Druídico)."),
            _traco("classe_favorecida", "Classe Favorecida: Qualquer uma", "A classe de maior nível é ignorada ao calcular penalidades de XP por multiclasse."),
        ],
    }


def _meio_orc() -> dict[str, Any]:
    return {
        "id": "meio_orc",
        "nome": "Meio-orc",
        "nome_plural": "Meio-orcs",
        "paginas_livro": "18–19",
        "descricao": "Guerreiros tenazes e corpulentos de linhagem humana e orc, guiados pela força física.",
        "ajustes_atributos": {"forca": 2, "inteligencia": -2, "carisma": -2},
        "tamanho": "Medio",
        "modificadores_tamanho": _mod_tamanho("Medio"),
        "deslocamento_m": 9,
        "ignora_penalidade_deslocamento_armadura_carga": False,
        "visao": "visao_no_escuro_18m",
        "classe_favorecida": "barbaro",
        "classe_favorecida_descricao": "Bárbaro.",
        "talento_adicional_nivel_1": 0,
        "pontos_pericia_extras_nivel_1": 0,
        "pontos_pericia_extras_por_nivel": 0,
        "bonus_pericias": {},
        "bonus_resistencias": {},
        "bonus_ataque_especial": [],
        "bonus_ca_esquiva_especial": [],
        "proficiencias_armas_raciais": [],
        "familiaridade_armas": [],
        "imunidades": [],
        "habilidades_similares_magia": None,
        "sangue_racial": ["orc"],
        "idiomas_basicos": ["Comum", "Orc"],
        "idiomas_adicionais_permitidos": ["Dracônico", "Gigante", "Gnoll", "Goblin", "Abissal"],
        "idade_adulta": 14,
        "expectativa_vida": "raramente mais de 75 anos",
        "altura_tipica_m": "1,80–2,10 m",
        "peso_tipico_kg": "90–125 kg",
        "tendencia_tipica": "Tende ao Caos (muitos criados entre orcs são malignos)",
        "religiao_tipica": "Gruumsh ou divindades humanas",
        "nomes_sugeridos": {
            "masculinos": ["Dench", "Feng", "Gell", "Henk", "Holg", "Imsh", "Keth", "Ront", "Shump", "Thokk"],
            "femininos": ["Baggi", "Emen", "Engong", "Myev", "Neega", "Ovak", "Ownka", "Shautha", "Vola", "Volen"],
            "familias_ou_clas": [],
        },
        "tracos_raciais": [
            _traco("ajustes_atributos", "+2 Força, -2 Inteligência, -2 Carisma", "Muito fortes, porém rudes e simplórios (Inteligência inicial mínima sempre é 3)."),
            _traco("tamanho_medio", "Tamanho Médio", "Sem bônus ou penalidades de tamanho."),
            _traco("deslocamento_9m", "Deslocamento 9 m", "Deslocamento básico de 9 metros."),
            _traco("visao_no_escuro", "Visão no Escuro (18 m)", "Enxerga até 18 metros na escuridão total em preto e branco."),
            _traco("sangue_orc", "Sangue Orc", "Para todos os efeitos e habilidades especiais, um meio-orc é considerado um orc."),
            _traco("idiomas", "Idiomas", "Básicos: Comum e Orc. Adicionais: Dracônico, Gigante, Gnoll, Goblin e Abissal."),
            _traco("classe_favorecida", "Classe Favorecida: Bárbaro", "A classe bárbaro é ignorada para penalidades de XP por multiclasse."),
        ],
    }


def _halfling() -> dict[str, Any]:
    return {
        "id": "halfling",
        "nome": "Halfling",
        "nome_plural": "Halflings",
        "paginas_livro": "19–20",
        "descricao": "Sobreviventes espertos, ágeis e oportunistas que encontram espaço em qualquer sociedade.",
        "ajustes_atributos": {"destreza": 2, "forca": -2},
        "tamanho": "Pequeno",
        "modificadores_tamanho": _mod_tamanho("Pequeno"),
        "deslocamento_m": 6,
        "ignora_penalidade_deslocamento_armadura_carga": False,
        "visao": "normal",
        "classe_favorecida": "ladino",
        "classe_favorecida_descricao": "Ladino.",
        "talento_adicional_nivel_1": 0,
        "pontos_pericia_extras_nivel_1": 0,
        "pontos_pericia_extras_por_nivel": 0,
        "bonus_pericias": {
            "esconder_se_tamanho": 4,
            "escalar": 2,
            "saltar": 2,
            "furtividade": 2,
            "ouvir": 2,
        },
        "bonus_resistencias": {
            "todos": 1,
            "medo_moral": 2,
        },
        "bonus_ataque_especial": [
            {"alvo": "armas_arremesso_e_fundas", "bonus": 1, "tipo": "racial"},
        ],
        "bonus_ca_esquiva_especial": [],
        "proficiencias_armas_raciais": [],
        "familiaridade_armas": [],
        "imunidades": [],
        "habilidades_similares_magia": None,
        "sangue_racial": [],
        "idiomas_basicos": ["Comum", "Halfling"],
        "idiomas_adicionais_permitidos": ["Anão", "Élfico", "Gnomo", "Goblin", "Orc"],
        "idade_adulta": 20,
        "expectativa_vida": "pouco mais de 150 anos",
        "altura_tipica_m": "até 0,90 m",
        "peso_tipico_kg": "15–18 kg",
        "tendencia_tipica": "Geralmente Neutro",
        "religiao_tipica": "Yondalla (a Abençoada)",
        "nomes_sugeridos": {
            "masculinos": ["Alton", "Beau", "Cade", "Eldon", "Garret", "Lyle", "Milo", "Osborn", "Roscoe", "Wellby"],
            "femininos": ["Amaryllis", "Charmaine", "Cora", "Euphemia", "Jillian", "Lavinia", "Merla", "Portia", "Seraphina", "Verna"],
            "familias_ou_clas": [
                "Goodbarrel (Bombarril)", "Greenbottle (Vasoverde)", "Brishgater (Portalisa)",
                "Highhill (Colinalta)", "Hilltopple (Tombacolina)", "Leagallow (Forca-Prado)",
                "Tealeaf (Borra-de-chá)", "Throngate (Quebra-espinho)", "Tosscobble (Contacobre)",
                "Under-bough (Galhofeiro)",
            ],
        },
        "tracos_raciais": [
            _traco("ajustes_atributos", "+2 Destreza, -2 Força", "Rápidos e ágeis, porém pequenos e menos fortes."),
            _traco("tamanho_pequeno", "Tamanho Pequeno", "+1 na CA, +1 nas jogadas de ataque, +4 em Esconder-se, -4 em Agarrar, 3/4 da capacidade de carga e usa armas menores."),
            _traco("deslocamento_6m", "Deslocamento 6 m", "Deslocamento básico de 6 metros."),
            _traco("pericias_atleticas_furtivas", "+2 em Escalar, Saltar e Furtividade", "+2 de bônus racial em Escalar, Saltar e Furtividade."),
            _traco("sorte_halfling", "+1 em Todos os Testes de Resistência", "+1 de bônus racial em Fortitude, Reflexos e Vontade."),
            _traco("coragem", "+2 contra Medo", "+2 de bônus de moral nos testes de resistência contra medo (acumula com o +1 racial)."),
            _traco("pontaria", "+1 com Arremesso e Fundas", "+1 de bônus racial nas jogadas de ataque com armas de arremesso e fundas."),
            _traco("audicao_agucada", "+2 em Ouvir", "+2 de bônus racial nos testes de Ouvir."),
            _traco("idiomas", "Idiomas", "Básicos: Comum e Halfling. Adicionais: Anão, Élfico, Gnomo, Goblin e Orc."),
            _traco("classe_favorecida", "Classe Favorecida: Ladino", "A classe ladino é ignorada para penalidades de XP por multiclasse."),
        ],
    }


def construir_racas() -> dict[str, Any]:
    """Constrói o documento completo dados/dnd35/racas.json."""
    return {
        "metadados": {
            "sistema": "Dungeons & Dragons 3.5",
            "edicao": "3.5 — Livro do Jogador (PT-BR)",
            "arquivo_fonte": "ref/3.5/3.5 - raças básicas.pdf",
            "paginas_livro": "11–20",
            "total_paginas_pdf": 10,
            "versao_schema": 1,
            "idioma": "pt-BR",
        },
        "regras_gerais": _regras_gerais(),
        "racas": [
            _humano(),
            _anao(),
            _elfo(),
            _gnomo(),
            _meio_elfo(),
            _meio_orc(),
            _halfling(),
        ],
    }


def validar_racas(dados: dict[str, Any]) -> None:
    """Valida integridade estrutural, mecânica e cruzamento com classes.json."""
    assert dados["metadados"]["sistema"] == "Dungeons & Dragons 3.5"
    assert dados["metadados"]["versao_schema"] == 1

    classes_json = json.loads(CAMINHO_CLASSES.read_text(encoding="utf-8"))
    ids_classes = {c["id"] for c in classes_json["classes"]} | {"qualquer"}

    racas = dados["racas"]
    ids_esperados = ["humano", "anao", "elfo", "gnomo", "meio_elfo", "meio_orc", "halfling"]
    assert [r["id"] for r in racas] == ids_esperados

    por_id = {r["id"]: r for r in racas}
    tabela_2_1 = {item["raca_id"]: item for item in dados["regras_gerais"]["tabela_ajustes_raciais"]}
    assert set(tabela_2_1.keys()) == set(ids_esperados)

    for r in racas:
        assert r["classe_favorecida"] in ids_classes
        assert r["ajustes_atributos"] == tabela_2_1[r["id"]]["ajustes"]
        assert r["classe_favorecida"] == tabela_2_1[r["id"]]["classe_favorecida"]
        assert r["tamanho"] in {"Medio", "Pequeno"}
        assert r["modificadores_tamanho"] == _mod_tamanho(r["tamanho"])
        if r["tamanho"] == "Pequeno":
            assert r["deslocamento_m"] == 6
            assert r["modificadores_tamanho"]["ca"] == 1
            assert r["modificadores_tamanho"]["ataque"] == 1
            assert r["modificadores_tamanho"]["esconder_se"] == 4
            assert r["modificadores_tamanho"]["agarrar"] == -4

    assert por_id["anao"]["ajustes_atributos"] == {"constituicao": 2, "carisma": -2}
    assert por_id["anao"]["deslocamento_m"] == 6
    assert por_id["anao"]["ignora_penalidade_deslocamento_armadura_carga"] is True
    assert por_id["elfo"]["ajustes_atributos"] == {"destreza": 2, "constituicao": -2}
    assert por_id["gnomo"]["ajustes_atributos"] == {"constituicao": 2, "forca": -2}
    assert por_id["meio_orc"]["ajustes_atributos"] == {"forca": 2, "inteligencia": -2, "carisma": -2}
    assert por_id["halfling"]["ajustes_atributos"] == {"destreza": 2, "forca": -2}
    assert por_id["humano"]["ajustes_atributos"] == {}
    assert por_id["meio_elfo"]["ajustes_atributos"] == {}

    assert por_id["humano"]["talento_adicional_nivel_1"] == 1
    assert por_id["humano"]["pontos_pericia_extras_nivel_1"] == 4
    assert por_id["humano"]["pontos_pericia_extras_por_nivel"] == 1

    hsm_gnomo = por_id["gnomo"]["habilidades_similares_magia"]
    assert hsm_gnomo is not None
    assert [m["magia"] for m in hsm_gnomo["inatas"]] == ["Falar com Animais"]
    assert [m["magia"] for m in hsm_gnomo["condicionais_carisma_10"]] == [
        "Globos de Luz", "Som Fantasma", "Prestidigitação"
    ]


def main() -> None:
    """Gera `dados/dnd35/racas.json`, recarrega do disco e valida."""
    dados = construir_racas()
    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    CAMINHO_SAIDA.write_text(
        json.dumps(dados, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    recarregado = json.loads(CAMINHO_SAIDA.read_text(encoding="utf-8"))
    validar_racas(recarregado)
    total_tracos = sum(len(r["tracos_raciais"]) for r in recarregado["racas"])
    print(f"OK — {CAMINHO_SAIDA.relative_to(RAIZ_PROJETO)} gerado e validado com sucesso!")
    print(f"Raças: {len(recarregado['racas'])} | Traços raciais detalhados: {total_tracos}")


if __name__ == "__main__":
    main()
