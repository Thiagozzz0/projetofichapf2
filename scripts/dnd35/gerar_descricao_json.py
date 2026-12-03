"""Gerador e validador de dados/dnd35/descricao.json a partir de ref/3.5/3.5 tendencias - deuses - caracteristicas.pdf (pp. 103–110)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
CAMINHO_SAIDA = RAIZ_PROJETO / "dados" / "dnd35" / "descricao.json"
CAMINHO_RACAS = RAIZ_PROJETO / "dados" / "dnd35" / "racas.json"
CAMINHO_CLASSES = RAIZ_PROJETO / "dados" / "dnd35" / "classes.json"
CAMINHO_EQUIPAMENTOS = RAIZ_PROJETO / "dados" / "dnd35" / "equipamentos.json"


def _deus(
    id_deus: str,
    nome: str,
    pronuncia: str,
    funcao: str,
    tendencia_id: str,
    tendencia_sigla: str,
    titulos: list[str],
    dominios: list[str],
    arma_predileta_texto: str,
    arma_predileta_id: str,
    adoradores_tipicos: list[str],
    resumo: str,
    *,
    raca_patrona_id: str | None = None,
    restricao_clerigos: str | None = None,
    observacao: str | None = None,
) -> dict[str, Any]:
    """Constrói uma entrada normalizada de divindade do Capítulo 6."""
    return {
        "id": id_deus,
        "nome": nome,
        "pronuncia": pronuncia,
        "funcao": funcao,
        "tendencia_id": tendencia_id,
        "tendencia_sigla": tendencia_sigla,
        "titulos": titulos,
        "dominios": dominios,
        "arma_predileta_texto": arma_predileta_texto,
        "arma_predileta_id": arma_predileta_id,
        "raca_patrona_id": raca_patrona_id,
        "adoradores_tipicos": adoradores_tipicos,
        "restricao_clerigos": restricao_clerigos,
        "resumo": resumo,
        "observacao": observacao,
    }


def _tendencias() -> dict[str, Any]:
    """Retorna as nove tendências, eixos morais e a Tabela 6–1."""
    lista = [
        {
            "id": "leal_e_bom",
            "sigla": "LB",
            "nome": "Leal e Bom",
            "arquetipo": "Cruzado",
            "eixo_ordem_caos": "leal",
            "eixo_bem_mal": "bom",
            "recomendada_para_pjs": True,
            "resumo": "Combina honra, disciplina e compaixão; diz a verdade, ajuda os necessitados e combate a injustiça.",
        },
        {
            "id": "neutro_e_bom",
            "sigla": "NB",
            "nome": "Neutro e Bom",
            "arquetipo": "Benfeitor",
            "eixo_ordem_caos": "neutro",
            "eixo_bem_mal": "bom",
            "recomendada_para_pjs": True,
            "resumo": "Fazer o bem sem se prender à ordem ou ao caos; colabora com leis justas quando útil, mas prioriza ajudar os outros.",
        },
        {
            "id": "caotico_e_bom",
            "sigla": "CB",
            "nome": "Caótico e Bom",
            "arquetipo": "Rebelde",
            "eixo_ordem_caos": "caotico",
            "eixo_bem_mal": "bom",
            "recomendada_para_pjs": True,
            "resumo": "Combina bom coração com espírito livre; segue a própria consciência e se opõe à opressão e burocracia.",
        },
        {
            "id": "leal_e_neutro",
            "sigla": "LN",
            "nome": "Leal e Neutro",
            "arquetipo": "Juiz",
            "eixo_ordem_caos": "leal",
            "eixo_bem_mal": "neutro",
            "recomendada_para_pjs": True,
            "resumo": "Prioriza lei, tradição ou um código de conduta pessoal rígido, mantendo-se confiável e honrado acima de tudo.",
        },
        {
            "id": "neutro",
            "sigla": "N",
            "nome": "Neutro",
            "arquetipo": "Indeciso",
            "eixo_ordem_caos": "neutro",
            "eixo_bem_mal": "neutro",
            "recomendada_para_pjs": True,
            "resumo": "Age naturalmente conforme a situação, ou busca filosoficamente o equilíbrio entre Bem, Mal, Ordem e Caos.",
        },
        {
            "id": "caotico_e_neutro",
            "sigla": "CN",
            "nome": "Caótico e Neutro",
            "arquetipo": "Espírito Livre",
            "eixo_ordem_caos": "caotico",
            "eixo_bem_mal": "neutro",
            "recomendada_para_pjs": True,
            "resumo": "Individualista que valoriza a própria liberdade acima de tudo, evitando autoridades, restrições e obrigações morais.",
        },
        {
            "id": "leal_e_mau",
            "sigla": "LM",
            "nome": "Leal e Mau",
            "arquetipo": "Dominador",
            "eixo_ordem_caos": "leal",
            "eixo_bem_mal": "mau",
            "recomendada_para_pjs": False,
            "resumo": "Maldade metódica dentro de hierarquias, leis ou códigos próprios, sem piedade nem respeito pela liberdade alheia.",
        },
        {
            "id": "neutro_e_mau",
            "sigla": "NM",
            "nome": "Neutro e Mau",
            "arquetipo": "Malfeitor",
            "eixo_ordem_caos": "neutro",
            "eixo_bem_mal": "mau",
            "recomendada_para_pjs": False,
            "resumo": "Mal puro e egoísta, focado em vantagem pessoal sem apreço pela ordem nem compulsão pelo caos.",
        },
        {
            "id": "caotico_e_mau",
            "sigla": "CM",
            "nome": "Caótico e Mau",
            "arquetipo": "Destruidor",
            "eixo_ordem_caos": "caotico",
            "eixo_bem_mal": "mau",
            "recomendada_para_pjs": False,
            "resumo": "Brutal, cruel e imprevisível; age movido por ódio, ambição e desejo de destruição.",
        },
    ]

    tabela_6_1 = [
        {"tendencia_id": "leal_e_bom", "sempre_ou_inerente": ["Arcontes", "Dragões Dourados", "Lammasu", "Paladinos"], "comum_ou_tipico": ["Anões"]},
        {"tendencia_id": "neutro_e_bom", "sempre_ou_inerente": ["Guardiões"], "comum_ou_tipico": ["Gnomos", "Centauros", "Águias Gigantes", "Pseudo-Dragões"]},
        {"tendencia_id": "caotico_e_bom", "sempre_ou_inerente": ["Eladrins", "Dragões de Cobre", "Unicórnios"], "comum_ou_tipico": ["Elfos", "Rangers"]},
        {"tendencia_id": "leal_e_neutro", "sempre_ou_inerente": ["Formians", "Azers"], "comum_ou_tipico": ["Monges"]},
        {"tendencia_id": "neutro", "sempre_ou_inerente": ["Animais", "Druidas"], "comum_ou_tipico": ["Meio-elfos", "Magos", "Halflings", "Humanos", "Povo Lagarto"]},
        {"tendencia_id": "caotico_e_neutro", "sempre_ou_inerente": [], "comum_ou_tipico": ["Meio-orcs", "Bárbaros", "Bardos", "Ladinos"]},
        {"tendencia_id": "leal_e_mau", "sempre_ou_inerente": ["Diabos", "Dragões Azuis"], "comum_ou_tipico": ["Beholders", "Ogro Mago", "Robgoblins", "Kobolds"]},
        {"tendencia_id": "neutro_e_mau", "sempre_ou_inerente": ["Allips"], "comum_ou_tipico": ["Drow", "Goblins", "Ettercaps", "Devoradores"]},
        {"tendencia_id": "caotico_e_mau", "sempre_ou_inerente": ["Demônios", "Dragões Vermelhos"], "comum_ou_tipico": ["Vampiros", "Trogloditas", "Gnolls", "Ogros", "Orcs"]},
    ]

    return {
        "eixos": {
            "ordem_caos": ["leal", "neutro", "caotico"],
            "bem_mal": ["bom", "neutro", "mau"],
        },
        "regra_pjs": "As seis primeiras tendências (de Leal e Bom até Caótico e Neutro) são recomendadas para PJs; as três malignas são reservadas a vilões e monstros.",
        "regra_tabela_6_1": "Entradas em itálico na Tabela 6–1 (sempre_ou_inerente) têm a tendência indicada de forma obrigatória ou inata; as demais representam apenas a inclinação típica.",
        "lista": lista,
        "tabela_6_1_tendencias_comuns": tabela_6_1,
    }


def _religiao() -> dict[str, Any]:
    """Retorna os 19 deuses, Tabela 6–2 (por raça) e Tabela 6–3 (por classe)."""
    deuses = [
        _deus(
            "boccob", "Boccob", "bó-cob", "Deus da magia", "neutro", "N",
            ["O Distraído", "Lorde de Todas as Magias", "Arquimago dos Deuses"],
            ["Conhecimento", "Magia", "Enganação"],
            "bordão", "bordao",
            ["Magos", "Feiticeiros", "Ilusionistas", "Sábios"],
            "Divindade distante da magia e do conhecimento que não interfere nos assuntos mortais.",
        ),
        _deus(
            "corellon_larethian", "Corellon Larethian", "cór-e-lon la-ré-ti-an", "Deus dos elfos", "caotico_e_bom", "CB",
            ["Criador dos Elfos", "O Protetor", "Protetor e Preservador da Vida", "Soberano dos Elfos"],
            ["Caos", "Bem", "Proteção", "Guerra"],
            "espada longa", "espada_longa",
            ["Elfos", "Meio-elfos", "Bardos"],
            "Criador e protetor da raça élfica; governa magia, música, artes, ofícios, poesia e guerra. Arqui-inimigo de Gruumsh.",
            raca_patrona_id="elfo",
        ),
        _deus(
            "ehlonna", "Ehlonna", "ê-lo-ná", "Deusa das florestas", "neutro_e_bom", "NB",
            ["Ehlonna das Florestas"],
            ["Animais", "Bem", "Plantas", "Sol"],
            "arco longo", "arco_longo",
            ["Rangers", "Alguns druidas", "Elfos", "Gnomos", "Meio-elfos", "Halflings"],
            "Protege os povos bons que vivem ou obtêm sustento da floresta; rival de Obad-Hai.",
        ),
        _deus(
            "erythnul", "Erythnul", "ê-rif-nul", "Deus da matança", "caotico_e_mau", "CM",
            ["O Diverso"],
            ["Caos", "Mal", "Enganação", "Guerra"],
            "maça-estrela com uma ponta de pedra e sem esporões", "maca_estrela",
            ["Guerreiros malignos", "Ladinos malignos", "Bárbaros", "Gnolls", "Bugbears", "Ogros", "Trolls"],
            "Sente prazer no pânico e na carnificina; cultuado por seitas criminosas e tribos selvagens.",
        ),
        _deus(
            "fharlanghn", "Fharlanghn", "far-lan-gun", "Deus das estradas", "neutro", "N",
            ["O Morador do Horizonte"],
            ["Sorte", "Proteção", "Viagem"],
            "bordão", "bordao",
            ["Bardos", "Aventureiros viajantes", "Mercadores"],
            "Deus das viagens, estradas, distâncias e do horizonte, com altares comuns à beira dos caminhos.",
        ),
        _deus(
            "garl_glittergold", "Garl Glittergold", "gá-url glí-ter gól-d", "Deus dos gnomos", "neutro_e_bom", "NB",
            ["Ouro-Líquido", "O Brincalhão", "O Protetor Vigilante", "A Gema Sem Preço", "A Esperteza Brilhante"],
            ["Bem", "Proteção", "Enganação"],
            "machado de batalha", "machado_de_batalha",
            ["Gnomos"],
            "Protetor dos gnomos; governa humor, esperteza, lapidação e joalheria. Inimigo jurado de Kurtulmak.",
            raca_patrona_id="gnomo",
        ),
        _deus(
            "gruumsh", "Gruumsh", "grúm-chi", "Deus dos orcs", "caotico_e_mau", "CM",
            ["O Caolho", "Aquele Que Nunca Dorme"],
            ["Caos", "Mal", "Força", "Guerra"],
            "lança", "lanca",
            ["Orcs", "Meio-orcs"],
            "Deus supremo dos orcs que exige força e conquista; odeia Corellon Larethian e Moradin.",
            raca_patrona_id="meio_orc",
            observacao="Patrono racial dos orcs (e opção típica de meio-orcs na Tabela 6–2).",
        ),
        _deus(
            "heironeous", "Heironeous", "rei-rô-neus", "Deus do heroísmo", "leal_e_bom", "LB",
            ["O Invencível"],
            ["Bem", "Ordem", "Guerra"],
            "espada longa", "espada_longa",
            ["Paladinos", "Guerreiros", "Monges bondosos"],
            "Promove justiça, heroísmo, cavalheirismo e honra; arqui-inimigo de seu meio-irmão Hextor.",
        ),
        _deus(
            "hextor", "Hextor", "récs-tor", "Deus da tirania", "leal_e_mau", "LM",
            ["O Campeão do Mal", "Porta-Voz do Inferno", "O Terror da Batalha"],
            ["Destruição", "Mal", "Ordem", "Guerra"],
            "mangual", "mangual",
            ["Guerreiros malignos", "Monges malignos"],
            "Deus de seis braços que promove guerra, conflito e destruição; busca aniquilar os seguidores de Heironeous.",
        ),
        _deus(
            "kord", "Kord", "córd", "Deus da força", "caotico_e_bom", "CB",
            ["O Lutador"],
            ["Caos", "Bem", "Sorte", "Força"],
            "espada larga", "espada_larga",
            ["Guerreiros", "Bárbaros", "Ladinos", "Atletas e lutadores"],
            "Patrono dos atletas e lutadores, valoriza proezas físicas e coragem.",
        ),
        _deus(
            "moradin", "Moradin", "mô-rá-din", "Deus dos anões", "leal_e_bom", "LB",
            ["O Forjador de Almas", "Pai dos Anões", "Pai de Todos", "O Criador"],
            ["Terra", "Bem", "Ordem", "Proteção"],
            "martelo de guerra", "martelo_de_guerra",
            ["Anões"],
            "Forjou os primeiros anões; governa metalurgia, engenharia e guerra.",
            raca_patrona_id="anao",
        ),
        _deus(
            "nerull", "Nerull", "nê-rul", "Deus da morte", "neutro_e_mau", "NM",
            ["A Morte", "O Inimigo do Bem", "Aquele que Odeia a Vida", "O Portador da Escuridão", "Rei de Toda a Escuridão", "O Dilacerador da Carne"],
            ["Morte", "Mal", "Enganação"],
            "foice", "foice_longa",
            ["Necromantes", "Ladinos malignos"],
            "Patrono dos que buscam o mal supremo e a morte por interesse ou prazer.",
            observacao="O texto cita 'foice', mapeado para 'foice_longa' na Tabela 7–5.",
        ),
        _deus(
            "obad_hai", "Obad-Hai", "oh-bad-rai", "Deus da natureza", "neutro", "N",
            ["O Oboé", "A Flauta do Pastor"],
            ["Ar", "Animais", "Terra", "Fogo", "Plantas", "Água"],
            "bordão", "bordao",
            ["Bárbaros", "Rangers", "Druidas"],
            "Governa o mundo natural defendendo estritamente a Neutralidade; rival de Ehlonna.",
        ),
        _deus(
            "olidammara", "Olidammara", "o-lí-dã-má-ra", "Deus dos ladinos", "caotico_e_neutro", "CN",
            ["O Ladino Sorridente"],
            ["Caos", "Sorte", "Enganação"],
            "sabre", "sabre",
            ["Ladinos", "Bardos"],
            "Vagabundo brincalhão e mestre dos disfarces que aprecia vinho, música e travessuras.",
        ),
        _deus(
            "pelor", "Pelor", "pê-lor", "Deus do sol", "neutro_e_bom", "NB",
            ["O Radiante"],
            ["Bem", "Cura", "Força", "Sol"],
            "maça", "maca_pesada",
            ["Humanos", "Rangers", "Bardos"],
            "Divindade mais adorada entre os humanos; traz cura, apoio aos necessitados e combate todo o mal.",
            observacao="O texto cita 'maça', mapeado para 'maca_pesada' (maça padrão de clérigos em D&D 3.5).",
        ),
        _deus(
            "st_cuthbert", "St. Cuthbert", "sain-ti cut-bért", "Deus da retribuição", "leal_e_neutro", "LN",
            ["St. Cuthbert da Maça"],
            ["Destruição", "Ordem", "Proteção", "Força"],
            "maça", "maca_pesada",
            ["Guerreiros", "Monges"],
            "Prega vingança e punição justa aos transgressores da lei, preferindo o Bem ao Mal.",
            restricao_clerigos="Seus clérigos não podem ser Maus.",
            observacao="O texto cita 'maça', mapeado para 'maca_pesada'.",
        ),
        _deus(
            "vecna", "Vecna", "véc-ná", "Deus dos segredos", "neutro_e_mau", "NM",
            ["O Lorde Aleijado", "O Nome Sussurado", "O Mestre de Todos os Segredos e Mistérios"],
            ["Mal", "Conhecimento", "Magia"],
            "adaga", "adaga",
            ["Feiticeiros", "Magos", "Ladinos malignos"],
            "Lich divino que governa o conhecimento oculto e tudo aquilo que deve permanecer em segredo.",
        ),
        _deus(
            "wee_jas", "Wee Jas", "ui-jaz", "Deusa da morte e da magia", "leal_e_neutro", "LN",
            ["A Deusa Bruxa", "A Feiticeira Rubi", "A Dama Severa", "A Guardiã da Morte"],
            ["Morte", "Ordem", "Magia"],
            "adaga", "adaga",
            ["Feiticeiros", "Magos", "Necromantes"],
            "Deusa exigente que cobra obediência rígida de seus fiéis arcanos e necromantes.",
        ),
        _deus(
            "yondalla", "Yondalla", "ion-dá-la", "Deusa dos halflings", "leal_e_bom", "LB",
            ["A Protetora e Provedora", "A Matriarca Cuidadosa", "A Abençoada"],
            ["Bem", "Ordem", "Proteção"],
            "espada curta", "espada_curta",
            ["Halflings"],
            "Criadora e protetora dos halflings; prega harmonia comunitária e defesa vigilante contra inimigos.",
            raca_patrona_id="halfling",
        ),
    ]

    deuses_por_raca = [
        {"raca_id": "humano", "deuses_ids": [], "conforme_classe_e_tendencia": True, "texto": "Conforme a classe e a tendência"},
        {"raca_id": "anao", "deuses_ids": ["moradin"], "conforme_classe_e_tendencia": True, "texto": "Moradin ou conforme a classe e a tendência"},
        {"raca_id": "elfo", "deuses_ids": ["corellon_larethian", "ehlonna"], "conforme_classe_e_tendencia": True, "texto": "Corellon Larethian, Ehlonna ou conforme a classe e a tendência"},
        {
            "raca_id": "gnomo",
            "deuses_ids": ["garl_glittergold", "ehlonna"],
            "conforme_classe_e_tendencia": True,
            "texto": "Garl Glittergold, Ehlonna ou conforme a classe e a tendência",
            "observacao": "Grafado como 'Carl Glittergold' na Tabela 6–2 do PDF PT-BR; descrição na p. 107 grafa 'Garl Glittergold'.",
        },
        {"raca_id": "meio_elfo", "deuses_ids": ["corellon_larethian", "ehlonna"], "conforme_classe_e_tendencia": True, "texto": "Corellon Larethian, Ehlonna ou conforme a classe e a tendência"},
        {"raca_id": "meio_orc", "deuses_ids": ["gruumsh"], "conforme_classe_e_tendencia": True, "texto": "Gruumsh ou conforme a classe e a tendência"},
        {"raca_id": "halfling", "deuses_ids": ["yondalla", "ehlonna"], "conforme_classe_e_tendencia": True, "texto": "Yondalla, Ehlonna ou conforme a classe e a tendência"},
    ]

    deuses_por_classe = [
        {"classe_id": "barbaro", "especializacao": False, "qualquer_um": False, "deuses_ids": ["kord", "obad_hai", "erythnul"]},
        {"classe_id": "bardo", "especializacao": False, "qualquer_um": False, "deuses_ids": ["pelor", "fharlanghn", "olidammara"]},
        {"classe_id": "clerigo", "especializacao": False, "qualquer_um": True, "deuses_ids": []},
        {"classe_id": "druida", "especializacao": False, "qualquer_um": False, "deuses_ids": ["obad_hai"]},
        {"classe_id": "feiticeiro", "especializacao": False, "qualquer_um": False, "deuses_ids": ["wee_jas", "boccob", "vecna"]},
        {"classe_id": "guerreiro", "especializacao": False, "qualquer_um": False, "deuses_ids": ["heironeous", "kord", "st_cuthbert", "hextor", "erythnul"]},
        {"classe_id": "ladino", "especializacao": False, "qualquer_um": False, "deuses_ids": ["olidammara", "nerull", "vecna", "erythnul"]},
        {"classe_id": "mago", "especializacao": False, "qualquer_um": False, "deuses_ids": ["wee_jas", "boccob", "vecna"]},
        {"classe_id": "monge", "especializacao": False, "qualquer_um": False, "deuses_ids": ["heironeous", "st_cuthbert", "hextor"]},
        {"classe_id": "paladino", "especializacao": False, "qualquer_um": False, "deuses_ids": ["heironeous"]},
        {"classe_id": "ranger", "especializacao": False, "qualquer_um": False, "deuses_ids": ["ehlonna", "obad_hai"]},
        {"classe_id": "ilusionista", "especializacao": True, "classe_base_id": "mago", "qualquer_um": False, "deuses_ids": ["boccob"]},
        {"classe_id": "necromante", "especializacao": True, "classe_base_id": "mago", "qualquer_um": False, "deuses_ids": ["wee_jas", "nerull"]},
    ]

    return {
        "regra_clerigo_divindade_racial": "Nenhum personagem pode ser clérigo de uma divindade racial sem pertencer à raça adequada, embora membros de outras raças possam venerá-la.",
        "deuses_por_raca": deuses_por_raca,
        "deuses_por_classe": deuses_por_classe,
        "deuses": deuses,
    }


def _caracteristicas_fisicas() -> dict[str, Any]:
    """Retorna as Tabelas 6–4, 6–5, 6–6 e orientações de criação pessoal."""
    idade_inicial = {
        "grupos_classe": {
            "simples": ["barbaro", "ladino", "feiticeiro"],
            "moderado": ["bardo", "guerreiro", "paladino", "ranger"],
            "complexo": ["clerigo", "druida", "monge", "mago"],
        },
        "por_raca": [
            {"raca_id": "humano", "idade_adulta": 15, "simples": "1d4", "moderado": "1d6", "complexo": "2d6"},
            {"raca_id": "anao", "idade_adulta": 40, "simples": "3d6", "moderado": "5d6", "complexo": "7d6"},
            {"raca_id": "elfo", "idade_adulta": 110, "simples": "4d6", "moderado": "6d6", "complexo": "10d6"},
            {"raca_id": "gnomo", "idade_adulta": 40, "simples": "4d6", "moderado": "6d6", "complexo": "9d6"},
            {"raca_id": "meio_elfo", "idade_adulta": 20, "simples": "1d6", "moderado": "2d6", "complexo": "3d6"},
            {"raca_id": "meio_orc", "idade_adulta": 14, "simples": "1d4", "moderado": "1d6", "complexo": "2d6"},
            {"raca_id": "halfling", "idade_adulta": 20, "simples": "2d4", "moderado": "3d6", "complexo": "4d6"},
        ],
    }

    envelhecimento = {
        "regra_geral": "Os modificadores de idade são cumulativos entre si, e nenhum valor de atributo pode cair abaixo de 1 devido ao envelhecimento.",
        "faixas": [
            {
                "id": "maturidade",
                "nome": "Maturidade",
                "ajustes_por_etapa": {"forca": -1, "destreza": -1, "constituicao": -1, "inteligencia": 1, "sabedoria": 1, "carisma": 1},
                "acumulado": {"forca": -1, "destreza": -1, "constituicao": -1, "inteligencia": 1, "sabedoria": 1, "carisma": 1},
            },
            {
                "id": "velho",
                "nome": "Velho",
                "ajustes_por_etapa": {"forca": -2, "destreza": -2, "constituicao": -2, "inteligencia": 1, "sabedoria": 1, "carisma": 1},
                "acumulado": {"forca": -3, "destreza": -3, "constituicao": -3, "inteligencia": 2, "sabedoria": 2, "carisma": 2},
            },
            {
                "id": "veneravel",
                "nome": "Venerável",
                "ajustes_por_etapa": {"forca": -3, "destreza": -3, "constituicao": -3, "inteligencia": 1, "sabedoria": 1, "carisma": 1},
                "acumulado": {"forca": -6, "destreza": -6, "constituicao": -6, "inteligencia": 3, "sabedoria": 3, "carisma": 3},
            },
        ],
        "por_raca": [
            {"raca_id": "humano", "maturidade": 35, "velho": 53, "veneravel": 70, "idade_maxima_extra": "2d20"},
            {"raca_id": "anao", "maturidade": 125, "velho": 188, "veneravel": 250, "idade_maxima_extra": "2d%"},
            {"raca_id": "elfo", "maturidade": 175, "velho": 263, "veneravel": 350, "idade_maxima_extra": "4d%"},
            {"raca_id": "gnomo", "maturidade": 100, "velho": 150, "veneravel": 200, "idade_maxima_extra": "3d%"},
            {"raca_id": "meio_elfo", "maturidade": 62, "velho": 93, "veneravel": 125, "idade_maxima_extra": "3d20"},
            {"raca_id": "meio_orc", "maturidade": 30, "velho": 45, "veneravel": 60, "idade_maxima_extra": "2d10"},
            {"raca_id": "halfling", "maturidade": 50, "velho": 75, "veneravel": 100, "idade_maxima_extra": "5d20"},
        ],
    }

    altura_e_peso = {
        "regra_calculo": (
            "Role os dados do modificador de altura para somar (resultado * 2,5 cm) à altura base. "
            "Para o peso extra, multiplique esse mesmo resultado dos dados de altura pelo modificador de peso (ex.: 2d4 * 0,5 kg, ou fixo 0,5 kg para gnomos e halflings) e some ao peso base."
        ),
        "por_raca": [
            {
                "raca_id": "humano",
                "masculino": {"altura_base_m": 1.60, "modificador_altura_dados": "2d10", "fator_altura_cm": 2.5, "peso_base_kg": 60, "modificador_peso_texto": "x (2d4 x 0,5) kg", "modificador_peso_dados": "2d4", "fator_peso_kg": 0.5},
                "feminino": {"altura_base_m": 1.45, "modificador_altura_dados": "2d10", "fator_altura_cm": 2.5, "peso_base_kg": 42, "modificador_peso_texto": "x (2d4 x 0,5) kg", "modificador_peso_dados": "2d4", "fator_peso_kg": 0.5},
            },
            {
                "raca_id": "anao",
                "masculino": {"altura_base_m": 1.25, "modificador_altura_dados": "2d4", "fator_altura_cm": 2.5, "peso_base_kg": 65, "modificador_peso_texto": "x (2d6 x 0,5) kg", "modificador_peso_dados": "2d6", "fator_peso_kg": 0.5},
                "feminino": {"altura_base_m": 1.20, "modificador_altura_dados": "2d4", "fator_altura_cm": 2.5, "peso_base_kg": 50, "modificador_peso_texto": "x (2d6 x 0,5) kg", "modificador_peso_dados": "2d6", "fator_peso_kg": 0.5},
            },
            {
                "raca_id": "elfo",
                "masculino": {"altura_base_m": 1.45, "modificador_altura_dados": "2d6", "fator_altura_cm": 2.5, "peso_base_kg": 42, "modificador_peso_texto": "x (1d6 x 0,5) kg", "modificador_peso_dados": "1d6", "fator_peso_kg": 0.5},
                "feminino": {"altura_base_m": 1.45, "modificador_altura_dados": "2d6", "fator_altura_cm": 2.5, "peso_base_kg": 40, "modificador_peso_texto": "x (1d6 x 0,5) kg", "modificador_peso_dados": "1d6", "fator_peso_kg": 0.5},
            },
            {
                "raca_id": "gnomo",
                "masculino": {"altura_base_m": 0.90, "modificador_altura_dados": "2d4", "fator_altura_cm": 2.5, "peso_base_kg": 20, "modificador_peso_texto": "x 0,5 kg", "modificador_peso_dados": None, "fator_peso_kg": 0.5},
                "feminino": {"altura_base_m": 0.85, "modificador_altura_dados": "2d4", "fator_altura_cm": 2.5, "peso_base_kg": 17, "modificador_peso_texto": "x 0,5 kg", "modificador_peso_dados": None, "fator_peso_kg": 0.5},
            },
            {
                "raca_id": "meio_elfo",
                "masculino": {"altura_base_m": 1.55, "modificador_altura_dados": "2d8", "fator_altura_cm": 2.5, "peso_base_kg": 50, "modificador_peso_texto": "x (2d4 x 0,5) kg", "modificador_peso_dados": "2d4", "fator_peso_kg": 0.5},
                "feminino": {"altura_base_m": 1.45, "modificador_altura_dados": "2d8", "fator_altura_cm": 2.5, "peso_base_kg": 40, "modificador_peso_texto": "x (2d4 x 0,5) kg", "modificador_peso_dados": "2d4", "fator_peso_kg": 0.5},
            },
            {
                "raca_id": "meio_orc",
                "masculino": {"altura_base_m": 1.65, "modificador_altura_dados": "2d10", "fator_altura_cm": 2.5, "peso_base_kg": 65, "modificador_peso_texto": "x (2d4 x 0,5) kg", "modificador_peso_dados": "2d4", "fator_peso_kg": 0.5},
                "feminino": {"altura_base_m": 1.45, "modificador_altura_dados": "2d10", "fator_altura_cm": 2.5, "peso_base_kg": 45, "modificador_peso_texto": "x (2d4 x 0,5) kg", "modificador_peso_dados": "2d4", "fator_peso_kg": 0.5},
            },
            {
                "raca_id": "halfling",
                "masculino": {"altura_base_m": 0.80, "modificador_altura_dados": "2d4", "fator_altura_cm": 2.5, "peso_base_kg": 15, "modificador_peso_texto": "x 0,5 kg", "modificador_peso_dados": None, "fator_peso_kg": 0.5},
                "feminino": {"altura_base_m": 0.75, "modificador_altura_dados": "2d4", "fator_altura_cm": 2.5, "peso_base_kg": 12, "modificador_peso_texto": "x 0,5 kg", "modificador_peso_dados": None, "fator_peso_kg": 0.5},
            },
        ],
    }

    orientacoes_criacao = {
        "lateralidade": ["destro", "canhoto"],
        "perguntas_historia": [
            "Como ele decidiu ser um aventureiro?",
            "Como ele entrou para sua classe?",
            "Onde ele conseguiu seu equipamento inicial?",
            "Qual foi a pior coisa que já lhe aconteceu?",
            "Qual foi a melhor coisa que já lhe aconteceu?",
            "Ele mantém contato com a família?",
            "O que a família pensa dele?",
        ],
        "exemplos_adaptacao": {
            "katana": "Não possui entrada própria na Tabela 7–5; utilize uma espada bastarda (obra-prima).",
            "observacao": "Customizações substanciais de raça, classe, perícias ou equipamentos requerem aprovação do Mestre.",
        },
    }

    return {
        "idade_inicial": idade_inicial,
        "envelhecimento": envelhecimento,
        "altura_e_peso": altura_e_peso,
        "orientacoes_criacao": orientacoes_criacao,
    }


def construir_descricao() -> dict[str, Any]:
    """Monta a estrutura completa de dados/dnd35/descricao.json."""
    return {
        "metadados": {
            "sistema": "Dungeons & Dragons 3.5",
            "edicao": "Livro do Jogador (Edição Revisada em Português)",
            "capitulo": "Capítulo 6: Descrição",
            "paginas": "103–110",
            "fonte_pdf": "ref/3.5/3.5 tendencias - deuses - caracteristicas.pdf",
            "observacao_edicao": (
                "No PDF PT-BR o cabeçalho superior imprime 'CAPÍTULO 5: DESCRIÇÃO' por erro tipográfico de diagramação, "
                "enquanto o rodapé ('CAPÍTULO SEIS') e as Tabelas 6–1 a 6–6 confirmam o Capítulo 6."
            ),
        },
        "tendencias": _tendencias(),
        "religiao": _religiao(),
        "caracteristicas_fisicas": _caracteristicas_fisicas(),
    }


def validar_descricao(dados: dict[str, Any]) -> list[str]:
    """Valida integridade estrutural e referências cruzadas com raças, classes e equipamentos."""
    erros: list[str] = []

    racas_json = json.loads(CAMINHO_RACAS.read_text(encoding="utf-8"))
    classes_json = json.loads(CAMINHO_CLASSES.read_text(encoding="utf-8"))
    equip_json = json.loads(CAMINHO_EQUIPAMENTOS.read_text(encoding="utf-8"))

    racas_validas = {r["id"] for r in racas_json["racas"]}
    classes_validas = {c["id"] for c in classes_json["classes"]}
    armas_validas = {a["id"] for a in equip_json["armas"]}

    lista_tendencias = dados["tendencias"]["lista"]
    ids_tendencias = {t["id"] for t in lista_tendencias}
    if len(lista_tendencias) != 9 or len(ids_tendencias) != 9:
        erros.append(f"Esperadas 9 tendências únicas, encontrado {len(lista_tendencias)}")

    tendencias_tab61 = {row["tendencia_id"] for row in dados["tendencias"]["tabela_6_1_tendencias_comuns"]}
    if tendencias_tab61 != ids_tendencias:
        erros.append(f"Tabela 6–1 diverge das 9 tendências: {tendencias_tab61 ^ ids_tendencias}")

    deuses = dados["religiao"]["deuses"]
    ids_deuses = {d["id"] for d in deuses}
    if len(deuses) != 19 or len(ids_deuses) != 19:
        erros.append(f"Esperados 19 deuses únicos, encontrado {len(deuses)}")

    for deus in deuses:
        if deus["tendencia_id"] not in ids_tendencias:
            erros.append(f"Deus {deus['id']} com tendência inválida: {deus['tendencia_id']}")
        if deus["arma_predileta_id"] not in armas_validas:
            erros.append(f"Deus {deus['id']} referencia arma inexistente: {deus['arma_predileta_id']}")
        if deus["raca_patrona_id"] and deus["raca_patrona_id"] not in racas_validas:
            erros.append(f"Deus {deus['id']} referencia raça inexistente: {deus['raca_patrona_id']}")

    racas_tab62 = {row["raca_id"] for row in dados["religiao"]["deuses_por_raca"]}
    if racas_tab62 != racas_validas:
        erros.append(f"Tabela 6–2 não cobre exatamente as 7 raças: {racas_tab62 ^ racas_validas}")
    for row in dados["religiao"]["deuses_por_raca"]:
        for did in row["deuses_ids"]:
            if did not in ids_deuses:
                erros.append(f"Tabela 6–2 ({row['raca_id']}) referencia deus inexistente: {did}")

    classes_tab63 = {row["classe_id"] for row in dados["religiao"]["deuses_por_classe"] if not row["especializacao"]}
    if classes_tab63 != classes_validas:
        erros.append(f"Tabela 6–3 não cobre exatamente as 11 classes: {classes_tab63 ^ classes_validas}")
    for row in dados["religiao"]["deuses_por_classe"]:
        for did in row["deuses_ids"]:
            if did not in ids_deuses:
                erros.append(f"Tabela 6–3 ({row['classe_id']}) referencia deus inexistente: {did}")

    car = dados["caracteristicas_fisicas"]
    grupos_classes = set()
    for grp, cls_list in car["idade_inicial"]["grupos_classe"].items():
        if grp not in {"simples", "moderado", "complexo"}:
            erros.append(f"Grupo de classe inválido na Tabela 6–4: {grp}")
        grupos_classes.update(cls_list)
    if grupos_classes != classes_validas:
        erros.append(f"Grupos da Tabela 6–4 não cobrem exatamente as 11 classes: {grupos_classes ^ classes_validas}")

    for chave_raca in ("idade_inicial", "envelhecimento", "altura_e_peso"):
        ids_secao = {row["raca_id"] for row in car[chave_raca]["por_raca"]}
        if ids_secao != racas_validas:
            erros.append(f"Seção {chave_raca} não cobre exatamente as 7 raças: {ids_secao ^ racas_validas}")

    return erros


def main() -> None:
    """Gera dados/dnd35/descricao.json e executa validação cruzada."""
    dados = construir_descricao()
    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    CAMINHO_SAIDA.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    recarregado = json.loads(CAMINHO_SAIDA.read_text(encoding="utf-8"))
    erros = validar_descricao(recarregado)
    if erros:
        for erro in erros:
            print(f"ERRO: {erro}")
        raise SystemExit(1)

    print(
        f"descricao.json gerado e validado com sucesso! "
        f"({len(recarregado['tendencias']['lista'])} tendências, "
        f"{len(recarregado['religiao']['deuses'])} deuses, "
        f"{len(recarregado['caracteristicas_fisicas']['altura_e_peso']['por_raca'])} raças com idade/envelhecimento/altura/peso)"
    )


if __name__ == "__main__":
    main()
